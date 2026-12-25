"""A physical copy's cover and the Game Shelf spine cut from it: /api/library/{id}/cover
(any physical copy) and /cover/spine (Game Shelf lab), on the shelf, through deletes and in
backups."""

import io
import json

import pytest
from PIL import Image

from app.models.catalog import Game, GameCategory, Platform
from app.models.labs import LabFeature
from app.models.library import CaseType, LibraryItem, LibraryStatus, MediaFormat, Whereabouts
from app.services import backup_service, copy_spine_service, upload_service
from app.services.game_case_catalog import parse_csv
from app.services.labs import LAB_GAME_SHELF


@pytest.fixture()
def ps5(db_session, game_shelf_lab):
    platform = Platform(name="PlayStation 5", slug="ps5", igdb_id=167)
    db_session.add(platform)
    db_session.commit()
    return platform


def _game(db_session, name="Grand Theft Auto VI") -> Game:
    game = Game(name=name, category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game


def _copy(db_session, game: Game, platform: Platform | None, fmt=MediaFormat.PHYSICAL, **fields) -> LibraryItem:
    item = LibraryItem(
        game_id=game.id,
        platform_id=platform.id if platform else None,
        status=LibraryStatus.OWNED,
        format=fmt,
        **fields,
    )
    db_session.add(item)
    db_session.commit()
    return item


def _image(size, fmt="JPEG", color=(20, 40, 160), **save) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, fmt, **save)
    return buffer.getvalue()


# The GTA VI PS5 insert as found online: 2000 x 1187, a 1.68 : 1 wrap-around.
WRAP = (2000, 1187)


def _upload(client, item_id: int, content: bytes, name="scan.jpg"):
    return client.post(f"/api/library/{item_id}/cover", files={"file": (name, io.BytesIO(content), "image/jpeg")})


def _path(url: str):
    if url.startswith(upload_service.CASE_SCANS_URL_PREFIX):
        return upload_service.CASE_SCANS_DIR / url.removeprefix(upload_service.CASE_SCANS_URL_PREFIX)
    return upload_service.CASE_SPINES_DIR / url.removeprefix(upload_service.CASE_SPINES_URL_PREFIX)


def _files() -> list[str]:
    return sorted(
        entry.name
        for folder in (upload_service.CASE_SCANS_DIR, upload_service.CASE_SPINES_DIR)
        if folder.is_dir()
        for entry in folder.iterdir()
    )


def test_a_wrap_around_scan_keeps_the_scan_and_cuts_a_centred_spine(auth_client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5)

    response = _upload(auth_client, item.id, _image(WRAP, exif=b"Exif\x00\x00MM\x00*\x00\x00\x00\x08\x00\x00"))

    assert response.status_code == 200, response.text
    body = response.json()
    # PS5 case: 171 mm tall, 12 mm spine -> 1187 / 171 * 12 = ~83 px of 2000, centred.
    assert body["spineLeft"] == pytest.approx(0.4792, abs=0.001)
    assert body["spineRight"] == pytest.approx(0.5208, abs=0.001)
    with Image.open(_path(body["spineScanUrl"])) as scan:
        assert scan.size == WRAP
        assert "exif" not in scan.info
    with Image.open(_path(body["spineImageUrl"])) as spine:
        assert spine.height == 1000
        assert 65 <= spine.width <= 75
    assert len(_files()) == 2


def _shelf_cases(client) -> list[dict]:
    return client.get("/api/games/shelf").json()["cases"]


def test_a_slipcase_cover_starts_as_wide_as_whats_inside(auth_client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5, case_type=CaseType.STANDARD_AND_STEELBOOK, outer_slipcase=True)

    body = _upload(auth_client, item.id, _image((3150, 1750))).json()

    # A 12 mm case, a 15 mm Steelbook and 4 mm of card, in a box 175 mm tall: 31/175 of its height.
    assert body["spineRight"] - body["spineLeft"] == pytest.approx(310 / 3150, abs=0.001)
    [case] = _shelf_cases(auth_client)
    assert (case["slipcase"], case["spineImageUrl"]) == (True, body["spineImageUrl"])
    assert case["spineAspect"] == pytest.approx(31 / 175, abs=0.002)

    # Moving the edges changes how wide it's drawn, up to half the cover.
    url = f"/api/library/{item.id}/cover/spine"
    assert auth_client.put(url, json={"left": 0.3, "right": 0.75}).status_code == 200
    assert _shelf_cases(auth_client)[0]["spineAspect"] == pytest.approx(0.45 * 1.8, abs=0.002)
    assert auth_client.put(url, json={"left": 0.2, "right": 0.75}).status_code == 400


