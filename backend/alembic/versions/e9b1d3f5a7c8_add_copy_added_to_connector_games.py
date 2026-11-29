"""add copy_added to connector_games

Revision ID: e9b1d3f5a7c8
Revises: c5e7a9b1d3f4
Create Date: 2026-11-29 00:00:00.000000

Whether a connector created the copy it tracks, rather than reusing one already in the
library. A connector set to "Remove the copy" only removes the copies it created; existing rows
start as false, so a copy synced before this is noted, never removed.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e9b1d3f5a7c8'
down_revision: Union[str, None] = 'c5e7a9b1d3f4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("connector_games") as batch_op:
        batch_op.add_column(sa.Column("copy_added", sa.Boolean(), server_default=sa.false(), nullable=False))


def downgrade() -> None:
    with op.batch_alter_table("connector_games") as batch_op:
        batch_op.drop_column("copy_added")
