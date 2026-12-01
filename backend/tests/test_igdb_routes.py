import io

import httpx
import respx
from PIL import Image

from app.models.catalog import Game, GameCategory
from app.models.epic import EpicLibraryEntry
from app.models.library import GameProgress, GameTag, LibraryItem, LibraryStatus, Note, Tag
from app.services import upload_service
from app.services.igdb_client import IGDB_API_BASE, IGDB_TOKEN_URL

TOKEN_RESPONSE = httpx.Response(200, json={"access_token": "test-token", "expires_in": 3600})


def test_igdb_search_requires_auth(client):
    response = client.get("/api/igdb/search", params={"query": "zelda"})

    assert response.status_code == 401


@respx.mock
def test_igdb_search_returns_mapped_results(auth_client, igdb_client):
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/games").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "id": 1942,
                    "name": "Old School Game",
                    "slug": "old-school-game",
                    "cover": 500,
                    "game_type": 9,  # remaster
                }
            ],
        )
    )
    respx.post(f"{IGDB_API_BASE}/covers").mock(
        return_value=httpx.Response(200, json=[{"id": 500, "url": "//images.igdb.com/t_thumb/x.jpg"}])
    )

    response = auth_client.get("/api/igdb/search", params={"query": "old school"})

    assert response.status_code == 200
    [result] = response.json()
    assert result["igdbId"] == 1942
    assert result["name"] == "Old School Game"
    assert result["coverUrl"] == "https://images.igdb.com/t_720p/x.jpg"
    assert result["category"] == "remaster"


@respx.mock
def test_igdb_search_by_id_syntax_returns_single_match(auth_client, igdb_client):
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    games_route = respx.post(f"{IGDB_API_BASE}/games").mock(
        return_value=httpx.Response(
            200,
            json=[{"id": 3542, "name": "Monster Truck Madness 2", "slug": "monster-truck-madness-2", "category": 0}],
        )
    )

    response = auth_client.get("/api/igdb/search", params={"query": "igdb:3542"})

    assert response.status_code == 200
    [result] = response.json()
    assert result["igdbId"] == 3542
    assert result["name"] == "Monster Truck Madness 2"
    # Confirms it took the id-lookup path (where id = (...)), not a name search.
    assert "where id = (3542)" in games_route.calls.last.request.content.decode()


@respx.mock
def test_igdb_search_by_id_syntax_returns_empty_for_unknown_id(auth_client, igdb_client):
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/games").mock(return_value=httpx.Response(200, json=[]))

    response = auth_client.get("/api/igdb/search", params={"query": "igdb:999999999"})

    assert response.status_code == 200
    assert response.json() == []


@respx.mock
def test_igdb_search_treats_non_id_query_as_name_search(auth_client, igdb_client):
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    games_route = respx.post(f"{IGDB_API_BASE}/games").mock(
        return_value=httpx.Response(200, json=[{"id": 1, "name": "igdb:nonsense", "category": 0}])
    )

    response = auth_client.get("/api/igdb/search", params={"query": "igdb:nonsense"})

    assert response.status_code == 200
    assert 'search "igdb:nonsense"' in games_route.calls.last.request.content.decode()


@respx.mock
def test_igdb_search_default_scope_queries_browsable_game_types(auth_client, igdb_client):
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    games_route = respx.post(f"{IGDB_API_BASE}/games").mock(return_value=httpx.Response(200, json=[]))

    response = auth_client.get("/api/igdb/search", params={"query": "zelda"})

    assert response.status_code == 200
    body = games_route.calls.last.request.content.decode()
    assert "game_type = (0,3,4,8,9,10,11) | game_type = null" in body


@respx.mock
def test_igdb_search_addon_scope_queries_hierarchical_game_types(auth_client, igdb_client):
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    games_route = respx.post(f"{IGDB_API_BASE}/games").mock(return_value=httpx.Response(200, json=[]))

    response = auth_client.get("/api/igdb/search", params={"query": "season pass", "categoryScope": "addon"})

    assert response.status_code == 200
    body = games_route.calls.last.request.content.decode()
    assert "game_type = (1,2,13)" in body
    assert "game_type = null" not in body


