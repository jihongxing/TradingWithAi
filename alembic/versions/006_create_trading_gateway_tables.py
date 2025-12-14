"""
创建交易网关表 / Create trading gateway tables

Revision ID: 006
Revises: 005_create_compliance_tables
Create Date: 2024-12-13

Tables:
    - gateway_orders: 网关订单表
    - fills: 成交记录表
    - positions: 持仓表
    - broker_configs: 券商配置表
    - risk_limits: 风控限制表
    - execution_reports: 执行报告表
    - trading_audit_logs: 交易审计日志表
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB


# revision identifiers, used by Alembic.
revision = '006'
down_revision = '005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    创建交易网关相关表 / Create trading gateway related tables
    """
    
    # ========================================================================
    # 券商配置表 / Broker Configs Table
    # ========================================================================
    op.create_table(
        'broker_configs',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('protocol', sa.String(20), nullable=False),
        sa.Column('api_endpoint', sa.String(500), nullable=False),
        sa.Column('credentials', JSONB, nullable=False, server_default='{}'),
        sa.Column('settings', JSONB, nullable=False, server_default='{}'),
        sa.Column('is_enabled', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('is_paper_trading', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('supported_order_types', JSONB, nullable=False, server_default='["market", "limit"]'),
        sa.Column('supported_symbols', JSONB, nullable=False, server_default='[]'),
        sa.Column('rate_limit', sa.Integer, nullable=False, server_default='100'),
        sa.Column('max_retries', sa.Integer, nullable=False, server_default='3'),
        sa.Column('retry_delay_ms', sa.Integer, nullable=False, server_default='1000'),
        sa.Column('connection_timeout_ms', sa.Integer, nullable=False, server_default='5000'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', UUID(as_uuid=True), nullable=True),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('version', sa.Integer, nullable=False, server_default='1'),
        sa.CheckConstraint(
            "protocol IN ('rest', 'websocket', 'fix', 'mock')",
            name='chk_broker_configs_protocol'
        ),
    )
    
    op.create_index('idx_broker_configs_name', 'broker_configs', ['name'], unique=True, postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_broker_configs_enabled', 'broker_configs', ['is_enabled'], postgresql_where=sa.text('deleted_at IS NULL'))
    
    # ========================================================================
    # 网关订单表 / Gateway Orders Table
    # ========================================================================
    op.create_table(
        'gateway_orders',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('account_id', sa.String(100), nullable=False),
        sa.Column('broker_id', UUID(as_uuid=True), sa.ForeignKey('broker_configs.id'), nullable=False),
        sa.Column('symbol', sa.String(50), nullable=False),
        sa.Column('side', sa.String(10), nullable=False),
        sa.Column('order_type', sa.String(20), nullable=False),
        sa.Column('quantity', sa.Numeric(20, 8), nullable=False),
        sa.Column('price', sa.Numeric(20, 8), nullable=True),
        sa.Column('stop_price', sa.Numeric(20, 8), nullable=True),
        sa.Column('time_in_force', sa.String(10), nullable=False, server_default='day'),
        sa.Column('expire_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('filled_quantity', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('average_fill_price', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('remaining_quantity', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('broker_order_id', sa.String(100), nullable=True),
        sa.Column('strategy_id', sa.String(100), nullable=True),
        sa.Column('signal_id', sa.String(100), nullable=True),
        sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('filled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reject_reason', sa.Text, nullable=True),
        sa.Column('commission', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('slippage', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('retry_count', sa.Integer, nullable=False, server_default='0'),
        sa.Column('metadata', JSONB, nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('version', sa.Integer, nullable=False, server_default='1'),
        sa.CheckConstraint(
            "side IN ('buy', 'sell')",
            name='chk_gateway_orders_side'
        ),
        sa.CheckConstraint(
            "order_type IN ('market', 'limit', 'stop', 'stop_limit')",
            name='chk_gateway_orders_order_type'
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'submitted', 'partial_filled', 'filled', 'cancelled', 'rejected', 'expired', 'failed')",
            name='chk_gateway_orders_status'
        ),
        sa.CheckConstraint(
            "time_in_force IN ('day', 'gtc', 'ioc', 'fok', 'gtd')",
            name='chk_gateway_orders_tif'
        ),
    )
    
    op.create_index('idx_gateway_orders_account', 'gateway_orders', ['account_id'])
    op.create_index('idx_gateway_orders_broker', 'gateway_orders', ['broker_id'])
    op.create_index('idx_gateway_orders_symbol', 'gateway_orders', ['symbol'])
    op.create_index('idx_gateway_orders_status', 'gateway_orders', ['status'])
    op.create_index('idx_gateway_orders_account_status', 'gateway_orders', ['account_id', 'status'])
    op.create_index('idx_gateway_orders_broker_order_id', 'gateway_orders', ['broker_order_id'])
    op.create_index('idx_gateway_orders_created_at', 'gateway_orders', ['created_at'])
    op.create_index('idx_gateway_orders_strategy', 'gateway_orders', ['strategy_id'], postgresql_where=sa.text("strategy_id IS NOT NULL"))
    
    # ========================================================================
    # 成交记录表 / Fills Table
    # ========================================================================
    op.create_table(
        'fills',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('order_id', UUID(as_uuid=True), sa.ForeignKey('gateway_orders.id'), nullable=False),
        sa.Column('broker_fill_id', sa.String(100), nullable=True),
        sa.Column('symbol', sa.String(50), nullable=False),
        sa.Column('side', sa.String(10), nullable=False),
        sa.Column('quantity', sa.Numeric(20, 8), nullable=False),
        sa.Column('price', sa.Numeric(20, 8), nullable=False),
        sa.Column('commission', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('account_id', sa.String(100), nullable=False),
        sa.Column('broker_id', UUID(as_uuid=True), sa.ForeignKey('broker_configs.id'), nullable=False),
        sa.Column('is_partial', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('metadata', JSONB, nullable=False, server_default='{}'),
        sa.CheckConstraint(
            "side IN ('buy', 'sell')",
            name='chk_fills_side'
        ),
    )
    
    op.create_index('idx_fills_order', 'fills', ['order_id'])
    op.create_index('idx_fills_account', 'fills', ['account_id'])
    op.create_index('idx_fills_symbol', 'fills', ['symbol'])
    op.create_index('idx_fills_timestamp', 'fills', ['timestamp'])
    op.create_index('idx_fills_broker_fill_id', 'fills', ['broker_fill_id'], postgresql_where=sa.text("broker_fill_id IS NOT NULL"))
    
    # ========================================================================
    # 持仓表 / Positions Table
    # ========================================================================
    op.create_table(
        'positions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('account_id', sa.String(100), nullable=False),
        sa.Column('broker_id', UUID(as_uuid=True), sa.ForeignKey('broker_configs.id'), nullable=False),
        sa.Column('symbol', sa.String(50), nullable=False),
        sa.Column('quantity', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('average_cost', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('market_price', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('unrealized_pnl', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('realized_pnl', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('cost_basis', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('last_fill_id', UUID(as_uuid=True), nullable=True),
        sa.Column('metadata', JSONB, nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('version', sa.Integer, nullable=False, server_default='1'),
        sa.UniqueConstraint('account_id', 'broker_id', 'symbol', name='uq_positions_account_broker_symbol'),
    )
    
    op.create_index('idx_positions_account', 'positions', ['account_id'])
    op.create_index('idx_positions_broker', 'positions', ['broker_id'])
    op.create_index('idx_positions_symbol', 'positions', ['symbol'])
    op.create_index('idx_positions_account_broker', 'positions', ['account_id', 'broker_id'])
    
    # ========================================================================
    # 风控限制表 / Risk Limits Table
    # ========================================================================
    op.create_table(
        'risk_limits',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('limit_type', sa.String(50), nullable=False),
        sa.Column('account_id', sa.String(100), nullable=True),
        sa.Column('symbol', sa.String(50), nullable=True),
        sa.Column('broker_id', UUID(as_uuid=True), nullable=True),
        sa.Column('max_value', sa.Numeric(20, 8), nullable=False),
        sa.Column('current_value', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('warning_threshold', sa.Numeric(5, 4), nullable=False, server_default='0.8'),
        sa.Column('is_enabled', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('is_breached', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('last_breach_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata', JSONB, nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('version', sa.Integer, nullable=False, server_default='1'),
    )
    
    op.create_index('idx_risk_limits_type', 'risk_limits', ['limit_type'], postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_risk_limits_account', 'risk_limits', ['account_id'], postgresql_where=sa.text('deleted_at IS NULL AND account_id IS NOT NULL'))
    op.create_index('idx_risk_limits_enabled', 'risk_limits', ['is_enabled'], postgresql_where=sa.text('deleted_at IS NULL'))
    
    # ========================================================================
    # 执行报告表 / Execution Reports Table
    # ========================================================================
    op.create_table(
        'execution_reports',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('order_id', UUID(as_uuid=True), sa.ForeignKey('gateway_orders.id'), nullable=False),
        sa.Column('broker_order_id', sa.String(100), nullable=True),
        sa.Column('broker_exec_id', sa.String(100), nullable=True),
        sa.Column('exec_type', sa.String(20), nullable=False),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('filled_quantity', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('filled_price', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('cumulative_quantity', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('average_price', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('remaining_quantity', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('commission', sa.Numeric(20, 8), nullable=False, server_default='0'),
        sa.Column('text', sa.Text, nullable=True),
        sa.Column('reject_reason', sa.Text, nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('metadata', JSONB, nullable=False, server_default='{}'),
        sa.CheckConstraint(
            "exec_type IN ('new', 'partial_fill', 'fill', 'cancelled', 'rejected', 'expired', 'replaced')",
            name='chk_execution_reports_exec_type'
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'submitted', 'partial_filled', 'filled', 'cancelled', 'rejected', 'expired', 'failed')",
            name='chk_execution_reports_status'
        ),
    )
    
    op.create_index('idx_execution_reports_order', 'execution_reports', ['order_id'])
    op.create_index('idx_execution_reports_timestamp', 'execution_reports', ['timestamp'])
    op.create_index('idx_execution_reports_exec_type', 'execution_reports', ['exec_type'])
    
    # ========================================================================
    # 交易审计日志表 / Trading Audit Logs Table
    # ========================================================================
    op.create_table(
        'trading_audit_logs',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('action', sa.String(50), nullable=False),
        sa.Column('entity_type', sa.String(50), nullable=False),
        sa.Column('entity_id', sa.String(100), nullable=False),
        sa.Column('user_id', sa.String(100), nullable=True),
        sa.Column('account_id', sa.String(100), nullable=True),
        sa.Column('session_id', sa.String(100), nullable=True),
        sa.Column('request_id', sa.String(100), nullable=True),
        sa.Column('trace_id', sa.String(100), nullable=True),
        sa.Column('before_state', JSONB, nullable=False, server_default='{}'),
        sa.Column('after_state', JSONB, nullable=False, server_default='{}'),
        sa.Column('details', JSONB, nullable=False, server_default='{}'),
        sa.Column('ip_address', sa.String(50), nullable=True),
        sa.Column('user_agent', sa.Text, nullable=True),
        sa.Column('hash', sa.String(64), nullable=False),
        sa.Column('prev_hash', sa.String(64), nullable=True),
        sa.Column('sequence', sa.BigInteger, nullable=False),
    )
    
    op.create_index('idx_trading_audit_logs_timestamp', 'trading_audit_logs', ['timestamp'])
    op.create_index('idx_trading_audit_logs_action', 'trading_audit_logs', ['action'])
    op.create_index('idx_trading_audit_logs_entity', 'trading_audit_logs', ['entity_type', 'entity_id'])
    op.create_index('idx_trading_audit_logs_user', 'trading_audit_logs', ['user_id'], postgresql_where=sa.text("user_id IS NOT NULL"))
    op.create_index('idx_trading_audit_logs_account', 'trading_audit_logs', ['account_id'], postgresql_where=sa.text("account_id IS NOT NULL"))
    op.create_index('idx_trading_audit_logs_sequence', 'trading_audit_logs', ['sequence'], unique=True)


def downgrade() -> None:
    """
    删除交易网关相关表 / Drop trading gateway related tables
    """
    op.drop_table('trading_audit_logs')
    op.drop_table('execution_reports')
    op.drop_table('risk_limits')
    op.drop_table('positions')
    op.drop_table('fills')
    op.drop_table('gateway_orders')
    op.drop_table('broker_configs')
