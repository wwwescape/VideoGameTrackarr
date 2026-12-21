from typing import Any

from sqlalchemy.orm import Session

from app.models.library import LibraryItem, LibraryStatus, MediaFormat
from app.repositories import game_repository, library_item_repository
from app.schemas.whereabouts import drop_null_whereabouts
from app.services import copy_spine_service, rom_service, slipcase_service
from app.services.exceptions import NotFoundError


def list_library_items(db: Session, game_id: int, status: LibraryStatus | None = None) -> list[LibraryItem]:
    _require_game(db, game_id)
    return library_item_repository.list_library_items(db, game_id, status=status)


def list_tracked_items(db: Session) -> list[LibraryItem]:
    return library_item_repository.list_tracked_items(db)


def list_distinct_storefronts(db: Session) -> list[str]:
    return library_item_repository.list_distinct_storefronts(db)


def list_copy_values(db: Session) -> dict[str, list[str]]:
    return {
        "purchased_from": library_item_repository.list_distinct_copy_values(db, LibraryItem.purchased_from),
        "locations": library_item_repository.list_distinct_copy_values(db, LibraryItem.location),
        "whereabouts_to": library_item_repository.list_whereabouts_names(db),
    }


def add_library_item(db: Session, game_id: int, **fields: Any) -> LibraryItem:
    _require_game(db, game_id)
    slipcase_copy_id = fields.pop("slipcase_copy_id", None)
    item = library_item_repository.create_library_item(db, game_id=game_id, **fields)
    slipcase_service.clear_impossible_outer_slipcase(item)
    if slipcase_copy_id is not None:
        slipcase_service.put_in(db, item, slipcase_copy_id)
    db.commit()
    db.refresh(item)
    return item


def has_store_copy(db: Session, game_id: int, status: LibraryStatus, storefront: str) -> bool:
    """Whether the game has a digital copy from this store with this status, on any platform."""
    return any(
        item.format == MediaFormat.DIGITAL and item.digital_storefront == storefront
        for item in library_item_repository.list_library_items(db, game_id, status=status)
    )


def own_store_copy(db: Session, game_id: int, platform_id: int, storefront: str) -> LibraryItem:
    """A game the store syncs (Steam, GOG, Epic) found bought. Its wishlist copy for the same
    platform and store becomes the owned one, keeping its notes and other details, so buying a
    wishlisted game doesn't leave it listed twice; without one, an owned copy is added. A
    wishlist copy with no platform set counts too, and gets this one."""
    wished = [
        item
        for item in library_item_repository.list_library_items(db, game_id, status=LibraryStatus.WISHLIST)
        if item.format == MediaFormat.DIGITAL
        and item.digital_storefront == storefront
        and item.platform_id in (platform_id, None)
    ]
    if wished:
        item = min(wished, key=lambda copy: copy.platform_id is None)
        return update_library_item(db, item.id, status=LibraryStatus.OWNED, platform_id=platform_id)
    return add_library_item(
        db,
        game_id,
        platform_id=platform_id,
        status=LibraryStatus.OWNED,
        format=MediaFormat.DIGITAL,
        digital_storefront=storefront,
    )


def update_library_item(db: Session, item_id: int, **fields: Any) -> LibraryItem:
    item = _require_library_item(db, item_id)
    # These can't be unset, only changed; an explicit null leaves them as they are.
    for name in ("case_type", "outer_slipcase"):
        if name in fields and fields[name] is None:
            del fields[name]
    drop_null_whereabouts(fields)
    slipcase_given = "slipcase_copy_id" in fields
    slipcase_copy_id = fields.pop("slipcase_copy_id", None)
    item = library_item_repository.update_library_item(db, item, **fields)
    slipcase_service.clear_impossible_outer_slipcase(item)
    if slipcase_given:
        slipcase_service.put_in(db, item, slipcase_copy_id)
    slipcase_service.clear_impossible_links(db, item)
    # A copy that's no longer an owned ROM/Abandonware/ISO copy can't hold a ROM — the
    # frontend warns before saving a change like this (LibraryItemDialog/GameLibrarySection).
    orphaned_files: list[str] = []
    if not rom_service.can_hold_rom(item.status, item.format):
        orphaned_files = rom_service.detach_roms(db, item)
    copy_spine_service.clear_if_not_physical(db, item)
    db.commit()
    rom_service.delete_files(orphaned_files)
    db.refresh(item)
    return item


def delete_library_item(db: Session, item_id: int) -> None:
    item = _require_library_item(db, item_id)
    orphaned_files = rom_service.detach_roms(db, item)
    copy_spine_service.delete_for_copy(db, item)
    library_item_repository.delete_library_item(db, item)
    db.commit()
    rom_service.delete_files(orphaned_files)


def _require_game(db: Session, game_id: int) -> None:
    if game_repository.get_game(db, game_id) is None:
        raise NotFoundError(f"Game {game_id} not found")


def _require_library_item(db: Session, item_id: int) -> LibraryItem:
    item = library_item_repository.get_library_item(db, item_id)
    if item is None:
        raise NotFoundError(f"Library item {item_id} not found")
    return item