@respx.mock
def test_igdb_search_includes_parent_game_when_present(auth_client, igdb_client):
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "id": 9001,
                    "name": "Real DLC Name",
                    "game_type": 1,
                    "parent_game": {"id": 9000, "name": "Real Parent Game"},
                }
            ],
        )
    )

    response = auth_client.get("/api/igdb/search", params={"query": "igdb:9001"})

    assert response.status_code == 200
    [result] = response.json()
    assert result["parentGame"] == {"igdbId": 9000, "name": "Real Parent Game"}


@respx.mock
def test_igdb_search_parent_game_is_null_when_absent(auth_client, igdb_client):
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        return_value=httpx.Response(200, json=[{"id": 1942, "name": "Old School Game", "game_type": 9}])
    )

    response = auth_client.get("/api/igdb/search", params={"query": "igdb:1942"})

    assert response.status_code == 200
    [result] = response.json()
    assert result["parentGame"] is None


@respx.mock
def test_import_game_creates_game_and_addons(auth_client, db_session, igdb_client):
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(200, json=[{"id": 1942, "name": "Main Game", "slug": "main-game", "category": 0}]),
            httpx.Response(
                200,
                json=[
                    {"id": 1943, "name": "Main Game Season Pass", "category": 1},
                ],
            ),
        ]
    )

    response = auth_client.post("/api/games", json={"igdbId": 1942})

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Main Game"
    assert body["category"] == "main_game"

    addon = db_session.query(Game).filter_by(igdb_id=1943).one()
    assert addon.category.value == "dlc_addon"
    assert addon.parent_game_id == body["id"]
    # A real user-initiated import (not the Collection/Series "what's missing" resync) must
    # never be flagged auto_discovered — regression guard for game_service.import_game_from_igdb's
    # default.
    assert body["autoDiscovered"] is False
    assert addon.auto_discovered is False


@respx.mock
def test_import_game_claims_a_missing_game(auth_client, db_session, igdb_client):
    """Adding a game that's already here as a Missing game (a Collection/Series discovery)
    claims it, so it shows on the Games list."""
    db_session.add(
        Game(igdb_id=1960, name="Found Game", slug="found-game", category=GameCategory.MAIN_GAME, auto_discovered=True)
    )
    db_session.commit()
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(200, json=[{"id": 1960, "name": "Found Game", "slug": "found-game", "category": 0}]),
            httpx.Response(200, json=[]),
        ]
    )

    response = auth_client.post("/api/games", json={"igdbId": 1960})

    assert response.status_code == 201
    assert response.json()["autoDiscovered"] is False
    assert [g["name"] for g in auth_client.get("/api/games").json()] == ["Found Game"]


@respx.mock
def test_import_game_stores_igdb_member_and_critic_ratings(auth_client, db_session, igdb_client):
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(
                200,
                json=[
                    {
                        "id": 1950,
                        "name": "Age of Empires II: Definitive Edition",
                        "category": 0,
                        "rating": 88.61,
                        "rating_count": 193,
                        "aggregated_rating": 77.67,
                        "aggregated_rating_count": 3,
                        "total_rating": 83.14,
                    }
                ],
            ),
            httpx.Response(200, json=[]),
        ]
    )

    response = auth_client.post("/api/games", json={"igdbId": 1950})

    assert response.status_code == 201
    body = response.json()
    assert (body["igdbRating"], body["igdbRatingCount"]) == (88.61, 193)
    assert (body["igdbCriticRating"], body["igdbCriticRatingCount"]) == (77.67, 3)
    # IGDB's ratings are separate from yours, which starts unrated.
    assert body["rating"] is None


@respx.mock
def test_import_game_cascade_discovered_standalone_expansion_is_display_only(auth_client, db_session, igdb_client):
    # get_addons_by_parent_igdb_id now filters to hierarchical game_types server-side, so
    # IGDB shouldn't actually return a standalone expansion here in practice — but this
    # exercises _upsert_from_igdb_payload's own safety net regardless: *if* something
    # non-hierarchical ever did come back from that endpoint, it must still end up
    # display-only, not structurally hidden, exactly like one found via direct import (see
    # the two tests below). This is what regressed Miles Morales: the cascade loop used to
    # force every discovered child's parent_game_id unconditionally.
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(200, json=[{"id": 1944, "name": "Main Game 2", "slug": "main-game-2", "category": 0}]),
            httpx.Response(
                200,
                json=[
                    {"id": 1945, "name": "Main Game 2: Standalone Spinoff", "game_type": 4},
                ],
            ),
        ]
    )

    response = auth_client.post("/api/games", json={"igdbId": 1944})

    assert response.status_code == 201
    body = response.json()

    addon = db_session.query(Game).filter_by(igdb_id=1945).one()
    assert addon.category.value == "standalone_expansion"
    assert addon.parent_game_id is None
    assert addon.display_parent_game_id == body["id"]

    games_list = auth_client.get("/api/games").json()
    assert addon.id in [g["id"] for g in games_list]


