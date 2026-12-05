from app.models.itad import ItadPriceCache
from app.models.library import GameProgress
from app.models.platprices import PlatPricesCache


def test_add_library_item_requires_auth(client, seed_game):
    response = client.post(f"/api/games/{seed_game.id}/library", json={"status": "owned"})

    assert response.status_code == 401


def test_add_library_item_404_for_missing_game(auth_client):
    response = auth_client.post("/api/games/999999/library", json={"status": "owned"})

    assert response.status_code == 404


def test_add_owned_library_item(auth_client, seed_game, seed_platform, seed_region):
    response = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={
            "status": "owned",
            "platformId": seed_platform.id,
            "regionId": seed_region.id,
            "format": "physical",
            "edition": "Game of the Year",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert body["gameId"] == seed_game.id
    assert body["status"] == "owned"
    assert body["platformName"] == "PlayStation 5"
    assert body["platformSlug"] == "ps5"
    assert body["regionName"] == "PAL"
    assert body["format"] == "physical"
    assert body["edition"] == "Game of the Year"


def test_add_wishlist_item_with_no_platform(auth_client, seed_game):
    response = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "wishlist"})

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "wishlist"
    assert body["platformId"] is None


def test_list_library_items_filters_by_status(auth_client, seed_game):
    auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "owned"})
    auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "wishlist"})

    owned = auth_client.get(f"/api/games/{seed_game.id}/library", params={"status": "owned"})
    everything = auth_client.get(f"/api/games/{seed_game.id}/library")

    assert [i["status"] for i in owned.json()] == ["owned"]
    assert sorted(i["status"] for i in everything.json()) == ["owned", "wishlist"]


def test_update_library_item_moves_wishlist_to_owned(auth_client, seed_game):
    created = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "wishlist"}).json()

    response = auth_client.put(f"/api/library/{created['id']}", json={"status": "owned"})

    assert response.status_code == 200
    assert response.json()["status"] == "owned"


def test_update_library_item_partial_update_does_not_clobber_other_fields(auth_client, seed_game, seed_platform):
    created = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={"status": "owned", "platformId": seed_platform.id, "edition": "Deluxe"},
    ).json()

    response = auth_client.put(f"/api/library/{created['id']}", json={"notes": "Bought on sale"})

    assert response.status_code == 200
    body = response.json()
    assert body["edition"] == "Deluxe"
    assert body["platformId"] == seed_platform.id
    assert body["notes"] == "Bought on sale"


def test_add_library_item_with_price(auth_client, seed_game):
    response = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "owned", "price": 59.99})

    assert response.status_code == 201
    assert response.json()["price"] == 59.99


def test_update_library_item_sets_price(auth_client, seed_game):
    created = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "owned"}).json()
    assert created["price"] is None

    response = auth_client.put(f"/api/library/{created['id']}", json={"price": 19.99})

    assert response.status_code == 200
    assert response.json()["price"] == 19.99


def test_add_wishlist_item_with_target_price(auth_client, seed_game):
    response = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "wishlist", "targetPrice": 15.0})

    assert response.status_code == 201
    assert response.json()["targetPrice"] == 15.0


def test_update_library_item_sets_target_price(auth_client, seed_game):
    created = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "wishlist"}).json()
    assert created["targetPrice"] is None

    response = auth_client.put(f"/api/library/{created['id']}", json={"targetPrice": 9.99})

    assert response.status_code == 200
    assert response.json()["targetPrice"] == 9.99


def test_add_wishlist_item_with_track_for_sales(auth_client, seed_game):
    response = auth_client.post(
        f"/api/games/{seed_game.id}/library", json={"status": "wishlist", "trackForSales": True}
    )

    assert response.status_code == 201
    assert response.json()["trackForSales"] is True


def test_update_library_item_toggles_track_for_sales_off(auth_client, seed_game):
    created = auth_client.post(
        f"/api/games/{seed_game.id}/library", json={"status": "wishlist", "trackForSales": True}
    ).json()
    assert created["trackForSales"] is True

    response = auth_client.put(f"/api/library/{created['id']}", json={"trackForSales": False})

    assert response.status_code == 200
    assert response.json()["trackForSales"] is False


def test_add_library_item_defaults_case_type_to_standard(auth_client, seed_game):
    response = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "owned"})

    assert response.status_code == 201
    assert response.json()["caseType"] == "standard"


