"""Epic platform tags: releaseInfo tags -> landing platform.

A title Epic's catalog tags as mobile-only or Mac-only lands on that platform
instead of PC; a title the tags can't decide stays on the picked/default Epic
sync platform. The catalog's releaseInfo shape can't be probed from the
sandbox (the public fetch needs a sign-in), so every level is defensive and
the tests drive the tags through fake catalog items.
"""

import httpx
import pytest
import respx

from app.models.catalog import Game, GameCategory, Platform
from app.models.epic import EpicLibraryEntry
from app.models.library import LibraryItem, LibraryStatus, MediaFormat
from app.repositories import platform_repository
from app.services import epic_jobs, epic_service
from app.services.epic_client import (
    EPIC_CATALOG_ITEM_URL,
    EPIC_CATALOG_URL,
    EPIC_LIBRARY_URL,
    EPIC_OAUTH_URL,
    EpicClient,
    EpicOwnedGame,
)
from app.services.igdb_client import IGDBClient

_TOKENS = {
    "access_token": "access-1",
    "refresh_token": "refresh-2",
    "account_id": "acc-42",
    "displayName": "Jill",
    "expires_in": 7200,
}


def _owned(item_id: str, name: str, platform_tags: list[str] | None = None) -> EpicOwnedGame:
    return EpicOwnedGame(
        catalog_item_id=item_id,
        namespace=f"ns-{item_id}",
        product_id=None,
        name=name,
        cover_url=f"https://cdn.epic.test/{item_id}.jpg",
        platform_tags=list(platform_tags or []),
    )


def _game(db_session, name: str, igdb_id: int) -> Game:
    game = Game(igdb_id=igdb_id, name=name, slug=name.lower().replace(" ", "-"), category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game


def _entry(db_session, catalog_item_id: str, game: Game | None, platform: Platform | None = None) -> EpicLibraryEntry:
    entry = EpicLibraryEntry(
        epic_catalog_item_id=catalog_item_id,
        epic_namespace=f"ns-{catalog_item_id}",
        epic_name=catalog_item_id,
        game_id=game.id if game else None,
        platform_id=platform.id if platform else None,
    )
    db_session.add(entry)
    db_session.commit()
    return entry


def _fake_library(monkeypatch, games):
    async def fake_get_owned_games(self):
        self._refresh_token = "refresh-2"
        return games

    monkeypatch.setattr(EpicClient, "get_owned_games", fake_get_owned_games)


def _fake_igdb(monkeypatch, mapping):
    async def fake_lookup(self, uids):
        return {uid: mapping[uid] for uid in uids if uid in mapping}

    async def fake_title_lookup(self, titles):
        return {}

    async def fake_game_table_lookup(self, titles):
        return {}

    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_epic_uids", fake_lookup)
    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_epic_names", fake_title_lookup)
    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_game_names", fake_game_table_lookup)
    monkeypatch.setattr(IGDBClient, "get_igdb_ids_for_edition_names", fake_game_table_lookup)


@pytest.fixture(autouse=True)
def _no_pacing(monkeypatch):
    monkeypatch.setattr(epic_jobs, "_PACE_DELAY_SECONDS", 0)


# --- tag -> platform resolution -----------------------------------------------------


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        (["Windows"], None),
        (["windows"], None),  # case-insensitive
        (["Windows", "Android"], None),  # PC + mobile is a PC game
        (["Windows", "Mac"], None),
        ([], None),
        (["Linux"], None),  # unrecognized tags don't decide
        (["Android"], ("Android", "android", "Android", 34)),
        (["Android", "iOS"], ("Android", "android", "Android", 34)),  # Android first
        (["iOS"], ("iOS", "ios", "iOS", 39)),
        (["iOS", "Mac"], ("iOS", "ios", "iOS", 39)),  # iOS before Mac
        (["Mac"], ("Mac", "mac", "Mac", 14)),
        (["macOS"], ("Mac", "mac", "Mac", 14)),  # the store's other Mac spelling
    ],
)
def test_tag_resolution(db_session, tags, expected):
    platform = epic_service.resolve_tag_platform(db_session, tags)

    if expected is None:
        assert platform is None
    else:
        name, slug, abbreviation, igdb_id = expected
        assert (platform.name, platform.slug, platform.abbreviation, platform.igdb_id) == (
            name,
            slug,
            abbreviation,
            igdb_id,
        )


