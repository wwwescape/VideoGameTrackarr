"""Settings → General → Danger Zone: clear one kind of your data, or reset the game library,
the hardware or everything. Each says exactly what it removes; the three resets take a
safety snapshot first (backup_service.write_safety_snapshot), restorable like any backup.
Your account, settings and integration setup are never touched."""

import enum
from dataclasses import dataclass, field

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.models.catalog import Collection, Franchise, Game
from app.models.connector import ConnectorGame
from app.models.epic import EpicLibraryEntry
from app.models.events import EventGame
from app.models.gog import GogDownload, GogLibraryEntry, GogWishlistEntry
from app.models.hardware import (
    Accessory,
    AccessoryAccessoryLink,
    AccessoryCompatibility,
    AccessoryDeviceLink,
    AccessoryNote,
    AccessoryTag,
    Device,
    DeviceNote,
    DeviceTag,
    UserAccessory,
    UserDevice,
)
from app.models.igdb_import import IgdbImportEntry
from app.models.itad import ItadPriceCache
from app.models.library import GameDocument, GameProgress, GameTag, Note, PlaySession, Tag
from app.models.platprices import PlatPricesCache
from app.models.steam import SteamLibraryEntry, SteamWishlistEntry
from app.models.toys_to_life import ToysToLifeCopy, ToysToLifeItem, ToysToLifeNote, ToysToLifeTag
from app.repositories import game_repository
from app.services import (
    backup_service,
    gog_download_service,
    hardware_document_service,
    rom_service,
    toys_to_life_document_service,
    upload_service,
)
from app.services.document_files import GUIDE_STORE, HARDWARE_STORE
from app.services.exceptions import ConflictError


class DangerZoneAction(enum.Enum):
    CLEAR_PROGRESS = "clear_progress"
    CLEAR_RATINGS = "clear_ratings"
    CLEAR_NOTES = "clear_notes"
    CLEAR_GUIDES = "clear_guides"
    CLEAR_DOCUMENTS = "clear_documents"
    CLEAR_TAGS = "clear_tags"
    CLEAR_SYNC_CACHES = "clear_sync_caches"
    RESET_LIBRARY = "reset_library"
    RESET_HARDWARE = "reset_hardware"
    RESET_EVERYTHING = "reset_everything"


# The ones that need RESET typed and take a safety snapshot first.
RESET_ACTIONS = {DangerZoneAction.RESET_LIBRARY, DangerZoneAction.RESET_HARDWARE, DangerZoneAction.RESET_EVERYTHING}
RESET_CONFIRMATION = "RESET"


@dataclass
class DangerZoneResult:
    # How many of each kind were removed (or cleared), e.g. {"games": 12}.
    removed: dict[str, int] = field(default_factory=dict)
    safety_snapshot_path: str | None = None


def run(db: Session, action: DangerZoneAction, confirmation: str | None = None) -> DangerZoneResult:
    if action in RESET_ACTIONS and confirmation != RESET_CONFIRMATION:
        raise ConflictError(f"Type {RESET_CONFIRMATION} to confirm")
    result = DangerZoneResult()
    if action in RESET_ACTIONS:
        result.safety_snapshot_path = str(backup_service.write_safety_snapshot(db, label=f"reset-{action.value}"))

    rom_files: list[str] = []
    uploads: list[str | None] = []
    if action is DangerZoneAction.CLEAR_PROGRESS:
        _clear_progress(db, result)
    elif action is DangerZoneAction.CLEAR_RATINGS:
        _clear_ratings(db, result)
    elif action is DangerZoneAction.CLEAR_NOTES:
        _clear_notes(db, result)
    elif action is DangerZoneAction.CLEAR_GUIDES:
        _clear_guides(db, result)
    elif action is DangerZoneAction.CLEAR_DOCUMENTS:
        _clear_documents(db, result)
    elif action is DangerZoneAction.CLEAR_TAGS:
        _clear_tags(db, result)
    elif action is DangerZoneAction.CLEAR_SYNC_CACHES:
        _clear_sync_caches(db, result)
    elif action is DangerZoneAction.RESET_LIBRARY:
        rom_files, uploads = _reset_library(db, result)
    elif action is DangerZoneAction.RESET_HARDWARE:
        uploads = _reset_hardware(db, result)
    else:
        rom_files, uploads = _reset_library(db, result)
        uploads += _reset_hardware(db, result)
        _clear_tags(db, result)
        _reset_toys_to_life(db, result)
        _clear_sync_caches(db, result, keep_ignored=False)
    db.commit()

    # Files go only once the rows are gone for good.
    rom_service.delete_files(rom_files)
    for url in uploads:
        upload_service.delete_if_local_upload(url)
    gog_download_service.prune_orphan_files(db)
    if action in (DangerZoneAction.CLEAR_GUIDES, DangerZoneAction.RESET_LIBRARY, DangerZoneAction.RESET_EVERYTHING):
        # Every guide row is gone, so nothing in the folder is still wanted.
        GUIDE_STORE.clear_folder()
    if action in (DangerZoneAction.CLEAR_DOCUMENTS, DangerZoneAction.RESET_EVERYTHING):
        # Every device, accessory and Toys-to-Life document is gone too.
        HARDWARE_STORE.clear_folder()
    return result


def _count(db: Session, statement) -> int:
    """Runs a bulk delete/update and returns how many rows it changed."""
    return db.execute(statement).rowcount or 0


def _clear_progress(db: Session, result: DangerZoneResult) -> None:
    """Play status, playtime, dates and reviews (each platform's progress) and play sessions."""
    result.removed["progress"] = _count(db, delete(GameProgress))
    result.removed["playSessions"] = _count(db, delete(PlaySession))


