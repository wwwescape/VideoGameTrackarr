"""replace library_items.steelbook with case_type

Revision ID: c8e2a4f6b1d3
Revises: b3d7f1a9c5e2
Create Date: 2026-12-05 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c8e2a4f6b1d3'
down_revision: Union[str, None] = 'b3d7f1a9c5e2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_CASE_TYPE_ENUM = sa.Enum(
    'standard', 'steelbook', 'standard_and_steelbook',
    name='casetype', native_enum=False, create_constraint=True,
)


def upgrade() -> None:
    # A copy that came with both a standard case and a separate Steelbook (e.g. some
    # anniversary editions) needs a third value, so the yes/no flag becomes a case type.
    with op.batch_alter_table('library_items') as batch_op:
        batch_op.add_column(
            sa.Column(
                'case_type',
                _CASE_TYPE_ENUM,
                nullable=False,
                server_default='standard',
                comment="Only meaningful when format=physical — standard case, Steelbook, or both",
            )
        )
    op.execute("UPDATE library_items SET case_type = 'steelbook' WHERE steelbook")
    with op.batch_alter_table('library_items') as batch_op:
        batch_op.drop_column('steelbook')


def downgrade() -> None:
    with op.batch_alter_table('library_items') as batch_op:
        batch_op.add_column(
            sa.Column(
                'steelbook',
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
                comment="Only meaningful when format=physical — a Steelbook/metal-case copy vs. a standard case",
            )
        )
    # Both Steelbook values map back to the flag.
    op.execute("UPDATE library_items SET steelbook = true WHERE case_type <> 'standard'")
    with op.batch_alter_table('library_items') as batch_op:
        # The column's CHECK goes first, or the rebuilt table would still name the column.
        for check in sa.inspect(op.get_bind()).get_check_constraints('library_items'):
            if check['name'] and 'case_type IN' in check['sqltext']:
                batch_op.drop_constraint(op.f(check['name']), type_='check')
        batch_op.drop_column('case_type')
