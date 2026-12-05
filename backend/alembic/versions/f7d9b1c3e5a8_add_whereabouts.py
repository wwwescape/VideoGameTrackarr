"""add whereabouts to game copies, devices and accessories

Revision ID: f7d9b1c3e5a8
Revises: b4d6f8a0c2e7
Create Date: 2026-12-05 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f7d9b1c3e5a8'
down_revision: Union[str, None] = 'b4d6f8a0c2e7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_TABLES = ('library_items', 'user_devices', 'user_accessories')


def _whereabouts_enum() -> sa.Enum:
    return sa.Enum(
        'in_collection', 'loaned', 'sold', 'traded', 'lost',
        name='whereabouts', native_enum=False, create_constraint=False,
    )


def upgrade() -> None:
    # Every existing copy is in the collection; the details start empty.
    for table in _TABLES:
        with op.batch_alter_table(table) as batch_op:
            batch_op.add_column(
                sa.Column(
                    'whereabouts',
                    _whereabouts_enum(),
                    nullable=False,
                    server_default='in_collection',
                    comment="Only meaningful when status=owned — in the collection, loaned, sold, traded or lost",
                )
            )
            batch_op.add_column(
                sa.Column(
                    'whereabouts_to',
                    sa.String(length=255),
                    nullable=True,
                    comment="Who it was loaned, sold or traded to (person or store)",
                )
            )
            batch_op.add_column(
                sa.Column(
                    'whereabouts_date', sa.Date(), nullable=True, comment="When it was loaned, sold, traded or lost"
                )
            )
            batch_op.add_column(
                sa.Column('sold_price', sa.Float(), nullable=True, comment="Only meaningful when whereabouts=sold")
            )
            # One named check, as the models declare it (an Enum's own constraint would add a
            # second, bare-named copy in a batch).
            batch_op.create_check_constraint(
                op.f(f'ck_{table}_whereabouts'),
                "whereabouts IN ('in_collection', 'loaned', 'sold', 'traded', 'lost')",
            )


def downgrade() -> None:
    for table in _TABLES:
        with op.batch_alter_table(table) as batch_op:
            batch_op.drop_column('sold_price')
            batch_op.drop_column('whereabouts_date')
            batch_op.drop_column('whereabouts_to')
            batch_op.drop_constraint(op.f(f'ck_{table}_whereabouts'), type_='check')
            batch_op.drop_column('whereabouts')