def test_add_library_item_with_a_standard_case_and_a_separate_steelbook(auth_client, seed_game):
    response = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={"status": "owned", "format": "physical", "caseType": "standard_and_steelbook"},
    )

    assert response.status_code == 201
    assert response.json()["caseType"] == "standard_and_steelbook"


def test_update_library_item_changes_case_type_and_ignores_null(auth_client, seed_game):
    created = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={"status": "owned", "format": "physical", "caseType": "steelbook"},
    ).json()
    assert created["caseType"] == "steelbook"

    # The case type can't be unset: an explicit null leaves it as it is.
    response = auth_client.put(f"/api/library/{created['id']}", json={"caseType": None})
    assert response.status_code == 200
    assert response.json()["caseType"] == "steelbook"

    response = auth_client.put(f"/api/library/{created['id']}", json={"caseType": "standard"})

    assert response.status_code == 200
    assert response.json()["caseType"] == "standard"


def test_add_library_item_rejects_an_unknown_case_type(auth_client, seed_game):
    response = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={"status": "owned", "format": "physical", "caseType": "tin"},
    )

    assert response.status_code == 422


def test_list_library_items_reflects_a_current_discount_for_an_eligible_digital_pc_row(
    auth_client, db_session, seed_game, seed_pc_platform
):
    db_session.add(
        ItadPriceCache(
            game_id=seed_game.id,
            itad_game_id="itad-1",
            current_price_amount=14.99,
            current_price_currency="USD",
            current_shop_name="GOG",
            current_cut=40,
        )
    )
    db_session.commit()

    auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={
            "status": "wishlist",
            "format": "digital",
            "platformId": seed_pc_platform.id,
            "trackForSales": True,
        },
    )

    response = auth_client.get(f"/api/games/{seed_game.id}/library")

    [item] = response.json()
    assert item["isOnSale"] is True
    assert item["salePriceAmount"] == 14.99
    assert item["saleShopName"] == "GOG"
    assert item["saleCut"] == 40


def test_list_library_items_matches_the_rows_own_storefront_not_the_cheapest_shop(
    auth_client, db_session, seed_game, seed_pc_platform
):
    """Regression test: a Steam wishlist row must show Steam's own price/discount, not Epic
    Games Store's, even when Epic happens to be cheaper right now."""
    db_session.add(
        ItadPriceCache(
            game_id=seed_game.id,
            itad_game_id="itad-1",
            current_price_amount=8.0,
            current_price_currency="USD",
            current_shop_name="Epic Games Store",
            current_cut=60,
            deals=[
                {"shop_name": "Steam", "price_amount": 12.0, "price_currency": "USD", "cut": 40},
                {"shop_name": "Epic Game Store", "price_amount": 8.0, "price_currency": "USD", "cut": 60},
            ],
        )
    )
    db_session.commit()

    auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={
            "status": "wishlist",
            "format": "digital",
            "platformId": seed_pc_platform.id,
            "trackForSales": True,
            "digitalStorefront": "Steam",
        },
    )

    response = auth_client.get(f"/api/games/{seed_game.id}/library")

    [item] = response.json()
    assert item["isOnSale"] is True
    assert item["saleShopName"] == "Steam"
    assert item["salePriceAmount"] == 12.0
    assert item["saleCut"] == 40


def test_list_library_items_is_not_on_sale_for_a_non_itad_platform(auth_client, db_session, seed_game, seed_platform):
    db_session.add(
        ItadPriceCache(game_id=seed_game.id, itad_game_id="itad-1", current_price_amount=14.99, current_cut=40)
    )
    db_session.commit()

    auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={"status": "wishlist", "format": "digital", "platformId": seed_platform.id},
    )

    response = auth_client.get(f"/api/games/{seed_game.id}/library")

    [item] = response.json()
    assert item["isOnSale"] is False
    assert item["salePriceAmount"] is None


