"""
创建回测相关表 / Create backtest related tables

Revision ID: 001
Revises: 
Create Date: 2024-01-01 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    创建回测相关表 / Create backtest related tables
    
    Tables:
    - backtests: 回测主表 / Main backtest table
    - backtest_metrics: 回测指标表 / Backtest metrics table
    - backtest_trades: 回测交易表 / Backtest trades table
    - backtest_equity: 回测权益曲线表 / Backtest equity curve table
    - cost_templates: 成本模板表 / Cost templates table
    """
    
    # 1. 创建回测主表 / Create main backtest table
    op.create_table(
        'backtests',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, 
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('strategy_id', sa.String(255), nullable=False, index=True),
        sa.Column('symbols', postgresql.JSONB, nullable=False, server_default='[]'),
        sa.Column('start_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('end_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('initial_capital', sa.Numeric(20, 4), nullable=False),
        sa.Column('market_type', sa.String(20), nullable=False, server_default='a_share'),
        sa.Column('commission_config', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('slippage_config', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('stamp_duty_rate', sa.Numeric(10, 6), nullable=False, server_default='0'),
        sa.Column('benchmark', sa.String(50), nullable=True),
        sa.Column('parameters', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('model_id', sa.String(255), nullable=True),
        sa.Column('model_version', sa.Integer, nullable=True),
        
        # 版本绑定 / Version binding
        sa.Column('strategy_version', sa.String(64), nullable=False),
        sa.Column('data_version', sa.String(64), nullable=False),
        sa.Column('mlflow_model_version', sa.String(64), nullable=True),
        
        # 状态 / Status
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('error_message', sa.Text, nullable=True),
        sa.Column('execution_time_ms', sa.Numeric(15, 2), nullable=True),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, 
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, 
                  server_default=sa.text('NOW()')),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('version', sa.Integer, nullable=False, server_default='1'),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed', 'timeout', 'cancelled')",
            name='chk_backtests_status'
        ),
        sa.CheckConstraint(
            "market_type IN ('a_share', 'us_stock', 'crypto', 'futures', 'custom')",
            name='chk_backtests_market_type'
        )
    )
    
    # 创建索引 / Create indexes
    op.create_index('idx_backtests_strategy_status', 'backtests', 
                    ['strategy_id', 'status'], 
                    postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_backtests_created_at', 'backtests', 
                    ['created_at'], 
                    postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_backtests_created_by', 'backtests', 
                    ['created_by'], 
                    postgresql_where=sa.text('deleted_at IS NULL'))
    
    # 2. 创建回测指标表 / Create backtest metrics table
    op.create_table(
        'backtest_metrics',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('backtest_id', postgresql.UUID(as_uuid=True), nullable=False),
        
        # 收益指标 / Return metrics
        sa.Column('total_return', sa.Numeric(15, 6), nullable=True),
        sa.Column('annual_return', sa.Numeric(15, 6), nullable=True),
        sa.Column('gross_return', sa.Numeric(15, 6), nullable=True),
        sa.Column('net_return', sa.Numeric(15, 6), nullable=True),
        
        # 风险指标 / Risk metrics
        sa.Column('sharpe_ratio', sa.Numeric(10, 4), nullable=True),
        sa.Column('sortino_ratio', sa.Numeric(10, 4), nullable=True),
        sa.Column('calmar_ratio', sa.Numeric(10, 4), nullable=True),
        sa.Column('volatility', sa.Numeric(15, 6), nullable=True),
        sa.Column('max_drawdown', sa.Numeric(15, 6), nullable=True),
        sa.Column('max_drawdown_duration', sa.Integer, nullable=True),
        sa.Column('drawdown_start', sa.DateTime(timezone=True), nullable=True),
        sa.Column('drawdown_end', sa.DateTime(timezone=True), nullable=True),
        sa.Column('drawdown_recovery', sa.DateTime(timezone=True), nullable=True),
        
        # 交易统计 / Trade statistics
        sa.Column('total_trades', sa.Integer, nullable=True, server_default='0'),
        sa.Column('winning_trades', sa.Integer, nullable=True, server_default='0'),
        sa.Column('losing_trades', sa.Integer, nullable=True, server_default='0'),
        sa.Column('win_rate', sa.Numeric(10, 4), nullable=True),
        sa.Column('profit_factor', sa.Numeric(10, 4), nullable=True),
        
        # 成本统计 / Cost statistics
        sa.Column('total_commission', sa.Numeric(20, 4), nullable=True, server_default='0'),
        sa.Column('total_slippage', sa.Numeric(20, 4), nullable=True, server_default='0'),
        sa.Column('total_stamp_duty', sa.Numeric(20, 4), nullable=True, server_default='0'),
        
        # 基准比较 / Benchmark comparison
        sa.Column('benchmark_return', sa.Numeric(15, 6), nullable=True),
        sa.Column('alpha', sa.Numeric(15, 6), nullable=True),
        sa.Column('beta', sa.Numeric(10, 4), nullable=True),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        
        # 外键 / Foreign key
        sa.ForeignKeyConstraint(['backtest_id'], ['backtests.id'], 
                                name='fk_backtest_metrics_backtest_id',
                                ondelete='CASCADE')
    )
    
    op.create_index('idx_backtest_metrics_backtest_id', 'backtest_metrics', ['backtest_id'])
    
    # 3. 创建回测交易表 / Create backtest trades table
    op.create_table(
        'backtest_trades',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('backtest_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('symbol', sa.String(50), nullable=False),
        sa.Column('side', sa.String(10), nullable=False),
        sa.Column('quantity', sa.Numeric(20, 8), nullable=False),
        sa.Column('price', sa.Numeric(20, 8), nullable=False),
        sa.Column('gross_value', sa.Numeric(20, 4), nullable=False),
        sa.Column('commission', sa.Numeric(20, 4), nullable=False, server_default='0'),
        sa.Column('slippage_cost', sa.Numeric(20, 4), nullable=False, server_default='0'),
        sa.Column('stamp_duty', sa.Numeric(20, 4), nullable=False, server_default='0'),
        sa.Column('net_value', sa.Numeric(20, 4), nullable=False),
        sa.Column('pnl', sa.Numeric(20, 4), nullable=True, server_default='0'),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        
        # 约束 / Constraints
        sa.CheckConstraint("side IN ('buy', 'sell')", name='chk_backtest_trades_side'),
        
        # 外键 / Foreign key
        sa.ForeignKeyConstraint(['backtest_id'], ['backtests.id'],
                                name='fk_backtest_trades_backtest_id',
                                ondelete='CASCADE')
    )
    
    op.create_index('idx_backtest_trades_backtest_id', 'backtest_trades', ['backtest_id'])
    op.create_index('idx_backtest_trades_timestamp', 'backtest_trades', 
                    ['backtest_id', 'timestamp'])
    op.create_index('idx_backtest_trades_symbol', 'backtest_trades', 
                    ['backtest_id', 'symbol'])
    
    # 4. 创建回测权益曲线表 / Create backtest equity curve table
    op.create_table(
        'backtest_equity',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('backtest_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False),
        sa.Column('equity', sa.Numeric(20, 4), nullable=False),
        sa.Column('cash', sa.Numeric(20, 4), nullable=False),
        sa.Column('position_value', sa.Numeric(20, 4), nullable=False),
        sa.Column('daily_return', sa.Numeric(15, 8), nullable=True),
        sa.Column('cumulative_return', sa.Numeric(15, 8), nullable=True),
        sa.Column('drawdown', sa.Numeric(15, 8), nullable=True),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        
        # 外键 / Foreign key
        sa.ForeignKeyConstraint(['backtest_id'], ['backtests.id'],
                                name='fk_backtest_equity_backtest_id',
                                ondelete='CASCADE')
    )
    
    op.create_index('idx_backtest_equity_backtest_id', 'backtest_equity', ['backtest_id'])
    op.create_index('idx_backtest_equity_timestamp', 'backtest_equity', 
                    ['backtest_id', 'timestamp'])
    
    # 5. 创建成本模板表 / Create cost templates table
    op.create_table(
        'cost_templates',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('market_type', sa.String(20), nullable=False, unique=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('commission_config', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('slippage_config', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('stamp_duty_rate', sa.Numeric(10, 6), nullable=False, server_default='0'),
        sa.Column('transfer_fee_rate', sa.Numeric(10, 6), nullable=False, server_default='0'),
        sa.Column('description', sa.Text, nullable=True),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "market_type IN ('a_share', 'us_stock', 'crypto', 'futures', 'custom')",
            name='chk_cost_templates_market_type'
        )
    )
    
    op.create_index('idx_cost_templates_market_type', 'cost_templates', ['market_type'])


def downgrade() -> None:
    """
    删除回测相关表 / Drop backtest related tables
    """
    op.drop_table('cost_templates')
    op.drop_table('backtest_equity')
    op.drop_table('backtest_trades')
    op.drop_table('backtest_metrics')
    op.drop_table('backtests')
