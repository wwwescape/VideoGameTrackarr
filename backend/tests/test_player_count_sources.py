import asyncio
import logging
import time

import pytest

from app.models.catalog import Game, GameAlternativeName, GameCategory, GamePlatform, Platform
from app.models.library import LibraryItem, LibraryStatus
from app.repositories import game_repository
from app.services import players_fill_jobs
from app.services.pcgamingwiki_client import parse_local_players
from app.services.steam_store_client import local_players_from_categories


def _wiki_page(**fields: str) -> str:
    rows = "".join(f"\n|{name.replace('_', ' ')} = {value}" for name, value in fields.items())
    return "{{Infobox game}}\n{{Network/Multiplayer" + rows + "\n}}\n"


@pytest.mark.parametrize(
    ("fields", "expected"),
    [
        ({"local_play": "true", "local_play_players": "8"}, 8),
        # Supported without a count: two at least.
        ({"local_play": "true", "local_play_players": ""}, 2),
        ({"local_play": "false"}, 1),
        # Only through a mod or ini edit (Divinity: Original Sin II), or not known.
        ({"local_play": "hackable", "local_play_players": "4"}, None),
        ({"local_play": "unknown"}, None),
    ],
)
def test_pcgamingwiki_local_play(fields, expected):
    assert parse_local_players(_wiki_page(**fields)) == expected


def test_a_pcgamingwiki_page_without_a_multiplayer_section_says_nothing():
    assert parse_local_players("{{Infobox game}}") is None


@pytest.mark.parametrize(
    ("categories", "expected"),
    [
        ({1, 9, 24, 39, 62}, 2),  # Pico Park: Shared/Split Screen
        ({2, 22, 23, 62}, 1),  # single-player, plus achievements, cloud saves, Family Sharing
        ({1, 2, 36}, None),  # online PvP: nothing about one screen
    ],
)
def test_steam_store_categories(categories, expected):
    assert local_players_from_categories(categories) == expected


def test_the_fill_job_asks_pcgamingwiki_then_steam_for_library_games_igdb_has_no_count_for(db_session, monkeypatch):
    pc = Platform(name="PC (Microsoft Windows)", slug="win", igdb_id=6)
    db_session.add(pc)
    wiki_game = Game(name="Pico Park", category=GameCategory.MAIN_GAME)
    store_game = Game(name="Narvas", category=GameCategory.MAIN_GAME)
    counted = Game(name="Counted", category=GameCategory.MAIN_GAME, local_players=4)
    not_owned = Game(name="Not Owned", category=GameCategory.MAIN_GAME)
    db_session.add_all([wiki_game, store_game, counted, not_owned])
    db_session.flush()
    for game in (wiki_game, store_game, counted):
        db_session.add(LibraryItem(game_id=game.id, platform_id=pc.id, status=LibraryStatus.OWNED))
        db_session.add(GamePlatform(game_id=game.id, platform_id=pc.id))
    db_session.commit()
    asked: list[str] = []

    class FakeWiki:
        async def get_local_players(self, name, steam_app_id=None):
            asked.append(name)
            return 8 if name == "Pico Park" else None

        async def aclose(self):
            pass

    class FakeStore:
        async def get_local_players(self, app_id):
            return 2

        async def aclose(self):
            pass

    monkeypatch.setattr(players_fill_jobs, "PCGamingWikiClient", FakeWiki)
    monkeypatch.setattr(players_fill_jobs, "SteamStoreClient", FakeStore)
    monkeypatch.setattr(players_fill_jobs, "_PACE_DELAY_SECONDS", 0)

    result = asyncio.run(players_fill_jobs._fill(db_session, lambda current, total: None))

    assert (result["total"], result["found"]) == (2, 1)
    assert sorted(asked) == ["Narvas", "Pico Park"]
    db_session.expire_all()
    assert (wiki_game.local_players_fallback, wiki_game.local_players_fallback_source) == (8, "pcgamingwiki")
    # Not matched to Steam, so no store lookup: no count rather than a guess.
    assert store_game.local_players_fallback is None


def _pc_library_game(db_session, name, **fields):
    pc = db_session.query(Platform).filter_by(igdb_id=6).first()
    if pc is None:
        pc = Platform(name="PC (Microsoft Windows)", slug="win", igdb_id=6)
        db_session.add(pc)
        db_session.flush()
    game = Game(name=name, category=GameCategory.MAIN_GAME, **fields)
    db_session.add(game)
    db_session.flush()
    db_session.add(LibraryItem(game_id=game.id, platform_id=pc.id, status=LibraryStatus.OWNED))
    db_session.add(GamePlatform(game_id=game.id, platform_id=pc.id))
    db_session.commit()
    return game


def _fake_clients(monkeypatch, wiki_counts, *, fail=()):
    asked: list[str] = []

    class FakeWiki:
        async def get_local_players(self, name, steam_app_id=None):
            asked.append(name)
            if name in fail:
                raise RuntimeError("PCGamingWiki unreachable")
            return wiki_counts.get(name)

        async def aclose(self):
            pass

    class FakeStore:
        async def get_local_players(self, app_id):
            return None

        async def aclose(self):
            pass

    monkeypatch.setattr(players_fill_jobs, "PCGamingWikiClient", FakeWiki)
    monkeypatch.setattr(players_fill_jobs, "SteamStoreClient", FakeStore)
    monkeypatch.setattr(players_fill_jobs, "_PACE_DELAY_SECONDS", 0)
    return asked