def test_resolution_reuses_the_platform_igdb_already_created(db_session):
    igdb_row = platform_repository.get_or_create_by_igdb(
        db_session, igdb_id=34, name="Android", slug="android", abbreviation="Android"
    )

    assert epic_service.resolve_tag_platform(db_session, ["Android"]).id == igdb_row.id
    assert db_session.query(Platform).filter(Platform.igdb_id == 34).count() == 1


def test_resolution_backfills_the_igdb_link_onto_a_slug_only_row(db_session):
    slug_only = Platform(name="Android", slug="android", abbreviation="Android")
    db_session.add(slug_only)
    db_session.commit()

    platform = epic_service.resolve_tag_platform(db_session, ["Android"])

    assert platform.id == slug_only.id
    assert platform.igdb_id == 34
    assert db_session.query(Platform).filter(Platform.slug == "android").count() == 1


# --- landing platform in _sync_one --------------------------------------------------


def _synced_platform(db_session) -> Platform:
    [item] = db_session.query(LibraryItem).all()
    return db_session.get(Platform, item.platform_id)


@pytest.mark.parametrize(
    ("tags", "expected_slug"),
    [
        (["Android"], "android"),
        (["iOS"], "ios"),
        (["Mac"], "mac"),
        (["Windows"], "win"),
        (["Windows", "Android"], "win"),
        ([], "win"),
        (["Linux"], "win"),
    ],
)
def test_sync_lands_on_the_tag_decided_platform(db_session, test_user, tags, expected_slug):
    game = _game(db_session, "Tagged", igdb_id=1)
    platform = epic_service.resolve_tag_platform(db_session, tags)
    _entry(db_session, "item-1", game, platform)

    epic_service.sync_entries(db_session, ["item-1"])

    item = db_session.query(LibraryItem).one()
    assert item.status == LibraryStatus.OWNED
    assert item.format == MediaFormat.DIGITAL
    assert item.digital_storefront == "Epic Games Store"
    assert _synced_platform(db_session).slug == expected_slug


def test_an_already_synced_copy_is_never_repointed(db_session, test_user):
    game = _game(db_session, "Synced", igdb_id=1)
    pc = platform_repository.get_or_create_by_igdb(
        db_session, igdb_id=6, name="PC (Microsoft Windows)", slug="win", abbreviation="PC"
    )
    android = epic_service.resolve_tag_platform(db_session, ["Android"])
    db_session.add(
        LibraryItem(
            game_id=game.id,
            platform_id=pc.id,
            status=LibraryStatus.OWNED,
            format=MediaFormat.DIGITAL,
            digital_storefront="Epic Games Store",
        )
    )
    db_session.commit()
    _entry(db_session, "item-1", game, android)

    epic_service.sync_entries(db_session, ["item-1"])

    # One Epic entry for the game: any Epic copy counts, wherever it is, like Steam and GOG
    # Sync. The PC copy keeps its platform (sync never repoints) and no Android copy is added.
    [item] = db_session.query(LibraryItem).all()
    assert db_session.get(Platform, item.platform_id).slug == "win"
    assert _statuses(db_session) == {"item-1": epic_service.EpicEntryStatus.UP_TO_DATE}


def test_a_single_listing_copy_moved_to_another_platform_stays_up_to_date(db_session, test_user):
    game = _game(db_session, "Hogwarts Legacy", igdb_id=1)
    _entry(db_session, "item-1", game)
    epic_service.sync_entries(db_session, ["item-1"])
    [item] = db_session.query(LibraryItem).all()
    item.platform_id = epic_service.resolve_tag_platform(db_session, ["Mac"]).id
    db_session.commit()

    epic_service.sync_entries(db_session, ["item-1"])

    assert db_session.query(LibraryItem).count() == 1
    assert _statuses(db_session) == {"item-1": epic_service.EpicEntryStatus.UP_TO_DATE}


