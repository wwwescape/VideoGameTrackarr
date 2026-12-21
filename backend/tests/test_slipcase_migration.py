"""The slipcases migration on a real (scratch) database: existing copies are untouched, Slipcase
becomes a valid case type, and a downgrade turns slipcases into standard cases."""

from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.core.config import get_settings

BACKEND_DIR = Path(__file__).resolve().parents[1]
BEFORE = "a6c8e0f2b4d7"
SLIPCASES = "b7d9f1a3c5e8"
BEFORE_OUTER = "c1e3a5b7d9f2"
OUTER = "d2f4b6c8e0a1"


@pytest.fixture()
def alembic_db(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'migrations.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    config = Config()
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    yield config, create_engine(url)
    get_settings.cache_clear()


def _insert(engine, row_id, case_type):
    with engine.begin() as connection:
        connection.execute(
            text("INSERT INTO library_items (id, game_id, status, case_type) VALUES (:id, 1, 'owned', :case_type)"),
            {"id": row_id, "case_type": case_type},
        )


def _case_types(engine):
    with engine.connect() as connection:
        return dict(connection.execute(text("SELECT id, case_type FROM library_items ORDER BY id")).all())


def test_outer_slipcase_round_trip(alembic_db):
    config, engine = alembic_db
    command.upgrade(config, BEFORE_OUTER)
    _insert(engine, 1, "standard_and_steelbook")

    command.upgrade(config, OUTER)
    _insert(engine, 2, "slipcase")
    with engine.connect() as connection:
        rows = connection.execute(text("SELECT outer_slipcase, spine_aspect FROM library_items")).all()
    # A real 0, not the text 'false', which would read back as true.
    assert [tuple(row) for row in rows] == [(0, None)] * 2

    command.downgrade(config, BEFORE_OUTER)
    assert _case_types(engine) == {1: "standard_and_steelbook", 2: "slipcase"}
    assert not {"outer_slipcase", "spine_aspect"} & {
        column["name"] for column in inspect(engine).get_columns("library_items")
    }
    # The rebuild kept the case type's check and the link between copies.
    with pytest.raises(IntegrityError):
        _insert(engine, 9, "cardboard")
    assert "slipcase_copy_id" in {
        key["constrained_columns"][0] for key in inspect(engine).get_foreign_keys("library_items")
    }

    command.upgrade(config, "head")


def test_slipcases_round_trip(alembic_db):
    config, engine = alembic_db
    command.upgrade(config, BEFORE)
    _insert(engine, 1, "standard")
    _insert(engine, 2, "standard_and_steelbook")
    with pytest.raises(IntegrityError):
        _insert(engine, 9, "slipcase")
    # What a run that failed part-way would leave behind.
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE _alembic_tmp_library_items (id INTEGER)"))

    command.upgrade(config, SLIPCASES)
    _insert(engine, 3, "slipcase")
    with pytest.raises(IntegrityError):
        _insert(engine, 9, "cardboard")
    with engine.begin() as connection:
        connection.execute(text("UPDATE library_items SET slipcase_copy_id = 3 WHERE id = 1"))
    assert _case_types(engine) == {1: "standard", 2: "standard_and_steelbook", 3: "slipcase"}
    references = {key["constrained_columns"][0]: key for key in inspect(engine).get_foreign_keys("library_items")}
    # The rebuilt table points at itself, not at the scratch copy, and keeps its other keys.
    assert references["slipcase_copy_id"]["referred_table"] == "library_items"
    assert {"game_id", "platform_id", "region_id"} <= set(references)

    command.downgrade(config, BEFORE)
    assert _case_types(engine) == {1: "standard", 2: "standard_and_steelbook", 3: "standard"}
    assert "slipcase_copy_id" not in {column["name"] for column in inspect(engine).get_columns("library_items")}
    with pytest.raises(IntegrityError):
        _insert(engine, 9, "slipcase")

    command.upgrade(config, "head")
