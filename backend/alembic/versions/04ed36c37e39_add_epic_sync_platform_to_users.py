"""add Epic sync platform column to users

Revision ID: 04ed36c37e39
Revises: c1f4fa1975b1
Create Date: 2026-12-01

users.epic_sync_platform_id holds the platform Epic Store Sync lands new
copies on, chosen on the Integrations page under the Epic section. Null means
the store default (PC (Microsoft Windows)). No foreign key — deleting a
platform must never be blocked by this; a stored id that no longer resolves
falls back to the default at sync time (see
app/services/integrations_service.resolve_sync_platform).
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '04ed36c37e39'
down_revision: str | None = 'c1f4fa1975b1'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column(
                "epic_sync_platform_id",
                sa.Integer(),
                nullable=True,
                comment="Platform Epic Store Sync lands new copies on — null means PC (Microsoft Windows)",
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("epic_sync_platform_id")
