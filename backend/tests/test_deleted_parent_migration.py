"""The migration that clears links to deleted parent games (#90), on a real (scratch) database."""

from pathlib import Path

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, text

from alembic import command
from app.core.config import get_settings

BACKEND_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture()
def alembic_db(tmp_path, monkeypatch):
    url = f"sqlite:///{(tmp_path / 'migrations.db').as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    config = Config()
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    yield config, create_engine(url)
    get_settings.cache_clear()


def test_only_links_to_deleted_games_are_cleared(alembic_db):
    config, engine = alembic_db
    command.upgrade(config, "b7d9f1a3c5e8")
    insert = text(
        "INSERT INTO games (id, uuid, name, parent_game_id, display_parent_game_id) "
        "VALUES (:id, :uuid, :name, :parent, :display)"
    )
    with engine.begin() as connection:
        for row_id, parent, display in [(1, None, None), (2, 1, None), (3, None, 1), (4, 98, None), (5, None, 99)]:
            values = {"id": row_id, "uuid": f"u-{row_id}", "name": f"G{row_id}", "parent": parent, "display": display}
            connection.execute(insert, values)

    command.upgrade(config, "c1e3a5b7d9f2")

    with engine.connect() as connection:
        rows = connection.execute(
            text("SELECT id, parent_game_id, display_parent_game_id FROM games ORDER BY id")
        ).all()
    assert [tuple(row) for row in rows] == [
        (1, None, None), (2, 1, None), (3, None, 1), (4, None, None), (5, None, None)
    ]