@respx.mock
def test_import_game_links_hierarchical_addon_to_parent_already_in_library(
    auth_client, db_session, igdb_client, seed_game
):
    # seed_game's igdb_id stands in for an already-imported "original" game. DLC/expansion/
    # pack are hierarchical (they extend an existing copy), so the addon being imported now
    # should set the *structural* parent_game_id via IGDB's parent_game backlink.
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(
                200,
                json=[
                    {
                        "id": 5001,
                        "name": "Some Expansion",
                        "game_type": 2,  # expansion
                        "parent_game": {"id": seed_game.igdb_id, "name": seed_game.name, "url": "https://igdb.com/x"},
                    }
                ],
            ),
            httpx.Response(200, json=[]),  # no addons
        ]
    )

    response = auth_client.post("/api/games", json={"igdbId": 5001})

    assert response.status_code == 201
    body = response.json()
    assert body["parentGameId"] == seed_game.id
    assert body["parentGameName"] == seed_game.name
    assert body["displayParentGameId"] is None
    assert body["externalParentName"] is None
    assert body["externalParentIgdbUrl"] is None


@respx.mock
def test_import_game_links_non_hierarchical_addon_as_display_only(auth_client, db_session, igdb_client, seed_game):
    # A standalone expansion (Miles Morales' real category) is independently owned/played —
    # it must NOT get the structural parent_game_id (that would hide it from the main games
    # list, see list_top_level_games), just a display-only link to the local parent.
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(
                200,
                json=[
                    {
                        "id": 5003,
                        "name": "Some Standalone Expansion",
                        "game_type": 4,  # standalone_expansion
                        "parent_game": {"id": seed_game.igdb_id, "name": seed_game.name, "url": "https://igdb.com/x"},
                    }
                ],
            ),
            httpx.Response(200, json=[]),  # no addons
        ]
    )

    response = auth_client.post("/api/games", json={"igdbId": 5003})

    assert response.status_code == 201
    body = response.json()
    assert body["parentGameId"] is None
    assert body["displayParentGameId"] == seed_game.id
    assert body["displayParentGameName"] == seed_game.name
    assert body["externalParentName"] is None
    assert body["externalParentIgdbUrl"] is None

    # The whole point of display_parent_game_id over parent_game_id: this still shows up in
    # the main games list rather than only being reachable via the parent's Addons tab.
    games_list = auth_client.get("/api/games").json()
    assert body["id"] in [g["id"] for g in games_list]


@respx.mock
def test_import_game_caches_external_parent_when_not_in_library(auth_client, db_session, igdb_client):
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(
                200,
                json=[
                    {
                        "id": 5002,
                        "name": "Age of Empires: Definitive Edition",
                        "game_type": 9,
                        "parent_game": {
                            "id": 289,
                            "name": "Age of Empires",
                            "url": "https://www.igdb.com/games/age-of-empires",
                        },
                    }
                ],
            ),
            httpx.Response(200, json=[]),  # no addons
        ]
    )

    response = auth_client.post("/api/games", json={"igdbId": 5002})

    assert response.status_code == 201
    body = response.json()
    assert body["parentGameId"] is None
    assert body["displayParentGameId"] is None
    assert body["externalParentName"] == "Age of Empires"
    assert body["externalParentIgdbUrl"] == "https://www.igdb.com/games/age-of-empires"


def test_import_game_returns_503_when_igdb_not_configured(auth_client, igdb_client):
    igdb_client._client_id = None
    igdb_client._client_secret = None

    response = auth_client.post("/api/games", json={"igdbId": 1942})

    assert response.status_code == 503


