import enum
from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.models.catalog import Platform
from app.models.epic import EpicLibraryEntry
from app.models.library import LibraryItem, LibraryStatus, MediaFormat
from app.models.system import User
from app.repositories import epic_repository, game_repository, library_item_repository, platform_repository
from app.services import integrations_service, library_service
from app.services.epic_client import (
    EPIC_LOGIN_URL,
    EpicClient,
    EpicNotConnectedError,
    extract_code,
)
from app.services.exceptions import NotFoundError

# The storefront label the copy dialog offers (see storefront_matching.py), so price tracking
# and the PC · Epic Games Store card pick these copies up.
EPIC_STOREFRONT = "Epic Games Store"


class EpicEntryStatus(enum.StrEnum):
    # Same as GOG: no playtime to bring over, so a matched game is either not in the
    # collection as an Epic copy yet (NEW) or already is (UP_TO_DATE).
    NO_MATCH = "no_match"
    NEW = "new"
    UP_TO_DATE = "up_to_date"
    IGNORED = "ignored"


@dataclass
class EpicEntryWithStatus:
    entry: EpicLibraryEntry
    status: EpicEntryStatus


# IGDB's platform ids for the platforms Epic's catalog tags can name. Windows is 6
# (PC_IGDB_PLATFORM_ID in steam_service.py, used for the Epic default); Mac, Android
# and iOS use the same well-known IGDB ids. Verified against the tree: no in-tree
# reference contradicts them, the ITAD eligible slugs confirm "mac"/"android" as
# IGDB slugs, and game_service passes IGDB's own platform ids straight through
# get_or_create_by_igdb — so these only ever have to match IGDB's catalog, and a
# row IGDB itself already created (by id, or by bare slug) is reused, never duplicated.
_MAC_IGDB_PLATFORM_ID = 14
_ANDROID_IGDB_PLATFORM_ID = 34
_IOS_IGDB_PLATFORM_ID = 39

# Epic's platformTag values, lowercased: "macOS" is accepted as a Mac alias alongside
# "Mac" because the store names the platform both ways.
_MAC_TAGS = frozenset({"mac", "macos"})


def resolve_tag_platform(db: Session, platform_tags: list[str]) -> Platform | None:
    """The platform Epic's catalog tags move this title to, or None when the tags leave
    it on the picked/default platform: Windows present — a title released for both PC
    and mobile is a PC game in this library — or no usable tags at all. Only a
    mobile-only or Mac-only title moves, Android before iOS before Mac. A mobile-only
    title lands on the platform picked for that kind under the Epic integration when
    one is set, else the IGDB Android / iOS row."""
    tags = {tag.strip().lower() for tag in platform_tags or [] if isinstance(tag, str)}
    if not tags or "windows" in tags:
        return None
    if "android" in tags:
        picked = integrations_service.resolve_epic_mobile_platform(db, "android")
        if picked is not None:
            return picked
        return platform_repository.get_or_create_by_igdb(
            db, igdb_id=_ANDROID_IGDB_PLATFORM_ID, name="Android", slug="android", abbreviation="Android"
        )
    if "ios" in tags:
        picked = integrations_service.resolve_epic_mobile_platform(db, "ios")
        if picked is not None:
            return picked
        return platform_repository.get_or_create_by_igdb(
            db, igdb_id=_IOS_IGDB_PLATFORM_ID, name="iOS", slug="ios", abbreviation="iOS"
        )
    if tags & _MAC_TAGS:
        return platform_repository.get_or_create_by_igdb(
            db, igdb_id=_MAC_IGDB_PLATFORM_ID, name="Mac", slug="mac", abbreviation="Mac"
        )
    return None


def tags_include_windows(platform_tags: list[str]) -> bool:
    """Whether the tags name Windows. The import re-resolves the entry's platform on
    every run, and a title whose tags now say Windows goes back to the picked/default
    platform (stored platform cleared) instead of keeping a stale mobile/Mac row."""
    return any(isinstance(tag, str) and tag.strip().lower() == "windows" for tag in platform_tags or [])


def effective_platform(db: Session, entry: EpicLibraryEntry) -> Platform:
    """The platform an entry's copy will land on when synced: the platform the catalog
    tags decided, when one is stored (and the row still exists), else the platform
    picked for Epic Store Sync — PC (Microsoft Windows) when none is picked."""
    return entry.platform or integrations_service.resolve_sync_platform(db, "epic")


