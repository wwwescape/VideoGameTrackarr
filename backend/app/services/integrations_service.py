from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.system import User
from app.schemas.integrations import IntegrationsStatusResponse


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
    )


def set_steam_id(db: Session, user: User, steam_id_64: str | None) -> User:
    user.steam_id_64 = steam_id_64
    db.commit()
    db.refresh(user)
    return user
