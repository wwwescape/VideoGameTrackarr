import os

# Must happen before any `app.core.config` import anywhere in the test session — Settings
# is read once and cached, so the secret needs to exist before the first import, not
# inside a fixture (which would run too late for module-level imports in test files).
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-do-not-use-outside-pytest")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_igdb_client, get_session_factory
from app.core.config import get_settings
from app.core.limiter import limiter
from app.core.security import hash_password
from app.main import app
from app.models import Base
from app.models.catalog import Game, GameCategory, Platform, Region
from app.models.hardware import Accessory, AccessoryType, Device, DeviceType, HardwarePlatform, Manufacturer
from app.models.system import User
from app.services import bulk_import_job, catalog_resync_job, job_definitions, job_registry, job_scheduler, restore_job
from app.services.cache import InMemoryTTLCache
from app.services.igdb_client import IGDBClient

get_settings.cache_clear()

# Registrations are process-lifetime (see job_registry.register's docstring), same as
# app.include_router(...) calls in app/main.py — done once here, at conftest import time,
# rather than per-test. Normally this happens inside app/main.py's lifespan, which the
# `client` fixture below never triggers (TestClient(app) isn't used as a context manager).
job_definitions.register_builtin_jobs()


@pytest.fixture(autouse=True)
def _no_igdb_request_spacing(monkeypatch):
    """IGDB requests are spaced 0.26s apart in the app; mocked in tests, the wait would only
    slow the suite down. test_igdb_client.py turns it back on where it tests the spacing."""
    from app.services import igdb_client

    monkeypatch.setattr(igdb_client, "MIN_REQUEST_INTERVAL_SECONDS", 0)


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    # Without this, the 5/minute login limit (a deliberate, real rate limit — see
    # app/api/routes/auth.py) would leak across test functions, since slowapi's in-memory
    # storage is process-global, not per-test.
    limiter.reset()
    yield


@pytest.fixture(autouse=True)
def _reset_restore_job():
    # Same leak-across-tests problem as the rate limiter above: restore_job's state is a
    # process-global singleton (see app/services/restore_job.py), not per-test.
    restore_job.reset_for_tests()
    yield
    restore_job.reset_for_tests()


@pytest.fixture(autouse=True)
def _reset_bulk_import_job():
    # Same leak-across-tests problem as restore_job above (see
    # app/services/bulk_import_job.py's own process-global single slot).
    bulk_import_job.reset_for_tests()
    yield
    bulk_import_job.reset_for_tests()


@pytest.fixture(autouse=True)
def _reset_catalog_resync_job():
    # Same leak-across-tests problem as restore_job above (see
    # app/services/catalog_resync_job.py's own process-global single slot).
    catalog_resync_job.reset_for_tests()
    yield
    catalog_resync_job.reset_for_tests()


@pytest.fixture(autouse=True)
def _reset_job_registry():
    # Same leak-across-tests problem as restore_job above, generalized to a per-job-id map
    # (see app/services/job_registry.py) — resets run-state only, not registrations.
    job_registry.reset_for_tests()
    yield
    job_registry.reset_for_tests()


@pytest.fixture(autouse=True)
def _reset_job_scheduler():
    job_scheduler.reset_for_tests()
    yield
    job_scheduler.reset_for_tests()


@pytest.fixture(autouse=True)
def _isolate_rom_storage(tmp_path, monkeypatch):
    # ROM uploads must never land in the real backend/uploads directory during tests.
    from app.services import rom_service

    rom_dir = tmp_path / "roms"
    monkeypatch.setattr(rom_service, "get_rom_dir", lambda: rom_dir)
    yield rom_dir


@pytest.fixture(autouse=True)
def _isolate_guide_storage(tmp_path, monkeypatch):
    # Guides, Cheats & more and hardware document files must never land in the real
    # backend/uploads directory either.
    from app.services.document_files import GUIDE_STORE, HARDWARE_STORE

    guide_dir = tmp_path / "guides"
    monkeypatch.setattr(GUIDE_STORE, "directory", lambda: guide_dir)
    monkeypatch.setattr(HARDWARE_STORE, "directory", lambda: tmp_path / "documents")
    yield guide_dir


@pytest.fixture(autouse=True)
def _isolate_backups_and_uploads(tmp_path, monkeypatch):
    # Safety snapshots (restore, Danger Zone resets) and uploaded images must never land in, or
    # be deleted from, the real backend/db/backups and backend/uploads directories.
    from app.services import backup_service, upload_service

    covers = tmp_path / "uploads" / "covers"
    accessories = tmp_path / "uploads" / "accessory-images"
    game_media = tmp_path / "uploads" / "game-media"
    monkeypatch.setattr(backup_service, "BACKUPS_DIR", tmp_path / "backups")
    monkeypatch.setattr(upload_service, "COVERS_DIR", covers)
    monkeypatch.setattr(upload_service, "ACCESSORY_IMAGES_DIR", accessories)
    monkeypatch.setattr(upload_service, "GAME_MEDIA_DIR", game_media)
    case_scans = tmp_path / "uploads" / "case-scans"
    case_spines = tmp_path / "uploads" / "case-spines"
    monkeypatch.setattr(upload_service, "CASE_SCANS_DIR", case_scans)
    monkeypatch.setattr(upload_service, "CASE_SPINES_DIR", case_spines)
    monkeypatch.setattr(
        backup_service,
        "_IMAGE_FOLDERS",
        (
            (backup_service.COVERS_URL_PREFIX, "covers", covers),
            (backup_service.ACCESSORY_IMAGES_URL_PREFIX, "accessory-images", accessories),
            (backup_service.GAME_MEDIA_URL_PREFIX, "game-media", game_media),
            (backup_service.CASE_SCANS_URL_PREFIX, "case-scans", case_scans),
            (backup_service.CASE_SPINES_URL_PREFIX, "case-spines", case_spines),
        ),
    )