def _clear_ratings(db: Session, result: DangerZoneResult) -> None:
    """Your star rating on every game and Toys-to-Life pack."""
    result.removed["ratings"] = _count(
        db, update(Game).where(Game.user_rating.is_not(None)).values(user_rating=None)
    ) + _count(db, update(ToysToLifeItem).where(ToysToLifeItem.user_rating.is_not(None)).values(user_rating=None))


def _clear_notes(db: Session, result: DangerZoneResult) -> None:
    """Every note on a game, device, accessory or Toys-to-Life pack. A copy's own short notes
    field stays."""
    result.removed["notes"] = (
        _count(db, delete(Note))
        + _count(db, delete(DeviceNote))
        + _count(db, delete(AccessoryNote))
        + _count(db, delete(ToysToLifeNote))
    )


def _clear_guides(db: Session, result: DangerZoneResult) -> None:
    """Every guide, cheat, manual, receipt and other document on every game, files and links
    alike."""
    result.removed["guides"] = _count(db, delete(GameDocument))


def _clear_documents(db: Session, result: DangerZoneResult) -> None:
    """Every manual, receipt and other document on every device, accessory and Toys-to-Life
    pack, files and links alike (a game's documents go with Clear guides, cheats & more)."""
    hardware = hardware_document_service.delete_all(db)
    result.removed["documents"] = hardware + toys_to_life_document_service.delete_all(db)


def _clear_tags(db: Session, result: DangerZoneResult) -> None:
    """Every tag, and every game, device, accessory and Toys-to-Life pack it was on."""
    db.execute(delete(GameTag))
    db.execute(delete(DeviceTag))
    db.execute(delete(AccessoryTag))
    db.execute(delete(ToysToLifeTag))
    result.removed["tags"] = result.removed.get("tags", 0) + _count(db, delete(Tag))


def _clear_sync_caches(db: Session, result: DangerZoneResult, keep_ignored: bool = True) -> None:
    """Steam Sync's and GOG Sync's libraries and wishlists, Epic Store Sync's library, IGDB
    Import's matches and the price caches — all fetched again on their next run. Ignoring a
    game there is your choice, not cached data, so those rows stay (except for Reset
    everything)."""
    removed = 0
    for model, flag in (
        (SteamLibraryEntry, SteamLibraryEntry.dismissed),
        (SteamWishlistEntry, SteamWishlistEntry.dismissed),
        (GogLibraryEntry, GogLibraryEntry.dismissed),
        (GogWishlistEntry, GogWishlistEntry.dismissed),
        (EpicLibraryEntry, EpicLibraryEntry.dismissed),
        (IgdbImportEntry, IgdbImportEntry.dismissed),
        (ItadPriceCache, ItadPriceCache.ignored),
        (PlatPricesCache, PlatPricesCache.ignored),
    ):
        statement = delete(model).where(flag.is_(False)) if keep_ignored else delete(model)
        removed += _count(db, statement)
    result.removed["cacheEntries"] = result.removed.get("cacheEntries", 0) + removed


def _reset_library(db: Session, result: DangerZoneResult) -> tuple[list[str], list[str | None]]:
    """Every game and everything on it — copies, ROMs and saves, progress, sessions, ratings,
    notes, tags on games, add-ons, catalog details — plus the Collections and Series that only
    existed for them. Returns the ROM files and uploaded images to delete afterwards."""
    game_ids = list(db.scalars(select(Game.id)))
    images: list[str | None] = list(game_repository.image_urls(db, game_ids))
    # Caches and links keyed on these games (Events keep their own list of IGDB games).
    db.execute(update(EventGame).values(game_id=None))
    db.execute(delete(SteamLibraryEntry))
    db.execute(delete(SteamWishlistEntry))
    db.execute(delete(GogLibraryEntry))
    db.execute(delete(GogWishlistEntry))
    db.execute(delete(EpicLibraryEntry))
    # Connectors and their devices are integration setup and stay; what they reported goes with
    # the games, so a device's next sync starts the library afresh.
    db.execute(delete(ConnectorGame))
    db.execute(delete(GogDownload))
    db.execute(delete(ItadPriceCache))
    db.execute(delete(PlatPricesCache))
    rom_files = game_repository._delete_games(db, game_ids) if game_ids else []
    db.execute(delete(Collection))
    db.execute(delete(Franchise))
    result.removed["games"] = len(game_ids)
    return rom_files, images


def _reset_toys_to_life(db: Session, result: DangerZoneResult) -> None:
    """Your copies, ratings, notes and documents on every Toys-to-Life pack (tags go with
    _clear_tags). The packs themselves are reference data and stay."""
    toys_to_life_document_service.delete_all(db)
    result.removed["toysToLife"] = _count(db, delete(ToysToLifeCopy))
    db.execute(delete(ToysToLifeNote))
    db.execute(update(ToysToLifeItem).values(user_rating=None))


def _reset_hardware(db: Session, result: DangerZoneResult) -> list[str | None]:
    """Every device and accessory, with their units, notes, documents, tags and links. The hardware
    reference list and its lookups stay. Returns the uploaded accessory photos to delete."""
    photos = list(db.scalars(select(Accessory.image_url)))
    # Their documents go too; the files once this commits.
    hardware_document_service.delete_all(db)
    devices = _count(db, delete(UserDevice))
    accessories = _count(db, delete(UserAccessory))
    for model in (DeviceTag, DeviceNote, AccessoryTag, AccessoryNote, AccessoryDeviceLink, AccessoryAccessoryLink):
        db.execute(delete(model))
    db.execute(delete(AccessoryCompatibility))
    db.execute(delete(Device))
    db.execute(delete(Accessory))
    result.removed["devices"] = devices
    result.removed["accessories"] = accessories
    return photos