def test_a_box_sets_cover_starts_as_wide_as_its_games(auth_client, db_session, ps5):
    box = _copy(db_session, _game(db_session, "Trilogy"), ps5, case_type=CaseType.SLIPCASE)
    first = _upload(auth_client, box.id, _image((3150, 1750))).json()
    # Empty: one case and its card.
    assert first["spineRight"] - first["spineLeft"] == pytest.approx(160 / 3150, abs=0.001)

    for name, fields in (("A", {}), ("B", {"case_type": CaseType.STEELBOOK}), ("C", {"outer_slipcase": True})):
        _copy(db_session, _game(db_session, name), ps5, slipcase_copy_id=box.id, **fields)
    _copy(db_session, _game(db_session, "Sold"), ps5, slipcase_copy_id=box.id, whereabouts=Whereabouts.SOLD)
    body = _upload(auth_client, box.id, _image((3150, 1750))).json()

    # 12, 15 and 12 + 4, plus the set's own 4.
    assert body["spineRight"] - body["spineLeft"] == pytest.approx(470 / 3150, abs=0.001)


def test_a_slipcase_scan_with_a_second_spine_starts_on_the_first(auth_client, db_session, ps5):
    box = _copy(db_session, _game(db_session, "Dark Souls Trilogy"), ps5, case_type=CaseType.SLIPCASE)
    # The Dark Souls Trilogy's proportions: back, spine, front and the spine again.
    scan = _image((2542, 1200))

    # With nothing inside, how wide the box is can't be told: centred.
    empty = _upload(auth_client, box.id, scan).json()
    assert empty["spineLeft"] + empty["spineRight"] == pytest.approx(1, abs=0.001)

    for name in ("I", "II", "III"):
        _copy(db_session, _game(db_session, name), ps5, slipcase_copy_id=box.id)
    body = _upload(auth_client, box.id, scan).json()
    assert (body["spineLeft"], body["spineRight"]) == (pytest.approx(0.378, abs=0.006), 0.5)

    # The same scan without its second spine: centred.
    cropped = _upload(auth_client, box.id, _image((2233, 1200))).json()
    assert cropped["spineLeft"] + cropped["spineRight"] == pytest.approx(1, abs=0.001)


def test_every_case_has_a_front_ratio():
    assert {row["case_label"] for row in parse_csv()} == set(copy_spine_service.CASE_FRONT_RATIOS)


def test_only_a_slipcase_takes_a_very_wide_cover(auth_client, db_session, ps5):
    plain = _copy(db_session, _game(db_session), ps5)
    boxed = _copy(db_session, _game(db_session, "Boxed"), ps5, outer_slipcase=True)
    wide = _image((2500, 1000))

    refused = _upload(auth_client, plain.id, wide)
    assert (refused.status_code, "slipcase" in refused.json()["detail"]) == (400, True)
    assert _upload(auth_client, boxed.id, wide).status_code == 200
    # A spine on its own still isn't enough, nor something wider still.
    assert _upload(auth_client, boxed.id, _image((200, 1200))).status_code == 400
    assert _upload(auth_client, boxed.id, _image((3200, 1000))).status_code == 400


def test_a_slipcases_spine_isnt_squeezed_onto_a_plain_case(auth_client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5, case_type=CaseType.STANDARD_AND_STEELBOOK, outer_slipcase=True)
    cover = _upload(auth_client, item.id, _image((2500, 1000))).json()
    auth_client.put(f"/api/library/{item.id}/cover/spine", json={"left": 0.45, "right": 0.55})

    # Out of its slipcase: the cover is kept, but the case is drawn plain.
    saved = auth_client.put(f"/api/library/{item.id}", json={"outerSlipcase": False}).json()
    assert saved["spineScanUrl"] == cover["spineScanUrl"]
    assert [(case["steelbook"], case["spineImageUrl"], case["spineAspect"]) for case in _shelf_cases(auth_client)] == [
        (False, None, None),
        (True, None, None),
    ]
    refused = auth_client.put(f"/api/library/{item.id}/cover/spine", json={"left": 0.48, "right": 0.52})
    assert (refused.status_code, "slipcase's" in refused.json()["detail"]) == (400, True)

    # Back in it, its spine is back.
    auth_client.put(f"/api/library/{item.id}", json={"outerSlipcase": True})
    assert _shelf_cases(auth_client)[0]["spineAspect"] == pytest.approx(0.25, abs=0.002)


def test_a_plain_cases_own_spine_is_still_drawn(auth_client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5)
    body = _upload(auth_client, item.id, _image(WRAP)).json()

    [case] = _shelf_cases(auth_client)
    # Its width stays the case's own.
    assert (case["spineImageUrl"], case["spineAspect"]) == (body["spineImageUrl"], None)


def test_a_large_scan_is_shrunk_to_3000_pixels_tall(auth_client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5)

    body = _upload(auth_client, item.id, _image((5400, 3200))).json()

    with Image.open(_path(body["spineScanUrl"])) as scan:
        assert scan.height == 3000


