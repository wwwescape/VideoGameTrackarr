"""Epic import reset: POST /api/integrations/epic/reset-import wipes the Epic
sync-entry cache so the next import re-fetches everything from scratch.
Library games are never touched."""

from app.models.catalog import Game, GameCategory
from app.models.epic import EpicLibraryEntry
from app.models.library import LibraryItem, LibraryStatus, MediaFormat
from app.services import import_reset_service


def _entry(db_session, catalog_item_id: str, dismissed: bool = False, game_id: int | None = None) -> EpicLibraryEntry:
    entry = EpicLibraryEntry(
        epic_catalog_item_id=catalog_item_id,
        epic_namespace=f"ns-{catalog_item_id}",
        epic_name=catalog_item_id,
        game_id=game_id,
        dismissed=dismissed,
    )
    db_session.add(entry)
    db_session.commit()
    return entry


def test_reset_deletes_all_epic_entries_including_ignored_and_unmatched(db_session):
    _entry(db_session, "matched", game_id=_game(db_session, "Matched", igdb_id=1).id)
    _entry(db_session, "ignored", dismissed=True)
    _entry(db_session, "unmatched")

    result = import_reset_service.reset_epic_import(db_session)

    assert result == {"cleared": 3}
    assert db_session.query(EpicLibraryEntry).count() == 0


def test_reset_leaves_library_games_untouched(db_session):
    game = _game(db_session, "Kept", igdb_id=1)
    db_session.add(
        LibraryItem(
            game_id=game.id,
            platform_id=None,
            status=LibraryStatus.OWNED,
            format=MediaFormat.DIGITAL,
            digital_storefront="Epic Games Store",
        )
    )
    db_session.commit()
    _entry(db_session, "matched", game_id=game.id)

    result = import_reset_service.reset_epic_import(db_session)

    assert result == {"cleared": 1}
    assert db_session.query(Game).count() == 1
    assert db_session.query(LibraryItem).count() == 1


def test_reset_endpoint_requires_auth(client, db_session):
    _entry(db_session, "one")

    assert client.post("/api/integrations/epic/reset-import").status_code == 401
    assert db_session.query(EpicLibraryEntry).count() == 1


def test_reset_endpoint_deletes_entries_and_returns_the_count(auth_client, db_session):
    _entry(db_session, "one")
    _entry(db_session, "two", dismissed=True)

    response = auth_client.post("/api/integrations/epic/reset-import")

    assert response.status_code == 200
    assert response.json() == {"cleared": 2}
    assert db_session.query(EpicLibraryEntry).count() == 0


def _game(db_session, name: str, igdb_id: int) -> Game:
    game = Game(igdb_id=igdb_id, name=name, slug=name.lower().replace(" ", "-"), category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game
