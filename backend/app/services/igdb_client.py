import asyncio
import json
import logging
import re
import time
import unicodedata
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Literal

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from app.core.config import get_settings
from app.services.cache import CacheBackend, get_cache
from app.services.http_errors import raise_for_status_redacted

logger = logging.getLogger(__name__)

IGDB_TOKEN_URL = "https://id.twitch.tv/oauth2/token"
IGDB_API_BASE = "https://api.igdb.com/v4"

SEARCH_CACHE_TTL_SECONDS = 5 * 60
# IGDB's maximum `limit` per request.
ALTERNATIVE_NAMES_BATCH_SIZE = 500
COVER_CACHE_TTL_SECONDS = 24 * 60 * 60
VERSION_PARENT_CACHE_TTL_SECONDS = 24 * 60 * 60
# The link picker's list of a base game's add-ons: new DLC is rare, and import/resync never use it.
ADDON_LIST_CACHE_TTL_SECONDS = 6 * 60 * 60

# IGDB's games.category/game_type ordinal scheme (0-14) — see GameCategory in
# app/models/catalog.py for the named enum this mirrors; kept as bare ints here rather than
# importing that model, since this client only speaks IGDB's wire format and leaves
# interpreting it to the service layer.
#
# Independently ownable/playable releases — what search should surface, and the only things
# someone should be able to add directly: main_game(0), bundle(3), standalone_expansion(4),
# remake(8), remaster(9), expanded_game(10), port(11).
_BROWSABLE_GAME_TYPES = (0, 3, 4, 8, 9, 10, 11)
# Content that only makes sense bolted onto an existing copy, never independently playable:
# dlc_addon(1), expansion(2), pack(13). The only categories get_addons_by_parent_igdb_id
# should ever cascade-import alongside a game — everything else a parent_game backlink
# turns up (mods, bundles, remasters, ports, ...) is something the user adds on its own, by
# searching for it directly, not a side effect of adding something else.
_HIERARCHICAL_ADDON_GAME_TYPES = (1, 2, 13)

# IGDB's Apicalypse query language expands relations inline via dot-notation — no extra
# round trips needed for genres/companies/franchises/collections/screenshots/videos/
# release_dates/platforms, verified against the real API while building this (M8). `fields
# *` alone would return these as bare ids; combining it with explicit dot-paths upgrades
# just those fields to nested objects while leaving every scalar field from `*` untouched.
GAME_FIELDS = (
    "fields *,"
    "genres.name,genres.slug,"
    "involved_companies.company.id,involved_companies.company.name,"
    "involved_companies.company.slug,involved_companies.company.logo.url,"
    "involved_companies.developer,involved_companies.publisher,"
    "involved_companies.porting,involved_companies.supporting,"
    "franchises.name,franchises.slug,"
    "collections.name,collections.slug,"
    "screenshots.url,"
    "artworks.url,"
    "videos.video_id,videos.name,"
    "release_dates.date,release_dates.human,release_dates.release_region,"
    "release_dates.platform.id,release_dates.platform.name,"
    "platforms.name,platforms.slug,platforms.abbreviation,"
    # parent_game is IGDB's generic backlink (same field get_addons_by_parent_igdb_id
    # queries against) — expanding it here means a game added directly, rather than
    # discovered via its parent's relation arrays, still carries its conceptual parent's
    # name/url, even when we don't have that parent imported locally ourselves.
    "parent_game.name,parent_game.slug,parent_game.url,"
    # Players and co-op support (see extract_play_fields) — per-platform rows, so a
    # game that's 4-player split-screen on Switch but single-player on PC keeps both.
    "multiplayer_modes.offlinemax,multiplayer_modes.offlinecoopmax,multiplayer_modes.onlinemax,"
    "multiplayer_modes.onlinecoopmax,multiplayer_modes.offlinecoop,multiplayer_modes.onlinecoop,"
    "multiplayer_modes.campaigncoop,multiplayer_modes.lancoop,multiplayer_modes.splitscreen,"
    "multiplayer_modes.platform,"
    # Store page links (see extract_store_urls) — expanded here rather than fetched via a
    # separate request, same free-ride-on-the-existing-query treatment as every other
    # relation above. Deliberately the `websites` relation, not `external_games`:
    # external_games only ever carries Steam/Xbox/PlayStation for a handful of source ids
    # (see get_igdb_id_for_steam_appid's comment) and is frequently missing entirely for
    # addons/DLC even when a game has one; `websites` is IGDB's richer, per-storefront-typed
    # list (it's what actually powers the store icons shown on a game's own igdb.com page)
    # and reliably has entries — including Nintendo, which external_games never had at all —
    # confirmed live (2026-09-05) against both a base game and one of its addons.
    "websites.url,websites.type,"
    # IGDB's other names for the game ("GTA 5", "Grand Theft Auto 5", foreign titles), stored
    # so library search can match them — see game_service.alternative_names_from_igdb.
    "alternative_names.name,alternative_names.comment;"
)

