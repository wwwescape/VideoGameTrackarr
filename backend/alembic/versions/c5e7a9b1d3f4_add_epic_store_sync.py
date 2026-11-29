"""add Epic Store Sync table and Epic account columns

Revision ID: c5e7a9b1d3f4
Revises: a1c3e5f7b9d0
Create Date: 2026-11-29 00:00:00.000000

Epic Store Sync, the Epic Games Store counterpart of GOG Sync:

- epic_library_entries caches the owned Epic games and their IGDB match, mirroring
  gog_library_entries, keyed by Epic's catalog item id (the namespace and product id are
  kept too, since IGDB files some Epic games under those).
- users.epic_refresh_token / epic_account_id / epic_display_name hold the connected Epic
  account. The refresh token is stored as plain text, like GOG's, and is never included in
  backups. Epic's refresh tokens are long, hence the wide column.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c5e7a9b1d3f4'
down_revision: Union[str, None] = 'a1c3e5f7b9d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "epic_library_entries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("epic_catalog_item_id", sa.String(length=64), nullable=False),
        sa.Column("epic_namespace", sa.String(length=64), nullable=False),
        sa.Column("epic_product_id", sa.String(length=64), nullable=True),
        sa.Column("epic_name", sa.String(length=255), nullable=False),
        sa.Column("epic_cover_url", sa.String(length=1024), nullable=True),
        sa.Column("game_id", sa.Integer(), nullable=True),
        sa.Column("dismissed", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("(CURRENT_TIMESTAMP)"), nullable=False),
        sa.ForeignKeyConstraint(["game_id"], ["games.id"], name=op.f("fk_epic_library_entries_game_id_games")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_epic_library_entries")),
    )
    op.create_index(op.f("ix_epic_library_entries_game_id"), "epic_library_entries", ["game_id"], unique=False)
    op.create_index(
        op.f("ix_epic_library_entries_epic_catalog_item_id"),
        "epic_library_entries",
        ["epic_catalog_item_id"],
        unique=True,
    )

    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column(
                "epic_refresh_token",
                sa.String(length=2048),
                nullable=True,
                comment="Epic Games OAuth refresh token, saved when Epic is connected on the Integrations page",
            )
        )
        batch_op.add_column(
            sa.Column("epic_account_id", sa.String(length=64), nullable=True, comment="Connected Epic account id")
        )
        batch_op.add_column(
            sa.Column(
                "epic_display_name",
                sa.String(length=64),
                nullable=True,
                comment="Connected Epic account's display name",
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("epic_display_name")
        batch_op.drop_column("epic_account_id")
        batch_op.drop_column("epic_refresh_token")
    op.drop_index(op.f("ix_epic_library_entries_epic_catalog_item_id"), table_name="epic_library_entries")
    op.drop_index(op.f("ix_epic_library_entries_game_id"), table_name="epic_library_entries")
    op.drop_table("epic_library_entries")
