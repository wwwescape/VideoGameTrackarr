import asyncio
import logging
import re
import threading
from collections.abc import Callable
from typing import Any

from sqlalchemy.orm import Session

from app.models.labs import LAB_CONNECTORS, LAB_LOCAL_PLAYER_COUNTS
from app.repositories import connector_repository, game_repository
from app.services import labs, nintendo_titledb
from app.services.job_registry import JobDefinition
from app.services.pcgamingwiki_client import PCGamingWikiClient
from app.services.steam_store_client import SteamStoreClient

logger = logging.getLogger(__name__)

JOB_PLAYERS_FILL = "players_fill"

SOURCE_NINTENDO = "nintendo"
SOURCE_PCGAMINGWIKI = "pcgamingwiki"
SOURCE_STEAM = "steam"

# One lookup a second: PCGamingWiki is a volunteer-run wiki, and Steam's store API has
# informal rate limits (see SteamStoreClient). The job only asks about the games IGDB has no
# count for, so a run is a few minutes, not hours.
_PACE_DELAY_SECONDS = 1.0


# Set by Settings -> Local Player Counts' "Look them all up again" just before it starts the
# job, and read (and cleared) by that run: the job registry runs one at a time and a run takes
# no arguments, so a scheduled run or a plain "Run now" never refreshes.
_refresh_requested = threading.Event()


def request_refresh() -> None:
    _refresh_requested.set()


def cancel_refresh() -> None:
    """For when the run it was meant for couldn't start (one was already running)."""
    _refresh_requested.clear()


def run(
    session_factory: Callable[[], Session],
    report_progress: Callable[[int, int], None] | None = None,
) -> dict[str, Any]:
    refresh = _refresh_requested.is_set()
    _refresh_requested.clear()
    db = session_factory()
    try:
        return asyncio.run(_fill(db, report_progress or (lambda current, total: None), refresh=refresh))
    finally:
        db.close()


async def _fill(db: Session, report_progress: Callable[[int, int], None], *, refresh: bool = False) -> dict[str, Any]:
    """Looks up a local player count for every library game IGDB has none for: the Nintendo
    title database for a game an NX Remote Launcher connector reported (no network call),
    PCGamingWiki for a PC game (it counts players), then the Steam store's categories for a game
    matched to Steam (they only say whether it's played on one screen, so "2 or more").
    What's found goes in local_players_fallback, never local_players, so the next IGDB
    resync doesn't erase it. Games already filled in are skipped unless `refresh`; on a
    refresh, a game found nowhere loses its old count rather than keeping a stale one, but
    one whose lookup fails keeps it."""
    games = game_repository.list_games_missing_local_players(db, include_filled=refresh)
    alternative_names = game_repository.alternative_names_by_game(db, [game.id for game in games])
    logger.info(
        "%d game(s) to look up%s",
        len(games),
        " (looking up the ones already filled in again)" if refresh else "",
    )
    # The Nintendo title list only counts while the Connectors lab (which keeps it) is on.
    switch_titles = (
        connector_repository.nintendo_title_ids_by_game(db) if labs.is_enabled(db, LAB_CONNECTORS) else {}
    )
    wiki = PCGamingWikiClient()
    store = SteamStoreClient()
    found = 0
    failures: list[dict[str, Any]] = []
    looked_up = 0
    try:
        for index, game in enumerate(games):
            try:
                local_players, source, matched_name = None, None, None
                titles = [nintendo_titledb.get_title(title_id) for title_id in switch_titles.get(game.id, [])]
                counts = [title.players for title in titles if title and title.players]
                if counts:
                    local_players, source = max(counts), SOURCE_NINTENDO
                elif game.on_pc or game.steam_app_id is not None:
                    for name in wiki_name_candidates(game.name, alternative_names.get(game.id, [])):
                        if looked_up:
                            await asyncio.sleep(_PACE_DELAY_SECONDS)
                        looked_up += 1
                        local_players = await wiki.get_local_players(name, game.steam_app_id)
                        if local_players is not None:
                            source, matched_name = SOURCE_PCGAMINGWIKI, name
                            break
                if local_players is None and game.steam_app_id is not None:
                    if looked_up:
                        await asyncio.sleep(_PACE_DELAY_SECONDS)
                    looked_up += 1
                    local_players = await store.get_local_players(game.steam_app_id)
                    if local_players is not None:
                        source = SOURCE_STEAM
                game_repository.set_local_players_fallback(db, game.id, local_players, source)
                db.commit()
                if local_players is not None:
                    found += 1
                _log_outcome(game, local_players, source, matched_name)
            except Exception as exc:  # noqa: BLE001 - one unreachable page must not abort the batch
                db.rollback()
                logger.warning("%s: lookup failed: %s", game.name, exc)
                failures.append({"game_id": game.id, "game_name": game.name, "error": str(exc)})
            report_progress(index + 1, len(games))
    finally:
        await wiki.aclose()
        await store.aclose()

    return {
        "total": len(games),
        "succeeded": len(games) - len(failures),
        "found": found,
        "failed": len(failures),
        "failures": failures,
    }


def _log_outcome(
    game: game_repository.GameMissingLocalPlayers,
    local_players: int | None,
    source: str | None,
    matched_name: str | None,
) -> None:
    if local_players is None:
        where = "PCGamingWiki or the Steam store" if game.steam_app_id is not None else "PCGamingWiki"
        if not game.on_pc and game.steam_app_id is None:
            where = "any source (not a PC game, not matched to Steam)"
        logger.info("%s: no local player count on %s", game.name, where)
    elif source == SOURCE_NINTENDO:
        logger.info("%s: %d local player(s) from the Nintendo title database", game.name, local_players)
    elif source == SOURCE_PCGAMINGWIKI:
        as_name = f" (page {matched_name!r})" if matched_name != game.name else ""
        logger.info("%s: %d local player(s) from PCGamingWiki%s", game.name, local_players, as_name)
    else:
        logger.info("%s: %d local player(s) from the Steam store's categories", game.name, local_players)


# The most PCGamingWiki pages tried for one game: its name, a tidied-up name, then IGDB's
# alternative names, one lookup a second each.
_MAX_WIKI_CANDIDATES = 4
_TRADEMARKS = re.compile(r"[™®©]")


def wiki_name_candidates(name: str, alternative_names: list[str]) -> list[str]:
    """The page titles to try on PCGamingWiki, in order, without repeats: the game's name, the
    name without ™/®/© and with " - " as ": " (how the wiki titles subtitles), then IGDB's
    alternative names written in Latin letters (the wiki's titles are English)."""
    tidied = " ".join(_TRADEMARKS.sub("", name).replace(" - ", ": ").split())
    candidates: list[str] = []
    for candidate in (name, tidied, *(alt for alt in alternative_names if alt.isascii())):
        candidate = candidate.strip()
        if candidate and candidate.casefold() not in {seen.casefold() for seen in candidates}:
            candidates.append(candidate)
    return candidates[:_MAX_WIKI_CANDIDATES]


# Run from Settings -> Local Player Counts (not the general Jobs page), and only while that lab is on.
DEFINITION_PLAYERS_FILL = JobDefinition(id=JOB_PLAYERS_FILL, run=run, listed=False, lab=LAB_LOCAL_PLAYER_COUNTS)