# Events' nested relations, expanded the same dot-notation way GAME_FIELDS expands
# genres/companies/etc. — confirmed live (2026-09-13): event_logo and games[].cover both
# expand inline with no separate batched lookup needed (unlike game covers, which don't
# carry a usable url this way and need get_covers_by_ids); event_networks.network_type is
# its own reference entity and needs the explicit `.name` dot-path, or it comes back as a
# bare ordinal int instead of a string.
EVENT_FIELDS = (
    "fields *,"
    "event_logo.url,"
    "event_networks.url,event_networks.network_type.name,"
    "videos.video_id,videos.name,"
    "games.id,games.name,games.cover.url;"
)

# IGDB's website_types ids for the storefronts this app links out to, confirmed live against
# the real API (2026-09-05) by cross-referencing the `type.type` labels IGDB's own site shows.
_STORE_WEBSITE_TYPES = {
    "steam_store_url": 13,
    "xbox_store_url": 22,
    "playstation_store_url": 23,
    "nintendo_store_url": 24,
    "epic_games_store_url": 16,
    "gog_store_url": 17,
}


def extract_store_urls(igdb_game: dict) -> dict[str, str | None]:
    """Picks one store URL per storefront out of a game payload's expanded websites list (see
    GAME_FIELDS). Where a storefront has more than one entry, prefer the more specific/readable
    xbox.com one over any other Xbox-typed URL (mirrors the same tie-break external_games used
    to need); otherwise just take the first URL found for that type."""
    urls_by_type: dict[int, list[str]] = {}
    for website in igdb_game.get("websites") or []:
        url = website.get("url")
        website_type = website.get("type")
        if url and website_type is not None:
            urls_by_type.setdefault(website_type, []).append(url)

    result: dict[str, str | None] = {}
    for field_name, type_id in _STORE_WEBSITE_TYPES.items():
        candidates = urls_by_type.get(type_id, [])
        preferred = next((url for url in candidates if "xbox.com" in url), None)
        result[field_name] = preferred or (candidates[0] if candidates else None)
    return result


# IGDB's external_game_source ids for GOG and Epic (Steam is 1, see
# get_igdb_id_for_steam_appid).
EXTERNAL_SOURCE_GOG = 5
EXTERNAL_SOURCE_EPIC = 26

# IGDB's game_modes ids: 1 Single player, 2 Multiplayer, 3 Co-operative, 4 Split screen,
# 5 MMO, 6 Battle Royale.
_SINGLE_PLAYER_MODE = 1
# Plain "Multiplayer" says nothing about where (Pico Park is a couch game), so only these
# count as online on their own.
_ONLINE_ONLY_MODES = {5, 6}
_COOP_MODE = 3
_SPLIT_SCREEN_MODE = 4


def extract_play_fields(igdb_game: dict) -> dict[str, int | bool | None]:
    """The Game columns behind the Players and Time to beat filters, out of a game payload's
    multiplayer_modes/game_modes (see GAME_FIELDS) and the time_to_beat row
    _attach_time_to_beats adds. local_players takes the best of every platform's row — the
    Games list filters a game, not one copy of it."""
    modes = igdb_game.get("multiplayer_modes") or []
    game_modes = set(igdb_game.get("game_modes") or [])
    # IGDB's offline counts include LAN play: a row that's LAN co-op without split screen
    # (Counter-Strike 2's 99, Age of Empires II's 8) says nothing about one console or screen.
    local_players = max(
        (
            max(mode.get("offlinemax") or 0, mode.get("offlinecoopmax") or 0)
            for mode in modes
            if mode.get("splitscreen") or not mode.get("lancoop")
        ),
        default=0,
    )
    if not local_players and game_modes == {_SINGLE_PLAYER_MODE}:
        local_players = 1
    # Split screen with no count (LEGO 2K Drive) is still two players on one screen at least.
    if not local_players and _SPLIT_SCREEN_MODE in game_modes:
        local_players = 2
    if modes:
        online = any(max(mode.get("onlinemax") or 0, mode.get("onlinecoopmax") or 0) > 1 for mode in modes) or bool(
            game_modes & _ONLINE_ONLY_MODES
        )
    elif game_modes & _ONLINE_ONLY_MODES:
        online = True
    elif game_modes == {_SINGLE_PLAYER_MODE}:
        online = False
    else:
        online = None
    coop = any(mode.get("offlinecoop") or mode.get("onlinecoop") or mode.get("campaigncoop") for mode in modes)
    time_to_beat = igdb_game.get("time_to_beat") or {}
    return {
        "local_players": local_players or None,
        "online_multiplayer": online,
        "coop": (coop or _COOP_MODE in game_modes) if (modes or game_modes) else None,
        "time_to_beat_main": time_to_beat.get("normally"),
        "time_to_beat_complete": time_to_beat.get("completely"),
    }

# IGDB/Twitch hiccups and transient network errors are worth retrying; a 4xx (bad
# credentials, malformed query) never gets better on retry, so only retry on
# connection-level failures and 5xx responses.
_retryable = retry(
    retry=retry_if_exception_type((httpx.TransportError, httpx.HTTPStatusError)),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=0.5, max=4),
    reraise=True,
)


