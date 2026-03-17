"""rename article index names

Revision ID: 56bd2881128b
Revises: 0e1af458bc67
Create Date: 2026-03-17 14:57:35.115246

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '56bd2881128b'
down_revision: Union[str, None] = '0e1af458bc67'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # article_favorites: 先删外键，再重建索引，最后恢复外键
    op.drop_constraint('article_favorites_ibfk_1', 'article_favorites', type_='foreignkey')
    op.drop_constraint('article_favorites_ibfk_2', 'article_favorites', type_='foreignkey')
    op.drop_index('idx_article_user', table_name='article_favorites')
    op.drop_index('idx_user_created', table_name='article_favorites')
    op.create_index('idx_article_favorites_article_user', 'article_favorites', ['article_id', 'user_id'], unique=True)
    op.create_index('idx_article_favorites_user_created', 'article_favorites', ['user_id', 'created_at'], unique=False)
    op.create_foreign_key('article_favorites_ibfk_1', 'article_favorites', 'articles', ['article_id'], ['id'])
    op.create_foreign_key('article_favorites_ibfk_2', 'article_favorites', 'users', ['user_id'], ['id'])

    # article_likes: 先删外键，再重建索引，最后恢复外键
    op.drop_constraint('article_likes_ibfk_1', 'article_likes', type_='foreignkey')
    op.drop_constraint('article_likes_ibfk_2', 'article_likes', type_='foreignkey')
    op.drop_index('idx_article_user', table_name='article_likes')
    op.drop_index('idx_user_created', table_name='article_likes')
    op.create_index('idx_article_likes_article_user', 'article_likes', ['article_id', 'user_id'], unique=True)
    op.create_index('idx_article_likes_user_created', 'article_likes', ['user_id', 'created_at'], unique=False)
    op.create_foreign_key('article_likes_ibfk_1', 'article_likes', 'articles', ['article_id'], ['id'])
    op.create_foreign_key('article_likes_ibfk_2', 'article_likes', 'users', ['user_id'], ['id'])


def downgrade() -> None:
    # article_likes: 先删外键，再恢复旧索引名，最后恢复外键
    op.drop_constraint('article_likes_ibfk_1', 'article_likes', type_='foreignkey')
    op.drop_constraint('article_likes_ibfk_2', 'article_likes', type_='foreignkey')
    op.drop_index('idx_article_likes_user_created', table_name='article_likes')
    op.drop_index('idx_article_likes_article_user', table_name='article_likes')
    op.create_index('idx_user_created', 'article_likes', ['user_id', 'created_at'], unique=False)
    op.create_index('idx_article_user', 'article_likes', ['article_id', 'user_id'], unique=True)
    op.create_foreign_key('article_likes_ibfk_1', 'article_likes', 'articles', ['article_id'], ['id'])
    op.create_foreign_key('article_likes_ibfk_2', 'article_likes', 'users', ['user_id'], ['id'])

    # article_favorites: 先删外键，再恢复旧索引名，最后恢复外键
    op.drop_constraint('article_favorites_ibfk_1', 'article_favorites', type_='foreignkey')
    op.drop_constraint('article_favorites_ibfk_2', 'article_favorites', type_='foreignkey')
    op.drop_index('idx_article_favorites_user_created', table_name='article_favorites')
    op.drop_index('idx_article_favorites_article_user', table_name='article_favorites')
    op.create_index('idx_user_created', 'article_favorites', ['user_id', 'created_at'], unique=False)
    op.create_index('idx_article_user', 'article_favorites', ['article_id', 'user_id'], unique=True)
    op.create_foreign_key('article_favorites_ibfk_1', 'article_favorites', 'articles', ['article_id'], ['id'])
    op.create_foreign_key('article_favorites_ibfk_2', 'article_favorites', 'users', ['user_id'], ['id'])
