"""add msg_type to ai_messages

Revision ID: a1b2c3d4e5f6
Revises: 2853134b73e3
Create Date: 2026-03-23 00:22:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '10de24a49087'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'ai_messages',
        sa.Column(
            'msg_type',
            sa.Enum('text', 'confirmation_request', 'confirmation_reply', name='message_type'),
            nullable=True,
            comment='消息类型：text / confirmation_request / confirmation_reply',
        ),
    )


def downgrade() -> None:
    op.drop_column('ai_messages', 'msg_type')
    op.execute("DROP TYPE IF EXISTS message_type")
