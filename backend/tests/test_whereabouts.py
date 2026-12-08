"""Whereabouts on game copies, consoles and accessories: In collection, Loaned, Sold, Traded or
Lost. Sold, traded and lost copies stop counting as owned but stay as history; loaned ones
still count."""

from datetime import date

import pytest

from app.models.catalog import Game, GameCategory, Platform
from app.models.hardware import UserAccessory, UserDevice
from app.models.library import LibraryItem, LibraryStatus, MediaFormat, Whereabouts


def _copy(game_id: int, platform_id: int | None, **fields) -> LibraryItem:
    return LibraryItem(
        game_id=game_id,
        platform_id=platform_id,
        status=fields.pop("status", LibraryStatus.OWNED),
        format=fields.pop("format", MediaFormat.PHYSICAL),
        **fields,
    )


def _game(db_session, name: str) -> Game:
    game = Game(name=name, slug=name.lower().replace(" ", "-"), category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.flush()
    return game


def _games(response) -> dict[str, bool]:
    assert response.status_code == 200, response.text
    return {game["name"]: game["owned"] for game in response.json()}


# --- The copy API --------------------------------------------------------------------------


def test_a_new_copy_is_in_the_collection_with_no_extras(auth_client, seed_game):
    created = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "owned"})

    assert created.status_code == 201
    body = created.json()
    assert (body["whereabouts"], body["whereaboutsTo"], body["whereaboutsDate"], body["soldPrice"]) == (
        "in_collection",
        None,
        None,
        None,
    )


def test_selling_a_copy_keeps_who_when_and_for_how_much(auth_client, seed_game):
    item_id = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "owned"}).json()["id"]

    sold = auth_client.put(
        f"/api/library/{item_id}",
        json={"whereabouts": "sold", "whereaboutsTo": "  CEX ", "whereaboutsDate": "2026-12-03", "soldPrice": 12.5},
    ).json()

    assert (sold["whereabouts"], sold["whereaboutsTo"], sold["whereaboutsDate"], sold["soldPrice"]) == (
        "sold",
        "CEX",
        "2026-12-03",
        12.5,
    )


def test_changing_whereabouts_clears_the_extras_that_no_longer_apply(auth_client, seed_game):
    item_id = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={
            "status": "owned",
            "whereabouts": "sold",
            "whereaboutsTo": "CEX",
            "whereaboutsDate": "2026-12-03",
            "soldPrice": 12,
        },
    ).json()["id"]

    # Lost: no one to give it to, no price; the date stays.
    lost = auth_client.put(f"/api/library/{item_id}", json={"whereabouts": "lost"}).json()
    assert (lost["whereaboutsTo"], lost["whereaboutsDate"], lost["soldPrice"]) == (None, "2026-12-03", None)

    # Back in the collection: no date either.
    home = auth_client.put(f"/api/library/{item_id}", json={"whereabouts": "in_collection"}).json()
    assert (home["whereabouts"], home["whereaboutsDate"]) == ("in_collection", None)


def test_a_price_is_only_kept_on_a_sold_copy(auth_client, seed_game):
    created = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={"status": "owned", "whereabouts": "loaned", "whereaboutsTo": "Sam", "soldPrice": 20},
    ).json()

    assert (created["whereaboutsTo"], created["soldPrice"]) == ("Sam", None)


def test_an_explicit_null_whereabouts_leaves_it_as_it_is(auth_client, seed_game):
    item_id = auth_client.post(
        f"/api/games/{seed_game.id}/library", json={"status": "owned", "whereabouts": "loaned", "whereaboutsTo": "Sam"}
    ).json()["id"]

    updated = auth_client.put(f"/api/library/{item_id}", json={"whereabouts": None, "edition": "Deluxe"}).json()

    assert (updated["whereabouts"], updated["whereaboutsTo"]) == ("loaned", "Sam")


def test_a_blank_to_is_stored_as_none(auth_client, seed_game):
    created = auth_client.post(
        f"/api/games/{seed_game.id}/library", json={"status": "owned", "whereabouts": "traded", "whereaboutsTo": "   "}
    ).json()

    assert created["whereaboutsTo"] is None


@pytest.mark.parametrize(
    "fields",
    [
        {"whereabouts": "stolen"},
        {"whereabouts": "sold", "soldPrice": -1},
        {"whereabouts": "loaned", "whereaboutsTo": "x" * 256},
    ],
)
def test_bad_whereabouts_are_rejected(auth_client, seed_game, fields):
    response = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "owned", **fields})

    assert response.status_code == 422


# --- What counts as owned ------------------------------------------------------------------


