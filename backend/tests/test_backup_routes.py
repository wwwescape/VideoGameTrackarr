import io
import json
import time
from datetime import date
from pathlib import Path

from app.models.catalog import Game, GameCategory
from app.models.hardware import Device, Manufacturer, UserDevice
from app.models.library import (
    CaseType,
    CopyCondition,
    GameProgress,
    GameTag,
    LibraryItem,
    LibraryStatus,
    MediaFormat,
    Note,
    PlayStatus,
    Tag,
    Whereabouts,
)


def _upload_backup(client, payload: dict):
    raw = json.dumps(payload).encode("utf-8")
    return client.post("/api/import/backup", files={"file": ("backup.json", io.BytesIO(raw), "application/json")})


def _wait_for_restore_completion(client, timeout: float = 5.0) -> dict:
    # Restore now runs on a background thread (see app/services/restore_job.py) so the POST
    # returns as soon as the job starts, not once it finishes — tests poll the status
    # endpoint the same way the frontend does.
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        body = client.get("/api/import/backup/status").json()
        if body["status"] != "running":
            return body
        time.sleep(0.02)
    raise AssertionError("Restore did not finish within the test timeout")


def test_export_backup_requires_auth(client):
    response = client.get("/api/export/backup")

    assert response.status_code == 401


def test_export_backup_contains_every_section(auth_client, db_session, seed_game, seed_platform, seed_region):
    db_session.add(
        LibraryItem(
            game_id=seed_game.id, platform_id=seed_platform.id, region_id=seed_region.id, status=LibraryStatus.OWNED
        )
    )
    seed_game.user_rating = 8
    db_session.add(GameProgress(game_id=seed_game.id, platform_id=seed_platform.id, play_status=PlayStatus.PLAYING))
    db_session.add(Note(game_id=seed_game.id, body="a note"))
    tag = Tag(name="Backup Test Tag")
    db_session.add(tag)
    db_session.commit()
    db_session.add(GameTag(game_id=seed_game.id, tag_id=tag.id))
    db_session.commit()

    response = auth_client.get("/api/export/backup")

    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    # The backup file's internal keys are snake_case by design, not camelCase -
    # see schemas/backup.py's note on why this file format skips the API convention.
    body = response.json()
    assert body["version"] == 17
    assert len(body["games"]) == 1
    assert body["games"][0]["user_rating"] == 8
    assert body["game_progress"][0]["rating"] is None
    assert len(body["library_items"]) == 1
    assert len(body["game_progress"]) == 1
    assert len(body["notes"]) == 1
    assert len(body["tags"]) == 1
    assert len(body["game_tags"]) == 1


def test_export_backup_contains_hardware_sections(auth_client, db_session, seed_device):
    auth_client.post(f"/api/devices/{seed_device.id}/user-devices", json={"status": "owned"})
    auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "compatiblePlatforms": ["PlayStation 5"],
        },
    )

    response = auth_client.get("/api/export/backup")

    assert response.status_code == 200
    body = response.json()
    assert len(body["manufacturers"]) >= 1
    assert len(body["hardware"]) == 1
    assert len(body["user_hardware"]) == 1
    assert len(body["accessories"]) == 1
    assert len(body["accessory_compatibility"]) == 1


def test_restore_backup_requires_auth(client):
    response = _upload_backup(client, {"version": 1, "exportedAt": "now", "games": []})

    assert response.status_code == 401


