import httpx
import pytest
import respx

from app.services import epic_client
from app.services.epic_client import (
    EPIC_CATALOG_URL,
    EPIC_CLIENT_ID,
    EPIC_LIBRARY_URL,
    EPIC_LOGIN_URL,
    EPIC_OAUTH_URL,
    EpicAuthError,
    EpicClient,
    EpicNotConnectedError,
)

_TOKENS = {
    "access_token": "access-1",
    "refresh_token": "refresh-2",
    "account_id": "acc-42",
    "displayName": "Jill",
    "expires_in": 7200,
}


@pytest.fixture(autouse=True)
def _no_pacing(monkeypatch):
    monkeypatch.setattr(epic_client, "_CATALOG_PACE_SECONDS", 0)


def test_login_url_redirects_to_the_launcher_client():
    assert EPIC_LOGIN_URL.startswith("https://www.epicgames.com/id/login?redirectUrl=")
    assert EPIC_CLIENT_ID in EPIC_LOGIN_URL
    assert "responseType%3Dcode" in EPIC_LOGIN_URL


@respx.mock
async def test_exchange_code_returns_tokens_and_the_display_name():
    route = respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))

    tokens = await EpicClient.exchange_code("the-code")

    assert (tokens.refresh_token, tokens.account_id, tokens.display_name) == ("refresh-2", "acc-42", "Jill")
    request = route.calls.last.request
    assert request.headers["Authorization"].startswith("Basic ")
    assert b"grant_type=authorization_code" in request.content
    assert b"code=the-code" in request.content


@respx.mock
async def test_exchange_code_turns_a_rejected_code_into_an_auth_error():
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(400, json={"errorCode": "invalid_grant"}))

    with pytest.raises(EpicAuthError):
        await EpicClient.exchange_code("spent")


@respx.mock
async def test_exchange_code_rejects_a_response_without_tokens():
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json={"access_token": "only"}))

    with pytest.raises(EpicAuthError):
        await EpicClient.exchange_code("the-code")


async def test_an_authenticated_call_without_a_refresh_token_is_not_connected():
    async with EpicClient() as client:
        with pytest.raises(EpicNotConnectedError):
            await client.get_owned_games()


@respx.mock
async def test_an_expired_refresh_token_is_an_auth_error():
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(400, json={"errorCode": "invalid_grant"}))

    async with EpicClient(refresh_token="old") as client:
        with pytest.raises(EpicAuthError):
            await client.get_owned_games()


@respx.mock
async def test_owned_games_walks_the_library_and_keeps_only_base_games():
    token_route = respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "records": [
                        {"namespace": "ns1", "catalogItemId": "game", "productId": "prod1"},
                        {"namespace": "ns1", "catalogItemId": "dlc"},
                        {"namespace": "ue", "catalogItemId": "asset"},
                    ],
                    "responseMetadata": {"nextCursor": "page-2"},
                },
            ),
            httpx.Response(200, json={"records": [{"namespace": "ns2", "catalogItemId": "app"}]}),
        ]
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(
        return_value=httpx.Response(
            200,
            json={
                "game": {
                    "title": "Control",
                    "categories": [{"path": "games"}, {"path": "applications"}],
                    "keyImages": [
                        {"type": "Thumbnail", "url": "https://cdn.epic.test/thumb.jpg"},
                        {"type": "DieselGameBoxTall", "url": "https://cdn.epic.test/tall.jpg"},
                    ],
                },
                "dlc": {"title": "Control DLC", "categories": [{"path": "games"}], "mainGameItem": {"id": "game"}},
            },
        )
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns2")).mock(
        return_value=httpx.Response(200, json={"app": {"title": "Some Tool", "categories": [{"path": "software"}]}})
    )

    async with EpicClient(refresh_token="refresh-1") as client:
        games = await client.get_owned_games()
        assert client.refresh_token == "refresh-2"

    assert [(game.catalog_item_id, game.namespace, game.product_id, game.name) for game in games] == [
        ("game", "ns1", "prod1", "Control")
    ]
    assert games[0].cover_url == "https://cdn.epic.test/tall.jpg"
    assert games[0].lookup_ids() == ["game", "ns1", "prod1"]
    # One refresh for the whole run, not one per request.
    assert token_route.call_count == 1


@respx.mock
async def test_a_rejected_library_call_is_an_auth_error():
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(return_value=httpx.Response(401))

    async with EpicClient(refresh_token="refresh-1") as client:
        with pytest.raises(EpicAuthError):
            await client.get_owned_games()
