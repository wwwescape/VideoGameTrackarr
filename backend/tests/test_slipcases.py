"""Slipcases (Game Shelf lab, issue #88): copies kept in a box set's outer sleeve, and the one case
that stands for them on the shelf."""

from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

from app.models.catalog import Game, GameCategory, Platform
from app.models.labs import LabFeature
from app.models.library import CaseType, LibraryItem, LibraryStatus, MediaFormat, Whereabouts
from app.services import backup_service


def _game(db_session, name: str, year: int | None = None, **fields) -> Game:
    game = Game(
        name=name,
        slug=name.lower().replace(" ", "-"),
        category=fields.pop("category", GameCategory.MAIN_GAME),
        first_release_date=int(datetime(year, 1, 1, tzinfo=UTC).timestamp()) if year else None,
        **fields,
    )
    db_session.add(game)
    db_session.flush()
    return game


def _copy(db_session, game: Game, platform: Platform, **fields) -> int:
    item = LibraryItem(
        game_id=game.id,
        platform_id=platform.id,
        status=fields.pop("status", LibraryStatus.OWNED),
        format=fields.pop("format", MediaFormat.PHYSICAL),
        **fields,
    )
    db_session.add(item)
    db_session.commit()
    return item.id


@pytest.fixture()
def trilogy(auth_client, db_session, game_shelf_lab):
    """Dark Souls Trilogy on PS4 as a slipcase with its three games inside, and a PS5 platform."""
    ps4 = Platform(name="PlayStation 4", slug="ps4", igdb_id=48)
    ps5 = Platform(name="PlayStation 5", slug="ps5", igdb_id=167)
    db_session.add_all([ps4, ps5])
    db_session.flush()
    box_game = _game(db_session, "Trilogy Box", 2018, category=GameCategory.BUNDLE)
    # Added out of order: the contents go by release.
    games = [_game(db_session, name, year) for name, year in (("Souls C", 2016), ("Souls A", 2011), ("Souls B", 2014))]
    box = _copy(db_session, box_game, ps4, case_type=CaseType.SLIPCASE)
    copies = {game.name: _copy(db_session, game, ps4) for game in games}
    response = auth_client.put(f"/api/library/{box}/slipcase-contents", json={"copyIds": list(copies.values())})
    assert response.status_code == 200, response.text
    return SimpleNamespace(
        ps4=ps4, ps5=ps5, box=box, box_game=box_game, copies=copies, games={g.name: g for g in games}
    )


def _shelf(client, **params) -> list[dict]:
    response = client.get("/api/games/shelf", params=params)
    assert response.status_code == 200, response.text
    return response.json()["cases"]


def _names(client, **params) -> list[str]:
    return [case["name"] for case in _shelf(client, **params)]


def _links(db_session, trilogy) -> list[int | None]:
    db_session.expire_all()
    return [db_session.get(LibraryItem, copy_id).slipcase_copy_id for copy_id in trilogy.copies.values()]


# --- On the shelf ---------------------------------------------------------------------------


def test_the_slipcase_stands_for_the_copies_inside(auth_client, trilogy):
    [case] = _shelf(auth_client)

    assert (case["name"], case["copyId"], case["slipcase"], case["steelbook"]) == (
        "Trilogy Box",
        trilogy.box,
        True,
        False,
    )
    assert [content["name"] for content in case["contents"]] == ["Souls A", "Souls B", "Souls C"]
    assert case["contents"][0] == {
        "gameId": trilogy.games["Souls A"].id,
        "uuid": trilogy.games["Souls A"].uuid,
        "slug": "souls-a",
        "name": "Souls A",
        "caseType": "standard",
        "outerSlipcase": False,
        "spineAspect": None,
        "onLoan": False,
        "loanedTo": None,
    }


def test_another_copy_of_a_game_inside_keeps_its_own_case(auth_client, db_session, trilogy):
    _copy(db_session, trilogy.games["Souls A"], trilogy.ps5)

    assert [(case["name"], case["platformId"]) for case in _shelf(auth_client)] == [
        ("Souls A", trilogy.ps5.id),
        ("Trilogy Box", trilogy.ps4.id),
    ]


