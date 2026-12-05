"""Whereabouts fields shared by game copies, owned consoles and owned accessories."""

from datetime import date
from typing import Annotated, Any

from pydantic import BeforeValidator, Field, StringConstraints

from app.models.library import Whereabouts, WhereaboutsMixin
from app.schemas.base import CamelModel


def _blank_to_none(value: object) -> object:
    if isinstance(value, str):
        value = value.strip()
        return value or None
    return value


WhereaboutsTo = Annotated[Annotated[str, StringConstraints(max_length=255)] | None, BeforeValidator(_blank_to_none)]


class WhereaboutsResponseFields(CamelModel):
    whereabouts: Whereabouts
    whereabouts_to: str | None
    whereabouts_date: date | None
    sold_price: float | None


def whereabouts_fields(item: WhereaboutsMixin) -> dict[str, Any]:
    return {
        "whereabouts": item.whereabouts,
        "whereabouts_to": item.whereabouts_to,
        "whereabouts_date": item.whereabouts_date,
        "sold_price": item.sold_price,
    }


class WhereaboutsCreateFields(CamelModel):
    whereabouts: Whereabouts = Whereabouts.IN_COLLECTION
    whereabouts_to: WhereaboutsTo = None
    whereabouts_date: date | None = None
    sold_price: float | None = Field(default=None, ge=0)


class WhereaboutsUpdateFields(CamelModel):
    # Can't be unset, only changed: an explicit null leaves it as it is (drop_null_whereabouts).
    whereabouts: Whereabouts | None = None
    whereabouts_to: WhereaboutsTo = None
    whereabouts_date: date | None = None
    sold_price: float | None = Field(default=None, ge=0)


def drop_null_whereabouts(fields: dict[str, Any]) -> dict[str, Any]:
    if "whereabouts" in fields and fields["whereabouts"] is None:
        del fields["whereabouts"]
    return fields
