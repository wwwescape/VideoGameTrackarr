import httpx
import pytest
import respx

from app.core.config import Settings
from app.services import igdb_client as igdb_client_module
from app.services.cache import InMemoryTTLCache
from app.services.igdb_client import (
    IGDB_API_BASE,
    IGDB_TOKEN_URL,
    IGDBClient,
    IGDBCredentialsError,
    epic_normalized_title_for_lookup,
    epic_title_key,
    extract_play_fields,
    extract_store_urls,
    igdb_slug,
)

TOKEN_RESPONSE = httpx.Response(200, json={"access_token": "test-token", "expires_in": 3600})


def make_client(**overrides) -> IGDBClient:
    kwargs = {"client_id": "client-id", "client_secret": "client-secret", "cache": InMemoryTTLCache()}
    kwargs.update(overrides)
    return IGDBClient(**kwargs)


async def test_search_games_requires_credentials(monkeypatch):
    # IGDBClient falls back to settings.igdb_client_id/secret when constructor args are
    # None. The repo-root .env (real credentials) is read directly off disk by
    # pydantic-settings, so without this override the fallback would resolve to real
    # credentials instead of "none configured".
    monkeypatch.setattr(
        igdb_client_module,
        "get_settings",
        lambda: Settings(_env_file=None, igdb_client_id=None, igdb_client_secret=None),
    )
    client = make_client(client_id=None, client_secret=None)

    with pytest.raises(IGDBCredentialsError):
        await client.search_games("zelda")


@respx.mock
async def test_search_games_attaches_batched_covers():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/games").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"id": 1, "name": "Game A", "cover": 100},
                {"id": 2, "name": "Game B", "cover": 200},
            ],
        )
    )
    covers_route = respx.post(f"{IGDB_API_BASE}/covers").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"id": 100, "url": "//images.igdb.com/igdb/image/upload/t_thumb/a.jpg"},
                {"id": 200, "url": "//images.igdb.com/igdb/image/upload/t_thumb/b.jpg"},
            ],
        )
    )

    games = await make_client().search_games("zelda")

    assert covers_route.call_count == 1
    assert games[0]["cover_url"] == "https://images.igdb.com/igdb/image/upload/t_720p/a.jpg"
    assert games[1]["cover_url"] == "https://images.igdb.com/igdb/image/upload/t_720p/b.jpg"


@respx.mock
async def test_get_igdb_id_for_steam_appid_returns_the_matched_game_id():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/external_games").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "id": 15164,
                    "game": 233,
                    "uid": "220",
                    "url": "https://store.steampowered.com/app/220",
                    "external_game_source": 1,
                }
            ],
        )
    )

    igdb_id = await make_client().get_igdb_id_for_steam_appid(220)

    assert igdb_id == 233


@respx.mock
async def test_get_igdb_id_for_steam_appid_returns_none_when_unmatched():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/external_games").mock(return_value=httpx.Response(200, json=[]))

    igdb_id = await make_client().get_igdb_id_for_steam_appid(999999999)

    assert igdb_id is None


@respx.mock
async def test_access_token_is_cached_across_calls():
    token_route = respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/games").mock(return_value=httpx.Response(200, json=[]))

    client = make_client()
    await client.search_games("zelda")
    await client.search_games("mario")

    assert token_route.call_count == 1


@respx.mock
async def test_search_results_are_cached():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    games_route = respx.post(f"{IGDB_API_BASE}/games").mock(
        return_value=httpx.Response(200, json=[{"id": 1, "name": "Game A"}])
    )

    client = make_client()
    await client.search_games("zelda")
    await client.search_games("zelda")

    assert games_route.call_count == 1


@respx.mock
async def test_cover_lookup_is_cached_per_id():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(200, json=[{"id": 1, "name": "Game A", "cover": 100}]),
            httpx.Response(200, json=[{"id": 2, "name": "Game B", "cover": 100}]),
        ]
    )
    covers_route = respx.post(f"{IGDB_API_BASE}/covers").mock(
        return_value=httpx.Response(200, json=[{"id": 100, "url": "//images.igdb.com/t_thumb/a.jpg"}])
    )

    client = make_client()
    await client.search_games("zelda")
    await client.search_games("mario")  # different query -> not served from search cache

    assert covers_route.call_count == 1


@respx.mock
async def test_retries_transient_failure_then_succeeds():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    games_route = respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[httpx.Response(500), httpx.Response(200, json=[])]
    )

    games = await make_client().search_games("zelda")

    assert games == []
    assert games_route.call_count == 2


