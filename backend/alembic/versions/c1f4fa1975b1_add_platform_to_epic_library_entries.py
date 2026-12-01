"""add platform_id to epic_library_entries

Epic's catalog tags can move a title off PC: a mobile-only or Mac-only title
lands on its own platform instead of the platform picked for Epic Store Sync
(see app/services/epic_service.resolve_tag_platform). The column is nullable —
null means the tags didn't decide, so the picked/default platform governs at
sync time.

Revision ID: c1f4fa1975b1
Revises: a3c5e7b9d1f2
Create Date: 2026-11-30
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c1f4fa1975b1'
down_revision: str | None = 'a3c5e7b9d1f2'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("epic_library_entries") as batch_op:
        batch_op.add_column(
            sa.Column(
                "platform_id",
                sa.Integer(),
                nullable=True,
                comment="Platform the catalog tags decided for this title — null means the tags "
                "didn't decide, so the picked/default Epic sync platform governs",
            )
        )
        batch_op.create_foreign_key(
            "fk_epic_library_entries_platform_id_platforms", "platforms", ["platform_id"], ["id"]
        )
        batch_op.create_index("ix_epic_library_entries_platform_id", ["platform_id"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("epic_library_entries") as batch_op:
        batch_op.drop_index("ix_epic_library_entries_platform_id")
        batch_op.drop_constraint(
            "fk_epic_library_entries_platform_id_platforms", type_="foreignkey"
        )
        batch_op.drop_column("platform_id")