@respx.mock
def test_resync_game_updates_existing_record(auth_client, db_session, seed_game, igdb_client):
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(
                200,
                json=[{"id": seed_game.igdb_id, "name": "Test Game (Updated)", "category": 0}],
            ),
            httpx.Response(200, json=[]),  # no addons
        ]
    )

    response = auth_client.post(f"/api/games/{seed_game.id}/resync")

    assert response.status_code == 200
    assert response.json()["name"] == "Test Game (Updated)"
    assert response.json()["id"] == seed_game.id


def test_resync_game_404_for_missing_game(auth_client, igdb_client):
    response = auth_client.post("/api/games/999999/resync")

    assert response.status_code == 404


@respx.mock
def test_resync_game_does_not_flip_auto_discovered_flag(auth_client, db_session, seed_game, igdb_client):
    """A real Resync (only reachable once a game is claimed, since discovered games show
    Add Game instead — see GameActionButtons.tsx) must never itself flip auto_discovered
    back on, even though it goes through the same import_game_from_igdb/upsert_game_from_igdb
    call chain the resync job uses — game_repository.upsert_game_from_igdb only applies the
    flag on a genuine insert, never on this update path."""
    seed_game.auto_discovered = True
    db_session.commit()
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(200, json=[{"id": seed_game.igdb_id, "name": "Test Game (Updated)", "category": 0}]),
            httpx.Response(200, json=[]),  # no addons
        ]
    )

    response = auth_client.post(f"/api/games/{seed_game.id}/resync")

    assert response.status_code == 200
    assert response.json()["autoDiscovered"] is True


def test_claim_discovered_game_clears_flag_and_is_idempotent(auth_client, db_session, seed_game):
    seed_game.auto_discovered = True
    db_session.commit()

    first_response = auth_client.post(f"/api/games/{seed_game.id}/claim")
    second_response = auth_client.post(f"/api/games/{seed_game.id}/claim")

    assert first_response.status_code == 200
    assert first_response.json()["autoDiscovered"] is False
    assert second_response.status_code == 200
    assert second_response.json()["autoDiscovered"] is False


def test_claim_discovered_game_404_for_missing_game(auth_client):
    response = auth_client.post("/api/games/999999/claim")

    assert response.status_code == 404


@respx.mock
def test_link_game_to_igdb_resyncs_in_place(auth_client, db_session, igdb_client):
    manual_game = Game(name="My Homebrew Game", category=None)
    db_session.add(manual_game)
    db_session.commit()

    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(200, json=[{"id": 4242, "name": "Real Game Name", "category": 0}]),
            httpx.Response(200, json=[]),  # no addons
        ]
    )

    response = auth_client.post(f"/api/games/{manual_game.id}/link-igdb", json={"igdbId": 4242})

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == manual_game.id
    assert body["igdbId"] == 4242
    assert body["name"] == "Real Game Name"
    # Remembered (never shown as custom): it's what offers Change IGDB link and Unlink.
    assert body["linkedFromCustom"] is True


def test_a_game_added_from_search_is_not_linked_from_custom(auth_client, seed_game):
    assert auth_client.get(f"/api/games/{seed_game.slug}").json()["linkedFromCustom"] is False


def _linked_from_custom(db_session, seed_platform, igdb_id=4242):
    """A game added by hand and linked to IGDB game `igdb_id`, with one addon that came in
    from that link (owned, with a note) — for the Change IGDB link / Unlink tests."""
    game = Game(
        igdb_id=igdb_id,
        name="Wrong Game",
        category=GameCategory.MAIN_GAME,
        igdb_url="https://www.igdb.com/games/wrong-game",
        igdb_rating=70.0,
        igdb_rating_count=10,
        linked_from_custom=True,
        user_rating=8,
    )
    db_session.add(game)
    db_session.flush()
    addon = Game(igdb_id=igdb_id + 1, name="Wrong Game DLC", category=GameCategory.DLC_ADDON, parent_game_id=game.id)
    db_session.add(addon)
    db_session.flush()
    db_session.add(LibraryItem(game_id=game.id, platform_id=seed_platform.id, status=LibraryStatus.OWNED))
    db_session.add(LibraryItem(game_id=addon.id, platform_id=seed_platform.id, status=LibraryStatus.OWNED))
    db_session.add(Note(game_id=addon.id, body="DLC note"))
    db_session.commit()
    return game, addon


