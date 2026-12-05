"""add purchased_from, product_code and location to library_items

Revision ID: b3d7f1a9c5e2
Revises: 5f5d71c8bc27
Create Date: 2026-12-05 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b3d7f1a9c5e2'
down_revision: Union[str, None] = '5f5d71c8bc27'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # All nullable with no backfill — NULL means not set.
    with op.batch_alter_table('library_items') as batch_op:
        batch_op.add_column(
            sa.Column(
                'purchased_from',
                sa.String(length=100),
                nullable=True,
                comment="Where this copy was bought (e.g. Humble Bundle) — separate from digital_storefront",
            )
        )
        batch_op.add_column(
            sa.Column(
                'product_code',
                sa.String(length=64),
                nullable=True,
                comment="The copy's product or serial code, e.g. BLES-01234",
            )
        )
        batch_op.add_column(
            sa.Column(
                'location',
                sa.String(length=255),
                nullable=True,
                comment="Where the copy is kept, e.g. Shelf B",
            )
        )


def downgrade() -> None:
    with op.batch_alter_table('library_items') as batch_op:
        batch_op.drop_column('location')
        batch_op.drop_column('product_code')
        batch_op.drop_column('purchased_from')