@pytest.fixture()
def db_session(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    Base.metadata.create_all(engine)
    session = Session(bind=engine)
    yield session
    session.close()


@pytest.fixture()
def client(db_session):
    def _override_get_db():
        yield db_session

    # The restore background job (app/services/restore_job.py) opens its own session after
    # the request returns, via this factory — pointing it at the same tmp_path engine as
    # db_session keeps a restore test's background thread off the app's real database.
    def _override_get_session_factory():
        return lambda: Session(bind=db_session.bind)

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_session_factory] = _override_get_session_factory
    yield TestClient(app)
    app.dependency_overrides.pop(get_db, None)
    app.dependency_overrides.pop(get_session_factory, None)


@pytest.fixture()
def test_user(db_session):
    user = User(username="admin", password_hash=hash_password("correct-password"))
    db_session.add(user)
    db_session.commit()
    return user


@pytest.fixture()
def auth_client(client, test_user):
    login = client.post("/api/auth/login", json={"username": "admin", "password": "correct-password"})
    token = login.json()["accessToken"]
    client.headers.update({"Authorization": f"Bearer {token}"})
    return client


@pytest.fixture()
def igdb_client():
    """A real IGDBClient (so respx can mock its HTTP calls in individual tests), wired in
    via dependency override so routes get this instance instead of the lifespan-created
    one on app.state."""
    test_client = IGDBClient(client_id="test-client-id", client_secret="test-client-secret", cache=InMemoryTTLCache())
    app.dependency_overrides[get_igdb_client] = lambda: test_client
    yield test_client
    app.dependency_overrides.pop(get_igdb_client, None)


@pytest.fixture()
def seed_platform(db_session):
    platform = Platform(name="PlayStation 5", slug="ps5")
    db_session.add(platform)
    db_session.commit()
    return platform


@pytest.fixture()
def seed_pc_platform(db_session):
    """An ITAD-eligible platform (slug in itad_service.ITAD_ELIGIBLE_PLATFORM_SLUGS) — for
    tests exercising sale-price matching/display, which is gated on platform+format."""
    platform = Platform(name="PC (Microsoft Windows)", slug="win")
    db_session.add(platform)
    db_session.commit()
    return platform


@pytest.fixture()
def seed_region(db_session):
    region = Region(name="PAL")
    db_session.add(region)
    db_session.commit()
    return region


@pytest.fixture()
def seed_game(db_session):
    game = Game(igdb_id=1001, name="Test Game", slug="test-game", category=GameCategory.MAIN_GAME)
    db_session.add(game)
    db_session.commit()
    return game


@pytest.fixture()
def seed_manufacturer(db_session):
    manufacturer = Manufacturer(name="Sony")
    db_session.add(manufacturer)
    db_session.commit()
    return manufacturer


@pytest.fixture()
def seed_device_type(db_session):
    device_type = DeviceType(name="Console")
    db_session.add(device_type)
    db_session.commit()
    return device_type


@pytest.fixture()
def seed_accessory_type(db_session):
    accessory_type = AccessoryType(name="Controller")
    db_session.add(accessory_type)
    db_session.commit()
    return accessory_type


@pytest.fixture()
def seed_hardware_platform(db_session):
    platform = HardwarePlatform(name="PlayStation 5")
    db_session.add(platform)
    db_session.commit()
    return platform


@pytest.fixture()
def seed_device(db_session, seed_manufacturer, seed_device_type, seed_hardware_platform):
    device = Device(
        manufacturer_id=seed_manufacturer.id,
        device_type_id=seed_device_type.id,
        hardware_platform_id=seed_hardware_platform.id,
        official_name="Test Console",
    )
    db_session.add(device)
    db_session.commit()
    return device


@pytest.fixture()
def seed_accessory(db_session, seed_manufacturer, seed_accessory_type):
    accessory = Accessory(
        manufacturer_id=seed_manufacturer.id,
        accessory_type_id=seed_accessory_type.id,
        official_name="Test Controller",
    )
    db_session.add(accessory)
    db_session.commit()
    return accessory


@pytest.fixture()
def filter_presets_lab(db_session):
    """The Filter Presets lab turned on: saved game-list filters can be written."""
    from app.models.labs import LabFeature
    from app.services.labs import LAB_FILTER_PRESETS

    db_session.add(LabFeature(id=LAB_FILTER_PRESETS, enabled=True))
    db_session.commit()


@pytest.fixture()
def local_player_counts_lab(db_session):
    """The Local Player Counts lab turned on: counts set by hand or filled in count in the
    Players filter, and their route and job are there."""
    from app.models.labs import LAB_LOCAL_PLAYER_COUNTS, LabFeature

    db_session.add(LabFeature(id=LAB_LOCAL_PLAYER_COUNTS, enabled=True))
    db_session.commit()


@pytest.fixture()
def connectors_lab(db_session):
    """The Connectors lab turned on: the connector routes, the device API and the Nintendo
    title list job are there."""
    from app.models.labs import LAB_CONNECTORS, LabFeature

    db_session.add(LabFeature(id=LAB_CONNECTORS, enabled=True))
    db_session.commit()


@pytest.fixture()
def game_shelf_lab(db_session):
    """The Game Shelf lab turned on, with the curated game cases loaded from the CSV (the test
    schema is built from the models, so the seed migration's rows aren't there)."""
    from app.models.labs import LabFeature
    from app.services import game_case_catalog
    from app.services.labs import LAB_GAME_SHELF

    db_session.add(LabFeature(id=LAB_GAME_SHELF, enabled=True))
    for row in game_case_catalog.parse_csv():
        game_case_catalog.upsert(db_session, row)
    db_session.commit()
