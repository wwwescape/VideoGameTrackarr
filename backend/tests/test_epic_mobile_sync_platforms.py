"""Epic Android/iOS linking platforms: the two extra pickers under the Epic
integration. An Android-only title lands on the picked Android platform when
one is set (else the IGDB Android row); same for iOS. Windows/default and Mac
behaviour is unchanged, and a pick only ever steers future syncs."""

from app.models.catalog import Game, GameCategory, Platform
from app.models.epic import EpicLibraryEntry
from app.models.library import LibraryItem, LibraryStatus, MediaFormat
from app.repositories import platform_repository
from app.services import epic_service

ANDROID = "/api/integrations/epic/sync-platform/android"
IOS = "/api/integrations/epic/sync-platform/ios"


def _seed_platform(db_session, name, slug):
    platform = Platform(name=name, slug=slug)
    db_session.add(platform)
    db_session.commit()
    return platform


def _game(db_session, name: str, igdb_id: int) -> Game:
    game = Game(igdb_id=igdb_id, name=name, slug=name.lower().replace(" ", "-"), category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game


def _entry(db_session, catalog_item_id: str, game: Game, platform: Platform | None = None) -> EpicLibraryEntry:
    entry = EpicLibraryEntry(
        epic_catalog_item_id=catalog_item_id,
        epic_namespace=f"ns-{catalog_item_id}",
        epic_name=catalog_item_id,
        game_id=game.id,
        platform_id=platform.id if platform else None,
    )
    db_session.add(entry)
    db_session.commit()
    return entry


# --- routes ---------------------------------------------------------------------------


def test_mobile_sync_platform_routes_require_auth(client):
    assert client.put(ANDROID, json={"platformId": 1}).status_code == 401
    assert client.put(IOS, json={"platformId": 1}).status_code == 401


def test_mobile_sync_platform_status_starts_unset(auth_client):
    status = auth_client.get("/api/integrations").json()
    assert status["epicAndroidSyncPlatformId"] is None
    assert status["epicIosSyncPlatformId"] is None


def test_set_mobile_sync_platforms_persists_per_kind(auth_client, db_session):
    deck = _seed_platform(db_session, "Steam Deck", "steam-deck")
    phone = _seed_platform(db_session, "Phone", "phone")

    android = auth_client.put(ANDROID, json={"platformId": deck.id})
    assert android.status_code == 200
    assert android.json()["epicAndroidSyncPlatformId"] == deck.id

    ios = auth_client.put(IOS, json={"platformId": phone.id})
    assert ios.status_code == 200
    assert ios.json()["epicIosSyncPlatformId"] == phone.id

    status = auth_client.get("/api/integrations").json()
    assert status["epicAndroidSyncPlatformId"] == deck.id
    assert status["epicIosSyncPlatformId"] == phone.id


def test_clear_mobile_sync_platform_with_null(auth_client, db_session):
    deck = _seed_platform(db_session, "Steam Deck", "steam-deck")
    auth_client.put(ANDROID, json={"platformId": deck.id})

    response = auth_client.put(ANDROID, json={"platformId": None})

    assert response.status_code == 200
    assert response.json()["epicAndroidSyncPlatformId"] is None
    assert auth_client.get("/api/integrations").json()["epicAndroidSyncPlatformId"] is None


def test_set_mobile_sync_platform_rejects_unknown_id(auth_client):
    for url, key in ((ANDROID, "epicAndroidSyncPlatformId"), (IOS, "epicIosSyncPlatformId")):
        response = auth_client.put(url, json={"platformId": 99999})
        assert response.status_code == 400
        assert "Platform 99999 not found" in response.json()["detail"]
        # The failed set must not have stuck.
        assert auth_client.get("/api/integrations").json()[key] is None


def test_set_mobile_sync_platform_leaves_the_other_pick_and_the_main_pick_alone(
    auth_client, db_session
):
    mac = _seed_platform(db_session, "Mac", "mac")
    auth_client.put("/api/integrations/epic/sync-platform", json={"platformId": mac.id})
    auth_client.put(IOS, json={"platformId": mac.id})

    auth_client.put(ANDROID, json={"platformId": mac.id})

    status = auth_client.get("/api/integrations").json()
    assert status["epicSyncPlatformId"] == mac.id
    assert status["epicAndroidSyncPlatformId"] == mac.id
    assert status["epicIosSyncPlatformId"] == mac.id

    auth_client.put(ANDROID, json={"platformId": None})
    status = auth_client.get("/api/integrations").json()
    assert status["epicAndroidSyncPlatformId"] is None
    assert status["epicIosSyncPlatformId"] == mac.id
    assert status["epicSyncPlatformId"] == mac.id


# --- tag resolution ---------------------------------------------------------------------


def test_android_pick_is_used_when_set(db_session, test_user):
    deck = _seed_platform(db_session, "Steam Deck", "steam-deck")
    test_user.epic_android_sync_platform_id = deck.id
    db_session.commit()

    assert epic_service.resolve_tag_platform(db_session, ["Android"]).id == deck.id


def test_android_falls_back_to_the_igdb_row_when_unset(db_session, test_user):
    platform = epic_service.resolve_tag_platform(db_session, ["Android"])

    assert (platform.name, platform.slug, platform.igdb_id) == ("Android", "android", 34)


def test_ios_pick_is_used_when_set(db_session, test_user):
    phone = _seed_platform(db_session, "Phone", "phone")
    test_user.epic_ios_sync_platform_id = phone.id
    db_session.commit()

    assert epic_service.resolve_tag_platform(db_session, ["iOS"]).id == phone.id


def test_ios_falls_back_to_the_igdb_row_when_unset(db_session, test_user):
    platform = epic_service.resolve_tag_platform(db_session, ["iOS"])

    assert (platform.name, platform.slug, platform.igdb_id) == ("iOS", "ios", 39)


def test_android_pick_does_not_move_ios_titles_and_vice_versa(db_session, test_user):
    deck = _seed_platform(db_session, "Steam Deck", "steam-deck")
    phone = _seed_platform(db_session, "Phone", "phone")
    test_user.epic_android_sync_platform_id = deck.id
    test_user.epic_ios_sync_platform_id = phone.id
    db_session.commit()

    assert epic_service.resolve_tag_platform(db_session, ["Android"]).id == deck.id
    assert epic_service.resolve_tag_platform(db_session, ["iOS"]).id == phone.id


def test_mobile_picks_leave_windows_and_mac_titles_alone(db_session, test_user):
    deck = _seed_platform(db_session, "Steam Deck", "steam-deck")
    test_user.epic_android_sync_platform_id = deck.id
    test_user.epic_ios_sync_platform_id = deck.id
    db_session.commit()

    assert epic_service.resolve_tag_platform(db_session, ["Windows"]) is None
    assert epic_service.resolve_tag_platform(db_session, ["Windows", "Android"]) is None
    assert epic_service.resolve_tag_platform(db_session, []) is None
    mac = epic_service.resolve_tag_platform(db_session, ["Mac"])
    assert (mac.name, mac.slug, mac.igdb_id) == ("Mac", "mac", 14)


def test_a_deleted_mobile_pick_falls_back_to_the_igdb_row(db_session, test_user):
    deck = _seed_platform(db_session, "Steam Deck", "steam-deck")
    test_user.epic_android_sync_platform_id = deck.id
    db_session.commit()
    db_session.delete(deck)
    db_session.commit()

    platform = epic_service.resolve_tag_platform(db_session, ["Android"])

    assert (platform.name, platform.slug, platform.igdb_id) == ("Android", "android", 34)


# --- sync landing platform ----------------------------------------------------------------


def test_sync_lands_an_android_only_title_on_the_picked_platform(db_session, test_user):
    game = _game(db_session, "Android Picked", igdb_id=1)
    deck = _seed_platform(db_session, "Steam Deck", "steam-deck")
    test_user.epic_android_sync_platform_id = deck.id
    db_session.commit()
    platform = epic_service.resolve_tag_platform(db_session, ["Android"])
    _entry(db_session, "item-1", game, platform)

    epic_service.sync_entries(db_session, ["item-1"])

    [item] = db_session.query(LibraryItem).all()
    assert item.platform_id == deck.id
    assert item.digital_storefront == "Epic Games Store"


def test_sync_lands_an_ios_only_title_on_the_picked_platform(db_session, test_user):
    game = _game(db_session, "iOS Picked", igdb_id=1)
    phone = _seed_platform(db_session, "Phone", "phone")
    test_user.epic_ios_sync_platform_id = phone.id
    db_session.commit()
    platform = epic_service.resolve_tag_platform(db_session, ["iOS"])
    _entry(db_session, "item-1", game, platform)

    epic_service.sync_entries(db_session, ["item-1"])

    [item] = db_session.query(LibraryItem).all()
    assert item.platform_id == phone.id


def test_sync_lands_untagged_titles_on_the_main_pick_not_a_mobile_pick(db_session, test_user):
    game = _game(db_session, "Untagged", igdb_id=1)
    mac = epic_service.resolve_tag_platform(db_session, ["Mac"])
    deck = _seed_platform(db_session, "Steam Deck", "steam-deck")
    test_user.epic_sync_platform_id = mac.id
    test_user.epic_android_sync_platform_id = deck.id
    test_user.epic_ios_sync_platform_id = deck.id
    db_session.commit()
    _entry(db_session, "item-1", game)

    epic_service.sync_entries(db_session, ["item-1"])

    [item] = db_session.query(LibraryItem).all()
    assert item.platform_id == mac.id


def test_a_mobile_pick_never_repoints_an_already_synced_copy(db_session, test_user):
    game = _game(db_session, "Synced", igdb_id=1)
    pc = platform_repository.get_or_create_by_igdb(
        db_session, igdb_id=6, name="PC (Microsoft Windows)", slug="win", abbreviation="PC"
    )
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
    deck = _seed_platform(db_session, "Steam Deck", "steam-deck")
    test_user.epic_android_sync_platform_id = deck.id
    db_session.commit()
    android = epic_service.resolve_tag_platform(db_session, ["Android"])
    _entry(db_session, "item-1", game, android)

    epic_service.sync_entries(db_session, ["item-1"])

    # The PC copy keeps its platform — sync never repoints — and the entry
    # creates its own copy on the picked mobile platform instead of claiming it.
    items = db_session.query(LibraryItem).order_by(LibraryItem.id).all()
    assert len(items) == 2
    assert items[0].platform_id == pc.id
    assert items[1].platform_id == deck.id
