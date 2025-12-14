"""
扩展审计日志表 / Extend audit logs table

添加完整的审计日志字段支持操作、登录、交易、系统事件
Add full audit log fields to support operation, login, trade, system events

Revision ID: 003
Revises: 002
Create Date: 2024-01-20 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    扩展审计日志表 / Extend audit logs table
    
    Changes:
    - 添加event_type字段 / Add event_type field
    - 添加trace_id和request_id字段 / Add trace_id and request_id fields
    - 添加操作相关字段 / Add operation related fields
    - 添加登录相关字段 / Add login related fields
    - 添加交易相关字段 / Add trade related fields
    - 添加系统相关字段 / Add system related fields
    - 创建保留策略表 / Create retention policies table
    """
    
    # 1. 添加新字段到audit_logs表 / Add new fields to audit_logs table
    
    # 事件类型字段 / Event type field
    op.add_column('audit_logs', sa.Column(
        'event_type', sa.String(20), nullable=True
    ))
    
    # 链路追踪字段 / Trace fields
    op.add_column('audit_logs', sa.Column(
        'trace_id', sa.String(36), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'request_id', sa.String(36), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'service_name', sa.String(50), nullable=True
    ))
    
    # 操作相关字段 / Operation related fields
    op.add_column('audit_logs', sa.Column(
        'operation_type', sa.String(20), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'resource_type', sa.String(50), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'old_value', postgresql.JSONB, nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'new_value', postgresql.JSONB, nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'success', sa.Boolean, nullable=True, server_default='true'
    ))
    op.add_column('audit_logs', sa.Column(
        'error_code', sa.String(50), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'error_message', sa.Text, nullable=True
    ))
    
    # 登录相关字段 / Login related fields
    op.add_column('audit_logs', sa.Column(
        'login_method', sa.String(20), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'is_suspicious', sa.Boolean, nullable=True, server_default='false'
    ))
    op.add_column('audit_logs', sa.Column(
        'failure_reason', sa.String(200), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'device_info', postgresql.JSONB, nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'session_duration', sa.Float, nullable=True
    ))
    
    # 交易相关字段 / Trade related fields
    op.add_column('audit_logs', sa.Column(
        'trade_type', sa.String(50), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'order_id', sa.String(50), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'signal_id', sa.String(50), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'strategy_id', sa.String(50), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'symbol', sa.String(20), nullable=True
    ))
    
    # 系统相关字段 / System related fields
    op.add_column('audit_logs', sa.Column(
        'system_event_type', sa.String(50), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'operator', sa.String(100), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'config_key', sa.String(100), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'target_service', sa.String(50), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'task_name', sa.String(100), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'status', sa.String(20), nullable=True
    ))
    op.add_column('audit_logs', sa.Column(
        'details', postgresql.JSONB, nullable=True
    ))
    
    # 添加created_at字段 / Add created_at field
    op.add_column('audit_logs', sa.Column(
        'created_at', sa.DateTime(timezone=True), nullable=True,
        server_default=sa.text('NOW()')
    ))
    
    # 2. 更新现有数据的event_type / Update event_type for existing data
    op.execute("""
        UPDATE audit_logs 
        SET event_type = 'operation',
            operation_type = action,
            resource_type = resource,
            trace_id = COALESCE(trace_id, gen_random_uuid()::text),
            request_id = COALESCE(request_id, gen_random_uuid()::text),
            service_name = 'quant-platform',
            success = CASE WHEN response_status < 400 THEN true ELSE false END,
            created_at = timestamp
        WHERE event_type IS NULL
    """)
    
    # 3. 设置event_type为非空 / Set event_type as not null
    op.alter_column('audit_logs', 'event_type', nullable=False)
    
    # 4. 创建新索引 / Create new indexes
    op.create_index('idx_audit_logs_event_type', 'audit_logs', ['event_type'])
    op.create_index('idx_audit_logs_trace_id', 'audit_logs', ['trace_id'])
    op.create_index('idx_audit_logs_request_id', 'audit_logs', ['request_id'])
    op.create_index('idx_audit_logs_resource_type', 'audit_logs', ['resource_type'])
    op.create_index('idx_audit_logs_operation_type', 'audit_logs', ['operation_type'])
    op.create_index('idx_audit_logs_success', 'audit_logs', ['success'])
    op.create_index('idx_audit_logs_order_id', 'audit_logs', ['order_id'],
                    postgresql_where=sa.text('order_id IS NOT NULL'))
    op.create_index('idx_audit_logs_strategy_id', 'audit_logs', ['strategy_id'],
                    postgresql_where=sa.text('strategy_id IS NOT NULL'))
    
    # 5. 创建复合索引 / Create composite indexes
    op.create_index(
        'idx_audit_logs_event_timestamp',
        'audit_logs',
        ['event_type', 'timestamp']
    )
    op.create_index(
        'idx_audit_logs_user_event_timestamp',
        'audit_logs',
        ['user_id', 'event_type', 'timestamp']
    )
    
    # 6. 添加约束 / Add constraints
    op.create_check_constraint(
        'chk_audit_logs_event_type',
        'audit_logs',
        "event_type IN ('operation', 'login', 'logout', 'trade', 'system')"
    )
    op.create_check_constraint(
        'chk_audit_logs_operation_type',
        'audit_logs',
        "operation_type IS NULL OR operation_type IN ('CREATE', 'UPDATE', 'DELETE', 'QUERY')"
    )
    
    # 7. 创建保留策略表 / Create retention policies table
    op.create_table(
        'audit_retention_policies',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('event_type', sa.String(20), nullable=False, unique=True),
        sa.Column('retention_days', sa.Integer, nullable=False),
        sa.Column('archive_enabled', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "event_type IN ('operation', 'login', 'logout', 'trade', 'system')",
            name='chk_retention_policies_event_type'
        ),
        sa.CheckConstraint(
            'retention_days > 0',
            name='chk_retention_policies_retention_days'
        )
    )
    
    # 8. 插入默认保留策略 / Insert default retention policies
    op.execute("""
        INSERT INTO audit_retention_policies (event_type, retention_days, archive_enabled)
        VALUES 
            ('operation', 180, true),
            ('login', 365, true),
            ('logout', 365, true),
            ('trade', 3650, true),
            ('system', 90, true)
    """)


