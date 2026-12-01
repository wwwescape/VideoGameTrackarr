"""add per-platform Epic Android/iOS sync platform columns to users

Revision ID: 17d3b51ec22a
Revises: 04ed36c37e39
Create Date: 2026-11-30 00:00:00.000000

Epic Android/iOS linking platforms:

- users.epic_android_sync_platform_id / epic_ios_sync_platform_id hold the
  platform Epic Android-only / iOS-only titles land on, chosen on the
  Integrations page under the Epic section. Null means the store default for
  that kind (the IGDB Android / iOS row). No foreign key — deleting a platform
  must never be blocked by these; a stored id that no longer resolves falls
  back to the IGDB row at sync time (see
  app/services/epic_service.resolve_tag_platform).
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '17d3b51ec22a'
down_revision: str | None = '04ed36c37e39'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column(
                "epic_android_sync_platform_id",
                sa.Integer(),
                nullable=True,
                comment="Platform Epic Android-only titles land on — null means the IGDB Android row",
            )
        )
        batch_op.add_column(
            sa.Column(
                "epic_ios_sync_platform_id",
                sa.Integer(),
                nullable=True,
                comment="Platform Epic iOS-only titles land on — null means the IGDB iOS row",
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("epic_ios_sync_platform_id")
        batch_op.drop_column("epic_android_sync_platform_id")