# The least time between two IGDB requests from one client: IGDB allows about 4 a second.
# Tests set it to 0 (tests/conftest.py).
MIN_REQUEST_INTERVAL_SECONDS = 0.26


class IGDBCredentialsError(Exception):
    """Raised when IGDB_CLIENT_ID / IGDB_CLIENT_SECRET aren't configured."""


# How many GOG product ids go into one external_games lookup.
GOG_LOOKUP_BATCH_SIZE = 50
# How many Epic ids (up to three per game) go into one external_games lookup.
EPIC_LOOKUP_BATCH_SIZE = 150
# How many Epic titles go into one external_games name lookup (a title can have a few rows).
EPIC_NAME_BATCH_SIZE = 100
_TRADEMARK_SIGNS = re.compile(r"[™®©]")


def epic_title_key(title: str) -> str:
    """An Epic store title as IGDB's Epic entries name it, for comparing: without ™/®/©,
    spaces collapsed, case ignored."""
    return " ".join(_TRADEMARK_SIGNS.sub("", title).split()).casefold()


def epic_title_for_lookup(title: str) -> str:
    """The title sent to IGDB: Epic's own, without ™/®/© (IGDB's Epic names leave them out)."""
    return " ".join(_TRADEMARK_SIGNS.sub("", title).split())


# Edition suffixes a catalog title can carry while IGDB files the game under its base
# title ("Hades: Game of the Year Edition" is IGDB's "Hades"), longest first so the
# alternation below prefers the whole suffix over a shorter tail of it.
#
# Only edition words that never name a different game: Remastered, Definitive, Enhanced,
# Director's Cut, Special, Anniversary and Complete editions are often their own IGDB game
# (Dark Souls Remastered, Age of Empires II: Definitive Edition, Skyrim Special Edition...),
# so stripping them would link the original instead. Editions IGDB does list match before
# this ever runs (get_igdb_ids_for_edition_names).
_EDITION_SUFFIXES = (
    "game of the year edition",
    "collector's edition",
    "ultimate edition",
    "deluxe edition",
    "goty edition",
    "gold edition",
)
_EDITION_SUFFIX_PATTERN = re.compile(
    r"[\s:–—-]+(" + "|".join(re.escape(suffix) for suffix in _EDITION_SUFFIXES) + r")$",
    re.IGNORECASE,
)
_SID_MEIER_PREFIX = re.compile(r"^sid meier['’]s\s+", re.IGNORECASE)


def epic_normalized_title_for_lookup(title: str) -> str | None:
    """The title with the "Sid Meier's" prefix and any edition suffix stripped, for a
    second-chance lookup when the raw title matched nothing. Returns None when the
    title has nothing to strip, so callers don't re-query what already failed.
    "Sid Meier's Civilization VI: Gathering Storm — Deluxe Edition" becomes
    "Civilization VI: Gathering Storm"; "Hades" stays None."""
    normalized = epic_title_for_lookup(title).replace("’", "'")
    lookup = normalized
    # Prefix first: "Sid Meier's Civilization VI" -> "Civilization VI".
    normalized = _SID_MEIER_PREFIX.sub("", normalized)
    # Then edition suffixes, looping so "Game: GOTY Edition Remastered" sheds both.
    for _ in range(3):
        stripped = _EDITION_SUFFIX_PATTERN.sub("", normalized).strip()
        if stripped == normalized:
            break
        normalized = stripped
    normalized = normalized.rstrip(": -–—").strip()
    if not normalized or normalized == lookup:
        return None
    return normalized


def _escape_apicalypse_string(value: str) -> str:
    """Apicalypse (IGDB's query language) delimits strings with double quotes; without
    escaping, a search term containing a `"` could break out of the string and inject
    arbitrary query clauses."""
    return value.replace("\\", "\\\\").replace('"', '\\"')


def igdb_slug(title: str) -> str:
    """A title as IGDB slugs it: accents and apostrophes dropped, "&" as "and", ™/®/©
    dropped, everything else that isn't a letter or digit a single dash. So punctuation never
    stops a match: "Forza Horizon 5 Premium Edition" and IGDB's "Forza Horizon 5: Premium
    Edition" share forza-horizon-5-premium-edition. IGDB gives later games with a taken slug
    "--1", "--2"... (two games called Hades: hades, hades--1)."""
    text = unicodedata.normalize("NFKD", _TRADEMARK_SIGNS.sub("", title))
    text = "".join(char for char in text if not unicodedata.combining(char)).lower()
    text = text.replace("&", " and ").replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


# IGDB game_type ids that are a game of their own, the kinds VGT's Add Game accepts: main game,
# standalone expansion, remake, remaster, expanded game, port (null reads as a main game).
# DLC, expansions, bundles, packs and the rest never auto-match.
_STANDALONE_GAME_TYPES = {None, 0, 4, 8, 9, 10, 11}
_SLUG_DUPLICATE_SUFFIX = re.compile(r"--\d+$")