def test_restore_backup_replaces_existing_data(auth_client, db_session, seed_game):
    # seed_game exists before the restore; the backup payload doesn't mention it, so a
    # full-replace restore must make it disappear. Keys are snake_case to match the backup
    # file's internal schema (not the camelCase API convention - see schemas/backup.py).
    snake_payload = {
        "version": 1,
        "exported_at": "2026-01-01T00:00:00+00:00",
        "platforms": [{"id": 50, "name": "Sega Saturn"}],
        "regions": [{"id": 60, "name": "PAL"}],
        "tags": [{"id": 70, "name": "Restored Tag", "color": None}],
        "games": [{"id": 100, "igdb_id": None, "name": "Restored Game", "category": "main_game"}],
        "library_items": [
            {
                "id": 200,
                "game_id": 100,
                "platform_id": 50,
                "region_id": 60,
                "status": "owned",
                "format": None,
                "edition": None,
                "acquired_at": None,
                "notes": None,
            }
        ],
        "game_progress": [
            {
                "id": 300,
                "game_id": 100,
                "platform_id": 50,
                "play_status": "completed",
                "playtime_minutes": 600,
                "rating": 9,
            }
        ],
        "play_sessions": [],
        "notes": [{"id": 400, "game_id": 100, "body": "Restored note"}],
        "game_tags": [{"game_id": 100, "tag_id": 70}],
    }

    seed_game_id = seed_game.id
    response = _upload_backup(auth_client, snake_payload)

    assert response.status_code == 202
    status_body = _wait_for_restore_completion(auth_client)
    assert status_body["status"] == "completed"
    body = status_body["result"]
    assert body["restoredGames"] == 1
    assert body["restoredLibraryItems"] == 1
    assert body["safetySnapshotPath"]

    assert db_session.query(Game).filter_by(id=seed_game_id).count() == 0
    restored = db_session.query(Game).filter_by(id=100).one()
    assert restored.name == "Restored Game"
    assert restored.category == GameCategory.MAIN_GAME

    library_item = db_session.query(LibraryItem).filter_by(id=200).one()
    assert library_item.platform.name == "Sega Saturn"
    assert library_item.region.name == "PAL"

    progress = db_session.query(GameProgress).filter_by(game_id=100).one()
    assert progress.play_status == PlayStatus.COMPLETED
    # A backup from before the overall rating: its per-platform rating becomes the game's.
    assert restored.user_rating == 9

    note = db_session.query(Note).filter_by(id=400).one()
    assert note.body == "Restored note"

    tag = db_session.query(Tag).filter_by(id=70).one()
    assert tag.name == "Restored Tag"
    assert db_session.query(GameTag).filter_by(game_id=100, tag_id=70).count() == 1

    Path(body["safetySnapshotPath"]).unlink()


def test_restore_backup_skips_progress_rows_from_a_pre_platform_scoped_backup(auth_client, db_session):
    # A backup taken before per-platform Progress has no platform_id to assign a row to —
    # restore drops those rows rather than crashing on the new NOT NULL column.
    snake_payload = {
        "version": 1,
        "exported_at": "2026-01-01T00:00:00+00:00",
        "games": [{"id": 100, "igdb_id": None, "name": "Old Backup Game", "category": "main_game"}],
        "game_progress": [{"id": 300, "game_id": 100, "play_status": "completed", "playtime_minutes": 600}],
        "play_sessions": [{"id": 500, "game_id": 100, "started_at": "2026-01-01T00:00:00+00:00"}],
    }

    response = _upload_backup(auth_client, snake_payload)

    assert response.status_code == 202
    status_body = _wait_for_restore_completion(auth_client)
    assert status_body["status"] == "completed"

    assert db_session.query(Game).filter_by(id=100).count() == 1
    assert db_session.query(GameProgress).filter_by(game_id=100).count() == 0

    Path(status_body["result"]["safetySnapshotPath"]).unlink()


def test_restore_backup_restores_hardware_sections(auth_client, db_session):
    payload = {
        "version": 1,
        "exported_at": "2026-01-01T00:00:00+00:00",
        "manufacturers": [{"id": 10, "name": "Sony"}],
        "hardware_platforms": [{"id": 20, "name": "PlayStation 5"}],
        "hardware_types": [{"id": 30, "name": "Console"}],
        "hardware": [
            {
                "id": 40,
                "uuid": "11111111-1111-1111-1111-111111111111",
                "manufacturer_id": 10,
                "hardware_platform_id": 20,
                "hardware_type_id": 30,
                "official_name": "Sony PlayStation 5",
            }
        ],
        "user_hardware": [{"id": 60, "hardware_id": 40, "status": "owned"}],
    }

    response = _upload_backup(auth_client, payload)

    assert response.status_code == 202
    status_body = _wait_for_restore_completion(auth_client)
    assert status_body["status"] == "completed"

    manufacturer = db_session.query(Manufacturer).filter_by(id=10).one()
    assert manufacturer.name == "Sony"
    device = db_session.query(Device).filter_by(id=40).one()
    assert device.official_name == "Sony PlayStation 5"
    user_device = db_session.query(UserDevice).filter_by(id=60).one()
    assert user_device.status.value == "owned"

    Path(status_body["result"]["safetySnapshotPath"]).unlink()


