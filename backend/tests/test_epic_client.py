import asyncio
import re

import httpx
import pytest
import respx

from app.services import epic_client
from app.services.epic_client import (
    EPIC_CATALOG_ITEM_URL,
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


def _mock_single_items_not_found(namespace: str) -> None:
    """The single-item fallback asks the endpoint for every catalog-missing id:
    in these tests the bulk lookup omitted them and the endpoint knows none of
    them either, so the records surface from their own library data.
    (The pattern must not match the bulk URL, which carries /bulk/ before /items/.)"""
    respx.get(url=re.compile(rf"/catalog/api/shared/namespace/{re.escape(namespace)}/items/")).mock(
        return_value=httpx.Response(404, json={})
    )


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
async def test_owned_games_carry_platform_tags_from_release_info():
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "records": [
                    {"namespace": "ns1", "catalogItemId": item_id}
                    for item_id in (
                        "win-game",
                        "android-game",
                        "multi-game",
                        "no-info",
                        "empty-info",
                        "bad-info",
                        "weird-info",
                    )
                ]
            },
        )
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(
        return_value=httpx.Response(
            200,
            json={
                "win-game": {
                    "title": "Windows Game",
                    "categories": [{"path": "games"}],
                    "releaseInfo": [{"platformTag": "Windows"}],
                },
                "android-game": {
                    "title": "Android Game",
                    "categories": [{"path": "games"}],
                    "releaseInfo": [{"platformTag": "Android"}],
                },
                "multi-game": {
                    "title": "Multi Game",
                    "categories": [{"path": "games"}],
                    "releaseInfo": [{"platformTag": "Windows"}, {"platformTag": "Android"}],
                },
                "no-info": {"title": "No Info", "categories": [{"path": "games"}]},
                "empty-info": {"title": "Empty Info", "categories": [{"path": "games"}], "releaseInfo": []},
                # A string instead of a list must not break the import.
                "bad-info": {"title": "Bad Info", "categories": [{"path": "games"}], "releaseInfo": "Windows"},
                # Non-dict entries, non-string tags and blank tags are skipped; a
                # tag with surrounding whitespace is kept, stripped.
                "weird-info": {
                    "title": "Weird Info",
                    "categories": [{"path": "games"}],
                    "releaseInfo": [{"platformTag": 42}, {"nope": 1}, "junk", {"platformTag": "  iOS  "}],
                },
            },
        )
    )

    async with EpicClient(refresh_token="refresh-1") as client:
        games = await client.get_owned_games()

    assert {game.catalog_item_id: game.platform_tags for game in games} == {
        "win-game": ["Windows"],
        "android-game": ["Android"],
        "multi-game": ["Windows", "Android"],
        "no-info": [],
        "empty-info": [],
        "bad-info": [],
        "weird-info": ["iOS"],
    }


