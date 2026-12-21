"""add outer slipcase

Revision ID: d2f4b6c8e0a1
Revises: c1e3a5b7d9f2
Create Date: 2026-12-21 19:00:00.000000

A single copy can come in an outer slipcase, whatever case is inside it. spine_aspect is the cut
spine's width over its height, which a slipcase is drawn by. Nothing existing changes.
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = 'd2f4b6c8e0a1'
down_revision: str | None = 'c1e3a5b7d9f2'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        'library_items', sa.Column('outer_slipcase', sa.Boolean(), nullable=False, server_default=sa.false())
    )
    op.add_column('library_items', sa.Column('spine_aspect', sa.Float(), nullable=True))


def downgrade() -> None:
    # What a run that failed part-way through a batch rebuild leaves behind on SQLite.
    op.execute("DROP TABLE IF EXISTS _alembic_tmp_library_items")
    with op.batch_alter_table('library_items') as batch_op:
        batch_op.drop_column('spine_aspect')
        batch_op.drop_column('outer_slipcase')
