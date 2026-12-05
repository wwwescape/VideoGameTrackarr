"""A physical copy's condition: set on a copy, and the Condition filter."""

from app.models.catalog import Game, GameCategory
from app.models.library import CopyCondition, LibraryItem, LibraryStatus, MediaFormat


def _copy(game_id: int, platform_id: int, fmt=MediaFormat.PHYSICAL, **fields) -> LibraryItem:
    return LibraryItem(game_id=game_id, platform_id=platform_id, status=LibraryStatus.OWNED, format=fmt, **fields)


def _names(response) -> set[str]:
    assert response.status_code == 200, response.text
    return {game["name"] for game in response.json()}


def _seed(db_session, seed_game, seed_platform):
    """Test Game: a Sealed and a Good physical copy. Other Game: a Good physical copy.
    Digital Game: a digital copy that still carries a condition, which never counts.
    Unset Game: a physical copy with no condition."""
    other = Game(igdb_id=7201, name="Other Game", category=GameCategory.MAIN_GAME)
    digital = Game(igdb_id=7202, name="Digital Game", category=GameCategory.MAIN_GAME)
    unset = Game(igdb_id=7203, name="Unset Game", category=GameCategory.MAIN_GAME)
    db_session.add_all([other, digital, unset])
    db_session.commit()
    db_session.add_all(
        [
            _copy(seed_game.id, seed_platform.id, condition=CopyCondition.SEALED),
            _copy(seed_game.id, seed_platform.id, condition=CopyCondition.GOOD),
            _copy(other.id, seed_platform.id, condition=CopyCondition.GOOD),
            _copy(digital.id, seed_platform.id, MediaFormat.DIGITAL, condition=CopyCondition.SEALED),
            _copy(unset.id, seed_platform.id),
        ]
    )
    db_session.commit()


def test_condition_filter_any_all_and_exclude(auth_client, db_session, seed_game, seed_platform):
    _seed(db_session, seed_game, seed_platform)

    assert _names(auth_client.get("/api/games", params={"condition": "sealed"})) == {"Test Game"}
    both = [("condition", "sealed"), ("condition", "good")]
    assert _names(auth_client.get("/api/games", params=both)) == {"Test Game", "Other Game"}
    assert _names(auth_client.get("/api/games", params=[*both, ("conditionMatchAll", "true")])) == {"Test Game"}
    excluded = auth_client.get("/api/games", params={"condition": "good", "conditionExclude": "true"})
    assert _names(excluded) == {"Digital Game", "Unset Game"}


def test_add_update_and_clear_a_copys_condition(auth_client, seed_game):
    created = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={"status": "owned", "format": "physical", "condition": "like_new"},
    )
    assert created.status_code == 201
    assert created.json()["condition"] == "like_new"

    item_id = created.json()["id"]
    updated = auth_client.put(f"/api/library/{item_id}", json={"condition": "damaged"})
    assert updated.json()["condition"] == "damaged"
    cleared = auth_client.put(f"/api/library/{item_id}", json={"condition": None})
    assert cleared.json()["condition"] is None


def test_a_copy_has_no_condition_by_default_and_rejects_unknown_ones(auth_client, seed_game):
    created = auth_client.post(f"/api/games/{seed_game.id}/library", json={"status": "owned"})
    assert created.json()["condition"] is None

    rejected = auth_client.post(
        f"/api/games/{seed_game.id}/library",
        json={"status": "owned", "format": "physical", "condition": "battered"},
    )
    assert rejected.status_code == 422