@respx.mock
async def test_owned_games_prefer_the_library_records_platform_over_release_info():
    # The record says what this account owns; the catalog's releaseInfo only says
    # where the title is released. A game owned only on Android can share the PC
    # listing in the bulk lookup, so its releaseInfo says Windows while the record
    # says Android — the record wins, or the game lands on PC. When the record
    # carries no usable platform list, the catalog tags are the fallback.
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "records": [
                    {"namespace": "ns1", "catalogItemId": "android-only", "platform": ["Android"]},
                    {"namespace": "ns1", "catalogItemId": "record-empty"},
                    {"namespace": "ns1", "catalogItemId": "record-blank", "platform": []},
                    {"namespace": "ns1", "catalogItemId": "win-and-android", "platform": ["Win32", "Android"]},
                    {"namespace": "ns1", "catalogItemId": "android-no-info", "platform": ["Android"]},
                    {"namespace": "ns1", "catalogItemId": "record-string", "platform": "Android"},
                    {
                        "namespace": "ns1",
                        "catalogItemId": "ghost-android",
                        "platform": ["Android"],
                        "sandboxName": "Ghost Game",
                        "appName": "hash-ghost",
                    },
                ]
            },
        )
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(
        return_value=httpx.Response(
            200,
            json={
                "android-only": {
                    "title": "Android Only",
                    "categories": [{"path": "games"}],
                    "releaseInfo": [{"platformTag": "Windows"}],
                },
                "record-empty": {
                    "title": "Record Empty",
                    "categories": [{"path": "games"}],
                    "releaseInfo": [{"platformTag": "Android"}],
                },
                "record-blank": {
                    "title": "Record Blank",
                    "categories": [{"path": "games"}],
                    "releaseInfo": [{"platformTag": "Android"}],
                },
                "win-and-android": {
                    "title": "Win And Android",
                    "categories": [{"path": "games"}],
                    "releaseInfo": [{"platformTag": "Windows"}],
                },
                "android-no-info": {"title": "Android No Info", "categories": [{"path": "games"}]},
                "record-string": {
                    "title": "Record String",
                    "categories": [{"path": "games"}],
                    "releaseInfo": [{"platformTag": "Windows"}],
                },
            },
        )
    )
    _mock_single_items_not_found("ns1")

    async with EpicClient(refresh_token="refresh-1") as client:
        games = await client.get_owned_games()

    assert {game.catalog_item_id: game.platform_tags for game in games} == {
        "android-only": ["Android"],
        "record-empty": ["Android"],
        "record-blank": ["Android"],
        # "Win32" is the same Windows release — Windows present means the
        # service layer leaves this on the picked/default (PC) platform.
        "win-and-android": ["Android", "Windows"],
        "android-no-info": ["Android"],
        "record-string": ["Android"],
        "ghost-android": ["Android"],
    }
    # The surfaced row is unchanged: titled by sandboxName, no cover, record tags.
    ghost = next(game for game in games if game.catalog_item_id == "ghost-android")
    assert (ghost.name, ghost.cover_url) == ("Ghost Game", None)


@respx.mock
async def test_a_rejected_library_call_is_an_auth_error():
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(return_value=httpx.Response(401))

    async with EpicClient(refresh_token="refresh-1") as client:
        with pytest.raises(EpicAuthError):
            await client.get_owned_games()


@respx.mock
async def test_owned_games_surface_catalog_missing_records_by_sandbox_name():
    # The catalog bulk lookup returns nothing for whole games at once (base game
    # and all its DLCs together): those records surface from their own library
    # data, titled by sandboxName and tagged from their platform list, with no
    # cover. A PC record and an Android record for the same game stay two rows.
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "records": [
                    {
                        "namespace": "ns1",
                        "catalogItemId": "ghost-pc",
                        "productId": "prod-ghost",
                        "appName": "1fe19232c0f7476a8e99fd8752e800c2",
                        "platform": ["Windows", "Mac"],
                        "sandboxName": "Mutazione",
                        "recordType": "APPLICATION",
                        "dependencies": [],
                    },
                    {
                        "namespace": "ns1",
                        "catalogItemId": "ghost-android",
                        "productId": "prod-ghost",
                        "appName": "1ff90e24a1184cdc85db9a07cc18f1aa",
                        "platform": ["Android"],
                        "sandboxName": "Mutazione",
                        "recordType": "APPLICATION",
                        "dependencies": [],
                    },
                    # "Win32" is the same Windows release as "Windows".
                    {
                        "namespace": "ns1",
                        "catalogItemId": "ghost-win32",
                        "productId": "prod-win32",
                        "appName": "hash-win32",
                        "platform": ["Win32", "Windows"],
                        "sandboxName": "Figment",
                        "recordType": "APPLICATION",
                        "dependencies": [],
                    },
                ]
            },
        )
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(return_value=httpx.Response(200, json={}))
    _mock_single_items_not_found("ns1")

    async with EpicClient(refresh_token="refresh-1") as client:
        games = await client.get_owned_games()

    assert [
        (game.catalog_item_id, game.namespace, game.product_id, game.name, game.cover_url, game.platform_tags)
        for game in games
    ] == [
        ("ghost-pc", "ns1", "prod-ghost", "Mutazione", None, ["Mac", "Windows"]),
        ("ghost-android", "ns1", "prod-ghost", "Mutazione", None, ["Android"]),
        ("ghost-win32", "ns1", "prod-win32", "Figment", None, ["Windows"]),
    ]


