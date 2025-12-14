"""Agent Framework Tables

Revision ID: agent_framework_001
Revises: 
Create Date: 2023-12-13

智能体框架数据库表迁移
Agent Framework Database Tables Migration
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'agent_framework_001'
down_revision = '20231213_training'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    创建智能体框架相关表 / Create agent framework related tables
    """
    
    # ==========================================================================
    # 智能体配置表 / Agent Configuration Table
    # ==========================================================================
    op.create_table(
        'agent_configs',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('agent_id', sa.String(100), nullable=False, unique=True),
        sa.Column('agent_type', sa.String(20), nullable=False),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('input_channels', postgresql.JSONB, nullable=False, server_default='[]'),
        sa.Column('output_channels', postgresql.JSONB, nullable=False, server_default='[]'),
        sa.Column('timeout_ms', sa.Integer, nullable=False, server_default='5000'),
        sa.Column('retry_count', sa.Integer, nullable=False, server_default='3'),
        sa.Column('parameters', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('state', sa.String(20), nullable=False, server_default='created'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('deleted_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('version', sa.Integer, server_default='1'),
        sa.CheckConstraint(
            "agent_type IN ('signal', 'risk', 'execution', 'custom')",
            name='chk_agent_configs_type'
        ),
        sa.CheckConstraint(
            "state IN ('created', 'deployed', 'running', 'paused', 'stopped', 'error')",
            name='chk_agent_configs_state'
        ),
    )
    
    op.create_index('idx_agent_configs_type', 'agent_configs', ['agent_type'])
    op.create_index('idx_agent_configs_state', 'agent_configs', ['state'])
    op.create_index(
        'idx_agent_configs_active',
        'agent_configs',
        ['agent_id'],
        postgresql_where=sa.text("deleted_at IS NULL")
    )
    
    # ==========================================================================
    # 决策链表 / Decision Chain Table
    # ==========================================================================
    op.create_table(
        'decision_chains',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('chain_id', sa.String(100), nullable=False, unique=True),
        sa.Column('state', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('initial_signal', postgresql.JSONB, nullable=False),
        sa.Column('final_order', postgresql.JSONB, nullable=True),
        sa.Column('started_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('completed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('total_duration_ms', sa.Numeric(10, 2), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.CheckConstraint(
            "state IN ('pending', 'processing', 'passed', 'rejected', 'executed', 'failed')",
            name='chk_decision_chains_state'
        ),
    )
    
    op.create_index('idx_decision_chains_state', 'decision_chains', ['state'])
    op.create_index('idx_decision_chains_time', 'decision_chains', [sa.text('started_at DESC')])
    
    # ==========================================================================
    # 决策记录表 / Decision Record Table
    # ==========================================================================
    op.create_table(
        'decision_records',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('decision_id', sa.String(100), nullable=False, unique=True),
        sa.Column('chain_id', sa.String(100), nullable=False),
        sa.Column('agent_id', sa.String(100), nullable=False),
        sa.Column('agent_type', sa.String(20), nullable=False),
        sa.Column('input_data', postgresql.JSONB, nullable=False),
        sa.Column('output_data', postgresql.JSONB, nullable=True),
        sa.Column('state', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('applied_rules', postgresql.JSONB, nullable=False, server_default='[]'),
        sa.Column('confidence', sa.Numeric(5, 4), nullable=True),
        sa.Column('reason', sa.Text, nullable=True),
        sa.Column('started_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('completed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('duration_ms', sa.Numeric(10, 2), nullable=True),
        sa.Column('order_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.ForeignKeyConstraint(['chain_id'], ['decision_chains.chain_id'], name='fk_decision_records_chain'),
        sa.CheckConstraint(
            "state IN ('pending', 'processing', 'passed', 'rejected', 'executed', 'failed')",
            name='chk_decision_records_state'
        ),
    )
    
    op.create_index('idx_decision_records_chain', 'decision_records', ['chain_id'])
    op.create_index('idx_decision_records_agent', 'decision_records', ['agent_id'])
    op.create_index('idx_decision_records_time', 'decision_records', [sa.text('started_at DESC')])
    op.create_index('idx_decision_records_order', 'decision_records', ['order_id'])
    
    # ==========================================================================
    # 熔断器状态表 / Circuit Breaker State Table
    # ==========================================================================
    op.create_table(
        'circuit_breaker_states',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('breaker_id', sa.String(100), nullable=False, unique=True),
        sa.Column('agent_id', sa.String(100), nullable=False),
        sa.Column('state', sa.String(20), nullable=False, server_default='closed'),
        sa.Column('failure_count', sa.Integer, nullable=False, server_default='0'),
        sa.Column('last_failure_time', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('last_success_time', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('half_open_success_count', sa.Integer, nullable=False, server_default='0'),
        sa.Column('confidence_threshold', sa.Numeric(5, 4), nullable=False, server_default='0.3'),
        sa.Column('failure_threshold', sa.Integer, nullable=False, server_default='5'),
        sa.Column('recovery_timeout_seconds', sa.Integer, nullable=False, server_default='60'),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.CheckConstraint(
            "state IN ('closed', 'open', 'half_open')",
            name='chk_circuit_breaker_state'
        ),
    )
    
    op.create_index('idx_circuit_breaker_agent', 'circuit_breaker_states', ['agent_id'])
    
    # ==========================================================================
    # 智能体审计日志表 / Agent Audit Log Table
    # ==========================================================================
    op.create_table(
        'agent_audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        sa.Column('operation_type', sa.String(50), nullable=False),
        sa.Column('agent_id', sa.String(100), nullable=False),
        sa.Column('input_data', postgresql.JSONB, nullable=True),
        sa.Column('output_data', postgresql.JSONB, nullable=True),
        sa.Column('applied_rules', postgresql.JSONB, nullable=True),
        sa.Column('decision_state', sa.String(20), nullable=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('is_manual_override', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('override_reason', sa.Text, nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.CheckConstraint(
            "operation_type IN ('register', 'deploy', 'undeploy', 'pause', 'resume', 'process', 'decision', 'override', 'circuit_break')",
            name='chk_agent_audit_operation'
        ),
    )
    
    op.create_index('idx_agent_audit_agent', 'agent_audit_logs', ['agent_id'])
    op.create_index('idx_agent_audit_time', 'agent_audit_logs', [sa.text('created_at DESC')])
    op.create_index('idx_agent_audit_operation', 'agent_audit_logs', ['operation_type'])
    op.create_index('idx_agent_audit_user', 'agent_audit_logs', ['user_id'])


def downgrade() -> None:
    """
    删除智能体框架相关表 / Drop agent framework related tables
    """
    op.drop_table('agent_audit_logs')
    op.drop_table('circuit_breaker_states')
    op.drop_table('decision_records')
    op.drop_table('decision_chains')
    op.drop_table('agent_configs')
