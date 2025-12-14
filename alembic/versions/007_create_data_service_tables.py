"""
创建数据服务表 / Create data service tables

Revision ID: 007
Revises: 006_create_trading_gateway_tables
Create Date: 2024-12-14

数据源、数据任务、数据版本、特征表
Data sources, data tasks, data versions, features tables
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '007'
down_revision = '006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    创建数据服务相关表 / Create data service related tables
    """
    # ========================================================================
    # 数据源表 / Data Sources Table
    # ========================================================================
    op.create_table(
        'data_sources',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(100), nullable=False, unique=True),
        sa.Column('type', sa.String(50), nullable=False),
        sa.Column('status', sa.String(20), nullable=False, server_default='active'),
        sa.Column('config', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('last_sync', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('active', 'inactive', 'error')", name='chk_data_sources_status'),
    )
    
    # 索引 / Indexes
    op.create_index('idx_data_sources_name', 'data_sources', ['name'], postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_data_sources_type', 'data_sources', ['type'])
    op.create_index('idx_data_sources_status', 'data_sources', ['status'])
    
    # ========================================================================
    # 数据任务表 / Data Tasks Table
    # ========================================================================
    op.create_table(
        'data_tasks',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('source_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('data_sources.id'), nullable=False),
        sa.Column('cron_expression', sa.String(100), nullable=False),
        sa.Column('status', sa.String(20), nullable=False, server_default='active'),
        sa.Column('symbols', postgresql.JSONB, nullable=False, server_default='[]'),
        sa.Column('config', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('last_run', sa.DateTime(timezone=True), nullable=True),
        sa.Column('next_run', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_run_status', sa.String(20), nullable=True),
        sa.Column('last_run_message', sa.Text, nullable=True),
        sa.Column('run_count', sa.Integer, nullable=False, server_default='0'),
        sa.Column('error_count', sa.Integer, nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("status IN ('active', 'inactive', 'running', 'error')", name='chk_data_tasks_status'),
    )
    
    # 索引 / Indexes
    op.create_index('idx_data_tasks_source', 'data_tasks', ['source_id'])
    op.create_index('idx_data_tasks_status', 'data_tasks', ['status'])
    op.create_index('idx_data_tasks_next_run', 'data_tasks', ['next_run'])
    
    # ========================================================================
    # 数据版本表 / Data Versions Table
    # ========================================================================
    op.create_table(
        'data_versions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('version', sa.String(50), nullable=False, unique=True),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('data_hash', sa.String(64), nullable=True),
        sa.Column('row_count', sa.Integer, nullable=True),
        sa.Column('file_size_bytes', sa.Integer, nullable=True),
        sa.Column('symbols_count', sa.Integer, nullable=True),
        sa.Column('start_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('end_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('source', sa.String(50), nullable=True),
        sa.Column('file_path', sa.String(500), nullable=True),
        # 注意: 'metadata' 是 SQLAlchemy ORM 保留字，使用 'meta_info' 代替
        # Note: 'metadata' is reserved in SQLAlchemy ORM, using 'meta_info' instead
        sa.Column('meta_info', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    
    # 索引 / Indexes
    op.create_index('idx_data_versions_version', 'data_versions', ['version'])
    op.create_index('idx_data_versions_created_at', 'data_versions', ['created_at'])
    
    # ========================================================================
    # 特征表 / Features Table
    # ========================================================================
    op.create_table(
        'features',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(100), nullable=False, unique=True),
        sa.Column('display_name', sa.String(200), nullable=True),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('category', sa.String(50), nullable=False, server_default='custom'),
        sa.Column('formula', sa.Text, nullable=True),
        sa.Column('data_type', sa.String(20), nullable=False, server_default='float'),
        sa.Column('is_builtin', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('is_enabled', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('config', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
    )
    
    # 索引 / Indexes
    op.create_index('idx_features_name', 'features', ['name'], postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_features_category', 'features', ['category'])
    op.create_index('idx_features_is_enabled', 'features', ['is_enabled'])


def downgrade() -> None:
    """
    删除数据服务相关表 / Drop data service related tables
    """
    # 删除特征表 / Drop features table
    op.drop_index('idx_features_is_enabled', table_name='features')
    op.drop_index('idx_features_category', table_name='features')
    op.drop_index('idx_features_name', table_name='features')
    op.drop_table('features')
    
    # 删除数据版本表 / Drop data versions table
    op.drop_index('idx_data_versions_created_at', table_name='data_versions')
    op.drop_index('idx_data_versions_version', table_name='data_versions')
    op.drop_table('data_versions')
    
    # 删除数据任务表 / Drop data tasks table
    op.drop_index('idx_data_tasks_next_run', table_name='data_tasks')
    op.drop_index('idx_data_tasks_status', table_name='data_tasks')
    op.drop_index('idx_data_tasks_source', table_name='data_tasks')
    op.drop_table('data_tasks')
    
    # 删除数据源表 / Drop data sources table
    op.drop_index('idx_data_sources_status', table_name='data_sources')
    op.drop_index('idx_data_sources_type', table_name='data_sources')
    op.drop_index('idx_data_sources_name', table_name='data_sources')
    op.drop_table('data_sources')