@respx.mock
def test_change_igdb_link_relinks_in_place_and_removes_the_old_addons(
    auth_client, db_session, igdb_client, seed_platform
):
    game, _addon = _linked_from_custom(db_session, seed_platform)
    game_id = game.id
    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(200, json=[{"id": 4343, "name": "Right Game", "category": 0}]),
            httpx.Response(200, json=[{"id": 4344, "name": "Right Game DLC", "category": 1}]),
        ]
    )

    response = auth_client.post(f"/api/games/{game_id}/link-igdb", json={"igdbId": 4343})

    assert response.status_code == 200
    body = response.json()
    assert (body["id"], body["igdbId"], body["name"]) == (game_id, 4343, "Right Game")
    assert body["linkedFromCustom"] is True
    assert body["rating"] == 8
    db_session.expire_all()
    # Every addon from the old link is gone, with its copies and notes (the user's choice).
    # Checked by IGDB id: SQLite can hand the freed row id to the new link's addon.
    assert db_session.query(Game).filter_by(igdb_id=4243).count() == 0
    assert db_session.query(Note).filter_by(body="DLC note").count() == 0
    [new_addon] = db_session.query(Game).filter_by(parent_game_id=game_id).all()
    assert new_addon.name == "Right Game DLC"
    assert db_session.query(LibraryItem).filter_by(game_id=new_addon.id).count() == 0
    # The game's own copy stays.
    assert db_session.query(LibraryItem).filter_by(game_id=game_id).count() == 1


def test_change_igdb_link_to_a_game_already_in_the_library_removes_nothing(
    auth_client, db_session, igdb_client, seed_game, seed_platform
):
    game, addon = _linked_from_custom(db_session, seed_platform)
    addon_id = addon.id

    response = auth_client.post(f"/api/games/{game.id}/link-igdb", json={"igdbId": seed_game.igdb_id})

    # The dialog then offers to merge into it; nothing is removed by this refusal.
    assert response.status_code == 409
    db_session.expire_all()
    assert db_session.get(Game, addon_id) is not None
    assert db_session.get(Game, game.id).igdb_id == 4242


def test_change_igdb_link_by_merging_into_a_game_already_in_the_library(
    auth_client, db_session, igdb_client, seed_game, seed_platform
):
    game, addon = _linked_from_custom(db_session, seed_platform)
    game_id, addon_id = game.id, addon.id

    response = auth_client.post(f"/api/games/{game_id}/merge-into-igdb", json={"igdbId": seed_game.igdb_id})

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == seed_game.id
    # The game that was already in the library keeps its own (search-added) flag.
    assert body["linkedFromCustom"] is False
    db_session.expire_all()
    assert db_session.get(Game, game_id) is None
    assert db_session.get(Game, addon_id) is None
    assert db_session.query(LibraryItem).filter_by(game_id=seed_game.id).count() == 1


def test_change_igdb_link_is_refused_for_a_game_added_from_search(auth_client, igdb_client, seed_game):
    for path in ("link-igdb", "merge-into-igdb", "link-igdb-via-parent"):
        response = auth_client.post(f"/api/games/{seed_game.id}/{path}", json={"igdbId": 5555})
        assert response.status_code == 409, path


def test_unlink_from_igdb_makes_it_custom_again_and_removes_the_old_addons(
    auth_client, db_session, seed_platform
):
    game, addon = _linked_from_custom(db_session, seed_platform)
    game_id, addon_id = game.id, addon.id

    response = auth_client.post(f"/api/games/{game_id}/unlink-igdb")

    assert response.status_code == 200
    body = response.json()
    assert body["igdbId"] is None
    assert body["igdbUrl"] is None
    assert body["igdbRating"] is None
    assert body["linkedFromCustom"] is False
    # Everything else it had stays as the custom game's own, along with your data.
    assert body["name"] == "Wrong Game"
    assert body["rating"] == 8
    assert body["owned"] is True
    db_session.expire_all()
    assert db_session.get(Game, addon_id) is None
    assert db_session.query(Note).filter_by(game_id=addon_id).count() == 0