class IGDBClient:
    def __init__(
        self,
        client_id: str | None = None,
        client_secret: str | None = None,
        http_client: httpx.AsyncClient | None = None,
        cache: CacheBackend | None = None,
    ) -> None:
        settings = get_settings()
        self._client_id = client_id or settings.igdb_client_id
        self._client_secret = client_secret or settings.igdb_client_secret
        self._http = http_client or httpx.AsyncClient(timeout=10.0)
        self._cache = cache or get_cache()
        self._access_token: str | None = None
        self._token_expires_at: datetime | None = None
        # Request spacing (see _space_requests): created on first use, so it belongs to the
        # event loop that uses this client.
        self._spacing_lock: asyncio.Lock | None = None
        self._last_request_at = 0.0

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> "IGDBClient":
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await self.aclose()

    async def _space_requests(self) -> None:
        """Waits until at least MIN_REQUEST_INTERVAL_SECONDS have passed since this client's
        last request started. IGDB allows about 4 requests a second, and callers may run
        several lookups at once (the Epic import matches its batches concurrently), so the
        spacing lives here, where every request goes through."""
        if MIN_REQUEST_INTERVAL_SECONDS <= 0:
            return
        if self._spacing_lock is None:
            self._spacing_lock = asyncio.Lock()
        async with self._spacing_lock:
            wait = self._last_request_at + MIN_REQUEST_INTERVAL_SECONDS - time.monotonic()
            if wait > 0:
                await asyncio.sleep(wait)
            self._last_request_at = time.monotonic()

    @_retryable
    async def _request(self, method: str, url: str, **kwargs: object) -> httpx.Response:
        await self._space_requests()
        response = await self._http.request(method, url, **kwargs)
        # The Twitch token request carries the client secret in its query string.
        raise_for_status_redacted(response)
        return response

    async def _get_access_token(self) -> str:
        if not self._client_id or not self._client_secret:
            raise IGDBCredentialsError("IGDB_CLIENT_ID / IGDB_CLIENT_SECRET are not configured")

        # 60s safety margin so a token doesn't expire mid-request.
        if (
            self._access_token
            and self._token_expires_at
            and self._token_expires_at > datetime.now(UTC) + timedelta(seconds=60)
        ):
            return self._access_token

        response = await self._request(
            "POST",
            IGDB_TOKEN_URL,
            params={
                "client_id": self._client_id,
                "client_secret": self._client_secret,
                "grant_type": "client_credentials",
            },
        )
        data = response.json()
        self._access_token = data["access_token"]
        self._token_expires_at = datetime.now(UTC) + timedelta(seconds=data.get("expires_in", 0))
        return self._access_token

    async def _auth_headers(self) -> dict[str, str]:
        token = await self._get_access_token()
        return {"Client-ID": self._client_id, "Authorization": f"Bearer {token}"}

    async def search_games(
        self, query: str, limit: int = 25, category_scope: Literal["game", "addon"] = "game"
    ) -> list[dict]:
        cache_key = f"igdb:search:{category_scope}:{limit}:{query.lower().strip()}"
        cached = await self._cache.get(cache_key)
        if cached is not None:
            return json.loads(cached)

        headers = await self._auth_headers()
        escaped_query = _escape_apicalypse_string(query)
        if category_scope == "addon":
            # No `| game_type = null` fallback here, unlike the "game" scope below: an
            # unclassified hit being guessed as a DLC/expansion/pack is too risky to surface
            # as a Link-to-IGDB suggestion for a custom addon.
            addon_types = ",".join(str(t) for t in _HIERARCHICAL_ADDON_GAME_TYPES)
            where_clause = f"game_type = ({addon_types})"
        else:
            # Not filtered by parent_game = null: a remaster/standalone expansion/bundle/remake
            # commonly carries a parent_game backlink to the original it's related to, but is
            # still something the user should be able to find and add on its own — the
            # game_type allowlist alone is what keeps DLC/expansion/pack/mods/etc. out of
            # search, regardless of whether they happen to have a backlink.
            browsable_types = ",".join(str(t) for t in _BROWSABLE_GAME_TYPES)
            where_clause = f"game_type = ({browsable_types}) | game_type = null"
        body = f'{GAME_FIELDS}\nsearch "{escaped_query}";\nwhere {where_clause};\nlimit {int(limit)};'
        response = await self._request("POST", f"{IGDB_API_BASE}/games", headers=headers, content=body)
        games = response.json()

        await self._attach_covers(games, headers)
        _normalize_nested_image_urls(games)
        await self._cache.set(cache_key, json.dumps(games), ttl_seconds=SEARCH_CACHE_TTL_SECONDS)
        return games

    async def get_games_by_ids(self, ids: list[int]) -> list[dict]:
        if not ids:
            return []

        headers = await self._auth_headers()
        id_list = ",".join(str(int(i)) for i in ids)
        body = f"{GAME_FIELDS}\nwhere id = ({id_list});\nlimit {len(ids)};"
        response = await self._request("POST", f"{IGDB_API_BASE}/games", headers=headers, content=body)
        games = response.json()

        await self._attach_covers(games, headers)
        await self._attach_time_to_beats(games, headers)
        _normalize_nested_image_urls(games)
        return games

    async def get_alternative_names_by_ids(self, ids: list[int]) -> dict[int, list[dict]]:
        """IGDB id → that game's alternative_names entries ({name, comment}), for the
        "Fetch alternative names" job. Queried on /games with the names expanded rather than
        on /alternative_names: one row per game means `limit` is exactly len(ids), however
        many names each game has. Callers pass at most ALTERNATIVE_NAMES_BATCH_SIZE ids."""
        if not ids:
            return {}

        headers = await self._auth_headers()
        id_list = ",".join(str(int(i)) for i in ids)
        body = (
            "fields alternative_names.name,alternative_names.comment;\n"
            f"where id = ({id_list});\nlimit {len(ids)};"
        )
        response = await self._request("POST", f"{IGDB_API_BASE}/games", headers=headers, content=body)
        return {game["id"]: game.get("alternative_names") or [] for game in response.json()}

    async def get_addons_by_parent_igdb_id(self, parent_igdb_id: int) -> list[dict]:
        """The hierarchical addons (DLC/expansion/pack only) of a game per IGDB's
        parent_game relationship — filtered by game_type so importing/resyncing a game only
        ever pulls in content that extends that specific copy. A parent_game backlink also
        turns up siblings (remasters, bundles, standalone expansions, mods, ...), but those
        are independently ownable/playable; cascading them in here is what used to flood the
        database with games nobody asked to add. Strict, no game_type IS NULL fallback:
        unlike search (where benefit of the doubt makes sense for something the user picked
        deliberately), an unclassifiable backlink hit here is exactly the kind of ambiguous
        case that shouldn't get auto-imported as a side effect."""
        headers = await self._auth_headers()
        hierarchical_types = ",".join(str(t) for t in _HIERARCHICAL_ADDON_GAME_TYPES)
        body = (
            f"{GAME_FIELDS}\n"
            f"where parent_game = {int(parent_igdb_id)} & game_type = ({hierarchical_types});\n"
            f"limit 100;"
        )
        response = await self._request("POST", f"{IGDB_API_BASE}/games", headers=headers, content=body)
        addons = response.json()

        await self._attach_covers(addons, headers)
        await self._attach_time_to_beats(addons, headers)
        _normalize_nested_image_urls(addons)
        return addons

    async def get_version_parent(self, igdb_id: int) -> dict | None:
        """The base game an edition is a version of (IGDB's version_parent), as {id, name,
        slug, url}, or None. E.g. Forza Horizon 5: Premium Edition (171270) -> Forza Horizon 5.
        Cached for a day: it rarely changes, and a game page asks on every view."""
        cache_key = f"igdb:version-parent:{int(igdb_id)}"
        cached = await self._cache.get(cache_key)
        if cached is not None:
            return json.loads(cached)
        headers = await self._auth_headers()
        body = (
            "fields version_parent.name,version_parent.slug,version_parent.url;\n"
            f"where id = {int(igdb_id)};\nlimit 1;"
        )
        response = await self._request("POST", f"{IGDB_API_BASE}/games", headers=headers, content=body)
        rows = response.json()
        parent = rows[0].get("version_parent") if rows else None
        result = parent if isinstance(parent, dict) and parent.get("id") is not None else None
        await self._cache.set(cache_key, json.dumps(result), ttl_seconds=VERSION_PARENT_CACHE_TTL_SECONDS)
        return result

    async def get_version_parent_ids(self, ids: list[int]) -> dict[int, int | None]:
        """Each game's version_parent id (None for a base game), 500 per request: backfills
        games imported before VGT stored it."""
        headers = await self._auth_headers()
        result: dict[int, int | None] = {}
        for start in range(0, len(ids), 500):
            chunk = ids[start : start + 500]
            id_list = ",".join(str(int(i)) for i in chunk)
            body = f"fields version_parent;\nwhere id = ({id_list});\nlimit 500;"
            response = await self._request("POST", f"{IGDB_API_BASE}/games", headers=headers, content=body)
            found = {row["id"]: row.get("version_parent") for row in response.json() if "id" in row}
            for igdb_id in chunk:
                parent = found.get(igdb_id)
                result[igdb_id] = parent if isinstance(parent, int) else None
        return result

    async def get_addons_by_parent_igdb_id_cached(self, parent_igdb_id: int) -> list[dict]:
        """get_addons_by_parent_igdb_id, cached for a few hours — for the link picker, so reopening it
        (and then linking from it) doesn't ask IGDB again. Import/resync keep using the
        uncached call, which must always see IGDB's current list."""
        cache_key = f"igdb:addons:{int(parent_igdb_id)}"
        cached = await self._cache.get(cache_key)
        if cached is not None:
            return json.loads(cached)
        addons = await self.get_addons_by_parent_igdb_id(parent_igdb_id)
        await self._cache.set(cache_key, json.dumps(addons), ttl_seconds=ADDON_LIST_CACHE_TTL_SECONDS)
        return addons

    async def get_igdb_id_for_steam_appid(self, steam_app_id: int) -> int | None:
        """Matches a Steam AppID to an IGDB game id via the external_games endpoint.
        external_game_source = 1 is Steam — confirmed via a live query (2026-08-29):
        IGDB's older documented `category` enum field is no longer populated on current
        rows, `external_game_source` is what's actually set today (verified against two
        known AppIDs — 220/Half-Life 2 and 730/CS:GO — both returning a
        store.steampowered.com url with external_game_source=1)."""
        headers = await self._auth_headers()
        escaped_appid = _escape_apicalypse_string(str(steam_app_id))
        body = f'fields game;\nwhere uid = "{escaped_appid}" & external_game_source = 1;\nlimit 1;'
        response = await self._request("POST", f"{IGDB_API_BASE}/external_games", headers=headers, content=body)
        matches = response.json()
        return matches[0]["game"] if matches and "game" in matches[0] else None

    async def get_igdb_ids_for_gog_products(self, gog_product_ids: list[int]) -> dict[int, int]:
        """GOG product ids -> IGDB game ids in one external_games query (Apicalypse accepts a
        uid tuple), instead of one request per game like the Steam lookup above. GOG is
        external_game_source 5 in IGDB's External Game Source enum. Ids with no mapping are
        simply absent from the result. Callers keep each batch at or under
        GOG_LOOKUP_BATCH_SIZE, well inside IGDB's 500-row limit."""
        if not gog_product_ids:
            return {}
        headers = await self._auth_headers()
        uids = ", ".join(f'"{_escape_apicalypse_string(str(product_id))}"' for product_id in gog_product_ids)
        body = (
            f"fields game, uid;\nwhere uid = ({uids}) & external_game_source = {EXTERNAL_SOURCE_GOG};\n"
            f"limit {len(gog_product_ids)};"
        )
        response = await self._request("POST", f"{IGDB_API_BASE}/external_games", headers=headers, content=body)
        return {
            int(row["uid"]): int(row["game"])
            for row in response.json()
            if "game" in row and str(row.get("uid", "")).isdigit()
        }

    async def get_igdb_ids_for_epic_uids(self, uids: list[str]) -> dict[str, int]:
        """Epic ids -> IGDB game ids in one external_games query, like the GOG lookup above.
        IGDB files an Epic Games Store game (external_game_source 26) under its store offer id
        (checked against Epic's own listings), which the library API doesn't give; callers send
        the ids it does (catalog item id, namespace, product id) in case one matches, then fall
        back to get_igdb_ids_for_epic_names. Ids with no mapping are absent. Callers keep each
        batch at or under EPIC_LOOKUP_BATCH_SIZE ids."""
        if not uids:
            return {}
        headers = await self._auth_headers()
        quoted = ", ".join(f'"{_escape_apicalypse_string(uid)}"' for uid in uids)
        body = (
            f"fields game, uid;\nwhere uid = ({quoted}) & external_game_source = {EXTERNAL_SOURCE_EPIC};\n"
            f"limit {len(uids)};"
        )
        response = await self._request("POST", f"{IGDB_API_BASE}/external_games", headers=headers, content=body)
        return {str(row["uid"]): int(row["game"]) for row in response.json() if "game" in row and row.get("uid")}

    async def get_igdb_ids_for_epic_names(self, names: list[str]) -> dict[str, int]:
        """Epic store titles -> IGDB game ids, matching only IGDB's Epic Games Store entries
        (external_game_source 26), whose name is the store title. Keyed by epic_title_key, so
        "DEATHLOOP" and "Dishonored®: Death of the Outsider™" find theirs. A title IGDB maps to
        more than one game is left out rather than guessed. Callers keep each batch at or under
        EPIC_NAME_BATCH_SIZE titles."""
        if not names:
            return {}
        headers = await self._auth_headers()
        quoted = ", ".join(f'"{_escape_apicalypse_string(name)}"' for name in names)
        body = (
            f"fields game, name;\nwhere name = ({quoted}) & external_game_source = {EXTERNAL_SOURCE_EPIC};\n"
            "limit 500;"
        )
        response = await self._request("POST", f"{IGDB_API_BASE}/external_games", headers=headers, content=body)
        games: dict[str, set[int]] = {}
        for row in response.json():
            if "game" in row and row.get("name"):
                games.setdefault(epic_title_key(str(row["name"])), set()).add(int(row["game"]))
        return {key: next(iter(ids)) for key, ids in games.items() if len(ids) == 1}

    async def _games_by_slug(self, names: list[str]) -> dict[str, list[dict]]:
        """IGDB games whose slug is each title's slug, or that slug with IGDB's "--n" suffix
        for a later game of the same name: base slug -> every such game (id, game_type,
        version_parent). One request for up to EPIC_NAME_BATCH_SIZE titles."""
        slugs = list(dict.fromkeys(slug for slug in (igdb_slug(name) for name in names) if slug))
        if not slugs:
            return {}
        headers = await self._auth_headers()
        exact = ", ".join(f'"{_escape_apicalypse_string(slug)}"' for slug in slugs)
        later = " | ".join(f'slug ~ "{_escape_apicalypse_string(slug)}--"*' for slug in slugs)
        body = f"fields id, slug, game_type, version_parent;\nwhere slug = ({exact}) | {later};\nlimit 500;"
        response = await self._request("POST", f"{IGDB_API_BASE}/games", headers=headers, content=body)
        games: dict[str, list[dict]] = {}
        for row in response.json():
            if row.get("id") and row.get("slug"):
                games.setdefault(_SLUG_DUPLICATE_SUFFIX.sub("", str(row["slug"])), []).append(row)
        return games

    async def _one_game_per_title(self, names: list[str], keep: Callable[[dict], bool]) -> dict[str, int]:
        """For each title, the one IGDB game with its slug that `keep` accepts, keyed by
        epic_title_key(title). A title with none, or more than one, is left out."""
        games = await self._games_by_slug(names)
        result: dict[str, int] = {}
        for name in names:
            candidates = [row for row in games.get(igdb_slug(name), []) if keep(row)]
            if len(candidates) == 1:
                result[epic_title_key(name)] = int(candidates[0]["id"])
        return result

    async def get_igdb_ids_for_edition_names(self, names: list[str]) -> dict[str, int]:
        """IGDB edition records by title: games IGDB marks as a version of another game
        (version_parent), whatever their game_type — Forza Horizon 5: Premium Edition is a
        "bundle" in IGDB yet the edition VGT keeps as its own game. Matched by slug, so
        punctuation doesn't matter; exactly one or nothing."""
        return await self._one_game_per_title(names, lambda row: row.get("version_parent") is not None)

    async def get_igdb_ids_for_game_names(self, names: list[str]) -> dict[str, int]:
        """IGDB games of their own by title (main games, standalone expansions, remakes,
        remasters, expanded games, ports; never DLC, packs or bundles, and never an edition
        record — get_igdb_ids_for_edition_names covers those). Matched by slug, so punctuation
        doesn't matter, and two games with one name (Hades, hades--1) are left out rather than
        guessed. Keyed by epic_title_key of the title asked for."""
        return await self._one_game_per_title(
            names,
            lambda row: row.get("version_parent") is None and row.get("game_type") in _STANDALONE_GAME_TYPES,
        )

    async def get_upcoming_events(self) -> list[dict]:
        """Events whose end_time hasn't passed yet, soonest first — matches the app's
        "upcoming only, drops off once it ends" scoping (no historical archive). A single
        call: unlike search/covers, EVENT_FIELDS already expands everything needed inline, so
        there's no per-item follow-up fetch and no caching (only ever called from the daily
        sync job or an explicit per-event resync, never a hot request path)."""
        headers = await self._auth_headers()
        now = int(datetime.now(UTC).timestamp())
        body = f"{EVENT_FIELDS}\nwhere end_time > {now};\nsort start_time asc;\nlimit 500;"
        response = await self._request("POST", f"{IGDB_API_BASE}/events", headers=headers, content=body)
        events = response.json()
        _normalize_event_image_urls(events)
        return events

    async def get_event_by_igdb_id(self, igdb_id: int) -> dict | None:
        """Single-event fetch for the per-event Resync action — re-fetches fresh data by id
        rather than relying on whatever the last daily sync happened to cache."""
        headers = await self._auth_headers()
        body = f"{EVENT_FIELDS}\nwhere id = {int(igdb_id)};\nlimit 1;"
        response = await self._request("POST", f"{IGDB_API_BASE}/events", headers=headers, content=body)
        events = response.json()
        if not events:
            return None
        _normalize_event_image_urls(events)
        return events[0]

    async def get_collection_member_game_ids(self, igdb_id: int) -> list[int] | None:
        """Browsable-category game ids belonging to an IGDB collection, for the "resync
        collection" flow that discovers games missing from the local library entirely.
        Fields are limited to id/game_type — the caller re-fetches each game's full payload
        via get_games_by_ids/import_game_from_igdb anyway, so there's no point expanding
        anything else here. `where` filters the collection itself, not its games sub-array
        (Apicalypse doesn't support filtering an expansion) — the game_type allowlist is
        applied client-side below instead, same set search_games uses for category_scope="game"."""
        headers = await self._auth_headers()
        body = f"fields games.id,games.game_type;\nwhere id = {int(igdb_id)};\nlimit 1;"
        response = await self._request("POST", f"{IGDB_API_BASE}/collections", headers=headers, content=body)
        rows = response.json()
        if not rows:
            return None
        return [
            member["id"]
            for member in rows[0].get("games", [])
            if member.get("game_type") in _BROWSABLE_GAME_TYPES or member.get("game_type") is None
        ]

    async def get_franchise_member_game_ids(self, igdb_id: int) -> list[int] | None:
        """Same shape as get_collection_member_game_ids, for IGDB franchises (this app's
        "Series")."""
        headers = await self._auth_headers()
        body = f"fields games.id,games.game_type;\nwhere id = {int(igdb_id)};\nlimit 1;"
        response = await self._request("POST", f"{IGDB_API_BASE}/franchises", headers=headers, content=body)
        rows = response.json()
        if not rows:
            return None
        return [
            member["id"]
            for member in rows[0].get("games", [])
            if member.get("game_type") in _BROWSABLE_GAME_TYPES or member.get("game_type") is None
        ]

    async def _attach_covers(self, games: list[dict], headers: dict[str, str]) -> None:
        cover_ids = [game["cover"] for game in games if game.get("cover")]
        if not cover_ids:
            return

        cover_urls = await self.get_covers_by_ids(cover_ids, headers=headers)
        for game in games:
            if game.get("cover"):
                game["cover_url"] = cover_urls.get(game["cover"])

    async def _attach_time_to_beats(self, games: list[dict], headers: dict[str, str]) -> None:
        """IGDB keeps length estimates in their own endpoint, keyed by game id rather than
        expandable from /games — one batched request per call, like the covers above."""
        game_ids = [game["id"] for game in games if game.get("id")]
        if not game_ids:
            return

        id_list = ",".join(str(int(i)) for i in game_ids)
        body = f"fields game_id,normally,completely;\nwhere game_id = ({id_list});\nlimit {len(game_ids)};"
        response = await self._request("POST", f"{IGDB_API_BASE}/game_time_to_beats", headers=headers, content=body)
        by_game = {row["game_id"]: row for row in response.json()}
        for game in games:
            if game.get("id") in by_game:
                game["time_to_beat"] = by_game[game["id"]]

    async def get_covers_by_ids(
        self, cover_ids: list[int], headers: dict[str, str] | None = None
    ) -> dict[int, str]:
        """Batched, per-id cached cover lookup — at most one HTTP request for whatever
        isn't already cached, instead of one request per game."""
        if not cover_ids:
            return {}

        result: dict[int, str] = {}
        uncached_ids: list[int] = []
        for cover_id in cover_ids:
            cached = await self._cache.get(f"igdb:cover:{cover_id}")
            if cached is not None:
                result[cover_id] = cached
            else:
                uncached_ids.append(cover_id)

        if uncached_ids:
            headers = headers or await self._auth_headers()
            id_list = ",".join(str(int(i)) for i in uncached_ids)
            body = f"fields url;\nwhere id = ({id_list});\nlimit {len(uncached_ids)};"
            response = await self._request("POST", f"{IGDB_API_BASE}/covers", headers=headers, content=body)

            for cover in response.json():
                url = _normalize_cover_url(cover.get("url"))
                if url:
                    result[cover["id"]] = url
                    await self._cache.set(f"igdb:cover:{cover['id']}", url, ttl_seconds=COVER_CACHE_TTL_SECONDS)

        return result


