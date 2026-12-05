from app.models.hardware import UserAccessory
from app.models.library import CopyCondition, LibraryStatus
from app.schemas.base import CamelModel
from app.schemas.whereabouts import (
    WhereaboutsCreateFields,
    WhereaboutsResponseFields,
    WhereaboutsUpdateFields,
    whereabouts_fields,
)


class UserAccessoryResponse(WhereaboutsResponseFields):
    id: int
    accessory_id: int
    status: LibraryStatus
    condition: CopyCondition | None
    purchase_price: float | None
    serial_number: str | None
    notes: str | None


def user_accessory_from_orm(item: UserAccessory) -> UserAccessoryResponse:
    return UserAccessoryResponse(
        **whereabouts_fields(item),
        id=item.id,
        accessory_id=item.accessory_id,
        status=item.status,
        condition=item.condition,
        purchase_price=item.purchase_price,
        serial_number=item.serial_number,
        notes=item.notes,
    )


class UserAccessoryCreateRequest(WhereaboutsCreateFields):
    status: LibraryStatus
    condition: CopyCondition | None = None
    purchase_price: float | None = None
    serial_number: str | None = None
    notes: str | None = None


class UserAccessoryUpdateRequest(WhereaboutsUpdateFields):
    status: LibraryStatus | None = None
    condition: CopyCondition | None = None
    purchase_price: float | None = None
    serial_number: str | None = None
    notes: str | None = None
