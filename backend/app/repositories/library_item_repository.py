from typing import Any

from sqlalchemy import Select, func, select, update
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.catalog import Game, Platform
from app.models.connector import ConnectorGame
from app.models.hardware import UserAccessory, UserDevice
from app.models.library import CaseType, LibraryItem, LibraryStatus, MediaFormat, RomFile, in_collection
from app.services import guide_service


def list_distinct_storefronts(db: Session) -> list[str]:
    """Every distinct digital_storefront value actually in use — powers the Games list's
    Storefront filter. The forms only offer a fixed list (frontend digitalStorefronts.ts),
    but the column is free text: older copies, connectors and restored backups can hold any
    name, so this reflects real data."""
    stmt = (
        select(LibraryItem.digital_storefront)
        .distinct()
        .where(LibraryItem.digital_storefront.is_not(None))
        .order_by(LibraryItem.digital_storefront)
    )
    return list(db.scalars(stmt))


def list_distinct_copy_values(db: Session, column: Any) -> list[str]:
    """Every distinct value of a free-text copy field (purchased_from, location) on *owned*
    copies, sorted — the Games list's filter options and the copy form's suggestions. Owned
    only, like the filters: the fields are owned-only in the form."""
    stmt = (
        select(column)
        .distinct()
        .where(column.is_not(None), LibraryItem.status == LibraryStatus.OWNED)
        .order_by(column)
    )
    return list(db.scalars(stmt))


def list_whereabouts_names(db: Session) -> list[str]:
    """Every person or store a game copy, device or accessory was loaned, sold or traded to,
    sorted: the To box's suggestions, shared across games and hardware."""
    columns = (LibraryItem.whereabouts_to, UserDevice.whereabouts_to, UserAccessory.whereabouts_to)
    names = {name for column in columns for name in db.scalars(select(column).distinct().where(column.is_not(None)))}
    return sorted(names, key=str.casefold)


def list_all_library_items(db: Session) -> list[LibraryItem]:
    """Every library item across every game, for CSV export — not scoped to one game
    like list_library_items below."""
    stmt = (
        select(LibraryItem)
        .options(joinedload(LibraryItem.game), joinedload(LibraryItem.platform), joinedload(LibraryItem.region))
        .join(Game, Game.id == LibraryItem.game_id)
        .order_by(Game.name)
    )
    return list(db.scalars(stmt))


def list_tracked_items(db: Session) -> list[LibraryItem]:
    """Every wishlisted, track_for_sales-opted-in library item across every game/addon, for
    the Settings -> Sale - Tracked management page — same join/order shape as
    list_all_library_items above, just scoped down."""
    stmt = (
        select(LibraryItem)
        .options(joinedload(LibraryItem.game), joinedload(LibraryItem.platform))
        .join(Game, Game.id == LibraryItem.game_id)
        .where(LibraryItem.status == LibraryStatus.WISHLIST, LibraryItem.track_for_sales.is_(True))
        .order_by(Game.name)
    )
    return list(db.scalars(stmt))


def list_library_items(db: Session, game_id: int, status: LibraryStatus | None = None) -> list[LibraryItem]:
    stmt = (
        select(LibraryItem)
        .options(
            joinedload(LibraryItem.platform),
            joinedload(LibraryItem.region),
            selectinload(LibraryItem.roms).selectinload(RomFile.save_states),
        )
        .where(LibraryItem.game_id == game_id)
    )
    if status is not None:
        stmt = stmt.where(LibraryItem.status == status)
    stmt = stmt.order_by(LibraryItem.id)
    return list(db.scalars(stmt))


def get_library_item(db: Session, item_id: int) -> LibraryItem | None:
    stmt = (
        select(LibraryItem)
        .options(
            joinedload(LibraryItem.platform),
            joinedload(LibraryItem.region),
            selectinload(LibraryItem.roms).selectinload(RomFile.save_states),
        )
        .where(LibraryItem.id == item_id)
    )
    return db.scalars(stmt).first()