def test_a_front_cover_is_kept_without_a_spine(auth_client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5)

    body = _upload(auth_client, item.id, _image((750, 1000), "PNG"), "front.png").json()

    assert body["spineImageUrl"] is None
    assert (body["spineLeft"], body["spineRight"]) == (None, None)
    with Image.open(_path(body["spineScanUrl"])) as cover:
        assert cover.size == (750, 1000)
    assert len(_files()) == 1


@pytest.mark.parametrize(
    ("size", "message"),
    [
        ((100, 1400), "full cover"),  # a spine on its own
        ((1300, 1050), "full cover"),  # between a front and a full cover
        ((3100, 1000), "full cover"),  # too wide even for a slipcase
        ((2500, 1000), "mark the copy as a slipcase"),  # a slipcase's, on a copy that isn't one
        ((1600, 900), "at least 1000 pixels tall"),
    ],
    ids=["spine-only", "in-between", "too-wide", "slipcase-wide", "too-small"],
)
def test_unusable_shapes_are_refused(auth_client, db_session, ps5, size, message):
    item = _copy(db_session, _game(db_session), ps5)

    response = _upload(auth_client, item.id, _image(size))

    assert response.status_code == 400
    assert message in response.json()["detail"]
    assert _files() == []


def test_not_an_image_is_refused(auth_client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5)
    response = _upload(auth_client, item.id, b"<svg xmlns='http://www.w3.org/2000/svg'/>", "x.svg")
    assert response.status_code == 400
    assert "Not a supported image" in response.json()["detail"]


def test_only_physical_copies_and_a_spine_only_on_a_shelf_platform(auth_client, db_session, ps5):
    game = _game(db_session)
    digital = _copy(db_session, game, ps5, MediaFormat.DIGITAL)
    nes = Platform(name="Nintendo Entertainment System", slug="nes", igdb_id=18)
    db_session.add(nes)
    db_session.commit()
    cartridge = _copy(db_session, game, nes)

    assert "Only physical copies" in _upload(auth_client, digital.id, _image(WRAP)).json()["detail"]
    # No case on the shelf: the cover is kept, with no spine.
    body = _upload(auth_client, cartridge.id, _image(WRAP)).json()
    assert body["spineScanUrl"] and body["spineImageUrl"] is None
    assert _upload(auth_client, 999, _image(WRAP)).status_code == 404


def test_the_cover_works_while_the_lab_is_off_and_the_spine_picker_doesnt(auth_client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5)
    db_session.get(LabFeature, LAB_GAME_SHELF).enabled = False
    db_session.commit()

    body = _upload(auth_client, item.id, _image(WRAP)).json()
    # The spine is cut anyway, ready for when the lab is turned on.
    assert body["spineScanUrl"] and body["spineImageUrl"]
    edges = {"left": 0.47, "right": 0.53}
    assert auth_client.put(f"/api/library/{item.id}/cover/spine", json=edges).status_code == 404
    assert auth_client.delete(f"/api/library/{item.id}/cover").status_code == 200
    assert _files() == []


def test_moving_the_edges_recuts_the_spine(auth_client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5)
    first = _upload(auth_client, item.id, _image(WRAP)).json()

    response = auth_client.put(f"/api/library/{item.id}/cover/spine", json={"left": 0.4745, "right": 0.526})

    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["spineLeft"], body["spineRight"]) == (0.4745, 0.526)
    assert body["spineScanUrl"] == first["spineScanUrl"]
    assert body["spineImageUrl"] != first["spineImageUrl"]
    # The old spine is gone, the new one is wider.
    assert not _path(first["spineImageUrl"]).exists()
    with Image.open(_path(body["spineImageUrl"])) as spine:
        assert 85 <= spine.width <= 90


@pytest.mark.parametrize(
    "edges",
    [
        {"left": 0.6, "right": 0.5},  # out of order
        {"left": 0.5, "right": 0.502},  # too narrow
        {"left": 0.1, "right": 0.9},  # too wide
        {"left": -0.1, "right": 0.1},  # off the scan
    ],
)
def test_edges_that_dont_fit_are_refused(auth_client, db_session, ps5, edges):
    item = _copy(db_session, _game(db_session), ps5)
    _upload(auth_client, item.id, _image(WRAP))
    response = auth_client.put(f"/api/library/{item.id}/cover/spine", json=edges)
    assert response.status_code == 400


def test_a_front_cover_has_no_spine_to_pick(auth_client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5)
    edges = {"left": 0.4, "right": 0.5}
    response = auth_client.put(f"/api/library/{item.id}/cover/spine", json=edges)
    assert "no cover" in response.json()["detail"]

    _upload(auth_client, item.id, _image((750, 1000)))
    response = auth_client.put(f"/api/library/{item.id}/cover/spine", json=edges)
    assert response.status_code == 400
    assert "front only" in response.json()["detail"]


