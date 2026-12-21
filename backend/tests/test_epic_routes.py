import json

import httpx
import pytest
import respx

from app.models.catalog import Game, GameCategory
from app.models.epic import EpicLibraryEntry
from app.models.library import LibraryItem, LibraryStatus, MediaFormat
from app.models.system import User
from app.services.epic_client import EPIC_LOGIN_URL, EPIC_OAUTH_URL, EpicAuthError, extract_code

_TOKENS = {
    "access_token": "access-1",
    "refresh_token": "refresh-1",
    "account_id": "acc-42",
    "displayName": "Jill",
    "expires_in": 7200,
}
_PAGE = json.dumps({"redirectUrl": "https://localhost/launcher/authorized?code=abc123", "authorizationCode": "abc123"})


def _game(db_session, name="Control", igdb_id=103329):
    game = Game(igdb_id=igdb_id, name=name, slug=name.lower().replace(" ", "-"), category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game


def _entry(db_session, catalog_item_id="item-1", game=None, dismissed=False, name="Control", cover=None):
    entry = EpicLibraryEntry(
        epic_catalog_item_id=catalog_item_id,
        epic_namespace=f"ns-{catalog_item_id}",
        epic_name=name,
        epic_cover_url=cover,
        game_id=game.id if game else None,
        dismissed=dismissed,
    )
    db_session.add(entry)
    db_session.commit()
    return entry


# --- account -----------------------------------------------------------------------------


def test_epic_routes_require_auth(client):
    assert client.get("/api/integrations/epic").status_code == 401
    assert client.get("/api/integrations/epic/entries").status_code == 401


def test_status_starts_disconnected_with_a_login_url(auth_client):
    body = auth_client.get("/api/integrations/epic").json()

    assert body == {"connected": False, "displayName": None, "loginUrl": EPIC_LOGIN_URL}
    integrations = auth_client.get("/api/integrations").json()
    assert integrations["epicConnected"] is False
    assert integrations["epicDisplayName"] is None


@respx.mock
def test_connect_with_the_pasted_page_saves_the_account(auth_client, db_session):
    token_route = respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))

    response = auth_client.post("/api/integrations/epic/connect", json={"pasted": _PAGE})

    assert response.status_code == 200
    assert response.json()["connected"] is True
    assert response.json()["displayName"] == "Jill"
    form = dict(item.split("=") for item in token_route.calls.last.request.content.decode().split("&"))
    assert form == {"grant_type": "authorization_code", "code": "abc123", "token_type": "eg1"}
    user = db_session.query(User).first()
    db_session.refresh(user)
    assert user.epic_refresh_token == "refresh-1"
    assert user.epic_account_id == "acc-42"
    assert auth_client.get("/api/integrations").json()["epicDisplayName"] == "Jill"


@respx.mock
def test_connect_with_a_rejected_code_is_a_422(auth_client):
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(400, json={"errorCode": "invalid_grant"}))

    response = auth_client.post("/api/integrations/epic/connect", json={"pasted": "abc123"})

    assert response.status_code == 422
    assert auth_client.get("/api/integrations/epic").json()["connected"] is False


def test_connect_with_a_page_that_has_no_code_is_a_422(auth_client):
    response = auth_client.post("/api/integrations/epic/connect", json={"pasted": '{"redirectUrl": "x"}'})

    assert response.status_code == 422


@pytest.mark.parametrize(
    ("pasted", "code"),
    [
        (_PAGE, "abc123"),
        ("  abc123  ", "abc123"),
        ("https://localhost/launcher/authorized?code=zz", "zz"),
    ],
)
def test_extract_code(pasted, code):
    assert extract_code(pasted) == code


@pytest.mark.parametrize(
    "pasted", ["", "   ", '{"redirectUrl": "x"}', "{not json", "https://localhost/launcher/authorized"]
)
def test_extract_code_rejects_pastes_without_a_code(pasted):
    with pytest.raises(EpicAuthError):
        extract_code(pasted)