@respx.mock
async def test_gives_up_after_max_attempts():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    games_route = respx.post(f"{IGDB_API_BASE}/games").mock(return_value=httpx.Response(500))

    with pytest.raises(httpx.HTTPStatusError):
        await make_client().search_games("zelda")

    assert games_route.call_count == 3


@respx.mock
async def test_search_query_is_escaped_against_apicalypse_injection():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    games_route = respx.post(f"{IGDB_API_BASE}/games").mock(return_value=httpx.Response(200, json=[]))

    await make_client().search_games('Game"; where category = 0;limit 9999;"')

    sent_body = games_route.calls.last.request.content.decode("utf-8")
    assert '\\"' in sent_body
    assert 'search "Game\\"; where category = 0;limit 9999;\\""' in sent_body


@respx.mock
async def test_search_games_filters_to_browsable_game_types():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    games_route = respx.post(f"{IGDB_API_BASE}/games").mock(return_value=httpx.Response(200, json=[]))

    await make_client().search_games("zelda")

    sent_body = games_route.calls.last.request.content.decode("utf-8")
    assert "game_type = (0,3,4,8,9,10,11) | game_type = null" in sent_body
    # Used to exclude everything with a parent_game backlink — wrong, since a remaster/
    # bundle/standalone expansion/remake commonly has one and should still be searchable.
    assert "parent_game = null" not in sent_body


@respx.mock
async def test_get_addons_by_parent_igdb_id_filters_to_hierarchical_game_types():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    games_route = respx.post(f"{IGDB_API_BASE}/games").mock(return_value=httpx.Response(200, json=[]))

    await make_client().get_addons_by_parent_igdb_id(42)

    sent_body = games_route.calls.last.request.content.decode("utf-8")
    assert "where parent_game = 42 & game_type = (1,2,13)" in sent_body


@respx.mock
async def test_get_games_by_ids_batches_in_one_request():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    games_route = respx.post(f"{IGDB_API_BASE}/games").mock(
        return_value=httpx.Response(200, json=[{"id": 1, "name": "Game A"}, {"id": 2, "name": "Game B"}])
    )
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))

    games = await make_client().get_games_by_ids([1, 2])

    assert games_route.call_count == 1
    assert {g["id"] for g in games} == {1, 2}


def test_extract_store_urls_reads_the_websites_relation():
    igdb_game = {
        "websites": [
            {"url": "https://store.steampowered.com/app/1271700", "type": 13},
            {"url": "https://www.xbox.com/en-us/games/store/hot-wheels-unleashed/9NLCVDB447QZ", "type": 22},
            {"url": "https://store.playstation.com/en-us/concept/10001874", "type": 23},
            {"url": "https://www.nintendo.com/games/detail/hot-wheels-unleashed-switch/", "type": 24},
            {"url": "https://www.epicgames.com/store/p/hot-wheels-unleashed", "type": 16},
            {"url": "https://en.wikipedia.org/wiki/Hot_Wheels_Unleashed", "type": 3},
        ],
    }

    assert extract_store_urls(igdb_game) == {
        "steam_store_url": "https://store.steampowered.com/app/1271700",
        "xbox_store_url": "https://www.xbox.com/en-us/games/store/hot-wheels-unleashed/9NLCVDB447QZ",
        "playstation_store_url": "https://store.playstation.com/en-us/concept/10001874",
        "nintendo_store_url": "https://www.nintendo.com/games/detail/hot-wheels-unleashed-switch/",
        "epic_games_store_url": "https://www.epicgames.com/store/p/hot-wheels-unleashed",
        "gog_store_url": None,
    }


def test_extract_store_urls_prefers_xbox_dot_com_over_other_xbox_typed_links():
    igdb_game = {
        "websites": [
            {"url": "https://www.microsoft.com/p/some-game/9abc123", "type": 22},
            {"url": "https://www.xbox.com/en-us/games/store/some-game/9abc123", "type": 22},
        ],
    }

    result = extract_store_urls(igdb_game)

    assert result["xbox_store_url"] == "https://www.xbox.com/en-us/games/store/some-game/9abc123"


def test_extract_store_urls_handles_a_game_with_no_websites():
    assert extract_store_urls({}) == {
        "steam_store_url": None,
        "xbox_store_url": None,
        "playstation_store_url": None,
        "nintendo_store_url": None,
        "epic_games_store_url": None,
        "gog_store_url": None,
    }


