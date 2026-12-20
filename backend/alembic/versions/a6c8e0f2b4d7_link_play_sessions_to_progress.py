"""link play sessions to progress

Revision ID: a6c8e0f2b4d7
Revises: f3b5d7e9a1c4
Create Date: 2026-12-20 14:00:00.000000

A play session now adds its minutes to its platform's playtime and remembers how many
(counted_minutes), and which day it was played on (played_on). Existing sessions keep NULL in
both: they were never added, and their time may already be in a playtime typed in by hand.
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = 'a6c8e0f2b4d7'
down_revision: str | None = 'f3b5d7e9a1c4'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table('play_sessions') as batch_op:
        batch_op.add_column(sa.Column('counted_minutes', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('played_on', sa.Date(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('play_sessions') as batch_op:
        batch_op.drop_column('played_on')
        batch_op.drop_column('counted_minutes')