def create_library_item(db: Session, **fields: Any) -> LibraryItem:
    item = LibraryItem(**fields)
    db.add(item)
    db.flush()
    return item


def update_library_item(db: Session, item: LibraryItem, **fields: Any) -> LibraryItem:
    for key, value in fields.items():
        setattr(item, key, value)
    db.flush()
    return item


def delete_library_item(db: Session, item: LibraryItem) -> None:
    # Its receipts and other documents stay with the game.
    guide_service.clear_copy(db, item.id)
    # A connector that added or reused it no longer points at it (SQLite doesn't enforce the
    # foreign key's ON DELETE SET NULL here), so a later id can't be mistaken for it.
    db.execute(update(ConnectorGame).where(ConnectorGame.library_item_id == item.id).values(library_item_id=None))
    # The copies it held as a slipcase stand on their own again.
    db.execute(update(LibraryItem).where(LibraryItem.slipcase_copy_id == item.id).values(slipcase_copy_id=None))
    db.delete(item)
    db.flush()


def _slipcase_select() -> Select[tuple[LibraryItem]]:
    return select(LibraryItem).join(Game, Game.id == LibraryItem.game_id).options(joinedload(LibraryItem.game))


def list_slipcase_contents(db: Session, slipcase_id: int) -> list[LibraryItem]:
    """Every copy kept in a slipcase, in the order the games came out (undated ones last)."""
    stmt = (
        _slipcase_select()
        .where(LibraryItem.slipcase_copy_id == slipcase_id)
        .order_by(Game.first_release_date.is_(None), Game.first_release_date, Game.name, LibraryItem.id)
    )
    return list(db.scalars(stmt))


def list_slipcase_candidates(db: Session, platform_id: int, *, slipcases: bool) -> list[LibraryItem]:
    """The physical copies you have on a platform that are slipcases, or else the ones that can go
    in one, by name. Add-ons are left out: they're never on the Game Shelf."""
    is_slipcase = LibraryItem.case_type == CaseType.SLIPCASE
    stmt = (
        _slipcase_select()
        .where(
            in_collection(LibraryItem),
            LibraryItem.format == MediaFormat.PHYSICAL,
            LibraryItem.platform_id == platform_id,
            Game.parent_game_id.is_(None),
            is_slipcase if slipcases else ~is_slipcase,
        )
        .order_by(func.lower(Game.name), LibraryItem.id)
    )
    return list(db.scalars(stmt))


def list_copy_platforms(db: Session, game_ids: list[int]) -> list[tuple[int, str]]:
    """(game_id, platform label) for every library copy (owned or wishlisted) of these games,
    the label being the platform's abbreviation or else its name — what the Games list's
    Table and Overview views show as each game's platforms."""
    if not game_ids:
        return []
    label = func.coalesce(Platform.abbreviation, Platform.name)
    stmt = (
        select(LibraryItem.game_id, label)
        .join(Platform, Platform.id == LibraryItem.platform_id)
        .where(LibraryItem.game_id.in_(game_ids))
        .distinct()
        .order_by(LibraryItem.game_id, label)
    )
    return [(game_id, name) for game_id, name in db.execute(stmt)]


def list_owned_roms(db: Session, game_ids: list[int]) -> list[tuple[int, str | None, RomFile]]:
    """(game_id, platform slug, rom) for every ROM on an owned copy of these games — the same
    copies the game page's Play button considers (see frontend utils/roms.ts)."""
    if not game_ids:
        return []
    stmt = (
        select(LibraryItem.game_id, Platform.slug, RomFile)
        .join(LibraryItem, LibraryItem.id == RomFile.library_item_id)
        .outerjoin(Platform, Platform.id == LibraryItem.platform_id)
        .where(LibraryItem.game_id.in_(game_ids), LibraryItem.status == LibraryStatus.OWNED)
    )
    return [(game_id, slug, rom) for game_id, slug, rom in db.execute(stmt)]