def test_restore_backup_writes_a_safety_snapshot_of_prior_data(auth_client, seed_game):
    # Captured before the restore, same as seed_game_id in the test above: the background
    # job (see app/services/restore_job.py) opens its own session, separate from
    # db_session/seed_game's — once that session deletes and commits the row, seed_game's
    # still-expired ORM attributes would try (and fail) to reload from a row that's gone.
    seed_game_name = seed_game.name

    response = _upload_backup(
        auth_client,
        {"version": 1, "exported_at": "now", "games": [], "library_items": []},
    )

    assert response.status_code == 202
    status_body = _wait_for_restore_completion(auth_client)
    assert status_body["status"] == "completed"
    snapshot_path = status_body["result"]["safetySnapshotPath"]

    snapshot = json.loads(Path(snapshot_path).read_text(encoding="utf-8"))
    assert any(g["name"] == seed_game_name for g in snapshot["games"])

    Path(snapshot_path).unlink()


def test_restore_backup_rejects_malformed_file(auth_client):
    response = auth_client.post(
        "/api/import/backup",
        files={"file": ("backup.json", io.BytesIO(b"not json"), "application/json")},
    )

    assert response.status_code == 400


def test_restore_backup_rejects_missing_required_fields(auth_client):
    response = _upload_backup(auth_client, {"games": []})

    assert response.status_code == 400


def test_restore_status_requires_auth(client):
    response = client.get("/api/import/backup/status")

    assert response.status_code == 401


def test_restore_status_defaults_to_idle(auth_client):
    response = auth_client.get("/api/import/backup/status")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "idle"
    assert body["result"] is None
    assert body["error"] is None


def test_acknowledge_restore_status_requires_auth(client):
    response = client.post("/api/import/backup/status/acknowledge")

    assert response.status_code == 401


def test_acknowledge_restore_status_resets_a_completed_job(auth_client):
    response = _upload_backup(auth_client, {"version": 1, "exported_at": "now", "games": []})
    assert response.status_code == 202
    status_body = _wait_for_restore_completion(auth_client)
    assert status_body["status"] == "completed"
    Path(status_body["result"]["safetySnapshotPath"]).unlink()

    ack_response = auth_client.post("/api/import/backup/status/acknowledge")
    assert ack_response.status_code == 204

    assert auth_client.get("/api/import/backup/status").json()["status"] == "idle"


def test_restore_backup_refuses_an_oversized_json_backup(auth_client, monkeypatch):
    from app.api.routes import import_export

    monkeypatch.setattr(import_export, "MAX_JSON_BACKUP_BYTES", 10)

    response = _upload_backup(auth_client, {"version": 1, "exportedAt": "now", "games": []})

    assert response.status_code == 413


def test_backup_round_trips_target_prices_ignored_lookups_and_settings(
    auth_client, db_session, test_user, seed_game, seed_platform
):
    from app.models.itad import ItadPriceCache
    from app.models.platprices import PlatPricesCache

    item = LibraryItem(
        game_id=seed_game.id, platform_id=seed_platform.id, status=LibraryStatus.WISHLIST, target_price=19.99
    )
    db_session.add(item)
    db_session.add(ItadPriceCache(game_id=seed_game.id, ignored=True))
    test_user.currency = "EUR"
    test_user.overview_layout = [{"key": "quickAdd", "hidden": True}]
    test_user.game_filter_fields = [{"key": "format", "hidden": True}]
    test_user.saved_game_filters = [{"name": "Couch", "filters": {"localPlayersMin": 2}}]
    test_user.steam_id_64 = "76561197960287930"
    db_session.commit()
    seed_game_id = seed_game.id

    body = auth_client.get("/api/export/backup").json()
    assert body["library_items"][0]["target_price"] == 19.99
    assert body["sales_ignored"] == [{"provider": "itad", "game_id": seed_game_id}]
    assert body["settings"]["currency"] == "EUR"

    # Change all of it, plus a cached price that would point at the wrong game afterwards.
    db_session.query(LibraryItem).update({"target_price": None})
    db_session.query(ItadPriceCache).delete()
    db_session.add(PlatPricesCache(game_id=seed_game_id, current_price_amount=5.0))
    test_user.currency = "USD"
    test_user.overview_layout = None
    test_user.game_filter_fields = None
    test_user.saved_game_filters = None
    test_user.steam_id_64 = None
    db_session.commit()

    assert _upload_backup(auth_client, body).status_code == 202
    assert _wait_for_restore_completion(auth_client)["status"] == "completed"

    db_session.expire_all()
    assert db_session.query(LibraryItem).one().target_price == 19.99
    [cache] = db_session.query(ItadPriceCache).all()
    assert (cache.game_id, cache.ignored) == (seed_game_id, True)
    # Price caches refetch after a restore; only the ignored choices come back.
    assert db_session.query(PlatPricesCache).count() == 0
    user = db_session.get(type(test_user), test_user.id)
    assert (user.currency, user.overview_layout, user.steam_id_64) == (
        "EUR",
        [{"key": "quickAdd", "hidden": True}],
        "76561197960287930",
    )
    assert user.game_filter_fields == [{"key": "format", "hidden": True}]
    assert user.saved_game_filters == [{"name": "Couch", "filters": {"localPlayersMin": 2}}]