def test_disconnect_forgets_the_account_but_keeps_entries(auth_client, db_session, test_user):
    test_user.epic_refresh_token = "refresh-1"
    test_user.epic_display_name = "Jill"
    db_session.commit()
    _entry(db_session, dismissed=True)

    response = auth_client.post("/api/integrations/epic/disconnect")

    assert response.json()["connected"] is False
    db_session.refresh(test_user)
    assert test_user.epic_refresh_token is None
    assert test_user.epic_display_name is None
    assert db_session.query(EpicLibraryEntry).count() == 1


def test_the_refresh_token_is_never_returned(auth_client, db_session, test_user):
    test_user.epic_refresh_token = "super-secret"
    db_session.commit()

    for path in ("/api/integrations", "/api/integrations/epic"):
        assert "super-secret" not in auth_client.get(path).text


# --- entries and sync --------------------------------------------------------------------


def test_entries_report_each_status(auth_client, db_session):
    matched = _game(db_session, "Matched", igdb_id=1)
    synced = _game(db_session, "Synced", igdb_id=2)
    _entry(db_session, "a", matched, name="Matched")
    _entry(db_session, "b", synced, name="Synced")
    _entry(db_session, "c", None, name="Unmatched", cover="https://cdn.epic.test/c.jpg")
    _entry(db_session, "d", None, dismissed=True, name="Ignored")
    auth_client.post("/api/integrations/epic/sync", json={"epicCatalogItemIds": ["b"]})

    rows = {row["epicCatalogItemId"]: row for row in auth_client.get("/api/integrations/epic/entries").json()}

    assert {key: row["status"] for key, row in rows.items()} == {
        "a": "new",
        "b": "up_to_date",
        "c": "no_match",
        "d": "ignored",
    }
    assert rows["c"]["epicCoverUrl"] == "https://cdn.epic.test/c.jpg"
    assert rows["a"]["gameName"] == "Matched"


def test_sync_adds_an_owned_digital_epic_copy_on_pc(auth_client, db_session):
    game = _game(db_session)
    _entry(db_session, game=game)

    response = auth_client.post("/api/integrations/epic/sync", json={"epicCatalogItemIds": ["item-1"]})

    assert response.json() == {"synced": 1, "failed": 0, "failures": []}
    [item] = db_session.query(LibraryItem).filter(LibraryItem.game_id == game.id).all()
    assert item.status == LibraryStatus.OWNED
    assert item.format == MediaFormat.DIGITAL
    assert item.digital_storefront == "Epic Games Store"
    assert item.platform.slug == "win"


def test_sync_twice_adds_only_one_copy(auth_client, db_session):
    game = _game(db_session)
    _entry(db_session, game=game)

    auth_client.post("/api/integrations/epic/sync", json={"epicCatalogItemIds": ["item-1"]})
    auth_client.post("/api/integrations/epic/sync", json={"epicCatalogItemIds": ["item-1"]})

    assert db_session.query(LibraryItem).filter(LibraryItem.game_id == game.id).count() == 1


def test_a_gog_copy_does_not_count_as_the_epic_copy(auth_client, db_session, seed_pc_platform):
    game = _game(db_session)
    _entry(db_session, game=game)
    db_session.add(
        LibraryItem(
            game_id=game.id,
            platform_id=seed_pc_platform.id,
            status=LibraryStatus.OWNED,
            format=MediaFormat.DIGITAL,
            digital_storefront="GOG",
        )
    )
    db_session.commit()

    [row] = auth_client.get("/api/integrations/epic/entries").json()

    assert row["status"] == "new"


def test_sync_of_unknown_and_unmatched_ids(auth_client, db_session):
    _entry(db_session, "c", None, name="Unmatched")

    body = auth_client.post("/api/integrations/epic/sync", json={"epicCatalogItemIds": ["c", "nope"]}).json()

    assert body["synced"] == 1
    assert body["failed"] == 1
    assert body["failures"][0]["epicCatalogItemId"] == "nope"
    assert db_session.query(LibraryItem).count() == 0


# --- ignore, relink, unlink --------------------------------------------------------------


def test_ignore_and_unignore(auth_client, db_session):
    _entry(db_session, game=_game(db_session))

    assert auth_client.post("/api/integrations/epic/item-1/ignore").json()["status"] == "ignored"
    assert auth_client.post("/api/integrations/epic/item-1/unignore").json()["status"] == "new"