def test_a_new_upload_replaces_the_old_files_and_remove_clears_them(auth_client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5)
    _upload(auth_client, item.id, _image(WRAP))
    second = _upload(auth_client, item.id, _image(WRAP)).json()

    assert sorted(_files()) == sorted(
        url.rsplit("/", 1)[1] for url in (second["spineScanUrl"], second["spineImageUrl"])
    )

    body = auth_client.delete(f"/api/library/{item.id}/cover").json()
    assert (body["spineScanUrl"], body["spineImageUrl"], body["spineLeft"]) == (None, None, None)
    assert _files() == []


def test_files_go_with_the_copy(auth_client, db_session, ps5):
    game = _game(db_session)
    deleted = _copy(db_session, game, ps5)
    turned_digital = _copy(db_session, game, ps5)
    whole_game = _copy(db_session, _game(db_session, "Other"), ps5)
    for item in (deleted, turned_digital, whole_game):
        _upload(auth_client, item.id, _image(WRAP))
    assert len(_files()) == 6

    assert auth_client.delete(f"/api/library/{deleted.id}").status_code == 204
    assert len(_files()) == 4
    response = auth_client.put(f"/api/library/{turned_digital.id}", json={"format": "digital"})
    assert response.status_code == 200, response.text
    assert response.json()["spineImageUrl"] is None
    assert len(_files()) == 2
    assert auth_client.delete(f"/api/games/{whole_game.game_id}").status_code == 204
    assert _files() == []


def test_the_shelf_shows_the_spine_on_the_standard_case_only(auth_client, client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5, case_type=CaseType.STANDARD_AND_STEELBOOK)
    spine = _upload(auth_client, item.id, _image(WRAP)).json()["spineImageUrl"]

    cases = auth_client.get("/api/games/shelf").json()["cases"]
    assert [(case["steelbook"], case["spineImageUrl"]) for case in cases] == [(False, spine), (True, None)]

    token = auth_client.post("/api/share-link").json()["token"]
    public = client.get(f"/api/public/{token}/shelf").json()["cases"]
    assert [case["spineImageUrl"] for case in public] == [spine, None]
    assert "copyId" not in public[0]


def test_backups_carry_the_spine_and_drop_foreign_paths(auth_client, db_session, ps5):
    item = _copy(db_session, _game(db_session), ps5)
    body = _upload(auth_client, item.id, _image(WRAP)).json()

    export = auth_client.get("/api/export/backup").json()
    [row] = export["library_items"]
    assert row["spine_scan_url"] == body["spineScanUrl"]
    assert row["spine_image_url"] == body["spineImageUrl"]
    assert row["spine_left"] == body["spineLeft"]

    # A second copy whose (hand-edited) spine points outside the folder, and a stray file.
    export["library_items"].append(
        {**row, "id": row["id"] + 1, "spine_image_url": "/uploads/case-spines/../../etc/passwd"}
    )
    (upload_service.CASE_SPINES_DIR / "stray.jpg").write_bytes(b"x")

    backup_service.restore_backup(db_session, backup_service.parse_backup_payload(json.dumps(export)))

    copies = {copy.id: copy for copy in db_session.query(LibraryItem)}
    kept = copies[row["id"]]
    assert (kept.spine_scan_url, kept.spine_image_url, kept.spine_left) == (
        body["spineScanUrl"],
        body["spineImageUrl"],
        body["spineLeft"],
    )
    assert (copies[row["id"] + 1].spine_image_url, copies[row["id"] + 1].spine_scan_url) == (None, None)
    # The files the restored copy uses stay; the stray one goes.
    assert "stray.jpg" not in _files()
    assert _path(body["spineImageUrl"]).is_file() and _path(body["spineScanUrl"]).is_file()


def test_older_backups_restore_without_spines(db_session, ps5):
    from app.schemas.backup import BackupLibraryItem

    row = BackupLibraryItem(id=1, game_id=1, status="owned", format="physical")
    assert backup_service._restored_spine(row) == {}


def test_a_front_cover_restores_without_a_spine(db_session, ps5):
    from app.schemas.backup import BackupLibraryItem

    cover = f"{upload_service.CASE_SCANS_URL_PREFIX}front.jpg"
    row = BackupLibraryItem(id=1, game_id=1, status="owned", format="physical", spine_scan_url=cover)
    assert backup_service._restored_spine(row) == {"spine_scan_url": cover}
    # A spine with no cover (made before covers could be front-only) is dropped.
    spine = f"{upload_service.CASE_SPINES_URL_PREFIX}spine.jpg"
    row = BackupLibraryItem(id=1, game_id=1, status="owned", format="physical", spine_image_url=spine)
    assert backup_service._restored_spine(row) == {}
