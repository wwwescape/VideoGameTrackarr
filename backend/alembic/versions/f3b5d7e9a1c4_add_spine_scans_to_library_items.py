"""add spine scans to library_items

Revision ID: f3b5d7e9a1c4
Revises: e2a4c6b8d0f1
Create Date: 2026-12-08 14:00:00.000000

A physical copy can carry a scan of its case insert; the Game Shelf then shows the spine cut
from it. The scan (a wrap-around insert; NULL for a spine-only upload), the cut spine, and the
picked spine edges as fractions of the scan's width. Files live in uploads/case-scans/ and
uploads/case-spines/.
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = 'f3b5d7e9a1c4'
down_revision: str | None = 'e2a4c6b8d0f1'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table('library_items') as batch_op:
        batch_op.add_column(sa.Column('spine_scan_url', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('spine_image_url', sa.String(length=255), nullable=True))
        batch_op.add_column(sa.Column('spine_left', sa.Float(), nullable=True))
        batch_op.add_column(sa.Column('spine_right', sa.Float(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('library_items') as batch_op:
        batch_op.drop_column('spine_right')
        batch_op.drop_column('spine_left')
        batch_op.drop_column('spine_image_url')
        batch_op.drop_column('spine_scan_url')