@pytest.mark.parametrize(
    ("name", "alternative_names", "expected"),
    [
        ("Pico Park", [], ["Pico Park"]),
        # Trademarks dropped and " - " as ": ", how the wiki titles subtitles.
        ("Overcooked™ - All You Can Eat", [], ["Overcooked™ - All You Can Eat", "Overcooked: All You Can Eat"]),
        # Alternative names in Latin letters only, no repeats (any case), at most four in all.
        (
            "Gang Beasts",
            ["GANG BEASTS", "ギャングビースト", "GB", "Gang Beasts Online", "Beasts"],
            ["Gang Beasts", "GB", "Gang Beasts Online", "Beasts"],
        ),
    ],
)
def test_pcgamingwiki_page_names_to_try(name, alternative_names, expected):
    assert players_fill_jobs.wiki_name_candidates(name, alternative_names) == expected


def test_the_fill_job_tries_igdbs_alternative_names_on_pcgamingwiki(db_session, monkeypatch):
    game = _pc_library_game(db_session, "PICO PARK: Classic Edition")
    db_session.add(GameAlternativeName(game_id=game.id, name="Pico Park"))
    db_session.commit()
    asked = _fake_clients(monkeypatch, {"Pico Park": 8})

    result = asyncio.run(players_fill_jobs._fill(db_session, lambda current, total: None))

    assert result["found"] == 1
    assert asked == ["PICO PARK: Classic Edition", "Pico Park"]
    db_session.expire_all()
    assert (game.local_players_fallback, game.local_players_fallback_source) == (8, "pcgamingwiki")


def test_the_fill_job_skips_games_it_already_filled_in_unless_asked_to_look_again(db_session, monkeypatch):
    filled = _pc_library_game(db_session, "Filled", local_players_fallback=4, local_players_fallback_source="steam")
    gone = _pc_library_game(db_session, "Gone", local_players_fallback=3, local_players_fallback_source="pcgamingwiki")
    flaky = _pc_library_game(
        db_session, "Flaky", local_players_fallback=2, local_players_fallback_source="pcgamingwiki"
    )
    asked = _fake_clients(monkeypatch, {"Filled": 6}, fail={"Flaky"})

    result = asyncio.run(players_fill_jobs._fill(db_session, lambda current, total: None))
    assert (result["total"], asked) == (0, [])

    result = asyncio.run(players_fill_jobs._fill(db_session, lambda current, total: None, refresh=True))
    assert (result["total"], result["found"], result["failed"]) == (3, 1, 1)
    db_session.expire_all()
    assert (filled.local_players_fallback, filled.local_players_fallback_source) == (6, "pcgamingwiki")
    # Found nowhere this time: the old count goes. A failed lookup keeps it.
    assert (gone.local_players_fallback, gone.local_players_fallback_source) == (None, None)
    assert (flaky.local_players_fallback, flaky.local_players_fallback_source) == (2, "pcgamingwiki")


def test_the_fill_job_logs_each_game(db_session, monkeypatch, caplog):
    _pc_library_game(db_session, "Pico Park")
    _pc_library_game(db_session, "Nowhere")
    _fake_clients(monkeypatch, {"Pico Park": 8})

    with caplog.at_level(logging.INFO, logger="app.services.players_fill_jobs"):
        asyncio.run(players_fill_jobs._fill(db_session, lambda current, total: None))

    assert "Pico Park: 8 local player(s) from PCGamingWiki" in caplog.messages
    assert "Nowhere: no local player count on PCGamingWiki" in caplog.messages


def test_a_resync_with_an_igdb_count_drops_a_filled_in_one(db_session):
    game = Game(igdb_id=4242, name="Couch Game", category=GameCategory.MAIN_GAME)
    game.local_players_fallback, game.local_players_fallback_source = 4, "steam"
    db_session.add(game)
    db_session.commit()

    game_repository.upsert_game_from_igdb(db_session, 4242, name="Couch Game", local_players=None)
    assert game.local_players_fallback == 4
    game_repository.upsert_game_from_igdb(db_session, 4242, name="Couch Game", local_players=2)
    assert (game.local_players_fallback, game.local_players_fallback_source) == (None, None)


def test_look_them_all_up_again_is_only_there_with_the_lab_on(auth_client):
    assert auth_client.post("/api/local-player-counts/look-up-again").status_code == 404


def test_look_them_all_up_again_runs_the_job_as_a_refresh(auth_client, local_player_counts_lab, monkeypatch):
    seen: list[bool] = []

    async def fake_fill(db, report_progress, *, refresh=False):
        seen.append(refresh)
        return {"total": 0, "succeeded": 0, "found": 0, "failed": 0, "failures": []}

    monkeypatch.setattr(players_fill_jobs, "_fill", fake_fill)

    assert auth_client.post("/api/local-player-counts/look-up-again").status_code == 202
    deadline = time.monotonic() + 5
    while auth_client.get("/api/jobs/players_fill/status").json()["run"]["status"] == "running":
        assert time.monotonic() < deadline
        time.sleep(0.02)
    # A plain Run now afterwards doesn't refresh.
    auth_client.post("/api/jobs/players_fill/status/acknowledge")
    assert auth_client.post("/api/jobs/players_fill/run").status_code == 202
    while auth_client.get("/api/jobs/players_fill/status").json()["run"]["status"] == "running":
        assert time.monotonic() < deadline
        time.sleep(0.02)
    assert seen == [True, False]
