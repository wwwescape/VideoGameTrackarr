"""The play sessions -> Progress migration on a real (scratch) database: sessions logged before
it stay out of the playtime, and a downgrade keeps them."""

from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from alembic import command
from app.core.config import get_settings

BACKEND_DIR = Path(__file__).resolve().parents[1]
BEFORE = "f3b5d7e9a1c4"
LINKED = "a6c8e0f2b4d7"


@pytest.fixture()
def alembic_db(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'migrations.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    config = Config()
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    yield config, create_engine(url)
    get_settings.cache_clear()


def _columns(engine) -> set[str]:
    return {column["name"] for column in inspect(engine).get_columns("play_sessions")}


def test_existing_sessions_are_kept_and_not_counted(alembic_db):
    config, engine = alembic_db
    command.upgrade(config, BEFORE)
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO play_sessions (id, game_id, platform_id, started_at, duration_minutes, notes) "
                "VALUES (1, 1, 1, '2026-01-01 10:00:00', 60, 'Boss')"
            )
        )

    command.upgrade(config, LINKED)
    with engine.connect() as connection:
        row = connection.execute(
            text("SELECT duration_minutes, notes, counted_minutes, played_on FROM play_sessions")
        ).one()
    assert tuple(row) == (60, "Boss", None, None)

    command.downgrade(config, BEFORE)
    assert not {"counted_minutes", "played_on"} & _columns(engine)
    with engine.connect() as connection:
        assert connection.execute(text("SELECT duration_minutes FROM play_sessions")).scalar_one() == 60
