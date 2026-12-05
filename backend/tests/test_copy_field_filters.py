"""The Purchased from and Location filters and GET /api/copy-values (issue #71)."""

from app.models.catalog import Collection, Franchise, Game, GameCategory
from app.models.library import LibraryItem, LibraryStatus


def _copy(game_id: int, platform_id: int, status=LibraryStatus.OWNED, **fields) -> LibraryItem:
    return LibraryItem(game_id=game_id, platform_id=platform_id, status=status, **fields)


def _names(response) -> set[str]:
    assert response.status_code == 200, response.text
    return {game["name"] for game in response.json()}


def _seed(db_session, seed_game, seed_platform):
    """Test Game: owned from Humble Bundle on Shelf B, and from GOG in Box 3.
    Other Game: owned from GOG on Shelf B. Wishlist Game: only a wishlist copy from eBay."""
    other = Game(igdb_id=7101, name="Other Game", category=GameCategory.MAIN_GAME)
    wishlisted = Game(igdb_id=7102, name="Wishlist Game", category=GameCategory.MAIN_GAME)
    db_session.add_all([other, wishlisted])
    db_session.commit()
    db_session.add_all(
        [
            _copy(seed_game.id, seed_platform.id, purchased_from="Humble Bundle", location="Shelf B"),
            _copy(seed_game.id, seed_platform.id, purchased_from="GOG", location="Box 3"),
            _copy(other.id, seed_platform.id, purchased_from="GOG", location="Shelf B"),
            _copy(wishlisted.id, seed_platform.id, LibraryStatus.WISHLIST, purchased_from="eBay", location="Attic"),
        ]
    )
    db_session.commit()


def test_purchased_from_filter_any_all_and_exclude(auth_client, db_session, seed_game, seed_platform):
    _seed(db_session, seed_game, seed_platform)

    assert _names(auth_client.get("/api/games", params={"purchasedFrom": "GOG"})) == {"Test Game", "Other Game"}
    both = [("purchasedFrom", "GOG"), ("purchasedFrom", "Humble Bundle")]
    assert _names(auth_client.get("/api/games", params=both)) == {"Test Game", "Other Game"}
    assert _names(auth_client.get("/api/games", params=[*both, ("purchasedFromMatchAll", "true")])) == {"Test Game"}
    excluded = auth_client.get("/api/games", params={"purchasedFrom": "Humble Bundle", "purchasedFromExclude": "true"})
    assert _names(excluded) == {"Other Game", "Wishlist Game"}


def test_location_filter_any_all_and_exclude(auth_client, db_session, seed_game, seed_platform):
    _seed(db_session, seed_game, seed_platform)

    assert _names(auth_client.get("/api/games", params={"location": "Shelf B"})) == {"Test Game", "Other Game"}
    both = [("location", "Shelf B"), ("location", "Box 3"), ("locationMatchAll", "true")]
    assert _names(auth_client.get("/api/games", params=both)) == {"Test Game"}
    excluded = auth_client.get("/api/games", params={"location": "Shelf B", "locationExclude": "true"})
    assert _names(excluded) == {"Wishlist Game"}


def test_copy_field_filters_ignore_wishlist_copies(auth_client, db_session, seed_game, seed_platform):
    _seed(db_session, seed_game, seed_platform)

    assert _names(auth_client.get("/api/games", params={"purchasedFrom": "eBay"})) == set()
    assert _names(auth_client.get("/api/games", params={"location": "Attic"})) == set()


def test_copy_field_filters_combine_with_each_other(auth_client, db_session, seed_game, seed_platform):
    _seed(db_session, seed_game, seed_platform)

    params = {"purchasedFrom": "GOG", "location": "Box 3"}
    assert _names(auth_client.get("/api/games", params=params)) == {"Test Game"}


def test_copy_field_filters_reach_every_list_that_takes_game_filters(auth_client, db_session, seed_game, seed_platform):
    # Each of these unpacks the same GameFilterParams into its own repository call, so a filter
    # missing from one of them would be a 500 rather than a quietly ignored filter.
    db_session.add_all(
        [
            Collection(igdb_id=7103, name="Copy Collection", slug="copy-collection"),
            Franchise(igdb_id=7104, name="Copy Series", slug="copy-series"),
        ]
    )
    db_session.commit()
    params = {"purchasedFrom": "GOG", "location": "Shelf B", "purchasedFromMatchAll": "true", "locationExclude": "true"}

    for url in (
        "/api/collections/copy-collection/addons",
        "/api/franchises/copy-series/addons",
        "/api/insights/missing-addons",
        f"/api/platforms/{seed_platform.id}/addons",
        "/api/games/shelf",
    ):
        response = auth_client.get(url, params=params)
        assert response.status_code in (200, 404), (url, response.status_code, response.text)
        assert response.status_code != 500


def test_copy_values_lists_owned_values_sorted_and_distinct(auth_client, db_session, seed_game, seed_platform):
    _seed(db_session, seed_game, seed_platform)
    db_session.add(_copy(seed_game.id, seed_platform.id))
    db_session.commit()

    response = auth_client.get("/api/copy-values")

    assert response.status_code == 200
    assert response.json() == {
        "purchasedFrom": ["GOG", "Humble Bundle"],
        "locations": ["Box 3", "Shelf B"],
        "whereaboutsTo": [],
    }


def test_copy_values_requires_auth(client):
    assert client.get("/api/copy-values").status_code == 401
