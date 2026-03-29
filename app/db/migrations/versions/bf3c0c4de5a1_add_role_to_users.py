"""add role to users

Revision ID: bf3c0c4de5a1
Revises: a1b2c3d4e5f6
Create Date: 2026-03-24 11:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'bf3c0c4de5a1'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

user_role = sa.Enum('farmer', 'tourist', 'admin', name='user_role')


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == 'postgresql':
        user_role.create(bind, checkfirst=True)

    op.add_column(
        'users',
        sa.Column('role', user_role, nullable=False, server_default='tourist'),
    )


def downgrade() -> None:
    bind = op.get_bind()
    op.drop_column('users', 'role')

    if bind.dialect.name == 'postgresql':
        user_role.drop(bind, checkfirst=True)