@respx.mock
async def test_owned_games_collapse_missing_records_for_one_game_to_a_single_row():
    # A base game and its DLCs share a sandboxName and platform set, so they
    # become one row — the record with the shortest appName wins, which picks
    # the base game ("Kinglet") over its DLCs.
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "records": [
                    {
                        "namespace": "ns1",
                        "catalogItemId": item_id,
                        "productId": "prod-civ",
                        "appName": app_name,
                        "platform": ["Windows"],
                        "sandboxName": "Sid Meier's Civilization VI",
                        "recordType": "APPLICATION",
                        "dependencies": [],
                    }
                    for item_id, app_name in (
                        ("civ-gathering-storm", "KingletGatheringStorm"),
                        ("civ-base", "Kinglet"),
                        ("civ-aztec", "KingletAztec"),
                    )
                ]
            },
        )
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(return_value=httpx.Response(200, json={}))
    _mock_single_items_not_found("ns1")

    async with EpicClient(refresh_token="refresh-1") as client:
        games = await client.get_owned_games()

    assert len(games) == 1
    assert (games[0].catalog_item_id, games[0].name, games[0].product_id, games[0].platform_tags) == (
        "civ-base",
        "Sid Meier's Civilization VI",
        "prod-civ",
        ["Windows"],
    )


@respx.mock
async def test_owned_games_skip_catalog_missing_records_without_a_title():
    # The generic "Live" sandbox and records with no sandboxName carry no game
    # title, so they never become rows.
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "records": [
                    {
                        "namespace": "ns1",
                        "catalogItemId": "live-1",
                        "appName": "hash-live",
                        "platform": ["Windows"],
                        "sandboxName": "Live",
                        "recordType": "APPLICATION",
                    },
                    {
                        "namespace": "ns1",
                        "catalogItemId": "blank-1",
                        "appName": "hash-blank",
                        "platform": ["Windows"],
                        "sandboxName": "  ",
                        "recordType": "APPLICATION",
                    },
                    {
                        "namespace": "ns1",
                        "catalogItemId": "untitled-1",
                        "appName": "hash-untitled",
                        "platform": ["Windows"],
                        "recordType": "APPLICATION",
                    },
                ]
            },
        )
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(return_value=httpx.Response(200, json={}))
    _mock_single_items_not_found("ns1")

    async with EpicClient(refresh_token="refresh-1") as client:
        games = await client.get_owned_games()

    assert games == []


@respx.mock
async def test_owned_games_fill_catalog_missing_items_from_the_single_item_endpoint():
    # The bulk lookup omits whole games at once: ids it missed are fetched one
    # by one from the single-item endpoint, and a known id becomes a catalog
    # game exactly like a bulk item (title, cover, tags) — only ids the
    # endpoint doesn't know either surface from their library records.
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        side_effect=[
            httpx.Response(
                200,
                json={
                    "records": [
                        {
                            "namespace": "ns1",
                            "catalogItemId": "found-ghost",
                            "productId": "prod-found",
                            "appName": "hash-found",
                            "platform": ["Windows"],
                            "sandboxName": "Found Game",
                            "recordType": "APPLICATION",
                            "dependencies": [],
                        }
                    ],
                    "responseMetadata": {"nextCursor": "page-2", "totalCount": 2},
                },
            ),
            httpx.Response(
                200,
                json={
                    "records": [
                        {
                            "namespace": "ns1",
                            "catalogItemId": "lost-ghost",
                            "productId": "prod-lost",
                            "appName": "hash-lost",
                            "platform": ["Android"],
                            "sandboxName": "Lost Game",
                            "recordType": "APPLICATION",
                            "dependencies": [],
                        }
                    ],
                    "responseMetadata": {},
                },
            ),
        ]
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(return_value=httpx.Response(200, json={}))
    respx.get(EPIC_CATALOG_ITEM_URL.format(namespace="ns1", item_id="found-ghost")).mock(
        return_value=httpx.Response(
            200,
            json={
                "title": "Found Game",
                "categories": [{"path": "games"}],
                "keyImages": [{"type": "DieselGameBoxTall", "url": "https://cdn.epic.test/found-tall.jpg"}],
                "releaseInfo": [{"platformTag": "Windows"}],
            },
        )
    )
    respx.get(EPIC_CATALOG_ITEM_URL.format(namespace="ns1", item_id="lost-ghost")).mock(
        return_value=httpx.Response(404, json={})
    )

    async with EpicClient(refresh_token="refresh-1") as client:
        games = await client.get_owned_games()

    assert [
        (game.catalog_item_id, game.name, game.product_id, game.cover_url, game.platform_tags) for game in games
    ] == [
        ("found-ghost", "Found Game", "prod-found", "https://cdn.epic.test/found-tall.jpg", ["Windows"]),
        ("lost-ghost", "Lost Game", "prod-lost", None, ["Android"]),
    ]


