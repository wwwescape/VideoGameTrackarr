"""add slipcases

Revision ID: b7d9f1a3c5e8
Revises: a6c8e0f2b4d7
Create Date: 2026-12-20 18:00:00.000000

A physical copy's case can be a slipcase (the outer sleeve of a box set), and slipcase_copy_id
says which slipcase a copy is kept in. Nothing existing changes.
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = 'b7d9f1a3c5e8'
down_revision: str | None = 'a6c8e0f2b4d7'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OLD = "'standard', 'steelbook', 'standard_and_steelbook'"
_NEW = f"{_OLD}, 'slipcase'"
_FK = 'fk_library_items_slipcase_copy_id_library_items'
_INDEX = 'ix_library_items_slipcase_copy_id'


def _drop_case_type_check(batch_op) -> None:
    for check in sa.inspect(op.get_bind()).get_check_constraints('library_items'):
        if check['name'] and 'case_type IN' in check['sqltext']:
            # op.f: the name as it stands, without the naming convention re-applied.
            batch_op.drop_constraint(op.f(check['name']), type_='check')


def _drop_leftover_batch_table() -> None:
    """What a run that failed part-way through a batch rebuild leaves behind on SQLite."""
    op.execute("DROP TABLE IF EXISTS _alembic_tmp_library_items")


def upgrade() -> None:
    _drop_leftover_batch_table()
    with op.batch_alter_table('library_items') as batch_op:
        _drop_case_type_check(batch_op)
        batch_op.create_check_constraint(op.f('ck_library_items_casetype'), f"case_type IN ({_NEW})")
        batch_op.add_column(sa.Column('slipcase_copy_id', sa.Integer(), nullable=True))
        batch_op.create_foreign_key(op.f(_FK), 'library_items', ['slipcase_copy_id'], ['id'], ondelete='SET NULL')
    op.create_index(op.f(_INDEX), 'library_items', ['slipcase_copy_id'])


def downgrade() -> None:
    _drop_leftover_batch_table()
    op.execute("UPDATE library_items SET case_type = 'standard' WHERE case_type = 'slipcase'")
    op.drop_index(op.f(_INDEX), table_name='library_items')
    with op.batch_alter_table('library_items') as batch_op:
        _drop_case_type_check(batch_op)
        batch_op.create_check_constraint(op.f('ck_library_items_casetype'), f"case_type IN ({_OLD})")
        batch_op.drop_constraint(op.f(_FK), type_='foreignkey')
        batch_op.drop_column('slipcase_copy_id')