@pytest.fixture()
def history(db_session, seed_platform):
    """Kept: in the collection. Lent: on loan. Gone: sold. Traded Away: traded, and lost."""
    games = {name: _game(db_session, name) for name in ("Kept", "Lent", "Gone", "Traded Away")}
    db_session.add_all(
        [
            _copy(games["Kept"].id, seed_platform.id),
            _copy(games["Lent"].id, seed_platform.id, whereabouts=Whereabouts.LOANED, whereabouts_to="Sam"),
            _copy(games["Gone"].id, seed_platform.id, whereabouts=Whereabouts.SOLD, whereabouts_to="CEX"),
            _copy(games["Traded Away"].id, seed_platform.id, whereabouts=Whereabouts.TRADED),
            _copy(games["Traded Away"].id, seed_platform.id, whereabouts=Whereabouts.LOST),
        ]
    )
    db_session.commit()
    return games


def test_sold_traded_and_lost_copies_no_longer_make_a_game_owned(auth_client, history):
    owned = _games(auth_client.get("/api/games"))

    assert owned["Kept"] is True
    assert owned["Lent"] is True
    # Still listed, as history, but not owned.
    assert owned["Gone"] is False
    assert owned["Traded Away"] is False


def test_the_dashboard_counts_only_copies_in_the_collection(auth_client, history):
    assert auth_client.get("/api/dashboard/stats").json()["totalOwned"] == 2


def test_copy_filters_skip_copies_that_are_gone(auth_client, db_session, seed_platform):
    kept = _game(db_session, "Kept")
    gone = _game(db_session, "Gone")
    db_session.add_all(
        [
            _copy(kept.id, seed_platform.id, location="Shelf B"),
            _copy(gone.id, seed_platform.id, location="Shelf B", whereabouts=Whereabouts.SOLD),
        ]
    )
    db_session.commit()

    assert set(_games(auth_client.get("/api/games", params={"location": "Shelf B"}))) == {"Kept"}


# --- The Whereabouts filter ----------------------------------------------------------------


def test_whereabouts_filter_any_all_and_exclude(auth_client, db_session, history, seed_platform):
    # Lent also has a sold copy, so it's the one game with both.
    db_session.add(_copy(history["Lent"].id, seed_platform.id, whereabouts=Whereabouts.SOLD))
    wished = _game(db_session, "Wished")
    db_session.add(_copy(wished.id, None, status=LibraryStatus.WISHLIST))
    db_session.commit()

    assert set(_games(auth_client.get("/api/games", params={"whereabouts": "loaned"}))) == {"Lent"}
    both = [("whereabouts", "loaned"), ("whereabouts", "sold")]
    assert set(_games(auth_client.get("/api/games", params=both))) == {"Lent", "Gone"}
    assert set(_games(auth_client.get("/api/games", params=[*both, ("whereaboutsMatchAll", "true")]))) == {"Lent"}
    excluded = auth_client.get("/api/games", params={"whereabouts": "in_collection", "whereaboutsExclude": "true"})
    # Wishlist copies never match, so a wishlist-only game stays.
    assert set(_games(excluded)) == {"Lent", "Gone", "Traded Away", "Wished"}


# --- The Game Shelf ------------------------------------------------------------------------


@pytest.fixture()
def ps5(db_session, game_shelf_lab):
    platform = Platform(name="PlayStation 5", slug="ps5", igdb_id=167)
    db_session.add(platform)
    db_session.commit()
    return platform


def test_the_shelf_dims_a_case_on_loan_and_drops_one_that_is_gone(auth_client, db_session, ps5):
    lent = _game(db_session, "Lent")
    half = _game(db_session, "Half Lent")
    gone = _game(db_session, "Gone")
    db_session.add_all(
        [
            _copy(lent.id, ps5.id, whereabouts=Whereabouts.LOANED, whereabouts_to="Sam"),
            _copy(lent.id, ps5.id, whereabouts=Whereabouts.LOANED, whereabouts_to="Alex"),
            # One copy home, one lent out: two cases, one dimmed.
            _copy(half.id, ps5.id),
            _copy(half.id, ps5.id, whereabouts=Whereabouts.LOANED, whereabouts_to="Sam"),
            _copy(gone.id, ps5.id, whereabouts=Whereabouts.SOLD),
        ]
    )
    db_session.commit()

    cases = [
        (case["name"], case["onLoan"], case["loanedTo"]) for case in auth_client.get("/api/games/shelf").json()["cases"]
    ]

    # One case per copy, each dimmed on its own; the sold one is gone.
    assert sorted(cases) == [
        ("Half Lent", False, None),
        ("Half Lent", True, "Sam"),
        ("Lent", True, "Alex"),
        ("Lent", True, "Sam"),
    ]


