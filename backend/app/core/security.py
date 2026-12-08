import uuid
from datetime import UTC, datetime, timedelta
from enum import StrEnum

import bcrypt
import jwt

from app.core.config import get_settings


class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"
    ROM = "rom"
    BIOS = "bios"
    BACKUP_DOWNLOAD = "backup_download"
    GOG_INSTALLER = "gog_installer"
    GUIDE = "guide"
    DOCUMENT = "document"


class TokenError(Exception):
    """Raised for any invalid, expired, malformed, or wrong-type token."""


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


# A shorter secret can be brute-forced offline from any token it signed.
MIN_SECRET_LENGTH = 32


def weak_secret_warning() -> str | None:
    """A warning to log at startup when JWT_SECRET_KEY is set but short. Not refused: an
    existing install with a short secret would otherwise be locked out by an upgrade."""
    secret = get_settings().jwt_secret_key
    if secret and len(secret) < MIN_SECRET_LENGTH:
        return (
            f"JWT_SECRET_KEY is only {len(secret)} characters; use at least {MIN_SECRET_LENGTH} "
            '(e.g. `python -c "import secrets; print(secrets.token_hex(32))"`). Changing it signs everyone out.'
        )
    return None


def _require_secret() -> str:
    secret = get_settings().jwt_secret_key
    if not secret:
        raise RuntimeError(
            "JWT_SECRET_KEY is not set. Generate one "
            '(e.g. `python -c "import secrets; print(secrets.token_hex(32))"`) '
            "and add it to the repo-root .env."
        )
    return secret


def create_access_token(user_id: int) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": TokenType.ACCESS.value,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    return jwt.encode(payload, _require_secret(), algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: int) -> tuple[str, str, datetime]:
    """Returns (token, jti, expires_at). The caller is responsible for persisting
    (user_id, jti, expires_at) so the token can be revoked before it naturally expires —
    see app/models/system.py: RefreshToken."""
    settings = get_settings()
    now = datetime.now(UTC)
    jti = str(uuid.uuid4())
    expires_at = now + timedelta(days=settings.refresh_token_expire_days)
    payload = {
        "sub": str(user_id),
        "type": TokenType.REFRESH.value,
        "jti": jti,
        "iat": now,
        "exp": expires_at,
    }
    token = jwt.encode(payload, _require_secret(), algorithm=settings.jwt_algorithm)
    return token, jti, expires_at


def create_rom_token(user_id: int, rom_id: int, expires_minutes: int = 10) -> str:
    """A short-lived token scoped to downloading one ROM file. EmulatorJS fetches the ROM
    itself (from inside the player iframe) and can't attach an Authorization header, so the
    token travels in the URL path instead — kept narrow (one rom id, its own token type,
    minutes-long expiry) so a leaked URL is worth very little. Only checked when the
    request starts, so a slow download of a large file isn't cut off mid-transfer."""
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": TokenType.ROM.value,
        "rom": rom_id,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
    }
    return jwt.encode(payload, _require_secret(), algorithm=settings.jwt_algorithm)


def create_bios_token(user_id: int, bios_id: int, expires_minutes: int = 10) -> str:
    """Same idea as create_rom_token, scoped to one uploaded BIOS file: the player fetches
    BIOS files itself and can't send an Authorization header either."""
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": TokenType.BIOS.value,
        "bios": bios_id,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
    }
    return jwt.encode(payload, _require_secret(), algorithm=settings.jwt_algorithm)


def create_backup_download_token(user_id: int, expires_minutes: int = 5) -> str:
    """A one-purpose link for downloading a full backup: the .zip can be many GB, so the
    browser downloads it directly (streamed to disk) instead of through a script holding it
    in memory — and a plain navigation can't carry an Authorization header."""
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": TokenType.BACKUP_DOWNLOAD.value,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
    }
    return jwt.encode(payload, _require_secret(), algorithm=settings.jwt_algorithm)


def create_gog_installer_token(user_id: int, download_id: int, expires_minutes: int = 5) -> str:
    """A one-purpose link for saving one downloaded GOG installer file to the user's device,
    for the same reason as the full-backup link: the file can be many GB. Checked only when
    the download starts, so a slow transfer isn't cut off."""
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": TokenType.GOG_INSTALLER.value,
        "download": download_id,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
    }
    return jwt.encode(payload, _require_secret(), algorithm=settings.jwt_algorithm)

GUIDE_VIEW_TOKEN_MINUTES = 60
GUIDE_DOWNLOAD_TOKEN_MINUTES = 10


def create_guide_token(user_id: int, guide_id: int, mode: str) -> str:
    """A short-lived link to one Guides, Cheats & more file. The reader's PDF viewer, a new tab and
    a download can't send an Authorization header, so the token travels in the path, scoped
    to one guide and one `mode`: "view" (served inline: the rendered copy if there is one) or
    "download" (the original, as an attachment). View links last longer, because the reader
    keeps one open while you read; both are only checked when the request starts."""
    if mode not in ("view", "download"):
        raise ValueError(f"Unknown guide link mode: {mode}")
    settings = get_settings()
    now = datetime.now(UTC)
    minutes = GUIDE_VIEW_TOKEN_MINUTES if mode == "view" else GUIDE_DOWNLOAD_TOKEN_MINUTES
    payload = {
        "sub": str(user_id),
        "type": TokenType.GUIDE.value,
        "guide": guide_id,
        "mode": mode,
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    return jwt.encode(payload, _require_secret(), algorithm=settings.jwt_algorithm)


DOCUMENT_SCOPES = ("hardware", "toys_to_life")


def create_document_token(user_id: int, scope: str, document_id: int, mode: str) -> str:
    """The same as create_guide_token, for one hardware or Toys-to-Life document. `scope`
    says which table the id belongs to ("hardware" or "toys_to_life"), so a link to one can
    never open a row of the other with the same id."""
    if scope not in DOCUMENT_SCOPES:
        raise ValueError(f"Unknown document scope: {scope}")
    if mode not in ("view", "download"):
        raise ValueError(f"Unknown document link mode: {mode}")
    settings = get_settings()
    now = datetime.now(UTC)
    minutes = GUIDE_VIEW_TOKEN_MINUTES if mode == "view" else GUIDE_DOWNLOAD_TOKEN_MINUTES
    payload = {
        "sub": str(user_id),
        "type": TokenType.DOCUMENT.value,
        "scope": scope,
        "document": document_id,
        "mode": mode,
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    return jwt.encode(payload, _require_secret(), algorithm=settings.jwt_algorithm)


def decode_token(token: str, expected_type: TokenType) -> dict:
    settings = get_settings()
    try:
        payload = jwt.decode(token, _require_secret(), algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise TokenError(str(exc)) from exc

    if payload.get("type") != expected_type.value:
        raise TokenError(f"Expected a {expected_type.value} token")

    return payload