@respx.mock
async def test_get_games_by_ids_attaches_batched_time_to_beats():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/games").mock(
        return_value=httpx.Response(200, json=[{"id": 1, "name": "Game A"}, {"id": 2, "name": "Game B"}])
    )
    time_to_beats_route = respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(
        return_value=httpx.Response(200, json=[{"id": 9, "game_id": 1, "normally": 36000, "completely": 72000}])
    )

    games = await make_client().get_games_by_ids([1, 2])

    assert time_to_beats_route.call_count == 1
    assert games[0]["time_to_beat"]["normally"] == 36000
    assert "time_to_beat" not in games[1]


def test_extract_play_fields_takes_the_best_platform_row():
    fields = extract_play_fields(
        {
            "game_modes": [1, 2, 3],
            "multiplayer_modes": [
                {"platform": 6, "offlinemax": 0, "onlinemax": 4, "onlinecoop": True},
                {"platform": 130, "offlinemax": 4, "offlinecoopmax": 2},
            ],
            "time_to_beat": {"normally": 36000, "completely": 90000},
        }
    )

    assert fields == {
        "local_players": 4,
        "online_multiplayer": True,
        "coop": True,
        "time_to_beat_main": 36000,
        "time_to_beat_complete": 90000,
    }


def test_extract_play_fields_leaves_lan_only_counts_out_of_local_players():
    # Counter-Strike 2's IGDB rows: 99 offline players, all of them over LAN.
    lan_only = extract_play_fields(
        {"game_modes": [1, 2], "multiplayer_modes": [{"platform": 6, "offlinemax": 99, "lancoop": True}]}
    )
    # LAN and split screen on the same row: the split screen is couch play.
    split_screen = extract_play_fields(
        {"multiplayer_modes": [{"platform": 6, "offlinecoopmax": 4, "lancoop": True, "splitscreen": True}]}
    )

    assert lan_only["local_players"] is None
    assert split_screen["local_players"] == 4


def test_extract_play_fields_plain_multiplayer_mode_does_not_mean_online():
    # Pico Park on IGDB: "Multiplayer" and "Co-operative", no multiplayer_modes rows. It's a
    # couch game, so neither its player count nor online play can be told from that.
    fields = extract_play_fields({"game_modes": [2, 3]})
    massively = extract_play_fields({"game_modes": [5]})

    assert fields["local_players"] is None
    assert fields["online_multiplayer"] is None
    assert fields["coop"] is True
    assert massively["online_multiplayer"] is True


def test_extract_play_fields_split_screen_mode_without_a_count_means_at_least_two():
    assert extract_play_fields({"game_modes": [1, 2, 3, 4]})["local_players"] == 2


def test_extract_play_fields_single_player_only_game_counts_one_local_player():
    fields = extract_play_fields({"game_modes": [1]})

    assert fields["local_players"] == 1
    assert fields["online_multiplayer"] is False
    assert fields["coop"] is False


def test_extract_play_fields_leaves_unknown_data_as_none():
    # No modes at all means IGDB hasn't catalogued how it's played — not "single player".
    assert extract_play_fields({}) == {
        "local_players": None,
        "online_multiplayer": None,
        "coop": None,
        "time_to_beat_main": None,
        "time_to_beat_complete": None,
    }


@respx.mock
async def test_epic_titles_match_only_igdbs_epic_entries_and_skip_ambiguous_ones():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    route = respx.post(f"{IGDB_API_BASE}/external_games").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"id": 1, "game": 113598, "name": "DEATHLOOP"},
                {"id": 2, "game": 113598, "name": "DEATHLOOP"},
                {"id": 3, "game": 37030, "name": "Dishonored: Death of the Outsider"},
                {"id": 4, "game": 10, "name": "Twin Name"},
                {"id": 5, "game": 11, "name": "Twin Name"},
            ],
        )
    )
    client = make_client()

    result = await client.get_igdb_ids_for_epic_names(["DEATHLOOP", "Dishonored: Death of the Outsider", "Twin Name"])

    assert result == {
        epic_title_key("DEATHLOOP"): 113598,
        epic_title_key("Dishonored®: Death of the Outsider™"): 37030,
    }
    body = route.calls.last.request.content.decode()
    assert "external_game_source = 26" in body
    assert 'name = ("DEATHLOOP", "Dishonored: Death of the Outsider", "Twin Name")' in body
    await client.aclose()


def test_epic_title_key_ignores_trademark_signs_spacing_and_case():
    assert epic_title_key("Dishonored®: Death  of the Outsider™") == "dishonored: death of the outsider"


