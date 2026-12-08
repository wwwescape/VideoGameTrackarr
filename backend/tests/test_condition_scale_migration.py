"""The shared condition scale migration on a real (scratch) database: hardware in New becomes
Mint without tripping the old CHECK, a scratch table left by an earlier failed run doesn't stop
the retry, and a downgrade folds the new values back into the old hardware scale."""

from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.core.config import get_settings

BACKEND_DIR = Path(__file__).resolve().parents[1]
BEFORE = "d2a6c8e4f0b7"
SHARED = "b4d6f8a0c2e7"
_HARDWARE = {"user_devices": "device_id", "user_accessories": "accessory_id"}


@pytest.fixture()
def alembic_db(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'migrations.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    # No config file: env.py then leaves the app's logging alone.
    config = Config()
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    yield config, create_engine(url)
    get_settings.cache_clear()


def _insert(engine, table, row_id, condition):
    # SQLite leaves foreign keys off by default, so no device/accessory rows are needed.
    with engine.begin() as connection:
        connection.execute(
            text(f"INSERT INTO {table} (id, {_HARDWARE[table]}, status, condition) VALUES (:id, 1, 'owned', :c)"),
            {"id": row_id, "c": condition},
        )


def _conditions(engine, table):
    with engine.connect() as connection:
        return dict(connection.execute(text(f"SELECT id, condition FROM {table} ORDER BY id")).all())


def test_new_hardware_becomes_mint_and_round_trips(alembic_db):
    config, engine = alembic_db
    command.upgrade(config, BEFORE)
    for table in _HARDWARE:
        _insert(engine, table, 1, "new")
        _insert(engine, table, 2, "good")
    # What a run that failed before this fix left behind.
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE _alembic_tmp_library_items (id INTEGER)"))

    command.upgrade(config, SHARED)
    for table in _HARDWARE:
        assert _conditions(engine, table) == {1: "mint", 2: "good"}
        _insert(engine, table, 3, "very_good")
        _insert(engine, table, 4, "damaged")
        with pytest.raises(IntegrityError):
            _insert(engine, table, 99, "new")

    command.downgrade(config, BEFORE)
    for table in _HARDWARE:
        assert _conditions(engine, table) == {1: "new", 2: "good", 3: "good", 4: "poor"}
        with pytest.raises(IntegrityError):
            _insert(engine, table, 98, "mint")

    command.upgrade(config, "head")
    for table in _HARDWARE:
        assert _conditions(engine, table)[1] == "mint"
