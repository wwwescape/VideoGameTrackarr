from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.epic import EpicLibraryEntry


def get_entry(db: Session, catalog_item_id: str) -> EpicLibraryEntry | None:
    return db.scalars(
        select(EpicLibraryEntry).where(EpicLibraryEntry.epic_catalog_item_id == catalog_item_id)
    ).first()


def get_entry_by_game_id(db: Session, game_id: int) -> EpicLibraryEntry | None:
    return db.scalars(select(EpicLibraryEntry).where(EpicLibraryEntry.game_id == game_id)).first()


def upsert_entry(
    db: Session,
    catalog_item_id: str,
    *,
    namespace: str,
    product_id: str | None,
    name: str,
    cover_url: str | None,
) -> EpicLibraryEntry:
    entry = get_entry(db, catalog_item_id)
    if entry is None:
        entry = EpicLibraryEntry(epic_catalog_item_id=catalog_item_id)
        db.add(entry)

    entry.epic_namespace = namespace
    entry.epic_product_id = product_id
    entry.epic_name = name
    entry.epic_cover_url = cover_url
    db.flush()
    return entry


def set_game_id(db: Session, entry: EpicLibraryEntry, game_id: int | None) -> EpicLibraryEntry:
    entry.game_id = game_id
    db.flush()
    return entry


def set_ignored(db: Session, entry: EpicLibraryEntry, ignored: bool) -> EpicLibraryEntry:
    entry.dismissed = ignored
    db.flush()
    return entry


def set_platform_id(db: Session, entry: EpicLibraryEntry, platform_id: int | None) -> EpicLibraryEntry:
    """The platform the catalog tags decided for this entry (None = the tags didn't
    decide, so the picked/default Epic sync platform governs at sync time)."""
    entry.platform_id = platform_id
    db.flush()
    return entry


def count_entries_for_game(db: Session, game_id: int) -> int:
    """How many Epic entries point at one game (more than one = separate per-platform
    listings of it)."""
    return db.scalar(select(func.count()).select_from(EpicLibraryEntry).where(EpicLibraryEntry.game_id == game_id)) or 0


def list_all_entries(db: Session) -> list[EpicLibraryEntry]:
    """Every cached Epic entry, matched or not, ignored or not — the Epic Store Sync page shows
    the full picture, like GOG Sync. Status is computed by the service layer."""
    stmt = (
        select(EpicLibraryEntry)
        .options(joinedload(EpicLibraryEntry.game), joinedload(EpicLibraryEntry.platform))
        .order_by(EpicLibraryEntry.epic_name)
    )
    return list(db.scalars(stmt))