def test_a_deleted_stored_platform_falls_back_to_pc(db_session, test_user):
    game = _game(db_session, "Orphaned", igdb_id=1)
    android = epic_service.resolve_tag_platform(db_session, ["Android"])
    entry = _entry(db_session, "item-1", game, android)
    db_session.delete(android)
    db_session.commit()
    db_session.refresh(entry)

    assert epic_service.effective_platform(db_session, entry).slug == "win"


# --- the import job carries the platform --------------------------------------------


def _connect(db_session, test_user):
    test_user.epic_refresh_token = "refresh-1"
    db_session.commit()


def test_import_stores_the_tag_decided_platform_on_unmatched_entries_too(db_session, test_user, monkeypatch):
    _connect(db_session, test_user)
    _fake_library(
        monkeypatch,
        [
            _owned("android-game", "Android Game", ["Android"]),
            _owned("win-game", "Windows Game", ["Windows"]),
            _owned("no-tags", "No Tags"),
        ],
    )
    _fake_igdb(monkeypatch, {})

    epic_jobs.run(lambda: db_session)

    entries = {e.epic_catalog_item_id: e for e in db_session.query(EpicLibraryEntry).all()}
    assert entries["android-game"].platform.slug == "android"
    assert entries["android-game"].platform.igdb_id == 34
    assert entries["win-game"].platform_id is None
    assert entries["no-tags"].platform_id is None


@respx.mock
def test_import_lands_an_android_owned_game_on_android_even_when_the_catalog_says_windows(
    db_session, test_user, monkeypatch
):
    # The record says what the account owns; the catalog's releaseInfo only says
    # where the title is released. A game owned only on Android shares the PC
    # listing in the bulk lookup, so its releaseInfo says Windows — the record
    # must still land it on Android, while a record that really is Win32+Android
    # stays on the picked/default (PC) platform.
    _connect(db_session, test_user)
    respx.post(EPIC_OAUTH_URL).mock(return_value=httpx.Response(200, json=_TOKENS))
    respx.get(EPIC_LIBRARY_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "records": [
                    {"namespace": "ns1", "catalogItemId": "android-owned", "platform": ["Android"]},
                    {"namespace": "ns1", "catalogItemId": "win-and-android", "platform": ["Win32", "Android"]},
                ]
            },
        )
    )
    respx.get(EPIC_CATALOG_URL.format(namespace="ns1")).mock(
        return_value=httpx.Response(
            200,
            json={
                "android-owned": {
                    "title": "Android Owned",
                    "categories": [{"path": "games"}],
                    "releaseInfo": [{"platformTag": "Windows"}],
                },
                "win-and-android": {
                    "title": "Win And Android",
                    "categories": [{"path": "games"}],
                    "releaseInfo": [{"platformTag": "Windows"}],
                },
            },
        )
    )
    _fake_igdb(monkeypatch, {})

    epic_jobs.run(lambda: db_session)

    entries = {e.epic_catalog_item_id: e for e in db_session.query(EpicLibraryEntry).all()}
    assert entries["android-owned"].platform.slug == "android"
    assert entries["android-owned"].platform.igdb_id == 34
    assert entries["win-and-android"].platform_id is None