def test_backup_round_trips_a_copys_purchased_from_product_code_and_location(
    auth_client, db_session, seed_game, seed_platform
):
    db_session.add(
        LibraryItem(
            game_id=seed_game.id,
            platform_id=seed_platform.id,
            status=LibraryStatus.OWNED,
            purchased_from="Humble Bundle",
            product_code="BLES-01234",
            location="Shelf B",
        )
    )
    db_session.commit()

    body = auth_client.get("/api/export/backup").json()
    row = body["library_items"][0]
    assert (row["purchased_from"], row["product_code"], row["location"]) == ("Humble Bundle", "BLES-01234", "Shelf B")

    db_session.query(LibraryItem).update({"purchased_from": None, "product_code": None, "location": None})
    db_session.commit()

    assert _upload_backup(auth_client, body).status_code == 202
    result = _wait_for_restore_completion(auth_client)
    assert result["status"] == "completed"

    db_session.expire_all()
    item = db_session.query(LibraryItem).one()
    assert (item.purchased_from, item.product_code, item.location) == ("Humble Bundle", "BLES-01234", "Shelf B")
    Path(result["result"]["safetySnapshotPath"]).unlink()


def test_restore_of_a_backup_from_before_copy_fields_leaves_them_empty(auth_client, db_session):
    payload = {
        "version": 13,
        "exported_at": "2026-12-01T00:00:00+00:00",
        "games": [{"id": 100, "igdb_id": None, "name": "Old Backup Game", "category": "main_game"}],
        "library_items": [{"id": 200, "game_id": 100, "status": "owned", "edition": "Standard"}],
    }

    assert _upload_backup(auth_client, payload).status_code == 202
    result = _wait_for_restore_completion(auth_client)
    assert result["status"] == "completed"

    item = db_session.query(LibraryItem).filter_by(id=200).one()
    assert item.edition == "Standard"
    assert (item.purchased_from, item.product_code, item.location) == (None, None, None)
    Path(result["result"]["safetySnapshotPath"]).unlink()


def test_backup_round_trips_a_copys_case_type_and_condition(auth_client, db_session, seed_game, seed_platform):
    db_session.add(
        LibraryItem(
            game_id=seed_game.id,
            platform_id=seed_platform.id,
            status=LibraryStatus.OWNED,
            format=MediaFormat.PHYSICAL,
            case_type=CaseType.STANDARD_AND_STEELBOOK,
            condition=CopyCondition.MINT,
        )
    )
    db_session.commit()

    body = auth_client.get("/api/export/backup").json()
    assert body["library_items"][0]["case_type"] == "standard_and_steelbook"
    assert body["library_items"][0]["condition"] == "mint"

    db_session.query(LibraryItem).update({"case_type": CaseType.STANDARD, "condition": None})
    db_session.commit()

    assert _upload_backup(auth_client, body).status_code == 202
    result = _wait_for_restore_completion(auth_client)
    assert result["status"] == "completed"

    db_session.expire_all()
    item = db_session.query(LibraryItem).one()
    assert (item.case_type, item.condition) == (CaseType.STANDARD_AND_STEELBOOK, CopyCondition.MINT)
    Path(result["result"]["safetySnapshotPath"]).unlink()


