"""add enabled to connectors

Revision ID: a3c5e7b9d1f2
Revises: e9b1d3f5a7c8
Create Date: 2026-11-30 00:00:00.000000

A connector can be switched off: its device API then answers 404 and nothing syncs into it,
while its devices, games and settings are kept. Connectors made from now on start off (you turn
on the ones you use); the ones that already exist stay on, so a device in use keeps syncing.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a3c5e7b9d1f2'
down_revision: Union[str, None] = 'e9b1d3f5a7c8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("connectors") as batch_op:
        batch_op.add_column(sa.Column("enabled", sa.Boolean(), server_default=sa.true(), nullable=False))
    # Existing rows got true above; new ones default to off.
    with op.batch_alter_table("connectors") as batch_op:
        batch_op.alter_column("enabled", existing_type=sa.Boolean(), server_default=sa.false(), existing_nullable=False)


def downgrade() -> None:
    with op.batch_alter_table("connectors") as batch_op:
        batch_op.drop_column("enabled")
