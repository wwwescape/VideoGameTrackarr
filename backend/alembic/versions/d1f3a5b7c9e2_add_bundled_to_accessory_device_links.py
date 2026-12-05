"""add bundled to accessory_device_links

Revision ID: d1f3a5b7c9e2
Revises: c9e1a3b5d7f0
Create Date: 2026-12-05 23:00:00.000000

A linked device can be marked as the one an accessory came bundled with (e.g. the controller
in a console's box). A label only: it doesn't change ownership or counts.
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = 'd1f3a5b7c9e2'
down_revision: str | None = 'c9e1a3b5d7f0'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table('accessory_device_links') as batch_op:
        batch_op.add_column(sa.Column('bundled', sa.Boolean(), server_default=sa.false(), nullable=False))


def downgrade() -> None:
    with op.batch_alter_table('accessory_device_links') as batch_op:
        batch_op.drop_column('bundled')