@respx.mock
async def test_the_single_item_fallback_asks_each_missing_id_exactly_once():
    # A 404 is an answer, not a transient failure: the fallback must ask once,
    # not retry it — the retried _get would ask three times with backoff per id,
    # which would add minutes to the import.
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "records": [
                    {
                        "namespace": "ns1",
                        "catalogItemId": item_id,
                        "sandboxName": f"Game {item_id}",
                        "platform": ["Windows"],
                    }
                    for item_id in ("ghost-1", "ghost-2", "ghost-3")
                ]
            },
        )
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(return_value=httpx.Response(200, json={}))
    routes = [
        respx.get(EPIC_CATALOG_ITEM_URL.format(namespace="ns1", item_id=item_id)).mock(
            return_value=httpx.Response(404, json={})
        )
        for item_id in ("ghost-1", "ghost-2", "ghost-3")
    ]

    async with EpicClient(refresh_token="refresh-1") as client:
        games = await client.get_owned_games()

    assert [route.call_count for route in routes] == [1, 1, 1]
    # The endpoint knows none of them, so the surfaced rows come from the records.
    assert [game.catalog_item_id for game in games] == ["ghost-1", "ghost-2", "ghost-3"]


@respx.mock
async def test_owned_games_recovers_112_operator_from_the_single_item_endpoint():
    # Live result (Dec 1, 2026): the bulk lookup omits both 112 Operator
    # listings, but the single-item endpoint returns them — the PC listing and
    # the Android listing. Each becomes a catalog game with its own cover and
    # tags, so the game appears as two rows (PC and Android) instead of none.
    pc_id = "52267ea31a9b4cac92baff60b438fb69"
    android_id = "4a745d3bf3954dc3ac395434b9a9a37a"
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "records": [
                    {
                        "namespace": "ns1",
                        "catalogItemId": pc_id,
                        "productId": "prod-112",
                        "appName": "hash-112-pc",
                        "platform": ["Win32"],
                        "sandboxName": "112 Operator",
                        "recordType": "APPLICATION",
                        "dependencies": [],
                    },
                    {
                        "namespace": "ns1",
                        "catalogItemId": android_id,
                        "productId": "prod-112",
                        "appName": "hash-112-android",
                        "platform": ["Android"],
                        "sandboxName": "112 Operator",
                        "recordType": "APPLICATION",
                        "dependencies": [],
                    },
                ]
            },
        )
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(return_value=httpx.Response(200, json={}))
    respx.get(EPIC_CATALOG_ITEM_URL.format(namespace="ns1", item_id=pc_id)).mock(
        return_value=httpx.Response(
            200,
            json={
                "title": "112 Operator",
                "categories": [{"path": "games"}],
                "keyImages": [{"type": "DieselGameBoxTall", "url": "https://cdn.epic.test/112-pc-tall.jpg"}],
                "releaseInfo": [{"platformTag": "Windows"}],
            },
        )
    )
    respx.get(EPIC_CATALOG_ITEM_URL.format(namespace="ns1", item_id=android_id)).mock(
        return_value=httpx.Response(
            200,
            json={
                "title": "112 Operator",
                "categories": [{"path": "games"}],
                "keyImages": [{"type": "DieselGameBoxTall", "url": "https://cdn.epic.test/112-android-tall.jpg"}],
                "releaseInfo": [{"platformTag": "Android"}],
            },
        )
    )

    async with EpicClient(refresh_token="refresh-1") as client:
        games = await client.get_owned_games()

    assert [
        (game.catalog_item_id, game.name, game.cover_url, game.platform_tags) for game in games
    ] == [
        (pc_id, "112 Operator", "https://cdn.epic.test/112-pc-tall.jpg", ["Windows"]),
        (android_id, "112 Operator", "https://cdn.epic.test/112-android-tall.jpg", ["Android"]),
    ]