def _normalize_image_url(url: str | None, size: str) -> str | None:
    if not url:
        return None

    sized_url = url.replace("t_thumb", size)
    return f"https:{sized_url}" if sized_url.startswith("//") else sized_url


def _normalize_cover_url(url: str | None) -> str | None:
    # t_cover_big is only 264x374 — fine for the small search-result thumbnails this size
    # was presumably chosen for, but covers get reused at much larger sizes too (the game
    # detail page's cover card, grid tiles on wide/high-DPI displays), where 264px wide
    # source data upscales visibly soft next to the surrounding vector/text UI. t_720p fits
    # a portrait cover within 1280x720 (≈540x720 for a 3:4 cover) — comfortably sharp at any
    # size this app actually renders one, without going as far as the much larger t_1080p.
    return _normalize_image_url(url, "t_720p")


def _normalize_nested_image_urls(games: list[dict]) -> None:
    """Screenshots and company logos arrive as full objects (via GAME_FIELDS' dot-path
    expansion, not a separate batched lookup like covers/_attach_covers) — their urls just
    need the same thumb->bigger-size upgrade applied in place."""
    for game in games:
        for screenshot in game.get("screenshots") or []:
            screenshot["url"] = _normalize_image_url(screenshot.get("url"), "t_screenshot_big")
        for artwork in game.get("artworks") or []:
            artwork["url"] = _normalize_image_url(artwork.get("url"), "t_1080p")
        for involved_company in game.get("involved_companies") or []:
            company = involved_company.get("company") or {}
            logo = company.get("logo")
            if logo:
                logo["url"] = _normalize_image_url(logo.get("url"), "t_thumb")


def _normalize_event_image_urls(events: list[dict]) -> None:
    """event_logo (a landscape banner, confirmed live — not a portrait cover like games) and
    each event-game's cover arrive as full objects via EVENT_FIELDS' dot-path expansion, same
    treatment as _normalize_nested_image_urls above."""
    for event in events:
        logo = event.get("event_logo")
        if logo:
            logo["url"] = _normalize_image_url(logo.get("url"), "t_1080p")
        for game in event.get("games") or []:
            cover = game.get("cover")
            if cover:
                cover["url"] = _normalize_cover_url(cover.get("url"))
