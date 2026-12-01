from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.catalog import Platform
from app.models.system import User
from app.repositories import platform_repository
from app.schemas.integrations import IntegrationsStatusResponse

# The store keys the sync-platform picker accepts, each mapped to its column on
# the user row — the routes pass one of these through verbatim. "epic-android"
# and "epic-ios" are the Epic section's per-kind pickers for Android-only and
# iOS-only titles (not whole-store picks, so resolve_sync_platform never sees
# them — resolve_epic_mobile_platform does).
SYNC_PLATFORM_COLUMNS = {
    "epic": "epic_sync_platform_id",
    "epic-android": "epic_android_sync_platform_id",
    "epic-ios": "epic_ios_sync_platform_id",
}


def get_status(user: User) -> IntegrationsStatusResponse:
    settings = get_settings()
    return IntegrationsStatusResponse(
        igdb_configured=bool(settings.igdb_client_id and settings.igdb_client_secret),
        steam_api_key_configured=bool(settings.steam_api_key),
        steam_id_64=user.steam_id_64,
        itad_configured=bool(settings.itad_api_key),
        itad_country=settings.itad_country.strip().upper(),
        platprices_configured=bool(settings.platprices_api_key),
        platprices_region=settings.platprices_region,
        gog_connected=bool(user.gog_refresh_token),
        gog_username=user.gog_username,
        epic_connected=bool(user.epic_refresh_token),
        epic_display_name=user.epic_display_name,
        epic_sync_platform_id=user.epic_sync_platform_id,
        epic_android_sync_platform_id=user.epic_android_sync_platform_id,
        epic_ios_sync_platform_id=user.epic_ios_sync_platform_id,
    )


def set_steam_id(db: Session, user: User, steam_id_64: str | None) -> User:
    user.steam_id_64 = steam_id_64
    db.commit()
    db.refresh(user)
    return user


def set_sync_platform(db: Session, user: User, store: str, platform_id: int | None) -> User:
    """Stores (or clears, with null) the platform one store's sync lands new copies
    on. A non-null id must resolve to an existing platform row — a stale id is never
    saved, so a stored id that stops resolving later can only come from the platform
    being deleted after the fact, which resolve_sync_platform handles by falling
    back to the store default."""
    column = SYNC_PLATFORM_COLUMNS.get(store)
    if column is None:
        raise ValueError(f"Unknown store {store}")
    if platform_id is not None and db.get(Platform, platform_id) is None:
        raise ValueError(f"Platform {platform_id} not found")
    setattr(user, column, platform_id)
    db.commit()
    db.refresh(user)
    return user


def resolve_epic_mobile_platform(db: Session, kind: str) -> Platform | None:
    """The platform an Epic Android-only (kind="android") or iOS-only (kind="ios")
    title lands on: the stored pick when it still resolves to a platform row,
    else None — the caller falls back to the IGDB Android / iOS row. Only
    future imports use it — already-synced copies are never repointed."""
    user = db.scalars(select(User)).first()
    stored_id = getattr(user, SYNC_PLATFORM_COLUMNS[f"epic-{kind}"], None) if user is not None else None
    if stored_id is not None:
        return db.get(Platform, stored_id)
    return None


def resolve_sync_platform(db: Session, store: str) -> Platform:
    """The platform a store's sync lands a new copy on: the stored pick when it
    still resolves to a platform row, else the store default. Only future
    imports/syncs use it — already-synced copies are never repointed."""
    user = db.scalars(select(User)).first()
    stored_id = getattr(user, SYNC_PLATFORM_COLUMNS[store], None) if user is not None else None
    if stored_id is not None:
        platform = db.get(Platform, stored_id)
        if platform is not None:
            return platform
    return _default_sync_platform(db, store)


def _default_sync_platform(db: Session, store: str) -> Platform:
    if store == "epic":
        # PC (Microsoft Windows) by default, the same as Steam and GOG Sync.
        from app.services.steam_service import PC_IGDB_PLATFORM_ID

        return platform_repository.get_or_create_by_igdb(
            db, igdb_id=PC_IGDB_PLATFORM_ID, name="PC (Microsoft Windows)", slug="win", abbreviation="PC"
        )
    raise ValueError(f"Unknown store {store}")