@respx.mock
async def test_owned_games_drop_missing_ids_the_single_item_endpoint_knows_as_non_games():
    # An id the single-item endpoint knows but that isn't a base game — a DLC,
    # a tool — is dropped outright, the same as a non-base bulk item: no row,
    # and no surfaced row for it either.
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "records": [
                    {
                        "namespace": "ns1",
                        "catalogItemId": "dlc-ghost",
                        "appName": "hash-dlc",
                        "platform": ["Windows"],
                        "sandboxName": "Some DLC",
                        "recordType": "APPLICATION",
                    },
                    {
                        "namespace": "ns1",
                        "catalogItemId": "tool-ghost",
                        "appName": "hash-tool",
                        "platform": ["Windows"],
                        "sandboxName": "Some Tool",
                        "recordType": "APPLICATION",
                    },
                ]
            },
        )
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(return_value=httpx.Response(200, json={}))
    respx.get(EPIC_CATALOG_ITEM_URL.format(namespace="ns1", item_id="dlc-ghost")).mock(
        return_value=httpx.Response(
            200,
            json={"title": "Some DLC", "categories": [{"path": "games"}], "mainGameItem": {"id": "base"}},
        )
    )
    respx.get(EPIC_CATALOG_ITEM_URL.format(namespace="ns1", item_id="tool-ghost")).mock(
        return_value=httpx.Response(200, json={"title": "Some Tool", "categories": [{"path": "software"}]})
    )

    async with EpicClient(refresh_token="refresh-1") as client:
        games = await client.get_owned_games()

    assert games == []


@respx.mock
async def test_owned_games_surface_missing_ids_when_the_single_item_endpoint_errors():
    # A 500 from the single-item endpoint is a failure, not an answer: the
    # record still surfaces from its own library data.
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "records": [
                    {
                        "namespace": "ns1",
                        "catalogItemId": "error-ghost",
                        "productId": "prod-error",
                        "appName": "hash-error",
                        "platform": ["Android"],
                        "sandboxName": "Error Game",
                        "recordType": "APPLICATION",
                        "dependencies": [],
                    }
                ]
            },
        )
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(return_value=httpx.Response(200, json={}))
    respx.get(EPIC_CATALOG_ITEM_URL.format(namespace="ns1", item_id="error-ghost")).mock(
        return_value=httpx.Response(500, json={})
    )

    async with EpicClient(refresh_token="refresh-1") as client:
        games = await client.get_owned_games()

    assert [
        (game.catalog_item_id, game.name, game.product_id, game.cover_url, game.platform_tags) for game in games
    ] == [("error-ghost", "Error Game", "prod-error", None, ["Android"])]


@respx.mock
async def test_catalog_bulk_batches_are_fetched_concurrently(monkeypatch):
    # 120 records in one namespace = three bulk batches of 50. Each batch blocks
    # on an event until the test releases it, so all three must be in flight at
    # once for the import to finish — a sequential fetch would leave only the
    # first started, and the poll below would fail instead of hanging.
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        return_value=httpx.Response(
            200,
            json={"records": [{"namespace": "ns1", "catalogItemId": f"item-{index:03d}"} for index in range(120)]},
        )
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(return_value=httpx.Response(200, json={}))
    _mock_single_items_not_found("ns1")

    started: list[str] = []
    release = asyncio.Event()
    real_get = EpicClient._get

    async def tracking_get(self, url, params):
        if "/bulk/items" in url:
            started.append(params["id"])
            await release.wait()
            return await real_get(self, url, params)
        return await real_get(self, url, params)

    monkeypatch.setattr(EpicClient, "_get", tracking_get)

    async with EpicClient(refresh_token="refresh-1") as client:
        task = asyncio.create_task(client.get_owned_games())
        for _ in range(200):
            if len(started) == 3:
                break
            await asyncio.sleep(0.01)
        assert len(started) == 3
        release.set()
        games = await task

    assert games == []
    assert sorted(len(batch.split(",")) for batch in started) == [20, 50, 50]
    assert sorted(item_id for batch in started for item_id in batch.split(",")) == [
        f"item-{index:03d}" for index in range(120)
    ]
