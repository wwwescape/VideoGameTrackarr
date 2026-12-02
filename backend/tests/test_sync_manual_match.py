"""Name fallback for sync matching (see app/services/sync_manual_match.py).

An Epic entry whose IGDB mapping fails links to a lone hand-added game with the same
(normalized) name instead of staying "No catalog match" — plus the shared helper
unit-tested directly.
"""

import pytest

from app.models.catalog import Game, GameAlternativeName, GameCategory
from app.models.epic import EpicLibraryEntry
from app.repositories import epic_repository
from app.services import epic_jobs
from app.services.epic_client import EpicClient, EpicOwnedGame
from app.services.igdb_client import IGDBClient
from app.services.sync_manual_match import find_unique_manual_game


async def fake_edition_lookup(self, titles):
    """No IGDB edition record matches unless a test says so."""
    return {}


def _manual_game(db_session, name: str, slug: str) -> Game:
    game = Game(igdb_id=None, name=name, slug=slug, category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game


def _igdb_game(db_session, igdb_id: int, name: str) -> Game:
    game = Game(igdb_id=igdb_id, name=name, slug=name.lower().replace(" ", "-"), category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game

# ---------------------------------------------------------------------------
# The shared helper, unit-tested directly.
# ---------------------------------------------------------------------------


def test_helper_finds_a_lone_manual_game_by_exact_name(db_session):
    game = _manual_game(db_session, "Hades", "hades")

    assert find_unique_manual_game(db_session, "Hades") is game


def test_helper_name_match_ignores_punctuation_case_spacing_and_accents(db_session):
    game = _manual_game(db_session, "Pokemon Lets Go", "pokemon-lets-go")

    assert find_unique_manual_game(db_session, "Pokémon: Let's Go!") is game
    assert find_unique_manual_game(db_session, "POKEMON  LETS GO") is game


def test_helper_two_manual_games_with_the_same_normalized_name_match_nothing(db_session):
    _manual_game(db_session, "Hades", "hades")
    _manual_game(db_session, "Hades!", "hades-2")

    assert find_unique_manual_game(db_session, "Hades") is None


def test_helper_no_candidate_matches_nothing(db_session):
    _manual_game(db_session, "Some Other Game", "some-other-game")

    assert find_unique_manual_game(db_session, "Hades") is None


def test_helper_an_igdb_linked_game_is_never_a_candidate(db_session):
    _igdb_game(db_session, igdb_id=100, name="Hades")

    assert find_unique_manual_game(db_session, "Hades") is None


def test_helper_an_igdb_linked_game_does_not_block_a_manual_namesake(db_session):
    _igdb_game(db_session, igdb_id=100, name="Hades")
    manual = _manual_game(db_session, "Hades", "hades-manual")

    assert find_unique_manual_game(db_session, "Hades") is manual


def test_helper_an_unlinked_game_matches_by_alternative_name(db_session):
    # A game whose IGDB link was removed keeps its alternative names (see
    # game_service.unlink_igdb), so "GTA 6" still finds it.
    game = _manual_game(db_session, "Grand Theft Auto VI", "grand-theft-auto-vi")
    db_session.add(GameAlternativeName(game_id=game.id, name="GTA 6"))
    db_session.commit()

    assert find_unique_manual_game(db_session, "GTA 6") is game
    assert find_unique_manual_game(db_session, "Grand Theft Auto VI") is game


def test_helper_an_excluded_game_is_not_a_candidate(db_session):
    game = _manual_game(db_session, "Hades", "hades")

    assert find_unique_manual_game(db_session, "Hades", exclude_game_ids={game.id}) is None


def test_helper_a_blank_name_matches_nothing(db_session):
    _manual_game(db_session, "Hades", "hades")

    assert find_unique_manual_game(db_session, "") is None
    assert find_unique_manual_game(db_session, "!!!") is None
    assert find_unique_manual_game(db_session, None) is None


def test_helper_a_substring_does_not_match(db_session):
    game = _manual_game(db_session, "Hades II", "hades-ii")

    # "Hades" must not auto-link the lone "Hades II" — only an exact
    # (normalized) name counts, so a wrong link needs a hand relink instead.
    assert find_unique_manual_game(db_session, "Hades") is None
    assert find_unique_manual_game(db_session, "Hades II") is game



# ---------------------------------------------------------------------------
# Epic import.
# ---------------------------------------------------------------------------


@pytest.fixture(autouse=True)
def _no_epic_pacing(monkeypatch):
    monkeypatch.setattr(epic_jobs, "_PACE_DELAY_SECONDS", 0)


def _connect_epic(db_session, test_user, token="refresh-1"):
    test_user.epic_refresh_token = token
    db_session.commit()


def _epic_library(monkeypatch, games, rotated_token="refresh-2"):
    async def fake_get_owned_games(self):
        self._refresh_token = rotated_token
        return games

    monkeypatch.setattr(EpicClient, "get_owned_games", fake_get_owned_games)


def _epic_igdb(monkeypatch, mapping):
    async def fake_lookup(self, uids):
        return {uid: mapping[uid] for uid in uids if uid in mapping}

    async def fake_title_lookup(self, titles):
        return {}

    async def fake_game_table_lookup(self, titles):
        return {}

    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_epic_uids", fake_lookup)
    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_epic_names", fake_title_lookup)
    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_game_names", fake_game_table_lookup)
    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_edition_names", fake_edition_lookup)


def _epic_owned(item_id: str, name: str) -> EpicOwnedGame:
    return EpicOwnedGame(
        catalog_item_id=item_id,
        namespace=f"ns-{item_id}",
        product_id=None,
        name=name,
        cover_url=f"https://cdn.epic.test/{item_id}.jpg",
    )


def test_epic_import_links_a_lone_manual_game(db_session, test_user, monkeypatch):
    game = _manual_game(db_session, "Hades", "hades")
    game_id = game.id  # captured before run() below closes db_session
    _connect_epic(db_session, test_user)
    _epic_library(monkeypatch, [_epic_owned("item-1", "Hades")])
    _epic_igdb(monkeypatch, {})

    result = epic_jobs.run(lambda: db_session)

    assert result["failed"] == 0
    assert epic_repository.get_entry(db_session, "item-1").game_id == game_id


def test_epic_import_prefers_the_igdb_match_over_a_manual_namesake(db_session, test_user, monkeypatch):
    igdb_game = _igdb_game(db_session, igdb_id=100, name="Hades")
    igdb_game_id = igdb_game.id  # captured before run() below closes db_session
    _manual_game(db_session, "Hades", "hades-manual")
    _connect_epic(db_session, test_user)
    _epic_library(monkeypatch, [_epic_owned("item-1", "Hades")])
    _epic_igdb(monkeypatch, {"item-1": 100})

    epic_jobs.run(lambda: db_session)

    assert epic_repository.get_entry(db_session, "item-1").game_id == igdb_game_id


def test_epic_import_leaves_an_entry_with_no_manual_candidate_unmatched(db_session, test_user, monkeypatch):
    _manual_game(db_session, "Some Other Game", "some-other-game")
    _connect_epic(db_session, test_user)
    _epic_library(monkeypatch, [_epic_owned("item-1", "Obscure Thing")])
    _epic_igdb(monkeypatch, {})

    epic_jobs.run(lambda: db_session)

    assert epic_repository.get_entry(db_session, "item-1").game_id is None


def test_epic_import_links_a_second_entry_to_the_same_manual_game(db_session, test_user, monkeypatch):
    # The PC and Android listings of one title are two entries with the same
    # name — the fallback links both to the one hand-added game.
    game = _manual_game(db_session, "Hades", "hades")
    game_id = game.id  # captured before run() below closes db_session
    db_session.add(
        EpicLibraryEntry(
            epic_catalog_item_id="item-0", epic_namespace="ns-item-0", epic_name="Hades", game_id=game_id
        )
    )
    db_session.commit()
    _connect_epic(db_session, test_user)
    _epic_library(monkeypatch, [_epic_owned("item-0", "Hades"), _epic_owned("item-1", "Hades")])
    _epic_igdb(monkeypatch, {})

    epic_jobs.run(lambda: db_session)

    entries = {entry.epic_catalog_item_id: entry.game_id for entry in db_session.query(EpicLibraryEntry).all()}
    assert entries == {"item-0": game_id, "item-1": game_id}