def test_unlink_from_igdb_is_refused_unless_linked_from_custom(auth_client, db_session, seed_game):
    custom = Game(name="Still Custom", category=None)
    db_session.add(custom)
    db_session.commit()

    assert auth_client.post(f"/api/games/{seed_game.id}/unlink-igdb").status_code == 409
    assert auth_client.post(f"/api/games/{custom.id}/unlink-igdb").status_code == 409
    assert auth_client.post("/api/games/999999/unlink-igdb").status_code == 404


@respx.mock
def test_link_game_to_igdb_deletes_uploaded_cover(auth_client, db_session, igdb_client):
    image_bytes = io.BytesIO()
    Image.new("RGB", (10, 10), color="blue").save(image_bytes, format="PNG")
    uploaded_url = upload_service.save_cover_image(image_bytes.getvalue())
    uploaded_path = upload_service.COVERS_DIR / uploaded_url.removeprefix("/uploads/covers/")
    assert uploaded_path.is_file()

    manual_game = Game(name="My Homebrew Game", category=None, cover_url=uploaded_url)
    db_session.add(manual_game)
    db_session.commit()

    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(
                200, json=[{"id": 8001, "name": "Real Game", "category": 0, "cover_url": "https://igdb.example/x.jpg"}]
            ),
            httpx.Response(200, json=[]),  # no addons
        ]
    )

    response = auth_client.post(f"/api/games/{manual_game.id}/link-igdb", json={"igdbId": 8001})

    assert response.status_code == 200
    assert response.json()["coverUrl"] == "https://igdb.example/x.jpg"
    assert not uploaded_path.exists()


def test_link_game_to_igdb_404_for_missing_game(auth_client, igdb_client):
    response = auth_client.post("/api/games/999999/link-igdb", json={"igdbId": 1})

    assert response.status_code == 404


def test_link_game_to_igdb_conflict_when_already_linked(auth_client, igdb_client, seed_game):
    response = auth_client.post(f"/api/games/{seed_game.id}/link-igdb", json={"igdbId": 5555})

    assert response.status_code == 409


def test_link_game_to_igdb_conflict_when_igdb_id_already_used(auth_client, db_session, igdb_client, seed_game):
    manual_game = Game(name="My Homebrew Game", category=None)
    db_session.add(manual_game)
    db_session.commit()

    response = auth_client.post(f"/api/games/{manual_game.id}/link-igdb", json={"igdbId": seed_game.igdb_id})

    assert response.status_code == 409


@respx.mock
def test_link_game_to_igdb_preserves_existing_parent(auth_client, db_session, igdb_client, seed_game):
    manual_addon = Game(name="Homebrew DLC", category=None, parent_game_id=seed_game.id)
    db_session.add(manual_addon)
    db_session.commit()

    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            httpx.Response(200, json=[{"id": 7777, "name": "Real DLC Name", "category": 1}]),
            httpx.Response(200, json=[]),  # no addons
        ]
    )

    response = auth_client.post(f"/api/games/{manual_addon.id}/link-igdb", json={"igdbId": 7777})

    assert response.status_code == 200
    body = response.json()
    assert body["parentGameId"] == seed_game.id


@respx.mock
def test_link_via_parent_imports_parent_and_merges_original(auth_client, db_session, igdb_client, seed_platform):
    manual_addon = Game(name="Homebrew DLC Placeholder", category=GameCategory.DLC_ADDON)
    db_session.add(manual_addon)
    db_session.commit()
    db_session.add(LibraryItem(game_id=manual_addon.id, platform_id=seed_platform.id, status=LibraryStatus.OWNED))
    db_session.add(Note(game_id=manual_addon.id, body="My placeholder notes"))
    db_session.commit()

    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        side_effect=[
            # 1. get_games_by_ids([9001]) — resolve the addon's parent before importing it.
            httpx.Response(
                200,
                json=[
                    {
                        "id": 9001,
                        "name": "Real DLC Name",
                        "game_type": 1,
                        "parent_game": {"id": 9000, "name": "Real Parent Game"},
                    }
                ],
            ),
            # 2. import_game_from_igdb(9000) -> get_games_by_ids([9000])
            httpx.Response(200, json=[{"id": 9000, "name": "Real Parent Game", "game_type": 0}]),
            # 3. import_game_from_igdb(9000) -> get_addons_by_parent_igdb_id(9000)
            httpx.Response(200, json=[{"id": 9001, "name": "Real DLC Name", "game_type": 1}]),
        ]
    )

    response = auth_client.post(f"/api/games/{manual_addon.id}/link-igdb-via-parent", json={"igdbId": 9001})

    assert response.status_code == 200
    body = response.json()
    assert body["igdbId"] == 9001
    assert body["id"] != manual_addon.id
    assert body["parentGameId"] is not None

    assert db_session.get(Game, manual_addon.id) is None
    assert db_session.query(LibraryItem).filter_by(game_id=body["id"]).one().status == LibraryStatus.OWNED
    assert db_session.query(Note).filter_by(game_id=body["id"]).one().body == "My placeholder notes"