def test_searching_a_game_inside_finds_its_slipcase(auth_client, trilogy):
    [case] = _shelf(auth_client, search="Souls B")

    assert case["name"] == "Trilogy Box"
    # Everything inside, not only the match: the slipcase keeps its size.
    assert len(case["contents"]) == 3
    assert _names(auth_client, search="Trilogy Box") == ["Trilogy Box"]
    assert _names(auth_client, search="Elsewhere") == []


def test_a_slipcase_brought_in_by_a_game_inside_is_sorted_as_itself(auth_client, db_session, trilogy):
    for name, year in (("Souls Zero", 2009), ("Souls Zzz", 2020)):
        _copy(db_session, _game(db_session, name, year), trilogy.ps4)

    assert _names(auth_client, search="Souls") == ["Souls Zero", "Souls Zzz", "Trilogy Box"]
    assert _names(auth_client, search="Souls", sort="release_date_asc") == ["Souls Zero", "Trilogy Box", "Souls Zzz"]


def test_a_slipcase_is_not_a_steelbook(auth_client, db_session, trilogy):
    assert _names(auth_client, steelbookOnly="true") == []
    assert auth_client.get("/api/games", params={"steelbookOnly": "true"}).json() == []

    # A Steelbook inside brings its slipcase in.
    db_session.get(LibraryItem, trilogy.copies["Souls A"]).case_type = CaseType.STEELBOOK
    db_session.commit()
    [case] = _shelf(auth_client, steelbookOnly="true")
    assert (case["name"], case["contents"][0]["caseType"]) == ("Trilogy Box", "steelbook")


@pytest.mark.parametrize("gone", [Whereabouts.SOLD, Whereabouts.TRADED, Whereabouts.LOST])
def test_the_games_come_back_while_the_slipcase_is_gone(auth_client, db_session, trilogy, gone):
    auth_client.put(f"/api/library/{trilogy.box}", json={"whereabouts": gone.value})
    assert _names(auth_client) == ["Souls A", "Souls B", "Souls C"]

    # Undone, the set is back as it was.
    auth_client.put(f"/api/library/{trilogy.box}", json={"whereabouts": "in_collection"})
    assert _names(auth_client) == ["Trilogy Box"]
    assert len(_shelf(auth_client)[0]["contents"]) == 3


def test_a_sold_game_leaves_the_slipcase(auth_client, trilogy):
    auth_client.put(f"/api/library/{trilogy.copies['Souls A']}", json={"whereabouts": "sold"})

    [case] = _shelf(auth_client)
    assert [content["name"] for content in case["contents"]] == ["Souls B", "Souls C"]


def test_a_game_inside_on_loan(auth_client, client, db_session, trilogy):
    item = db_session.get(LibraryItem, trilogy.copies["Souls B"])
    item.whereabouts, item.whereabouts_to = Whereabouts.LOANED, "Sam"
    db_session.commit()

    [case] = _shelf(auth_client)
    # The slipcase itself is still on the shelf.
    assert case["onLoan"] is False
    assert [(c["onLoan"], c["loanedTo"]) for c in case["contents"]] == [(False, None), (True, "Sam"), (False, None)]

    token = auth_client.post("/api/share-link").json()["token"]
    shared = client.get(f"/api/public/{token}/shelf")
    [public_case] = shared.json()["cases"]
    assert public_case["slipcase"] is True
    assert public_case["contents"][1] == {
        "gameId": trilogy.games["Souls B"].id,
        "name": "Souls B",
        "caseType": "standard",
        "outerSlipcase": False,
        "spineAspect": None,
        "onLoan": True,
    }
    assert "Sam" not in shared.text