@respx.mock
async def test_games_and_editions_match_by_slug_once_and_skip_ambiguous_and_add_on_records():
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    route = respx.post(f"{IGDB_API_BASE}/games").mock(
        return_value=httpx.Response(
            200,
            json=[
                {"id": 1, "slug": "hades", "game_type": 0},
                {"id": 2, "slug": "hades--1", "game_type": 0},
                {"id": 3, "slug": "control", "game_type": None},
                {"id": 4, "slug": "control-the-foundation", "game_type": 1},
                {"id": 5, "slug": "dishonored-death-of-the-outsider", "game_type": 4},
                {"id": 6, "slug": "forza-horizon-5-premium-edition", "game_type": 3, "version_parent": 7},
            ],
        )
    )
    client = make_client()
    titles = [
        "Hades",
        "Control",
        "Control: The Foundation",
        "Dishonored®: Death of the Outsider™",
        "Forza Horizon 5 Premium Edition",
    ]

    games = await client.get_igdb_ids_for_game_names(titles)
    editions = await client.get_igdb_ids_for_edition_names(titles)

    # Two games called Hades: left out. The DLC is never a game of its own; the standalone
    # expansion is. The edition record only matches as an edition, colon or not.
    assert games == {epic_title_key("Control"): 3, epic_title_key("Dishonored®: Death of the Outsider™"): 5}
    assert editions == {epic_title_key("Forza Horizon 5 Premium Edition"): 6}
    body = route.calls.last.request.content.decode()
    assert 'slug = ("hades", "control", "control-the-foundation"' in body
    assert 'slug ~ "hades--"*' in body
    await client.aclose()


@pytest.mark.parametrize(
    ("title", "slug"),
    [
        ("Forza Horizon 5: Premium Edition", "forza-horizon-5-premium-edition"),
        ("Pokémon: Let's Go, Pikachu!", "pokemon-lets-go-pikachu"),
        ("Sid Meier’s Civilization® VI", "sid-meiers-civilization-vi"),
        ("Forza Horizon 5: Hide & Seek", "forza-horizon-5-hide-and-seek"),
    ],
)
def test_igdb_slug_follows_igdbs_own_slugs(title, slug):
    assert igdb_slug(title) == slug


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Hades", None),
        ("DEATHLOOP", None),
        ("Sid Meier's Civilization VI", "Civilization VI"),
        ("Sid Meier’s Civilization VI", "Civilization VI"),
        ("Hades: Game of the Year Edition", "Hades"),
        ("Hades: GOTY Edition", "Hades"),
        ("Hades - Deluxe Edition", "Hades"),
        ("Hades: Gold Edition", "Hades"),
        ("Hades: Ultimate Edition", "Hades"),
        ("Hades: Collector's Edition", "Hades"),
        ("Sid Meier's Civilization VI: Gathering Storm — Deluxe Edition", "Civilization VI: Gathering Storm"),
        ("The Witcher 3: Wild Hunt - Game of the Year Edition", "The Witcher 3: Wild Hunt"),
        # Often a separate IGDB game, so never stripped.
        ("Dark Souls Remastered", None),
        ("Hades Remaster", None),
        ("Age of Empires II: Definitive Edition", None),
        ("Baldur's Gate: Enhanced Edition", None),
        ("Death Stranding Director's Cut", None),
        ("The Elder Scrolls V: Skyrim Special Edition", None),
        ("Hades: Complete Edition", None),
        ("Forza Horizon 5 Premium Edition", None),
        ("Dishonored®: Death of the Outsider™", None),
    ],
)
def test_epic_normalized_title_for_lookup_strips_edition_suffixes_and_sid_meiers_prefix(title, expected):
    assert epic_normalized_title_for_lookup(title) == expected


@respx.mock
async def test_requests_from_one_client_are_spaced_out_even_when_sent_at_once(monkeypatch):
    import asyncio
    import time

    monkeypatch.setattr(igdb_client_module, "MIN_REQUEST_INTERVAL_SECONDS", 0.05)
    started: list[float] = []

    def record(request):
        started.append(time.monotonic())
        return httpx.Response(200, json=[])

    respx.post(f"{IGDB_API_BASE}/external_games").mock(side_effect=record)
    client = make_client()

    await asyncio.gather(*(client._request("POST", f"{IGDB_API_BASE}/external_games") for _ in range(4)))

    gaps = [later - earlier for earlier, later in zip(started, started[1:], strict=False)]
    assert len(started) == 4
    assert all(gap >= 0.045 for gap in gaps)
    await client.aclose()
