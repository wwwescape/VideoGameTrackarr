from app.models.hardware import UserDevice
from app.models.library import CopyCondition, LibraryStatus
from app.schemas.base import CamelModel
from app.schemas.whereabouts import (
    WhereaboutsCreateFields,
    WhereaboutsResponseFields,
    WhereaboutsUpdateFields,
    whereabouts_fields,
)


class UserDeviceResponse(WhereaboutsResponseFields):
    id: int
    device_id: int
    status: LibraryStatus
    condition: CopyCondition | None
    purchase_price: float | None
    serial_number: str | None
    notes: str | None


def user_device_from_orm(item: UserDevice) -> UserDeviceResponse:
    return UserDeviceResponse(
        **whereabouts_fields(item),
        id=item.id,
        device_id=item.device_id,
        status=item.status,
        condition=item.condition,
        purchase_price=item.purchase_price,
        serial_number=item.serial_number,
        notes=item.notes,
    )


class UserDeviceCreateRequest(WhereaboutsCreateFields):
    status: LibraryStatus
    condition: CopyCondition | None = None
    purchase_price: float | None = None
    serial_number: str | None = None
    notes: str | None = None


class UserDeviceUpdateRequest(WhereaboutsUpdateFields):
    status: LibraryStatus | None = None
    condition: CopyCondition | None = None
    purchase_price: float | None = None
    serial_number: str | None = None
    notes: str | None = None