@respx.mock
def test_import_recovers_112_operator_as_two_rows_via_the_single_item_fallback(
    db_session, test_user, monkeypatch
):
    # Live result (Dec 1, 2026): the bulk lookup omits both 112 Operator
    # listings, but the single-item endpoint returns them. The import must
    # recover both as catalog games — the PC listing on the picked/default
    # (PC) platform with its cover, the Android listing on Android — instead
    # of surfacing them as coverless rows or dropping them.
    pc_id = "52267ea31a9b4cac92baff60b438fb69"
    android_id = "4a745d3bf3954dc3ac395434b9a9a37a"
    _connect(db_session, test_user)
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
    _fake_igdb(monkeypatch, {})

    epic_jobs.run(lambda: db_session)

    entries = {e.epic_catalog_item_id: e for e in db_session.query(EpicLibraryEntry).all()}
    assert set(entries) == {pc_id, android_id}
    assert (entries[pc_id].epic_name, entries[pc_id].epic_cover_url) == (
        "112 Operator",
        "https://cdn.epic.test/112-pc-tall.jpg",
    )
    assert entries[pc_id].platform_id is None
    assert (entries[android_id].epic_name, entries[android_id].epic_cover_url) == (
        "112 Operator",
        "https://cdn.epic.test/112-android-tall.jpg",
    )
    assert entries[android_id].platform.slug == "android"
    assert entries[android_id].platform.igdb_id == 34


def test_reimport_re_resolves_and_a_tagless_run_keeps_the_decision(db_session, test_user, monkeypatch):
    _connect(db_session, test_user)
    _fake_igdb(monkeypatch, {})

    _fake_library(monkeypatch, [_owned("game", "Game", ["Android"])])
    epic_jobs.run(lambda: db_session)
    assert db_session.query(EpicLibraryEntry).one().platform.slug == "android"

    # A run with no usable tags (flaky catalog response) must not erase the decision.
    _fake_library(monkeypatch, [_owned("game", "Game")])
    epic_jobs.run(lambda: db_session)
    assert db_session.query(EpicLibraryEntry).one().platform.slug == "android"

    # ...but tags that now say Windows send it back to the picked/default platform.
    _fake_library(monkeypatch, [_owned("game", "Game", ["Windows", "Android"])])
    epic_jobs.run(lambda: db_session)
    assert db_session.query(EpicLibraryEntry).one().platform_id is None


# --- the entries response -----------------------------------------------------------


def test_entries_report_the_effective_landing_platform(auth_client, db_session):
    game = _game(db_session, "Tagged", igdb_id=1)
    android = epic_service.resolve_tag_platform(db_session, ["Android"])
    _entry(db_session, "a", game, android)
    _entry(db_session, "b", _game(db_session, "Untagged", igdb_id=2))

    rows = {row["epicCatalogItemId"]: row for row in auth_client.get("/api/integrations/epic/entries").json()}

    assert rows["a"]["platformName"] == "Android"
    assert rows["b"]["platformName"] == "PC (Microsoft Windows)"


# --- dual listings: one game, one entry per platform -----------------------------------


def _dual_listing(db_session, name="112 Operator"):
    """A game with its PC and Android Epic entries, like 112 Operator: the PC
    entry carries no stored platform (its tags say Windows, so the picked/default
    platform governs), the Android entry carries the Android row."""
    game = _game(db_session, name, igdb_id=1)
    android = epic_service.resolve_tag_platform(db_session, ["Android"])
    pc_entry = _entry(db_session, "item-pc", game)
    android_entry = _entry(db_session, "item-android", game, android)
    return game, pc_entry, android_entry


def _statuses(db_session):
    return {w.entry.epic_catalog_item_id: w.status for w in epic_service.list_entries(db_session)}


def _copy_platform_slugs(db_session, game_id):
    return sorted(
        db_session.get(Platform, item.platform_id).slug
        for item in db_session.query(LibraryItem).filter_by(game_id=game_id).all()
    )


def test_link_custom_game_links_a_second_entry_to_the_same_game(db_session):
    game = _game(db_session, "Custom", igdb_id=1)
    _entry(db_session, "item-a", game)
    _entry(db_session, "item-b", None)

    epic_service.link_custom_game(db_session, "item-b", game.id)

    assert db_session.query(EpicLibraryEntry).filter_by(game_id=game.id).count() == 2


