"""Connectors keeping their bookkeeping right: what "Remove the copy" may remove, and what
happens to the games they reported when games, copies or the whole library go away."""

import pytest

from app.models.catalog import Game, GameCategory
from app.models.connector import Connector, ConnectorAbsentMode, ConnectorDevice, ConnectorGame, ConnectorKind
from app.models.library import LibraryItem, LibraryStatus
from app.repositories import game_repository
from app.services import connector_service
from app.services.connector_service import ReportedGame
from tests.test_backup_routes import _upload_backup, _wait_for_restore_completion


@pytest.fixture(autouse=True)
def _lab_on(connectors_lab):
    """These go through the routes for deletes, restores and resets; the lab gates none of them,
    but connector state is only meaningful with it on."""


def _connector(db_session, platform, mode=ConnectorAbsentMode.REMOVE) -> Connector:
    connector = Connector(
        name="Steam Deck", slug="steam-deck", kind=ConnectorKind.CUSTOM, platform_id=platform.id, absent_mode=mode
    )
    db_session.add(connector)
    db_session.commit()
    return connector


def _game(db_session, name: str) -> Game:
    game = Game(name=name, slug=name.lower().replace(" ", "-"), category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game


def _sync(db_session, connector, *names, complete=True):
    games = [ReportedGame(external_id=name.lower(), name=name) for name in names]
    return connector_service.sync(db_session, connector, games, complete)


# --- "Remove the copy" -------------------------------------------------------------------


def test_remove_deletes_a_copy_the_connector_added(db_session, seed_platform):
    connector = _connector(db_session, seed_platform)
    _sync(db_session, connector, "Kept", "Gone")

    result = _sync(db_session, connector, "Kept")

    assert result.absent == 1
    gone = db_session.query(Game).filter_by(name="Gone").one()
    assert db_session.query(LibraryItem).filter_by(game_id=gone.id).count() == 0
    entry = db_session.query(ConnectorGame).filter_by(external_id="gone").one()
    assert (entry.present, entry.library_item_id, entry.copy_added) == (False, None, False)


def test_remove_only_notes_a_copy_that_was_already_in_the_library(db_session, seed_platform):
    connector = _connector(db_session, seed_platform)
    mine = _game(db_session, "Hand Added")
    db_session.add(LibraryItem(game_id=mine.id, platform_id=seed_platform.id, status=LibraryStatus.OWNED))
    db_session.commit()
    _sync(db_session, connector, "Kept", "Hand Added")
    assert db_session.query(ConnectorGame).filter_by(external_id="hand added").one().copy_added is False

    _sync(db_session, connector, "Kept")

    [copy] = db_session.query(LibraryItem).filter_by(game_id=mine.id).all()
    assert copy.notes == "No longer reported by Steam Deck."


def test_a_complete_sync_that_reports_nothing_marks_nothing_as_gone(db_session, seed_platform):
    connector = _connector(db_session, seed_platform)
    _sync(db_session, connector, "Kept")

    result = _sync(db_session, connector)

    assert result.absent == 0
    assert db_session.query(ConnectorGame).one().present is True
    assert db_session.query(LibraryItem).count() == 1


def test_keep_leaves_the_copy_alone(db_session, seed_platform):
    connector = _connector(db_session, seed_platform, ConnectorAbsentMode.KEEP)
    _sync(db_session, connector, "Kept", "Gone")

    _sync(db_session, connector, "Kept")

    gone = db_session.query(Game).filter_by(name="Gone").one()
    [copy] = db_session.query(LibraryItem).filter_by(game_id=gone.id).all()
    assert copy.notes is None


# --- games, copies and the library going away -------------------------------------------


def test_deleting_a_copy_unlinks_it_and_the_next_sync_adds_it_again(auth_client, db_session, seed_platform):
    connector = _connector(db_session, seed_platform)
    _sync(db_session, connector, "Hades")
    item = db_session.query(LibraryItem).one()

    assert auth_client.delete(f"/api/library/{item.id}").status_code == 204

    db_session.expire_all()
    assert db_session.query(ConnectorGame).one().library_item_id is None
    _sync(db_session, connector, "Hades")
    entry = db_session.query(ConnectorGame).one()
    assert entry.library_item_id is not None
    assert entry.copy_added is True


def test_deleting_a_game_unlinks_what_connectors_reported(auth_client, db_session, seed_platform):
    connector = _connector(db_session, seed_platform)
    _sync(db_session, connector, "Hades")
    game = db_session.query(Game).filter_by(name="Hades").one()

    assert auth_client.delete(f"/api/games/{game.id}").status_code in (200, 204)

    db_session.expire_all()
    entry = db_session.query(ConnectorGame).one()
    assert (entry.game_id, entry.library_item_id) == (None, None)


def test_merging_a_game_moves_what_connectors_reported(db_session, seed_platform):
    connector = _connector(db_session, seed_platform)
    _sync(db_session, connector, "Hades")
    source = db_session.query(Game).filter_by(name="Hades").one()
    target = _game(db_session, "Hades (IGDB)")
    target_id = target.id

    game_repository.merge_game(db_session, source=source, target=target)
    db_session.commit()

    assert db_session.query(ConnectorGame).one().game_id == target_id


def test_a_restore_forgets_what_connectors_reported_but_keeps_them_and_their_devices(
    auth_client, db_session, seed_platform
):
    connector = _connector(db_session, seed_platform)
    db_session.add(ConnectorDevice(connector_id=connector.id, name="Deck", token_hash="x" * 64))
    db_session.commit()
    _sync(db_session, connector, "Hades")

    _upload_backup(auth_client, {"version": 1, "exported_at": "2026-01-01T00:00:00+00:00"})
    assert _wait_for_restore_completion(auth_client)["status"] == "completed"

    db_session.expire_all()
    assert db_session.query(ConnectorGame).count() == 0
    assert db_session.query(Connector).count() == 1
    assert db_session.query(ConnectorDevice).count() == 1


def test_resetting_the_library_forgets_what_connectors_reported(
    auth_client, db_session, seed_platform, monkeypatch, tmp_path
):
    from app.services import backup_service

    monkeypatch.setattr(backup_service, "BACKUPS_DIR", tmp_path / "backups")
    connector = _connector(db_session, seed_platform)
    _sync(db_session, connector, "Hades")

    response = auth_client.post("/api/danger-zone/reset_library", json={"confirmation": "RESET"})

    assert response.status_code == 200
    db_session.expire_all()
    assert db_session.query(ConnectorGame).count() == 0
    assert db_session.query(Connector).count() == 1