def test_bulk_ignore_reports_failures_per_id(auth_client, db_session):
    _entry(db_session, "a", None, name="A")

    body = auth_client.post("/api/integrations/epic/ignore", json={"epicCatalogItemIds": ["a", "nope"]}).json()

    assert body["ignored"] == 1
    assert body["failed"] == 1
    assert db_session.query(EpicLibraryEntry).filter_by(epic_catalog_item_id="a").one().dismissed is True


def test_relink_an_unmatched_entry_then_unlink_it(auth_client, db_session):
    _entry(db_session, "c", None, name="Unmatched")
    game = _game(db_session, "Right", igdb_id=2)

    relinked = auth_client.post("/api/integrations/epic/c/relink", json={"gameId": game.id}).json()
    assert relinked["gameId"] == game.id
    assert relinked["status"] == "new"

    unlinked = auth_client.post("/api/integrations/epic/c/unlink").json()
    assert unlinked["gameId"] is None
    assert unlinked["status"] == "no_match"


def test_relink_a_second_entry_to_the_same_game_succeeds(auth_client, db_session):
    # One game sold as separate per-platform listings (PC + Android) is two
    # entries pointing at one game — relinking the second entry is not a conflict.
    game = _game(db_session, "Taken", igdb_id=1)
    _entry(db_session, "a", game, name="Taken")
    _entry(db_session, "b", None, name="Other")

    response = auth_client.post("/api/integrations/epic/b/relink", json={"gameId": game.id})

    assert response.status_code == 200
    assert response.json()["gameId"] == game.id
    assert db_session.query(EpicLibraryEntry).filter_by(game_id=game.id).count() == 2


def test_actions_on_an_unknown_entry_are_404(auth_client):
    assert auth_client.post("/api/integrations/epic/nope/ignore").status_code == 404
    assert auth_client.post("/api/integrations/epic/nope/unlink").status_code == 404
    assert auth_client.get("/api/integrations/epic/nope/store-details").status_code == 404


# --- store details and custom games ------------------------------------------------------


def test_store_details_come_from_the_cached_entry(auth_client, db_session):
    _entry(db_session, "c", None, name="Obscure Thing", cover="https://cdn.epic.test/box.jpg")

    body = auth_client.get("/api/integrations/epic/c/store-details").json()

    assert body == {"name": "Obscure Thing", "summary": None, "coverUrl": "https://cdn.epic.test/box.jpg"}


def test_a_custom_game_from_epic_store_sync_links_its_entry(auth_client, db_session):
    _entry(db_session, "c", None, name="Obscure Thing")

    response = auth_client.post("/api/games/manual", json={"name": "Obscure Thing", "epicCatalogItemId": "c"})

    assert response.status_code in (200, 201)
    [row] = auth_client.get("/api/integrations/epic/entries").json()
    assert row["gameId"] == response.json()["id"]
    assert row["status"] == "new"


# --- cleanup when games go away ----------------------------------------------------------


def test_deleting_a_game_unmatches_its_entry(auth_client, db_session):
    game = _game(db_session)
    _entry(db_session, game=game)

    assert auth_client.delete(f"/api/games/{game.id}").status_code in (200, 204)

    db_session.expire_all()
    [row] = auth_client.get("/api/integrations/epic/entries").json()
    assert row["status"] == "no_match"


def test_syncing_a_bought_game_turns_its_epic_wishlist_copy_into_the_owned_one(auth_client, db_session):
    game = _game(db_session)
    _entry(db_session, game=game)
    # Epic has no wishlist sync; this one was added by hand, with no platform.
    wished = LibraryItem(
        game_id=game.id,
        status=LibraryStatus.WISHLIST,
        format=MediaFormat.DIGITAL,
        digital_storefront="Epic Games Store",
    )
    db_session.add(wished)
    db_session.commit()

    auth_client.post("/api/integrations/epic/sync", json={"epicCatalogItemIds": ["item-1"]})

    db_session.expire_all()
    [item] = db_session.query(LibraryItem).filter(LibraryItem.game_id == game.id).all()
    assert (item.id, item.status, item.platform.slug) == (wished.id, LibraryStatus.OWNED, "win")