def test_sync_creates_one_copy_per_platform_for_dual_listings(db_session, test_user):
    game, _, _ = _dual_listing(db_session)

    epic_service.sync_entries(db_session, ["item-pc"])

    [item] = db_session.query(LibraryItem).all()
    assert item.status == LibraryStatus.OWNED
    assert item.format == MediaFormat.DIGITAL
    assert item.digital_storefront == "Epic Games Store"
    assert _copy_platform_slugs(db_session, game.id) == ["win"]
    # The PC entry is done; the Android entry still needs its own copy — a PC
    # copy does not satisfy it.
    assert _statuses(db_session) == {
        "item-pc": epic_service.EpicEntryStatus.UP_TO_DATE,
        "item-android": epic_service.EpicEntryStatus.NEW,
    }

    epic_service.sync_entries(db_session, ["item-android"])

    items = db_session.query(LibraryItem).all()
    assert len(items) == 2
    assert _copy_platform_slugs(db_session, game.id) == ["android", "win"]
    assert all(
        item.status == LibraryStatus.OWNED
        and item.format == MediaFormat.DIGITAL
        and item.digital_storefront == "Epic Games Store"
        for item in items
    )
    assert _statuses(db_session) == {
        "item-pc": epic_service.EpicEntryStatus.UP_TO_DATE,
        "item-android": epic_service.EpicEntryStatus.UP_TO_DATE,
    }


def test_resyncing_dual_listings_is_idempotent(db_session, test_user):
    game, _, _ = _dual_listing(db_session)

    epic_service.sync_entries(db_session, ["item-pc", "item-android"])
    assert db_session.query(LibraryItem).count() == 2

    epic_service.sync_entries(db_session, ["item-pc", "item-android"])

    assert db_session.query(LibraryItem).count() == 2
    assert _copy_platform_slugs(db_session, game.id) == ["android", "win"]


def test_a_repointed_copy_is_left_alone_and_its_platform_copy_is_recreated(db_session, test_user):
    # Chosen behaviour: Epic sync never moves or deletes copies. A copy the user
    # repointed away from its entry's platform belongs to no entry, so the next
    # sync recreates the entry's own platform copy — and the repointed copy is
    # left exactly where the user put it. Re-syncing after that is a no-op.
    game, pc_entry, android_entry = _dual_listing(db_session)
    epic_service.sync_entries(db_session, ["item-pc", "item-android"])
    assert db_session.query(LibraryItem).count() == 2

    pc = platform_repository.get_or_create_by_igdb(
        db_session, igdb_id=6, name="PC (Microsoft Windows)", slug="win", abbreviation="PC"
    )
    [pc_item] = db_session.query(LibraryItem).filter_by(game_id=game.id, platform_id=pc.id).all()
    pc_item.platform_id = android_entry.platform_id
    db_session.commit()

    assert _statuses(db_session) == {
        "item-pc": epic_service.EpicEntryStatus.NEW,
        "item-android": epic_service.EpicEntryStatus.UP_TO_DATE,
    }

    epic_service.sync_entries(db_session, ["item-pc", "item-android"])

    assert db_session.query(LibraryItem).filter_by(game_id=game.id).count() == 3
    assert _copy_platform_slugs(db_session, game.id) == ["android", "android", "win"]

    epic_service.sync_entries(db_session, ["item-pc", "item-android"])
    assert db_session.query(LibraryItem).filter_by(game_id=game.id).count() == 3


def test_a_backup_restore_forgets_each_entrys_landing_platform(auth_client, db_session):
    from tests.test_backup_routes import _upload_backup, _wait_for_restore_completion

    android = epic_service.resolve_tag_platform(db_session, ["Android"])
    _entry(db_session, "item-1", None, android)

    _upload_backup(auth_client, {"version": 1, "exported_at": "2026-01-01T00:00:00+00:00"})
    assert _wait_for_restore_completion(auth_client)["status"] == "completed"

    db_session.expire_all()
    # A restore renumbers platforms; the next Import works the platform out again.
    assert db_session.query(EpicLibraryEntry).one().platform_id is None
