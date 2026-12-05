"""add condition to library_items

Revision ID: d2a6c8e4f0b7
Revises: c8e2a4f6b1d3
Create Date: 2026-12-05 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd2a6c8e4f0b7'
down_revision: Union[str, None] = 'c8e2a4f6b1d3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_CONDITION_ENUM = sa.Enum(
    'sealed', 'mint', 'like_new', 'very_good', 'good', 'fair', 'damaged',
    name='copycondition', native_enum=False, create_constraint=True,
)


def upgrade() -> None:
    # Nullable with no backfill: NULL means not set.
    with op.batch_alter_table('library_items') as batch_op:
        batch_op.add_column(
            sa.Column(
                'condition',
                _CONDITION_ENUM,
                nullable=True,
                comment="Only meaningful when format=physical — NULL means not set",
            )
        )


def downgrade() -> None:
    with op.batch_alter_table('library_items') as batch_op:
        # The column's CHECK goes first, or the rebuilt table would still name the column.
        for check in sa.inspect(op.get_bind()).get_check_constraints('library_items'):
            if check['name'] and 'condition IN' in check['sqltext']:
                batch_op.drop_constraint(op.f(check['name']), type_='check')
        batch_op.drop_column('condition')