def test_list_library_items_reflects_a_current_discount_for_an_eligible_digital_ps5_row(
    auth_client, db_session, seed_game, seed_platform
):
    # conftest's seed_platform is "Sony PlayStation 5" (slug "ps5").
    db_session.add(
        PlatPricesCache(
            game_id=seed_game.id,
            ppid="222",
            current_price_amount=19.99,
            current_price_currency="USD",
            current_shop_name="PlayStation Store",
            current_cut=50,
        )
    )
    db_session.commit()

    auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={
            "status": "wishlist",
            "format": "digital",
            "platformId": seed_platform.id,
            "trackForSales": True,
        },
    )

    response = auth_client.get(f"/api/games/{seed_game.id}/library")

    [item] = response.json()
    assert item["isOnSale"] is True
    assert item["salePriceAmount"] == 19.99
    assert item["saleShopName"] == "PlayStation Store"
    assert item["saleCut"] == 50


def test_update_library_item_404_for_missing_item(auth_client):
    response = auth_client.put("/api/library/999999", json={"status": "owned"})

    assert response.status_code == 404


def test_delete_library_item(auth_client, seed_game):
    created = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "wishlist"}).json()

    response = auth_client.delete(f"/api/library/{created['id']}")
    assert response.status_code == 204

    remaining = auth_client.get(f"/api/games/{seed_game.id}/library")
    assert remaining.json() == []


def test_delete_library_item_404_for_missing_item(auth_client):
    response = auth_client.delete("/api/library/999999")

    assert response.status_code == 404


def test_adding_library_item_does_not_create_game_progress(auth_client, db_session, seed_game):
    """Library items (ownership/wishlist) and game progress (play status) are
    deliberately separate concerns — adding a library item shouldn't silently create a
    progress row too."""
    auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "owned"})

    assert db_session.query(GameProgress).filter_by(game_id=seed_game.id).count() == 0


def test_add_library_item_defaults_copy_fields_to_none(auth_client, seed_game):
    body = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "owned"}).json()

    assert (body["purchasedFrom"], body["productCode"], body["location"]) == (None, None, None)


def test_add_library_item_with_copy_fields(auth_client, seed_game):
    response = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={
            "status": "owned",
            "format": "physical",
            "purchasedFrom": "Humble Bundle",
            "productCode": "BLES-01234",
            "location": "Shelf B",
        },
    )

    assert response.status_code == 201
    body = response.json()
    assert (body["purchasedFrom"], body["productCode"], body["location"]) == ("Humble Bundle", "BLES-01234", "Shelf B")


def test_copy_fields_are_trimmed_and_blank_is_stored_as_none(auth_client, db_session, seed_game):
    from app.models.library import LibraryItem

    created = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={"status": "owned", "purchasedFrom": "  GAME  ", "productCode": "   ", "location": ""},
    ).json()

    assert (created["purchasedFrom"], created["productCode"], created["location"]) == ("GAME", None, None)
    item = db_session.get(LibraryItem, created["id"])
    assert (item.purchased_from, item.product_code, item.location) == ("GAME", None, None)


def test_update_library_item_sets_and_clears_copy_fields(auth_client, seed_game):
    created = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={"status": "owned", "purchasedFrom": "eBay", "productCode": "SLES-50330", "location": "Box 3"},
    ).json()

    response = auth_client.put(f"/api/library/{created['id']}", json={"location": "Shelf A", "productCode": ""})

    assert response.status_code == 200
    body = response.json()
    # Only what was sent changes; a blank value clears the field.
    assert (body["purchasedFrom"], body["productCode"], body["location"]) == ("eBay", None, "Shelf A")


def test_copy_fields_are_kept_when_a_copy_flips_to_wishlist(auth_client, seed_game):
    created = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={"status": "owned", "purchasedFrom": "GOG", "location": "Shelf C"},
    ).json()

    body = auth_client.put(f"/api/library/{created['id']}", json={"status": "wishlist"}).json()

    assert (body["status"], body["purchasedFrom"], body["location"]) == ("wishlist", "GOG", "Shelf C")


def test_copy_fields_reject_values_longer_than_their_columns(auth_client, seed_game):
    url = f"/api/games/{seed_game.id}/library"

    assert auth_client.post(url, json={"status": "owned", "purchasedFrom": "x" * 101}).status_code == 422
    assert auth_client.post(url, json={"status": "owned", "productCode": "x" * 65}).status_code == 422
    assert auth_client.post(url, json={"status": "owned", "location": "x" * 256}).status_code == 422
    assert auth_client.post(url, json={"status": "owned", "location": "x" * 255}).status_code == 201