def list_entries(db: Session) -> list[EpicEntryWithStatus]:
    """Every cached Epic entry with its status — the Epic Store Sync table, NO_MATCH and
    ignored entries too, like GOG Sync."""
    return [_with_status(db, entry) for entry in epic_repository.list_all_entries(db)]


def sync_entries(db: Session, catalog_item_ids: list[str]) -> dict[str, Any]:
    """The explicit, confirmed "Sync" from the Epic Store Sync page: adds an owned
    Digital/Epic Games Store copy for each matched game that doesn't have one on that
    entry's platform. One game sold as separate per-platform listings gets one copy
    per platform. A NO_MATCH or already-synced id is a harmless no-op, so a bulk
    selection never fails on such a row."""
    synced = 0
    failures: list[dict[str, Any]] = []
    for catalog_item_id in catalog_item_ids:
        try:
            entry = _require_entry(db, catalog_item_id)
            if entry.game_id is not None and entry.game is not None:
                _sync_one(db, entry)
                db.commit()
            synced += 1
        except Exception as exc:  # noqa: BLE001 - one bad id must not abort the batch
            db.rollback()
            failures.append({"epicCatalogItemId": catalog_item_id, "error": str(exc)})
    return {"synced": synced, "failed": len(failures), "failures": failures}


def ignore_entry(db: Session, catalog_item_id: str) -> EpicEntryWithStatus:
    return _set_ignored(db, catalog_item_id, True)


def unignore_entry(db: Session, catalog_item_id: str) -> EpicEntryWithStatus:
    """Brings an ignored entry back with its recalculated status. One ignored before IGDB
    matched it stays NO_MATCH until the next Import."""
    return _set_ignored(db, catalog_item_id, False)


def ignore_entries(db: Session, catalog_item_ids: list[str]) -> dict[str, Any]:
    ignored = 0
    failures: list[dict[str, Any]] = []
    for catalog_item_id in catalog_item_ids:
        try:
            _set_ignored(db, catalog_item_id, True)
            ignored += 1
        except Exception as exc:  # noqa: BLE001 - one bad id must not abort the batch
            db.rollback()
            failures.append({"epicCatalogItemId": catalog_item_id, "error": str(exc)})
    return {"ignored": ignored, "failed": len(failures), "failures": failures}


def relink_entry(db: Session, catalog_item_id: str, game_id: int) -> EpicEntryWithStatus:
    """Points an entry at a different game, for when IGDB's Epic mapping is wrong or missing.
    Several Epic entries may point at the same game: one game is sold as separate
    per-platform listings (PC, Android, iOS), each its own owned copy on its platform —
    so, unlike the other stores, there is no already-linked conflict here."""
    entry = _require_entry(db, catalog_item_id)
    if game_repository.get_game(db, game_id) is None:
        raise NotFoundError(f"Game {game_id} not found")
    epic_repository.set_game_id(db, entry, game_id)
    db.commit()
    return _with_status(db, entry)


def unlink_entry(db: Session, catalog_item_id: str) -> EpicEntryWithStatus:
    entry = _require_entry(db, catalog_item_id)
    epic_repository.set_game_id(db, entry, None)
    db.commit()
    return _with_status(db, entry)


def link_custom_game(db: Session, catalog_item_id: str, game_id: int) -> None:
    """Best-effort link from "Add as custom game". A missing entry is a silent no-op:
    linking is a bonus, not a requirement for creating the game. Several Epic entries
    may point at the same game (the per-platform listings of one title), so a game
    another Epic entry already claims is linked too. The caller commits."""
    entry = epic_repository.get_entry(db, catalog_item_id)
    if entry is not None and entry.game_id is None:
        epic_repository.set_game_id(db, entry, game_id)


def _set_ignored(db: Session, catalog_item_id: str, ignored: bool) -> EpicEntryWithStatus:
    entry = _require_entry(db, catalog_item_id)
    epic_repository.set_ignored(db, entry, ignored)
    db.commit()
    return _with_status(db, entry)