def test_restore_of_a_backup_with_the_old_steelbook_flag_keeps_its_steelbooks(auth_client, db_session):
    payload = {
        "version": 14,
        "exported_at": "2026-12-01T00:00:00+00:00",
        "games": [{"id": 100, "igdb_id": None, "name": "Old Backup Game", "category": "main_game"}],
        "library_items": [
            {"id": 200, "game_id": 100, "status": "owned", "format": "physical", "steelbook": True},
            {"id": 201, "game_id": 100, "status": "owned", "format": "physical", "steelbook": False},
        ],
    }

    assert _upload_backup(auth_client, payload).status_code == 202
    result = _wait_for_restore_completion(auth_client)
    assert result["status"] == "completed"

    assert db_session.query(LibraryItem).filter_by(id=200).one().case_type == CaseType.STEELBOOK
    assert db_session.query(LibraryItem).filter_by(id=201).one().case_type == CaseType.STANDARD
    # Older files have no condition: left unset; and every copy is in the collection.
    assert db_session.query(LibraryItem).filter_by(id=200).one().condition is None
    assert db_session.query(LibraryItem).filter_by(id=200).one().whereabouts == Whereabouts.IN_COLLECTION
    Path(result["result"]["safetySnapshotPath"]).unlink()


def test_backup_round_trips_whereabouts_on_copies_and_hardware(
    auth_client, db_session, seed_game, seed_platform, seed_device
):
    db_session.add(
        LibraryItem(
            game_id=seed_game.id,
            platform_id=seed_platform.id,
            status=LibraryStatus.OWNED,
            format=MediaFormat.PHYSICAL,
            whereabouts=Whereabouts.SOLD,
            whereabouts_to="CEX",
            whereabouts_date=date(2026, 12, 3),
            sold_price=12.5,
        )
    )
    db_session.add(
        UserDevice(
            device_id=seed_device.id, status=LibraryStatus.OWNED, whereabouts=Whereabouts.LOANED, whereabouts_to="Sam"
        )
    )
    db_session.commit()

    body = auth_client.get("/api/export/backup").json()
    copy = body["library_items"][0]
    assert (copy["whereabouts"], copy["whereabouts_to"], copy["whereabouts_date"], copy["sold_price"]) == (
        "sold",
        "CEX",
        "2026-12-03",
        12.5,
    )
    assert (body["user_hardware"][0]["whereabouts"], body["user_hardware"][0]["whereabouts_to"]) == ("loaned", "Sam")

    db_session.query(LibraryItem).update({"whereabouts": Whereabouts.IN_COLLECTION})
    db_session.commit()

    assert _upload_backup(auth_client, body).status_code == 202
    result = _wait_for_restore_completion(auth_client)
    assert result["status"] == "completed"

    db_session.expire_all()
    item = db_session.query(LibraryItem).one()
    assert (item.whereabouts, item.whereabouts_to, item.whereabouts_date, item.sold_price) == (
        Whereabouts.SOLD,
        "CEX",
        date(2026, 12, 3),
        12.5,
    )
    user_device = db_session.query(UserDevice).one()
    assert (user_device.whereabouts, user_device.whereabouts_to) == (Whereabouts.LOANED, "Sam")
    Path(result["result"]["safetySnapshotPath"]).unlink()


def test_restore_of_old_hardware_condition_new_becomes_mint(auth_client, db_session):
    payload = {
        "version": 14,
        "exported_at": "2026-12-01T00:00:00+00:00",
        "manufacturers": [{"id": 10, "name": "Sony"}],
        "hardware_types": [{"id": 30, "name": "Console"}],
        "hardware": [
            {
                "id": 40,
                "uuid": "11111111-1111-1111-1111-111111111111",
                "manufacturer_id": 10,
                "hardware_type_id": 30,
                "official_name": "PS5",
            }
        ],
        "user_hardware": [{"id": 60, "hardware_id": 40, "status": "owned", "condition": "new"}],
    }

    assert _upload_backup(auth_client, payload).status_code == 202
    result = _wait_for_restore_completion(auth_client)
    assert result["status"] == "completed"

    user_device = db_session.query(UserDevice).filter_by(id=60).one()
    assert user_device.condition == CopyCondition.MINT
    assert user_device.whereabouts == Whereabouts.IN_COLLECTION
    Path(result["result"]["safetySnapshotPath"]).unlink()


