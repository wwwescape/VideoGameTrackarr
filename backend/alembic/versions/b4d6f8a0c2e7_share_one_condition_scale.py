"""share one condition scale between game copies and hardware

Revision ID: b4d6f8a0c2e7
Revises: d2a6c8e4f0b7
Create Date: 2026-12-05 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b4d6f8a0c2e7'
down_revision: Union[str, None] = 'd2a6c8e4f0b7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_SHARED = "'sealed', 'mint', 'like_new', 'very_good', 'good', 'fair', 'poor', 'damaged'"
_OLD_COPY = "'sealed', 'mint', 'like_new', 'very_good', 'good', 'fair', 'damaged'"
_OLD_HARDWARE = "'sealed', 'new', 'like_new', 'good', 'fair', 'poor'"
_HARDWARE_TABLES = ('user_devices', 'user_accessories')


def _drop_condition_checks(batch_op, table: str) -> None:
    """Drop every CHECK on the condition column, under the names it has now. Those vary with the
    table's history: user_devices kept user_hardware's name from before its rename, and
    library_items got a bare `copycondition` from d2a6c8e4f0b7."""
    for check in sa.inspect(op.get_bind()).get_check_constraints(table):
        if check['name'] and 'condition IN' in check['sqltext']:
            # op.f: the name as it stands, without the naming convention re-applied.
            batch_op.drop_constraint(op.f(check['name']), type_='check')


def upgrade() -> None:
    # Game copies gain Poor (worn but working).
    with op.batch_alter_table('library_items', schema=None) as batch_op:
        _drop_condition_checks(batch_op, 'library_items')
        batch_op.create_check_constraint(op.f('ck_library_items_copycondition'), f"condition IN ({_SHARED})")

    # Consoles and accessories move to the same scale: New (opened, perfect) becomes Mint.
    for table in _HARDWARE_TABLES:
        op.execute(f"UPDATE {table} SET condition = 'mint' WHERE condition = 'new'")
        with op.batch_alter_table(table, schema=None) as batch_op:
            _drop_condition_checks(batch_op, table)
            batch_op.alter_column(
                'condition', existing_type=sa.String(length=8), type_=sa.String(length=9), existing_nullable=True
            )
            batch_op.create_check_constraint(op.f(f'ck_{table}_copycondition'), f"condition IN ({_SHARED})")


def downgrade() -> None:
    # Fold the values each side didn't have into the nearest one it did.
    for table in _HARDWARE_TABLES:
        op.execute(f"UPDATE {table} SET condition = 'new' WHERE condition = 'mint'")
        op.execute(f"UPDATE {table} SET condition = 'good' WHERE condition = 'very_good'")
        op.execute(f"UPDATE {table} SET condition = 'poor' WHERE condition = 'damaged'")
        with op.batch_alter_table(table, schema=None) as batch_op:
            _drop_condition_checks(batch_op, table)
            batch_op.alter_column(
                'condition', existing_type=sa.String(length=9), type_=sa.String(length=8), existing_nullable=True
            )
            batch_op.create_check_constraint(op.f(f'ck_{table}_hardwarecondition'), f"condition IN ({_OLD_HARDWARE})")

    op.execute("UPDATE library_items SET condition = 'fair' WHERE condition = 'poor'")
    with op.batch_alter_table('library_items', schema=None) as batch_op:
        _drop_condition_checks(batch_op, 'library_items')
        batch_op.create_check_constraint(op.f('ck_library_items_copycondition'), f"condition IN ({_OLD_COPY})")
