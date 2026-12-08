import json
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_DIR.parent
DEFAULT_SQLITE_PATH = BACKEND_DIR / "db" / "videogametrackarr.db"
UPLOADS_DIR = BACKEND_DIR / "uploads"
# Curated product shots for HardwareReferenceEntry rows — checked into the repo (unlike
# UPLOADS_DIR, which is gitignored runtime storage), one file per SKU. See the seed migration
# that backfills HardwareReferenceEntry.image_url for the naming convention.
HARDWARE_REFERENCE_IMAGES_DIR = BACKEND_DIR / "static" / "hardware-reference"
# Curated Toys-to-Life pack photos, one subfolder per line — see toys_to_life_image_service.py.
TOYS_TO_LIFE_IMAGES_DIR = BACKEND_DIR / "static" / "toys-to-life"


class Settings(BaseSettings):
    # Secrets live in one .env at the repo root (not backend/), so the same file works for
    # both local dev and the Docker Compose setup, which reads it from there too.
    model_config = SettingsConfigDict(env_file=str(REPO_ROOT / ".env"), extra="ignore", env_ignore_empty=True)

    app_name: str = "VideoGameTrackarr API"
    environment: str = "development"
    log_level: str = "INFO"
    database_url: str = f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"

    # Auth. jwt_secret_key has no default on purpose — see app/core/security.py, which
    # fails loudly and only when auth is actually used, rather than baking in an insecure
    # default that would inevitably end up reused in production (a real, recurring CVE
    # pattern in other frameworks).
    jwt_secret_key: str | None = None
    # First-run setup code. Optional: when unset, the server makes one up and prints it to its
    # log at startup while no account exists (see auth_service.get_setup_code), so only
    # someone with access to the server can create the first account.
    setup_code: str | None = None
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    # Each refresh starts a new window, so this is how long you can stay away and still be
    # signed in when you come back (REFRESH_TOKEN_EXPIRE_DAYS in .env to change it).
    refresh_token_expire_days: int = 90

    # IGDB credentials. No default — see app/services/igdb_client.py, which raises a clear
    # error rather than silently failing if these aren't set.
    igdb_client_id: str | None = None
    igdb_client_secret: str | None = None

    # Steam Web API key — same "bring your own credentials" shape as IGDB above. Unlike
    # IGDB, Steam sync is optional, so there's no dedicated error type for a missing key yet;
    # see app/api/routes/integrations.py for the configured/not-configured status check.
    steam_api_key: str | None = None

    # IsThereAnyDeal API key — same "bring your own credentials," optional shape as Steam
    # above. itad_country picks which region's shops/currency prices come back in;
    # deliberately separate from the app's own display-currency setting (that's a display
    # formatting preference, this changes which real prices get fetched).
    itad_api_key: str | None = None
    itad_country: str = "US"

    # PlatPrices API key — same "bring your own credentials" shape as ITAD above, but the
    # free tier itself is much narrower: any 2 PS Store regions of the account's choosing
    # (changeable once every 24h on the PlatPrices dashboard, not from VGT) and 1,000
    # requests/month. A self-hoster wanting more regions tracked at once or more headroom
    # upgrades their own PlatPrices plan directly — VGT never holds or proxies a shared
    # key/plan.
    platprices_api_key: str | None = None
    platprices_region: str = "US"

    @field_validator("platprices_region")
    @classmethod
    def _normalise_platprices_region(cls, value: str) -> str:
        # Stored upper-case for display/comparison (PlatPrices echoes "US" in meta.region);
        # PlatPricesClient sends it lower-case, as PlatPrices' docs show (region=us).
        return value.strip().upper() or "US"

    # Optional response cache backend — falls back to an in-process TTL cache if unset.
    redis_url: str | None = None

    # CORS allow-list. The Vite dev server's origin is included by default since that's the
    # only case where frontend and backend are genuinely cross-origin — in production,
    # FastAPI serves both from one origin (see the root README's "Deploying with Docker").
    cors_origins: list[str] = ["http://localhost:3000"]

    # In-browser emulation (see app/services/rom_service.py). ROMs default to a roms/
    # subfolder of UPLOADS_DIR so they land on the same persistent Docker volume as every
    # other upload, with no compose change needed — main.py's /uploads static mount
    # explicitly refuses to serve that subfolder, since ROMs are only ever served through the
    # authenticated, signed-URL route. rom_storage_dir overrides the location (mainly so a
    # manual verification run can point at a scratch directory instead of real uploads).
    rom_storage_dir: str | None = None
    rom_max_upload_mb: int = 2048

    # Guides, Cheats & more files (see app/services/guide_service.py) live in a guides/ subfolder of
    # UPLOADS_DIR, which the public /uploads mount refuses to serve, like roms/. The override
    # exists for the same reason as rom_storage_dir.
    guide_storage_dir: str | None = None
    guide_max_upload_mb: int = 50
    # Largest image (width x height, in megapixels) a document upload may be. Every image is
    # decoded and re-encoded to strip its metadata, which takes about 3-4 bytes per pixel of
    # memory, so this bounds the server's peak memory. Clamped to 1-175 (Pillow refuses
    # anything past ~179 MP outright).
    guide_max_image_megapixels: int = 150
    # Device, accessory and Toys-to-Life documents (see app/services/document_files.py) live in
    # a documents/ subfolder of UPLOADS_DIR, also refused by the public mount. They share
    # guide_max_upload_mb; the override exists for the same reason as rom_storage_dir.
    document_storage_dir: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_app_version() -> str:
    """package.json's "version" is this app's single source of truth for its own displayed
    version (see app/api/routes/version.py) — not a Settings field, since it isn't
    env-configurable. Falls back to "0.0.0" rather than raising if the file is missing or
    malformed, so a bad read never breaks startup or the version check that depends on it."""
    try:
        package_json = json.loads((REPO_ROOT / "package.json").read_text())
        return str(package_json["version"])
    except (OSError, ValueError, KeyError):
        return "0.0.0"
