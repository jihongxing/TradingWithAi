"""
多市场数据适配器数据库表 / Multi-Market Data Adapter Database Tables

Revision ID: 20231213_market_adapter
Revises: 20231213_model_toolchain_tables
Create Date: 2023-12-13

Requirements: 5.1, 7.1, 9.2, 10.1
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20231213_market_adapter'
down_revision = '20231213_model_toolchain'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    创建多市场数据适配器相关表 / Create multi-market data adapter tables
    """
    
    # ========================================================================
    # market_adapters - 市场适配器配置表 / Market Adapter Configuration Table
    # ========================================================================
    op.create_table(
        'market_adapters',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(100), nullable=False, unique=True,
                  comment='适配器名称 / Adapter name'),
        sa.Column('market_type', sa.String(20), nullable=False,
                  comment='市场类型 / Market type'),
        sa.Column('adapter_class', sa.String(200), nullable=False,
                  comment='适配器类路径 / Adapter class path'),
        sa.Column('config', postgresql.JSONB, nullable=False, server_default='{}',
                  comment='适配器配置 / Adapter configuration'),
        sa.Column('credentials_key', sa.String(100), nullable=True,
                  comment='凭证密钥名 / Credentials key name'),
        sa.Column('is_primary', sa.Boolean, nullable=False, server_default='false',
                  comment='是否为主数据源 / Whether primary source'),
        sa.Column('is_enabled', sa.Boolean, nullable=False, server_default='true',
                  comment='是否启用 / Whether enabled'),
        sa.Column('priority', sa.Integer, nullable=False, server_default='0',
                  comment='优先级(用于故障转移) / Priority for failover'),
        sa.Column('rate_limit', sa.Integer, nullable=True,
                  comment='速率限制(请求/分钟) / Rate limit (requests/min)'),
        sa.Column('health_status', sa.String(20), nullable=False, server_default="'unknown'",
                  comment='健康状态 / Health status'),
        sa.Column('last_health_check', sa.DateTime(timezone=True), nullable=True,
                  comment='最后健康检查时间 / Last health check time'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.CheckConstraint(
            "market_type IN ('cn_stock', 'us_stock', 'hk_stock', 'crypto', 'forex', 'futures')",
            name='chk_market_adapters_market_type'
        ),
        sa.CheckConstraint(
            "health_status IN ('healthy', 'degraded', 'unhealthy', 'unknown')",
            name='chk_market_adapters_health_status'
        ),
        comment='市场数据适配器配置 / Market data adapter configuration'
    )
    op.create_index('idx_market_adapters_market_type', 'market_adapters', ['market_type'])
    op.create_index('idx_market_adapters_enabled', 'market_adapters', ['is_enabled'],
                    postgresql_where=sa.text('is_enabled = true'))
    
    # ========================================================================
    # symbol_mappings - 标的映射表 / Symbol Mapping Table
    # ========================================================================
    op.create_table(
        'symbol_mappings',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('internal_symbol', sa.String(50), nullable=False,
                  comment='内部标的代码 / Internal symbol code'),
        sa.Column('external_symbol', sa.String(50), nullable=False,
                  comment='外部标的代码 / External symbol code'),
        sa.Column('source', sa.String(50), nullable=False,
                  comment='数据源 / Data source'),
        sa.Column('market_type', sa.String(20), nullable=False,
                  comment='市场类型 / Market type'),
        sa.Column('exchange', sa.String(20), nullable=True,
                  comment='交易所 / Exchange'),
        sa.Column('symbol_name', sa.String(200), nullable=True,
                  comment='标的名称 / Symbol name'),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true',
                  comment='是否有效 / Whether active'),
        sa.Column('confidence', sa.Float, nullable=False, server_default='1.0',
                  comment='映射置信度 / Mapping confidence'),
        sa.Column('metadata', postgresql.JSONB, nullable=False, server_default='{}',
                  comment='元数据 / Metadata'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.UniqueConstraint('internal_symbol', 'source', 'market_type',
                           name='uq_symbol_mappings_internal'),
        comment='标的代码映射 / Symbol code mapping'
    )
    op.create_index('idx_symbol_mappings_internal', 'symbol_mappings',
                    ['internal_symbol', 'market_type'])
    op.create_index('idx_symbol_mappings_external', 'symbol_mappings',
                    ['external_symbol', 'source'])
    op.create_index('idx_symbol_mappings_source', 'symbol_mappings', ['source'])

    
    # ========================================================================
    # cost_model_configs - 成本模型配置表 / Cost Model Configuration Table
    # ========================================================================
    op.create_table(
        'cost_model_configs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(100), nullable=False,
                  comment='配置名称 / Configuration name'),
        sa.Column('market_type', sa.String(20), nullable=False,
                  comment='市场类型 / Market type'),
        sa.Column('version', sa.Integer, nullable=False, server_default='1',
                  comment='版本号 / Version number'),
        sa.Column('commission', postgresql.JSONB, nullable=False,
                  comment='佣金结构 / Commission structure'),
        sa.Column('stamp_duty', postgresql.JSONB, nullable=True,
                  comment='印花税结构 / Stamp duty structure'),
        sa.Column('transfer_fee', postgresql.JSONB, nullable=True,
                  comment='过户费结构 / Transfer fee structure'),
        sa.Column('slippage_model', sa.String(20), nullable=False, server_default="'linear'",
                  comment='滑点模型类型 / Slippage model type'),
        sa.Column('slippage_params', postgresql.JSONB, nullable=False, server_default='{}',
                  comment='滑点模型参数 / Slippage model parameters'),
        sa.Column('impact_model', sa.String(20), nullable=False, server_default="'sqrt'",
                  comment='冲击模型类型 / Impact model type'),
        sa.Column('impact_params', postgresql.JSONB, nullable=False, server_default='{}',
                  comment='冲击模型参数 / Impact model parameters'),
        sa.Column('is_default', sa.Boolean, nullable=False, server_default='false',
                  comment='是否为默认配置 / Whether default'),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true',
                  comment='是否有效 / Whether active'),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True,
                  comment='创建人 / Created by'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True,
                  comment='软删除时间 / Soft delete time'),
        sa.CheckConstraint(
            "slippage_model IN ('fixed', 'linear', 'sqrt', 'volume_based')",
            name='chk_cost_model_slippage'
        ),
        sa.CheckConstraint(
            "impact_model IN ('linear', 'sqrt', 'almgren_chriss', 'power_law')",
            name='chk_cost_model_impact'
        ),
        comment='交易成本模型配置 / Trading cost model configuration'
    )
    op.create_index('idx_cost_model_configs_market', 'cost_model_configs',
                    ['market_type', 'is_default'],
                    postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_cost_model_configs_name_version', 'cost_model_configs',
                    ['name', 'version'])
    
    # ========================================================================
    # market_calendars - 市场日历表 / Market Calendar Table
    # ========================================================================
    op.create_table(
        'market_calendars',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('market_type', sa.String(20), nullable=False,
                  comment='市场类型 / Market type'),
        sa.Column('date', sa.Date, nullable=False,
                  comment='日期 / Date'),
        sa.Column('is_trading_day', sa.Boolean, nullable=False, server_default='true',
                  comment='是否交易日 / Whether trading day'),
        sa.Column('is_early_close', sa.Boolean, nullable=False, server_default='false',
                  comment='是否提前收盘 / Whether early close'),
        sa.Column('holiday_name', sa.String(100), nullable=True,
                  comment='节假日名称 / Holiday name'),
        sa.Column('sessions', postgresql.JSONB, nullable=False, server_default='[]',
                  comment='交易时段 / Trading sessions'),
        sa.Column('notes', sa.Text, nullable=True,
                  comment='备注 / Notes'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.UniqueConstraint('market_type', 'date', name='uq_market_calendars_market_date'),
        comment='市场交易日历 / Market trading calendar'
    )
    op.create_index('idx_market_calendars_date', 'market_calendars',
                    ['market_type', 'date'])
    op.create_index('idx_market_calendars_trading', 'market_calendars',
                    ['market_type', 'date'],
                    postgresql_where=sa.text('is_trading_day = true'))

    
    # ========================================================================
    # data_quality_records - 数据质量记录表 / Data Quality Records Table
    # ========================================================================
    op.create_table(
        'data_quality_records',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('symbol', sa.String(50), nullable=False,
                  comment='标的代码 / Symbol code'),
        sa.Column('market_type', sa.String(20), nullable=False,
                  comment='市场类型 / Market type'),
        sa.Column('check_time', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()'),
                  comment='检查时间 / Check time'),
        sa.Column('completeness_score', sa.Float, nullable=False, server_default='0.0',
                  comment='完整性分数 / Completeness score'),
        sa.Column('consistency_score', sa.Float, nullable=False, server_default='0.0',
                  comment='一致性分数 / Consistency score'),
        sa.Column('timeliness_score', sa.Float, nullable=False, server_default='0.0',
                  comment='时效性分数 / Timeliness score'),
        sa.Column('accuracy_score', sa.Float, nullable=False, server_default='0.0',
                  comment='准确性分数 / Accuracy score'),
        sa.Column('overall_score', sa.Float, nullable=False, server_default='0.0',
                  comment='综合分数 / Overall score'),
        sa.Column('total_records', sa.Integer, nullable=False, server_default='0',
                  comment='总记录数 / Total records'),
        sa.Column('missing_records', sa.Integer, nullable=False, server_default='0',
                  comment='缺失记录数 / Missing records'),
        sa.Column('outlier_records', sa.Integer, nullable=False, server_default='0',
                  comment='异常记录数 / Outlier records'),
        sa.Column('issues', postgresql.JSONB, nullable=False, server_default='[]',
                  comment='问题列表 / Issue list'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        comment='数据质量检查记录 / Data quality check records'
    )
    op.create_index('idx_data_quality_symbol', 'data_quality_records',
                    ['symbol', 'market_type', 'check_time'])
    op.create_index('idx_data_quality_time', 'data_quality_records',
                    ['check_time'])
    
    # ========================================================================
    # data_lineage - 数据血缘表 / Data Lineage Table
    # ========================================================================
    op.create_table(
        'data_lineage',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('symbol', sa.String(50), nullable=False,
                  comment='标的代码 / Symbol code'),
        sa.Column('market_type', sa.String(20), nullable=False,
                  comment='市场类型 / Market type'),
        sa.Column('source', sa.String(50), nullable=False,
                  comment='数据源 / Data source'),
        sa.Column('source_version', sa.String(50), nullable=True,
                  comment='数据源版本 / Source version'),
        sa.Column('operation', sa.String(50), nullable=False,
                  comment='操作类型 / Operation type'),
        sa.Column('operation_params', postgresql.JSONB, nullable=False, server_default='{}',
                  comment='操作参数 / Operation parameters'),
        sa.Column('fetch_time', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()'),
                  comment='获取时间 / Fetch time'),
        sa.Column('data_start', sa.DateTime(timezone=True), nullable=True,
                  comment='数据开始时间 / Data start time'),
        sa.Column('data_end', sa.DateTime(timezone=True), nullable=True,
                  comment='数据结束时间 / Data end time'),
        sa.Column('parent_id', postgresql.UUID(as_uuid=True), nullable=True,
                  comment='父记录ID / Parent record ID'),
        sa.Column('transformations', postgresql.JSONB, nullable=False, server_default='[]',
                  comment='转换列表 / Transformation list'),
        sa.Column('consumed_by', postgresql.JSONB, nullable=False, server_default='[]',
                  comment='消费者列表 / Consumer list'),
        sa.Column('record_count', sa.Integer, nullable=True,
                  comment='记录数量 / Record count'),
        sa.Column('checksum', sa.String(64), nullable=True,
                  comment='数据校验和 / Data checksum'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['parent_id'], ['data_lineage.id'],
                               name='fk_data_lineage_parent'),
        comment='数据血缘追踪 / Data lineage tracking'
    )
    op.create_index('idx_data_lineage_symbol', 'data_lineage',
                    ['symbol', 'market_type', 'fetch_time'])
    op.create_index('idx_data_lineage_source', 'data_lineage',
                    ['source', 'fetch_time'])
    op.create_index('idx_data_lineage_parent', 'data_lineage', ['parent_id'])


def downgrade() -> None:
    """
    删除多市场数据适配器相关表 / Drop multi-market data adapter tables
    """
    op.drop_table('data_lineage')
    op.drop_table('data_quality_records')
    op.drop_table('market_calendars')
    op.drop_table('cost_model_configs')
    op.drop_table('symbol_mappings')
    op.drop_table('market_adapters')