def test_link_via_parent_404_for_missing_game(auth_client, igdb_client):
    response = auth_client.post("/api/games/999999/link-igdb-via-parent", json={"igdbId": 1})

    assert response.status_code == 404


def test_link_via_parent_conflict_when_already_linked(auth_client, igdb_client, seed_game):
    response = auth_client.post(f"/api/games/{seed_game.id}/link-igdb-via-parent", json={"igdbId": 5555})

    assert response.status_code == 409


@respx.mock
def test_link_via_parent_conflict_when_addon_has_no_parent(auth_client, db_session, igdb_client):
    manual_addon = Game(name="Homebrew DLC Placeholder", category=GameCategory.DLC_ADDON)
    db_session.add(manual_addon)
    db_session.commit()

    respx.post(IGDB_TOKEN_URL).mock(return_value=TOKEN_RESPONSE)
    respx.post(f"{IGDB_API_BASE}/game_time_to_beats").mock(return_value=httpx.Response(200, json=[]))
    respx.post(f"{IGDB_API_BASE}/games").mock(
        return_value=httpx.Response(200, json=[{"id": 9001, "name": "Real DLC Name", "game_type": 1}])
    )

    response = auth_client.post(f"/api/games/{manual_addon.id}/link-igdb-via-parent", json={"igdbId": 9001})

    assert response.status_code == 409


def test_merge_into_igdb_moves_user_data_and_deletes_source(auth_client, db_session, seed_game, seed_platform):
    manual_game = Game(name="F1 25: 2026 Season Pack (custom)", category=None)
    db_session.add(manual_game)
    db_session.commit()
    db_session.add(LibraryItem(game_id=manual_game.id, platform_id=seed_platform.id, status=LibraryStatus.OWNED))
    db_session.add(Note(game_id=manual_game.id, body="My placeholder notes"))
    db_session.commit()

    response = auth_client.post(f"/api/games/{manual_game.id}/merge-into-igdb", json={"igdbId": seed_game.igdb_id})

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == seed_game.id

    assert db_session.get(Game, manual_game.id) is None
    assert db_session.query(LibraryItem).filter_by(game_id=seed_game.id).one().status == LibraryStatus.OWNED
    assert db_session.query(Note).filter_by(game_id=seed_game.id).one().body == "My placeholder notes"


def test_merge_into_igdb_carries_your_rating_unless_the_target_has_one(auth_client, db_session, seed_game):
    rated = Game(name="Rated Custom", category=None, user_rating=7)
    db_session.add(rated)
    db_session.commit()

    auth_client.post(f"/api/games/{rated.id}/merge-into-igdb", json={"igdbId": seed_game.igdb_id})
    db_session.refresh(seed_game)
    assert seed_game.user_rating == 7

    another = Game(name="Another Custom", category=None, user_rating=3)
    db_session.add(another)
    db_session.commit()

    auth_client.post(f"/api/games/{another.id}/merge-into-igdb", json={"igdbId": seed_game.igdb_id})
    db_session.refresh(seed_game)
    assert seed_game.user_rating == 7