def test_an_empty_slipcase_is_on_the_shelf(auth_client, trilogy):
    auth_client.put(f"/api/library/{trilogy.box}/slipcase-contents", json={"copyIds": []})

    cases = {case["name"]: case for case in _shelf(auth_client)}
    assert list(cases) == ["Souls A", "Souls B", "Souls C", "Trilogy Box"]
    assert (cases["Trilogy Box"]["slipcase"], cases["Trilogy Box"]["contents"]) == (True, [])


# --- Putting copies in ----------------------------------------------------------------------


def test_both_sides_show_the_link(auth_client, trilogy):
    [inner] = auth_client.get(f"/api/games/{trilogy.games['Souls A'].id}/library").json()
    assert (inner["slipcase"]["copyId"], inner["slipcase"]["game"]["name"]) == (trilogy.box, "Trilogy Box")
    assert inner["slipcaseContents"] == []

    [box] = auth_client.get(f"/api/games/{trilogy.box_game.id}/library").json()
    assert box["slipcase"] is None
    assert [copy["game"]["name"] for copy in box["slipcaseContents"]] == ["Souls A", "Souls B", "Souls C"]


def test_setting_and_clearing_from_the_games_copy(auth_client, db_session, trilogy):
    game = _game(db_session, "Extra")
    created = auth_client.post(
        f"/api/games/{game.id}/library",
        json={"status": "owned", "format": "physical", "platformId": trilogy.ps4.id, "slipcaseCopyId": trilogy.box},
    )
    assert created.status_code == 201
    assert created.json()["slipcase"]["copyId"] == trilogy.box

    # An update that doesn't mention the slipcase keeps it.
    url = f"/api/library/{created.json()['id']}"
    assert auth_client.put(url, json={"notes": "Boxed"}).json()["slipcase"]["copyId"] == trilogy.box
    assert auth_client.put(url, json={"slipcaseCopyId": None}).json()["slipcase"] is None


def test_candidates_are_physical_copies_on_the_platform(auth_client, db_session, trilogy):
    parent = trilogy.games["Souls A"]
    _copy(db_session, _game(db_session, "Digital"), trilogy.ps4, format=MediaFormat.DIGITAL)
    _copy(db_session, _game(db_session, "Wished"), trilogy.ps4, status=LibraryStatus.WISHLIST)
    _copy(db_session, _game(db_session, "Elsewhere"), trilogy.ps5)
    _copy(db_session, _game(db_session, "Gone"), trilogy.ps4, whereabouts=Whereabouts.SOLD)
    addon = _game(db_session, "Addon", category=GameCategory.DLC_ADDON, parent_game_id=parent.id)
    _copy(db_session, addon, trilogy.ps4)
    _copy(db_session, _game(db_session, "Loose"), trilogy.ps4)

    params = {"platformId": trilogy.ps4.id}
    copies = auth_client.get("/api/slipcases/copies", params=params).json()
    assert [(copy["game"]["name"], copy["slipcaseCopyId"]) for copy in copies] == [
        ("Loose", None),
        ("Souls A", trilogy.box),
        ("Souls B", trilogy.box),
        ("Souls C", trilogy.box),
    ]
    assert [row["copyId"] for row in auth_client.get("/api/slipcases", params=params).json()] == [trilogy.box]


def test_what_cant_go_in_changes_nothing(auth_client, db_session, trilogy):
    other_platform = _copy(db_session, _game(db_session, "Elsewhere"), trilogy.ps5)
    digital = _copy(db_session, _game(db_session, "Digital"), trilogy.ps4, format=MediaFormat.DIGITAL)
    second_box = _copy(db_session, _game(db_session, "Box 2"), trilogy.ps4, case_type=CaseType.SLIPCASE)
    url = f"/api/library/{trilogy.box}/slipcase-contents"

    for bad in (other_platform, digital, second_box, trilogy.box):
        assert auth_client.put(url, json={"copyIds": [bad]}).status_code == 409
        assert auth_client.put(f"/api/library/{bad}", json={"slipcaseCopyId": trilogy.box}).status_code == 409
    assert auth_client.put(url, json={"copyIds": [99999]}).status_code == 404
    # Not a slipcase.
    ordinary = f"/api/library/{trilogy.copies['Souls A']}/slipcase-contents"
    assert auth_client.put(ordinary, json={"copyIds": []}).status_code == 409
    assert _links(db_session, trilogy) == [trilogy.box] * 3


