from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'c8f9d1a2b3c4'
down_revision: Union[str, None] = 'bf3c0c4de5a1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'adopt_trees',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('display_name', sa.String(length=100), nullable=False),
        sa.Column('age_label', sa.String(length=50), nullable=False),
        sa.Column('estimated_yield_label', sa.String(length=50), nullable=False),
        sa.Column('yield_score', sa.Integer(), nullable=False),
        sa.Column('status_text', sa.String(length=100), nullable=False),
        sa.Column('weather_tag', sa.String(length=100), nullable=False),
        sa.Column('image_url', sa.String(length=512), nullable=False),
        sa.Column('tags', sa.String(length=500), nullable=False),
        sa.Column('blockchain_hash', sa.String(length=255), nullable=False),
        sa.Column('farmer_name', sa.String(length=100), nullable=False),
        sa.Column('farmer_avatar', sa.String(length=512), nullable=True),
        sa.Column('weather_location', sa.String(length=100), nullable=False),
        sa.Column('weather_wind', sa.String(length=100), nullable=False),
        sa.Column('weather_temperature', sa.Integer(), nullable=False),
        sa.Column('growth_stage', sa.String(length=50), nullable=False),
        sa.Column('growth_progress', sa.Integer(), nullable=False),
        sa.Column('power_value', sa.Integer(), nullable=False),
        sa.Column('grid_id', sa.Integer(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_available', sa.Boolean(), nullable=False),
        sa.Column('sort_order', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_adopt_trees_name'), 'adopt_trees', ['name'], unique=False)
    op.create_index(op.f('ix_adopt_trees_yield_score'), 'adopt_trees', ['yield_score'], unique=False)
    op.create_index(op.f('ix_adopt_trees_grid_id'), 'adopt_trees', ['grid_id'], unique=False)
    op.create_index(op.f('ix_adopt_trees_is_active'), 'adopt_trees', ['is_active'], unique=False)
    op.create_index(op.f('ix_adopt_trees_is_available'), 'adopt_trees', ['is_available'], unique=False)

    op.create_table(
        'adopt_orders',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('order_no', sa.String(length=50), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('tree_id', sa.Integer(), nullable=False),
        sa.Column('package_id', sa.Integer(), nullable=False),
        sa.Column('package_name', sa.String(length=100), nullable=False),
        sa.Column('package_price', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tree_id'], ['adopt_trees.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_adopt_orders_order_no'), 'adopt_orders', ['order_no'], unique=True)
    op.create_index(op.f('ix_adopt_orders_user_id'), 'adopt_orders', ['user_id'], unique=False)
    op.create_index(op.f('ix_adopt_orders_tree_id'), 'adopt_orders', ['tree_id'], unique=False)
    op.create_index(op.f('ix_adopt_orders_status'), 'adopt_orders', ['status'], unique=False)

    op.create_table(
        'adopt_timeline_events',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('tree_id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(length=100), nullable=False),
        sa.Column('tag_type', sa.String(length=20), nullable=False),
        sa.Column('event_date', sa.Date(), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('image_url', sa.String(length=512), nullable=True),
        sa.Column('alert_info', sa.String(length=255), nullable=True),
        sa.Column('sort_order', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tree_id'], ['adopt_trees.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_adopt_timeline_events_tree_id'), 'adopt_timeline_events', ['tree_id'], unique=False)
    op.create_index(op.f('ix_adopt_timeline_events_event_date'), 'adopt_timeline_events', ['event_date'], unique=False)
    op.create_index(op.f('ix_adopt_timeline_events_is_active'), 'adopt_timeline_events', ['is_active'], unique=False)

    op.create_table(
        'adopt_messages',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('tree_id', sa.Integer(), nullable=False),
        sa.Column('tag', sa.String(length=50), nullable=False),
        sa.Column('tag_type', sa.String(length=20), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('is_read', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['tree_id'], ['adopt_trees.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_adopt_messages_user_id'), 'adopt_messages', ['user_id'], unique=False)
    op.create_index(op.f('ix_adopt_messages_tree_id'), 'adopt_messages', ['tree_id'], unique=False)
    op.create_index(op.f('ix_adopt_messages_is_read'), 'adopt_messages', ['is_read'], unique=False)

    op.create_table(
        'adopt_grid_snapshots',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('grid_id', sa.Integer(), nullable=False),
        sa.Column('soil_moisture', sa.Integer(), nullable=False),
        sa.Column('temperature', sa.Integer(), nullable=False),
        sa.Column('ai_health_score', sa.Integer(), nullable=False),
        sa.Column('panorama_url', sa.String(length=512), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_adopt_grid_snapshots_grid_id'), 'adopt_grid_snapshots', ['grid_id'], unique=True)
    op.create_index(op.f('ix_adopt_grid_snapshots_is_active'), 'adopt_grid_snapshots', ['is_active'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_adopt_grid_snapshots_is_active'), table_name='adopt_grid_snapshots')
    op.drop_index(op.f('ix_adopt_grid_snapshots_grid_id'), table_name='adopt_grid_snapshots')
    op.drop_table('adopt_grid_snapshots')

    op.drop_index(op.f('ix_adopt_messages_is_read'), table_name='adopt_messages')
    op.drop_index(op.f('ix_adopt_messages_tree_id'), table_name='adopt_messages')
    op.drop_index(op.f('ix_adopt_messages_user_id'), table_name='adopt_messages')
    op.drop_table('adopt_messages')

    op.drop_index(op.f('ix_adopt_timeline_events_is_active'), table_name='adopt_timeline_events')
    op.drop_index(op.f('ix_adopt_timeline_events_event_date'), table_name='adopt_timeline_events')
    op.drop_index(op.f('ix_adopt_timeline_events_tree_id'), table_name='adopt_timeline_events')
    op.drop_table('adopt_timeline_events')

    op.drop_index(op.f('ix_adopt_orders_status'), table_name='adopt_orders')
    op.drop_index(op.f('ix_adopt_orders_tree_id'), table_name='adopt_orders')
    op.drop_index(op.f('ix_adopt_orders_user_id'), table_name='adopt_orders')
    op.drop_index(op.f('ix_adopt_orders_order_no'), table_name='adopt_orders')
    op.drop_table('adopt_orders')

    op.drop_index(op.f('ix_adopt_trees_is_available'), table_name='adopt_trees')
    op.drop_index(op.f('ix_adopt_trees_is_active'), table_name='adopt_trees')
    op.drop_index(op.f('ix_adopt_trees_grid_id'), table_name='adopt_trees')
    op.drop_index(op.f('ix_adopt_trees_yield_score'), table_name='adopt_trees')
    op.drop_index(op.f('ix_adopt_trees_name'), table_name='adopt_trees')
    op.drop_table('adopt_trees')