def test_merge_into_igdb_moves_every_epic_entry_to_the_target(auth_client, db_session, seed_game):
    # Dual listings: the source's Android entry and the target's PC entry are
    # two entries for one game after the merge — neither is dropped.
    manual_game = Game(name="112 Operator (custom)", category=None)
    db_session.add(manual_game)
    db_session.commit()
    db_session.add_all(
        [
            EpicLibraryEntry(
                epic_catalog_item_id="item-pc",
                epic_namespace="ns",
                epic_name="112 Operator",
                game_id=seed_game.id,
            ),
            EpicLibraryEntry(
                epic_catalog_item_id="item-android",
                epic_namespace="ns",
                epic_name="112 Operator",
                game_id=manual_game.id,
            ),
        ]
    )
    db_session.commit()

    response = auth_client.post(f"/api/games/{manual_game.id}/merge-into-igdb", json={"igdbId": seed_game.igdb_id})

    assert response.status_code == 200
    entries = {entry.epic_catalog_item_id: entry.game_id for entry in db_session.query(EpicLibraryEntry).all()}
    assert entries == {"item-pc": seed_game.id, "item-android": seed_game.id}


def test_merge_into_igdb_dedupes_a_tag_shared_by_both_entries(auth_client, db_session, seed_game):
    manual_game = Game(name="Custom Duplicate", category=None)
    db_session.add(manual_game)
    db_session.commit()
    shared_tag = Tag(name="Speedrun")
    other_tag = Tag(name="Backlog")
    db_session.add_all([shared_tag, other_tag])
    db_session.commit()
    db_session.add(GameTag(game_id=seed_game.id, tag_id=shared_tag.id))
    db_session.add(GameTag(game_id=manual_game.id, tag_id=shared_tag.id))
    db_session.add(GameTag(game_id=manual_game.id, tag_id=other_tag.id))
    db_session.commit()

    response = auth_client.post(f"/api/games/{manual_game.id}/merge-into-igdb", json={"igdbId": seed_game.igdb_id})

    assert response.status_code == 200
    target_tag_ids = {row.tag_id for row in db_session.query(GameTag).filter_by(game_id=seed_game.id).all()}
    assert target_tag_ids == {shared_tag.id, other_tag.id}


def test_merge_into_igdb_conflict_when_both_entries_have_progress(auth_client, db_session, seed_game, seed_platform):
    manual_game = Game(name="Custom Duplicate", category=None)
    db_session.add(manual_game)
    db_session.commit()
    db_session.add(GameProgress(game_id=seed_game.id, platform_id=seed_platform.id, playtime_minutes=80))
    db_session.add(GameProgress(game_id=manual_game.id, platform_id=seed_platform.id, playtime_minutes=90))
    db_session.commit()

    response = auth_client.post(f"/api/games/{manual_game.id}/merge-into-igdb", json={"igdbId": seed_game.igdb_id})

    assert response.status_code == 409
    # Refused before touching anything — both rows still exist, untouched.
    assert db_session.get(Game, manual_game.id) is not None
    assert db_session.query(GameProgress).filter_by(game_id=seed_game.id).one().playtime_minutes == 80


def test_merge_into_igdb_404_when_igdb_id_not_in_library(auth_client, db_session):
    manual_game = Game(name="Custom Duplicate", category=None)
    db_session.add(manual_game)
    db_session.commit()

    response = auth_client.post(f"/api/games/{manual_game.id}/merge-into-igdb", json={"igdbId": 999999})

    assert response.status_code == 404


def test_merge_into_igdb_conflict_when_source_already_linked(auth_client, seed_game):
    response = auth_client.post(f"/api/games/{seed_game.id}/merge-into-igdb", json={"igdbId": 5555})

    assert response.status_code == 409


def test_merge_into_igdb_404_for_missing_game(auth_client):
    response = auth_client.post("/api/games/999999/merge-into-igdb", json={"igdbId": 1})

    assert response.status_code == 404


def test_merge_into_igdb_discards_source_cover_image(auth_client, db_session, seed_game):
    image_bytes = io.BytesIO()
    Image.new("RGB", (10, 10), color="blue").save(image_bytes, format="PNG")
    uploaded_url = upload_service.save_cover_image(image_bytes.getvalue())
    uploaded_path = upload_service.COVERS_DIR / uploaded_url.removeprefix("/uploads/covers/")
    assert uploaded_path.is_file()

    manual_game = Game(name="Custom Duplicate", category=None, cover_url=uploaded_url)
    db_session.add(manual_game)
    db_session.commit()

    response = auth_client.post(f"/api/games/{manual_game.id}/merge-into-igdb", json={"igdbId": seed_game.igdb_id})

    assert response.status_code == 200
    assert not uploaded_path.exists()