def _find_epic_library_item(db: Session, game_id: int, platform_id: int) -> LibraryItem | None:
    """The owned copy Epic Store Sync is responsible for on one platform (Digital,
    storefront Epic Games Store). One game is sold as separate per-platform listings,
    so each entry owns the copy on its own effective platform — a PC copy does not
    satisfy the Android entry, and vice versa. A copy the user repointed to another
    platform is not found here: it belongs to no entry, and the entry's own platform
    copy is recreated on the next sync instead (sync never moves or deletes copies)."""
    return next(
        (
            item
            for item in library_item_repository.list_library_items(db, game_id, status=LibraryStatus.OWNED)
            if item.format == MediaFormat.DIGITAL
            and item.digital_storefront == EPIC_STOREFRONT
            and item.platform_id == platform_id
        ),
        None,
    )


def _sync_one(db: Session, entry: EpicLibraryEntry) -> None:
    # New copies land on the platform the entry's catalog tags decided (mobile/
    # Mac-only titles), else the platform picked for Epic Store Sync — PC
    # (Microsoft Windows) when none is picked; the user can repoint it.
    # Already-synced copies are never repointed.
    platform = effective_platform(db, entry)
    if _find_epic_library_item(db, entry.game_id, platform.id) is None:
        library_service.add_library_item(
            db,
            entry.game_id,
            platform_id=platform.id,
            status=LibraryStatus.OWNED,
            format=MediaFormat.DIGITAL,
            digital_storefront=EPIC_STOREFRONT,
        )


def _with_status(db: Session, entry: EpicLibraryEntry) -> EpicEntryWithStatus:
    if entry.dismissed:
        return EpicEntryWithStatus(entry, EpicEntryStatus.IGNORED)
    if entry.game_id is None or entry.game is None:
        return EpicEntryWithStatus(entry, EpicEntryStatus.NO_MATCH)
    if _find_epic_library_item(db, entry.game_id, effective_platform(db, entry).id) is None:
        return EpicEntryWithStatus(entry, EpicEntryStatus.NEW)
    return EpicEntryWithStatus(entry, EpicEntryStatus.UP_TO_DATE)


def _require_entry(db: Session, catalog_item_id: str) -> EpicLibraryEntry:
    entry = epic_repository.get_entry(db, catalog_item_id)
    if entry is None:
        raise NotFoundError(f"Epic game {catalog_item_id} not found")
    return entry


def get_store_details(db: Session, catalog_item_id: str) -> dict[str, Any]:
    """Name and box art for "Add as custom game", from what the last Import cached: Epic's
    catalog needs a sign-in, so it's never called on demand."""
    entry = _require_entry(db, catalog_item_id)
    return {"name": entry.epic_name, "summary": None, "cover_url": entry.epic_cover_url}


# ---------------------------------------------------------------------------
# The connected Epic account. The refresh token never leaves the server: the status only
# says whether Epic is connected and as whom.
# ---------------------------------------------------------------------------


def get_status(user: User) -> dict[str, Any]:
    return {
        "connected": bool(user.epic_refresh_token),
        "display_name": user.epic_display_name,
        "login_url": EPIC_LOGIN_URL,
    }


async def connect(db: Session, user: User, pasted: str) -> User:
    """Swaps the code from Epic's sign-in page for tokens and saves the account. The user
    pastes the page's whole JSON (or just the code). The display name comes with the tokens."""
    tokens = await EpicClient.exchange_code(extract_code(pasted))
    user.epic_refresh_token = tokens.refresh_token
    user.epic_account_id = tokens.account_id
    user.epic_display_name = tokens.display_name
    db.commit()
    db.refresh(user)
    return user


def disconnect(db: Session, user: User) -> User:
    """Forgets the Epic account. Cached entries stay, like GOG's, so reconnecting doesn't
    lose ignores or relinks."""
    user.epic_refresh_token = None
    user.epic_account_id = None
    user.epic_display_name = None
    db.commit()
    db.refresh(user)
    return user


def client_for_user(user: User) -> EpicClient:
    if not user.epic_refresh_token:
        raise EpicNotConnectedError("Epic isn't connected yet — connect it in Settings → Integrations")
    return EpicClient(refresh_token=user.epic_refresh_token)


def save_rotated_token(db: Session, user: User, client: EpicClient) -> None:
    """Epic returns a new refresh token on every refresh, so save it back after any
    authenticated call, or the next call would use a spent one."""
    if client.refresh_token and client.refresh_token != user.epic_refresh_token:
        user.epic_refresh_token = client.refresh_token
        db.commit()