def test_a_copy_moves_between_slipcases(auth_client, db_session, trilogy):
    second = _copy(db_session, _game(db_session, "Box 2"), trilogy.ps4, case_type=CaseType.SLIPCASE)
    moved = trilogy.copies["Souls A"]

    auth_client.put(f"/api/library/{second}/slipcase-contents", json={"copyIds": [moved]})

    cases = {case["name"]: [c["name"] for c in case["contents"]] for case in _shelf(auth_client)}
    assert cases == {"Box 2": ["Souls A"], "Trilogy Box": ["Souls B", "Souls C"]}


# --- Links that stop fitting ----------------------------------------------------------------


@pytest.mark.parametrize(
    "change", [{"caseType": "standard"}, {"format": "digital"}, {"status": "wishlist"}, {"platformId": None}]
)
def test_a_copy_that_stops_being_a_slipcase_lets_go(auth_client, db_session, trilogy, change):
    assert auth_client.put(f"/api/library/{trilogy.box}", json=change).status_code == 200
    assert _links(db_session, trilogy) == [None] * 3


def test_moving_the_slipcase_to_another_platform_lets_go(auth_client, db_session, trilogy):
    auth_client.put(f"/api/library/{trilogy.box}", json={"platformId": trilogy.ps5.id})
    assert _links(db_session, trilogy) == [None] * 3


@pytest.mark.parametrize("change", [{"format": "digital"}, {"status": "wishlist"}, {"caseType": "slipcase"}])
def test_a_copy_that_no_longer_fits_comes_out(auth_client, db_session, trilogy, change):
    assert auth_client.put(f"/api/library/{trilogy.copies['Souls C']}", json=change).status_code == 200
    assert _links(db_session, trilogy) == [None, trilogy.box, trilogy.box]


def test_deleting_the_slipcase_keeps_the_games(auth_client, db_session, trilogy):
    assert auth_client.delete(f"/api/library/{trilogy.box}").status_code == 204
    assert _links(db_session, trilogy) == [None] * 3
    assert _names(auth_client) == ["Souls A", "Souls B", "Souls C"]


def test_deleting_the_sets_game_keeps_the_games(auth_client, db_session, trilogy):
    assert auth_client.delete(f"/api/games/{trilogy.box_game.id}").status_code == 204
    assert _links(db_session, trilogy) == [None] * 3


# --- One copy's own outer slipcase ----------------------------------------------------------


@pytest.mark.parametrize("case_type", ["standard", "steelbook", "standard_and_steelbook"])
def test_an_outer_slipcase_is_one_box(auth_client, client, db_session, trilogy, case_type):
    game = _game(db_session, "Anniversary Edition")
    body = {"status": "owned", "format": "physical", "platformId": trilogy.ps5.id, "caseType": case_type}
    created = auth_client.post(f"/api/games/{game.id}/library", json={**body, "outerSlipcase": True}).json()
    assert (created["outerSlipcase"], created["caseType"]) == (True, case_type)
    item = db_session.get(LibraryItem, created["id"])
    item.spine_image_url = "/uploads/case-spines/a.jpg"
    item.whereabouts, item.whereabouts_to = Whereabouts.LOANED, "Sam"
    db_session.commit()

    [case] = _shelf(auth_client, search="Anniversary")
    assert (case["slipcase"], case["steelbook"], case["caseType"], case["contents"]) == (True, False, case_type, [])
    # The slipcase's own spine, even around a Steelbook.
    assert case["spineImageUrl"] == "/uploads/case-spines/a.jpg"
    assert (case["onLoan"], case["loanedTo"]) == (True, "Sam")
    # Found as a Steelbook when there's one inside, still as one box.
    steelbooks = _shelf(auth_client, search="Anniversary", steelbookOnly="true")
    assert [found["slipcase"] for found in steelbooks] == ([] if case_type == "standard" else [True])

    token = auth_client.post("/api/share-link").json()["token"]
    shared = client.get(f"/api/public/{token}/shelf").json()["cases"]
    [public_case] = [entry for entry in shared if entry["name"] == "Anniversary Edition"]
    assert (public_case["slipcase"], public_case["caseType"]) == (True, case_type)
    assert "loanedTo" not in public_case