def test_backup_round_trips_hardware_links_tags_and_notes(auth_client, db_session, seed_device):
    from app.models.hardware import (
        Accessory,
        AccessoryAccessoryLink,
        AccessoryDeviceLink,
        AccessoryNote,
        AccessoryTag,
        DeviceNote,
        DeviceTag,
    )
    from app.models.library import RatingBoard

    tag_id = auth_client.post("/api/tags", json={"name": "Launch", "color": None}).json()["id"]
    pad_id = auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "revision": "v2",
            "edition": "Astro Bot",
            "summary": "The pad from the box.",
            "ratingBoard": "pegi",
            "deviceIds": [seed_device.id],
            "bundledDeviceIds": [seed_device.id],
            "tagIds": [tag_id],
        },
    ).json()["id"]
    auth_client.post(
        "/api/accessories",
        json={"manufacturer": "Sony", "accessoryType": "Case", "officialName": "Pad Case", "accessoryIds": [pad_id]},
    )
    db_session.add_all(
        [
            DeviceTag(device_id=seed_device.id, tag_id=tag_id),
            DeviceNote(device_id=seed_device.id, body="Day-one console."),
            AccessoryNote(accessory_id=pad_id, body="Stick drift."),
        ]
    )
    db_session.commit()

    body = auth_client.get("/api/export/backup").json()
    assert body["accessory_device_links"] == [{"accessory_id": pad_id, "device_id": seed_device.id, "bundled": True}]
    assert len(body["accessory_links"]) == 1

    # Changes after the backup, which the restore should undo.
    db_session.query(AccessoryDeviceLink).update({"bundled": False})
    db_session.query(AccessoryNote).delete()
    db_session.commit()

    assert _upload_backup(auth_client, body).status_code == 202
    result = _wait_for_restore_completion(auth_client)
    assert result["status"] == "completed"

    db_session.expire_all()
    link = db_session.query(AccessoryDeviceLink).one()
    assert (link.accessory_id, link.device_id, link.bundled) == (pad_id, seed_device.id, True)
    case_link = db_session.query(AccessoryAccessoryLink).one()
    assert case_link.linked_accessory_id == pad_id
    assert [(t.accessory_id, t.tag_id) for t in db_session.query(AccessoryTag)] == [(pad_id, tag_id)]
    assert [(t.device_id, t.tag_id) for t in db_session.query(DeviceTag)] == [(seed_device.id, tag_id)]
    assert [n.body for n in db_session.query(DeviceNote)] == ["Day-one console."]
    assert [n.body for n in db_session.query(AccessoryNote)] == ["Stick drift."]
    pad = db_session.get(Accessory, pad_id)
    assert (pad.revision, pad.edition, pad.summary, pad.rating_board) == (
        "v2",
        "Astro Bot",
        "The pad from the box.",
        RatingBoard.PEGI,
    )
    Path(result["result"]["safetySnapshotPath"]).unlink()


def test_restore_clears_hardware_links_tags_and_notes_a_backup_lacks(auth_client, db_session, seed_device):
    from app.models.hardware import AccessoryDeviceLink, AccessoryTag, DeviceNote, DeviceTag

    body = auth_client.get("/api/export/backup").json()
    # A version-15 file: no link, tag or note sections at all.
    for key in (
        "accessory_device_links",
        "accessory_links",
        "device_tags",
        "accessory_tags",
        "device_notes",
        "accessory_notes",
    ):
        body.pop(key)
    body["version"] = 15

    tag_id = auth_client.post("/api/tags", json={"name": "Launch", "color": None}).json()["id"]
    auth_client.post(
        "/api/accessories",
        json={
            "manufacturer": "Sony",
            "accessoryType": "Controller",
            "officialName": "DualSense",
            "deviceIds": [seed_device.id],
            "tagIds": [tag_id],
        },
    )
    db_session.add_all(
        [DeviceTag(device_id=seed_device.id, tag_id=tag_id), DeviceNote(device_id=seed_device.id, body="x")]
    )
    db_session.commit()

    assert _upload_backup(auth_client, body).status_code == 202
    result = _wait_for_restore_completion(auth_client)
    assert result["status"] == "completed"

    db_session.expire_all()
    for model in (AccessoryDeviceLink, AccessoryTag, DeviceTag, DeviceNote):
        assert db_session.query(model).count() == 0
    Path(result["result"]["safetySnapshotPath"]).unlink()
