import pytest

from app.models.catalog import Game, GameCategory
from app.models.epic import EpicLibraryEntry
from app.models.library import LibraryItem
from app.models.system import User
from app.services import epic_jobs, game_service
from app.services.epic_client import EpicAuthError, EpicClient, EpicNotConnectedError, EpicOwnedGame
from app.services.igdb_client import IGDBClient


def _connect(db_session, test_user, token="refresh-1"):
    test_user.epic_refresh_token = token
    db_session.commit()


def _seed_game(db_session, igdb_id: int, name: str) -> Game:
    game = Game(igdb_id=igdb_id, name=name, slug=name.lower().replace(" ", "-"), category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game


def _owned(item_id: str, name: str, namespace: str | None = None, product_id: str | None = None) -> EpicOwnedGame:
    return EpicOwnedGame(
        catalog_item_id=item_id,
        namespace=namespace or f"ns-{item_id}",
        product_id=product_id,
        name=name,
        cover_url=f"https://cdn.epic.test/{item_id}.jpg",
    )


def _fake_library(monkeypatch, games, rotated_token="refresh-2"):
    async def fake_get_owned_games(self):
        self._refresh_token = rotated_token
        return games

    monkeypatch.setattr(EpicClient, "get_owned_games", fake_get_owned_games)


def _fake_igdb(monkeypatch, mapping, calls=None):
    async def fake_lookup(self, uids):
        if calls is not None:
            calls.append(list(uids))
        return {uid: mapping[uid] for uid in uids if uid in mapping}

    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_epic_uids", fake_lookup)


@pytest.fixture(autouse=True)
def _no_pacing(monkeypatch):
    monkeypatch.setattr(epic_jobs, "_PACE_DELAY_SECONDS", 0)


def test_run_requires_a_connected_account(db_session, test_user):
    with pytest.raises(EpicNotConnectedError):
        epic_jobs.run(lambda: db_session)


def test_run_caches_matches_existing_games_and_never_adds_library_items(db_session, test_user, monkeypatch):
    game_id = _seed_game(db_session, igdb_id=103329, name="Control").id
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [_owned("item-1", "Control"), _owned("item-2", "Obscure Thing")])
    _fake_igdb(monkeypatch, {"item-1": 103329})

    result = epic_jobs.run(lambda: db_session)

    assert result == {"total": 2, "succeeded": 2, "failed": 0, "failures": []}
    entries = {entry.epic_catalog_item_id: entry for entry in db_session.query(EpicLibraryEntry).all()}
    assert entries["item-1"].game_id == game_id
    assert entries["item-2"].game_id is None
    assert entries["item-2"].epic_cover_url == "https://cdn.epic.test/item-2.jpg"
    assert db_session.query(LibraryItem).count() == 0


def test_a_game_igdb_files_under_its_namespace_or_product_id_still_matches(db_session, test_user, monkeypatch):
    by_namespace = _seed_game(db_session, igdb_id=1, name="By Namespace").id
    by_product = _seed_game(db_session, igdb_id=2, name="By Product").id
    _connect(db_session, test_user)
    _fake_library(
        monkeypatch,
        [_owned("a", "By Namespace", namespace="ns-hex"), _owned("b", "By Product", product_id="prod-hex")],
    )
    calls: list[list[str]] = []
    _fake_igdb(monkeypatch, {"ns-hex": 1, "prod-hex": 2}, calls)

    epic_jobs.run(lambda: db_session)

    entries = {entry.epic_catalog_item_id: entry.game_id for entry in db_session.query(EpicLibraryEntry).all()}
    assert entries == {"a": by_namespace, "b": by_product}
    assert calls == [["a", "ns-hex", "b", "ns-b", "prod-hex"]]


def test_run_saves_the_rotated_refresh_token(db_session, test_user, monkeypatch):
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [], rotated_token="refresh-2")
    _fake_igdb(monkeypatch, {})

    epic_jobs.run(lambda: db_session)

    assert db_session.query(User).first().epic_refresh_token == "refresh-2"


def test_an_expired_sign_in_fails_the_run(db_session, test_user, monkeypatch):
    _connect(db_session, test_user)

    async def expired(self):
        raise EpicAuthError("Epic's sign-in has expired")

    monkeypatch.setattr(EpicClient, "get_owned_games", expired)

    with pytest.raises(EpicAuthError):
        epic_jobs.run(lambda: db_session)


def test_ignored_and_already_matched_entries_are_not_looked_up_again(db_session, test_user, monkeypatch):
    game = _seed_game(db_session, igdb_id=1, name="Relinked")
    game_id = game.id
    db_session.add_all(
        [
            EpicLibraryEntry(epic_catalog_item_id="a", epic_namespace="ns-a", epic_name="Relinked", game_id=game.id),
            EpicLibraryEntry(epic_catalog_item_id="b", epic_namespace="ns-b", epic_name="Ignored", dismissed=True),
        ]
    )
    db_session.commit()
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [_owned("a", "Relinked"), _owned("b", "Ignored")])
    calls: list[list[str]] = []
    _fake_igdb(monkeypatch, {"a": 999}, calls)

    epic_jobs.run(lambda: db_session)

    assert calls == []
    assert db_session.query(EpicLibraryEntry).filter_by(epic_catalog_item_id="a").one().game_id == game_id


def test_a_match_igdb_has_but_vgt_doesnt_is_imported(db_session, test_user, monkeypatch):
    _connect(db_session, test_user)
    _fake_library(monkeypatch, [_owned("a", "New To VGT")])
    _fake_igdb(monkeypatch, {"a": 555})
    imported: list[int] = []

    async def fake_import(db, igdb_client, igdb_id):
        imported.append(igdb_id)
        game = _seed_game(db, igdb_id=igdb_id, name="New To VGT")
        return type("GameWithStatus", (), {"game": game})()

    monkeypatch.setattr(game_service, "import_game_from_igdb", fake_import)

    epic_jobs.run(lambda: db_session)

    assert imported == [555]
    assert db_session.query(EpicLibraryEntry).one().game_id is not None


def test_lookups_are_batched_by_id_count(monkeypatch):
    monkeypatch.setattr(epic_jobs, "EPIC_LOOKUP_BATCH_SIZE", 4)
    games = [_owned(str(index), f"Game {index}") for index in range(5)]

    batches = epic_jobs._batches(games)

    # Two ids each (catalog item id and namespace), so two games per batch of four.
    assert [len(batch) for batch in batches] == [2, 2, 1]