def test_a_boxed_copy_inside_a_box_set(auth_client, trilogy):
    boxed = auth_client.put(f"/api/library/{trilogy.copies['Souls A']}", json={"outerSlipcase": True}).json()
    assert boxed["slipcase"]["copyId"] == trilogy.box

    [case] = _shelf(auth_client)
    assert [content["outerSlipcase"] for content in case["contents"]] == [True, False, False]


@pytest.mark.parametrize("change", [{"caseType": "slipcase"}, {"format": "digital"}])
def test_an_outer_slipcase_goes_with_the_case(auth_client, trilogy, change):
    url = f"/api/library/{trilogy.copies['Souls A']}"
    auth_client.put(url, json={"outerSlipcase": True})
    # Not mentioned, or null: kept.
    assert auth_client.put(url, json={"notes": "x", "outerSlipcase": None}).json()["outerSlipcase"] is True

    assert auth_client.put(url, json={**change, "outerSlipcase": True}).json()["outerSlipcase"] is False


# --- The lab and backups --------------------------------------------------------------------


def test_with_the_lab_off_links_are_hidden_and_kept(auth_client, db_session, trilogy):
    lab = db_session.get(LabFeature, "game_shelf")
    lab.enabled = False
    db_session.commit()
    copy_id = trilogy.copies["Souls A"]

    assert auth_client.get("/api/slipcases", params={"platformId": trilogy.ps4.id}).status_code == 404
    assert auth_client.get("/api/slipcases/copies", params={"platformId": trilogy.ps4.id}).status_code == 404
    assert auth_client.put(f"/api/library/{trilogy.box}/slipcase-contents", json={"copyIds": []}).status_code == 404
    # A form that knows nothing about slipcases can't take it out.
    body = auth_client.put(f"/api/library/{copy_id}", json={"slipcaseCopyId": None, "notes": "x"}).json()
    assert body["slipcase"] is None
    assert _links(db_session, trilogy) == [trilogy.box] * 3


def test_a_backup_keeps_outer_slipcases(db_session, trilogy):
    boxed = trilogy.copies["Souls A"]
    item = db_session.get(LibraryItem, boxed)
    item.outer_slipcase = True
    item.spine_scan_url, item.spine_image_url = "/uploads/case-scans/a.jpg", "/uploads/case-spines/a.jpg"
    item.spine_aspect = 0.18
    db_session.commit()

    payload = backup_service.build_backup_payload(db_session)
    # A hand-edited file can't make a box set come in a slipcase of its own.
    next(row for row in payload.library_items if row.id == trilogy.box).outer_slipcase = True
    backup_service.restore_backup(db_session, payload)
    db_session.commit()
    db_session.expire_all()

    restored = db_session.get(LibraryItem, boxed)
    assert (restored.outer_slipcase, restored.spine_aspect) == (True, 0.18)
    assert db_session.get(LibraryItem, trilogy.box).outer_slipcase is False


def test_a_backup_keeps_slipcases(db_session, trilogy):
    payload = backup_service.build_backup_payload(db_session)
    backup_service.restore_backup(db_session, payload)
    db_session.commit()
    assert _links(db_session, trilogy) == [trilogy.box] * 3
    assert db_session.get(LibraryItem, trilogy.box).case_type is CaseType.SLIPCASE

    # A file whose slipcase is missing restores the copy without it.
    payload = backup_service.build_backup_payload(db_session)
    payload.library_items = [row for row in payload.library_items if row.id != trilogy.box]
    backup_service.restore_backup(db_session, payload)
    db_session.commit()
    assert _links(db_session, trilogy) == [None] * 3