def downgrade() -> None:
    """
    回滚审计日志表扩展 / Rollback audit logs table extension
    """
    # 删除保留策略表 / Drop retention policies table
    op.drop_table('audit_retention_policies')
    
    # 删除约束 / Drop constraints
    op.drop_constraint('chk_audit_logs_operation_type', 'audit_logs', type_='check')
    op.drop_constraint('chk_audit_logs_event_type', 'audit_logs', type_='check')
    
    # 删除索引 / Drop indexes
    op.drop_index('idx_audit_logs_user_event_timestamp', 'audit_logs')
    op.drop_index('idx_audit_logs_event_timestamp', 'audit_logs')
    op.drop_index('idx_audit_logs_strategy_id', 'audit_logs')
    op.drop_index('idx_audit_logs_order_id', 'audit_logs')
    op.drop_index('idx_audit_logs_success', 'audit_logs')
    op.drop_index('idx_audit_logs_operation_type', 'audit_logs')
    op.drop_index('idx_audit_logs_resource_type', 'audit_logs')
    op.drop_index('idx_audit_logs_request_id', 'audit_logs')
    op.drop_index('idx_audit_logs_trace_id', 'audit_logs')
    op.drop_index('idx_audit_logs_event_type', 'audit_logs')
    
    # 删除新增字段 / Drop new columns
    op.drop_column('audit_logs', 'created_at')
    op.drop_column('audit_logs', 'details')
    op.drop_column('audit_logs', 'status')
    op.drop_column('audit_logs', 'task_name')
    op.drop_column('audit_logs', 'target_service')
    op.drop_column('audit_logs', 'config_key')
    op.drop_column('audit_logs', 'operator')
    op.drop_column('audit_logs', 'system_event_type')
    op.drop_column('audit_logs', 'symbol')
    op.drop_column('audit_logs', 'strategy_id')
    op.drop_column('audit_logs', 'signal_id')
    op.drop_column('audit_logs', 'order_id')
    op.drop_column('audit_logs', 'trade_type')
    op.drop_column('audit_logs', 'session_duration')
    op.drop_column('audit_logs', 'device_info')
    op.drop_column('audit_logs', 'failure_reason')
    op.drop_column('audit_logs', 'is_suspicious')
    op.drop_column('audit_logs', 'login_method')
    op.drop_column('audit_logs', 'error_message')
    op.drop_column('audit_logs', 'error_code')
    op.drop_column('audit_logs', 'success')
    op.drop_column('audit_logs', 'new_value')
    op.drop_column('audit_logs', 'old_value')
    op.drop_column('audit_logs', 'resource_type')
    op.drop_column('audit_logs', 'operation_type')
    op.drop_column('audit_logs', 'service_name')
    op.drop_column('audit_logs', 'request_id')
    op.drop_column('audit_logs', 'trace_id')
    op.drop_column('audit_logs', 'event_type')