def test_the_whereabouts_filter_picks_which_copies_become_cases(auth_client, db_session, ps5):
    lent = _game(db_session, "Lent")
    kept = _game(db_session, "Kept")
    db_session.add_all(
        [
            _copy(lent.id, ps5.id, whereabouts=Whereabouts.LOANED, whereabouts_to="Sam"),
            _copy(kept.id, ps5.id),
        ]
    )
    db_session.commit()

    only_lent = auth_client.get("/api/games/shelf", params={"whereabouts": "loaned"}).json()["cases"]
    assert [case["name"] for case in only_lent] == ["Lent"]
    not_lent = auth_client.get(
        "/api/games/shelf", params={"whereabouts": "loaned", "whereaboutsExclude": "true"}
    ).json()["cases"]
    assert [case["name"] for case in not_lent] == ["Kept"]


def test_the_share_page_shelf_says_on_loan_but_never_who_has_it(auth_client, client, db_session, ps5):
    lent = _game(db_session, "Lent")
    db_session.add(_copy(lent.id, ps5.id, whereabouts=Whereabouts.LOANED, whereabouts_to="Sam"))
    db_session.commit()
    token = auth_client.post("/api/share-link").json()["token"]

    body = client.get(f"/api/public/{token}/shelf").json()

    assert body["cases"][0]["onLoan"] is True
    assert "loanedTo" not in body["cases"][0]
    assert "Sam" not in str(body)


# --- Hardware ------------------------------------------------------------------------------


def test_a_console_takes_whereabouts_and_a_sold_one_stops_counting(auth_client, seed_device):
    lent = auth_client.post(
        f"/api/devices/{seed_device.id}/user-devices",
        json={"status": "owned", "whereabouts": "loaned", "whereaboutsTo": "Sam", "whereaboutsDate": "2026-12-01"},
    )
    assert lent.status_code == 201
    assert (lent.json()["whereabouts"], lent.json()["whereaboutsTo"]) == ("loaned", "Sam")
    sold = auth_client.post(
        f"/api/devices/{seed_device.id}/user-devices",
        json={"status": "owned", "whereabouts": "sold", "soldPrice": 200, "purchasePrice": 400},
    )
    assert sold.json()["soldPrice"] == 200

    stats = auth_client.get("/api/hardware-stats").json()
    assert stats["ownedConsoles"] == 1
    # A sold console's purchase price no longer counts toward the collection's value.
    assert stats["collectionValue"] == 0

    back = auth_client.patch(f"/api/user-devices/{lent.json()['id']}", json={"whereabouts": "in_collection"}).json()
    assert (back["whereabouts"], back["whereaboutsTo"], back["whereaboutsDate"]) == ("in_collection", None, None)


def test_an_accessory_takes_whereabouts_and_a_lost_one_stops_counting(auth_client, seed_accessory):
    created = auth_client.post(
        f"/api/accessories/{seed_accessory.id}/user-accessories",
        json={"status": "owned", "whereabouts": "lost", "whereaboutsDate": "2026-11-30"},
    )
    assert created.status_code == 201
    assert (created.json()["whereabouts"], created.json()["whereaboutsDate"]) == ("lost", "2026-11-30")

    assert auth_client.get("/api/hardware-stats").json()["ownedAccessories"] == 0


def test_a_device_listed_as_owned_needs_one_in_the_collection(auth_client, db_session, seed_device):
    db_session.add(UserDevice(device_id=seed_device.id, status=LibraryStatus.OWNED, whereabouts=Whereabouts.TRADED))
    db_session.commit()

    assert auth_client.get("/api/devices", params={"status": "owned"}).json() == []


# --- Suggestions ---------------------------------------------------------------------------


def test_copy_values_suggest_names_used_on_copies_and_hardware(
    auth_client, db_session, seed_game, seed_platform, seed_device, seed_accessory
):
    db_session.add_all(
        [
            _copy(seed_game.id, seed_platform.id, whereabouts=Whereabouts.LOANED, whereabouts_to="Sam"),
            _copy(seed_game.id, seed_platform.id, whereabouts=Whereabouts.SOLD, whereabouts_to="CEX"),
            UserDevice(
                device_id=seed_device.id,
                status=LibraryStatus.OWNED,
                whereabouts=Whereabouts.LOANED,
                whereabouts_to="Sam",
            ),
            UserAccessory(
                accessory_id=seed_accessory.id,
                status=LibraryStatus.OWNED,
                whereabouts=Whereabouts.TRADED,
                whereabouts_to="GAME",
                whereabouts_date=date(2026, 12, 1),
            ),
        ]
    )
    db_session.commit()

    assert auth_client.get("/api/copy-values").json()["whereaboutsTo"] == ["CEX", "GAME", "Sam"]
