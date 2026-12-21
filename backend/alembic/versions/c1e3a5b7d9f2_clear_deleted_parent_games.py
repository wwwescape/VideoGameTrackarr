"""clear links to deleted parent games

Revision ID: c1e3a5b7d9f2
Revises: b7d9f1a3c5e8
Create Date: 2026-12-21 18:00:00.000000

Deleting a game used to leave its id on the remasters, bundles and the like that named it as their
original (#90), which broke their pages. Those links are cleared; a resync brings back the
original's name.
"""
from collections.abc import Sequence

from alembic import op

revision: str = 'c1e3a5b7d9f2'
down_revision: str | None = 'b7d9f1a3c5e8'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for column in ('parent_game_id', 'display_parent_game_id'):
        op.execute(
            f"UPDATE games SET {column} = NULL "
            f"WHERE {column} IS NOT NULL AND {column} NOT IN (SELECT id FROM games)"
        )


def downgrade() -> None:
    # Nothing to put back: the games those links named are gone.
    pass
