from dataclasses import dataclass
from typing import Any

from sqlalchemy import ColumnElement, delete, exists, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.hardware import AccessoryDeviceLink, Device, DeviceNote, DeviceTag, HardwareReferenceEntry, UserDevice
from app.models.library import LibraryStatus, in_collection
from app.services import hardware_document_service

# Repositories only add/flush/delete — they never commit. The service that calls them owns
# the transaction boundary. Mirrors game_repository.py's shape exactly.


@dataclass
class DeviceWithStatus:
    """A Device row plus whether it's owned/wishlisted and how many copies (a count of
    UserDevice rows — one row per physical unit) — computed fresh via EXISTS/scalar-subquery
    on every query, never a stored counter."""

    device: Device
    owned: bool
    wishlisted: bool
    owned_quantity: int
    wishlisted_quantity: int


def _owned_exists(device_id_column: ColumnElement[int]) -> ColumnElement[bool]:
    # A loaned device is still yours; a sold, traded or lost one isn't.
    return exists().where(UserDevice.device_id == device_id_column, in_collection(UserDevice))


def _wishlisted_exists(device_id_column: ColumnElement[int]) -> ColumnElement[bool]:
    return exists().where(
        UserDevice.device_id == device_id_column, UserDevice.status == LibraryStatus.WISHLIST
    )


def _count_subquery(device_id_column: ColumnElement[int], status: LibraryStatus) -> ColumnElement[int]:
    return (
        select(func.count(UserDevice.id))
        .where(
            UserDevice.device_id == device_id_column,
            in_collection(UserDevice) if status == LibraryStatus.OWNED else UserDevice.status == status,
        )
        .scalar_subquery()
    )


def _row_to_device_with_status(row: Any) -> DeviceWithStatus:
    return DeviceWithStatus(
        device=row[0], owned=bool(row[1]), wishlisted=bool(row[2]), owned_quantity=row[3], wishlisted_quantity=row[4]
    )


_STATUS_COLUMNS = (
    _owned_exists(Device.id),
    _wishlisted_exists(Device.id),
    _count_subquery(Device.id, LibraryStatus.OWNED),
    _count_subquery(Device.id, LibraryStatus.WISHLIST),
)


def list_devices(
    db: Session,
    search: str | None = None,
    manufacturer_ids: list[int] | None = None,
    device_type_ids: list[int] | None = None,
    hardware_platform_ids: list[int] | None = None,
    status: LibraryStatus | None = None,
) -> list[DeviceWithStatus]:
    stmt = select(Device, *_STATUS_COLUMNS).options(*_list_options())
    if search:
        stmt = stmt.outerjoin(
            HardwareReferenceEntry, Device.hardware_reference_entry_id == HardwareReferenceEntry.id
        ).where(
            or_(
                Device.official_name.ilike(f"%{search}%"),
                HardwareReferenceEntry.generation_short.ilike(f"%{search}%"),
            )
        )
    if manufacturer_ids:
        stmt = stmt.where(Device.manufacturer_id.in_(manufacturer_ids))
    if device_type_ids:
        stmt = stmt.where(Device.device_type_id.in_(device_type_ids))
    if hardware_platform_ids:
        stmt = stmt.where(Device.hardware_platform_id.in_(hardware_platform_ids))
    if status is not None:
        # Owned means one still in the collection (or on loan), as the cards count it.
        stmt = stmt.where(_owned_exists(Device.id) if status == LibraryStatus.OWNED else _wishlisted_exists(Device.id))
    stmt = stmt.order_by(Device.official_name)
    return [_row_to_device_with_status(row) for row in db.execute(stmt)]


# Everything a list row shows (device_summary_from_orm, public_device_from_orm), loaded with
# the devices rather than one query per device.
def _list_options() -> tuple[Any, ...]:
    return (
        joinedload(Device.manufacturer),
        joinedload(Device.hardware_platform),
        joinedload(Device.device_type),
        joinedload(Device.storage_variant),
        joinedload(Device.color),
        joinedload(Device.hardware_reference_entry),
    )


def _get_device_options() -> tuple[Any, ...]:
    return (
        *_list_options(),
        selectinload(Device.linked_accessories).joinedload(AccessoryDeviceLink.accessory),
    )


def list_devices_by_ids(db: Session, device_ids: list[int]) -> list[DeviceWithStatus]:
    """These devices with their status, sorted by name: the cards a detail page links to,
    in one query rather than one per card."""
    if not device_ids:
        return []
    stmt = (
        select(Device, *_STATUS_COLUMNS)
        .options(*_list_options())
        .where(Device.id.in_(device_ids))
        .order_by(Device.official_name)
    )
    return [_row_to_device_with_status(row) for row in db.execute(stmt)]


def get_device(db: Session, device_id: int) -> DeviceWithStatus | None:
    stmt = select(Device, *_STATUS_COLUMNS).options(*_get_device_options()).where(Device.id == device_id)
    row = db.execute(stmt).first()
    return _row_to_device_with_status(row) if row else None


def get_device_by_uuid(db: Session, device_uuid: str) -> DeviceWithStatus | None:
    stmt = select(Device, *_STATUS_COLUMNS).options(*_get_device_options()).where(Device.uuid == device_uuid)
    row = db.execute(stmt).first()
    return _row_to_device_with_status(row) if row else None


def create_device(db: Session, **fields: Any) -> Device:
    device = Device(**fields)
    db.add(device)
    db.flush()
    return device


def update_device(db: Session, device: Device, **fields: Any) -> Device:
    for key, value in fields.items():
        setattr(device, key, value)
    db.flush()
    return device


def delete_device(db: Session, device: Device) -> None:
    db.execute(delete(DeviceTag).where(DeviceTag.device_id == device.id))
    db.execute(delete(DeviceNote).where(DeviceNote.device_id == device.id))
    hardware_document_service.delete_for_owners(db, device_ids=[device.id])
    db.delete(device)
    db.flush()
