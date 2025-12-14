"""
创建合规审计相关表 / Create compliance audit related tables

Revision ID: 005
Revises: 004
Create Date: 2024-12-13 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '005'
down_revision = '004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    创建合规审计相关表 / Create compliance audit related tables
    
    Tables:
    - audit_records: 审计记录表 / Audit records table
    - decision_lineage: 决策血缘表 / Decision lineage table
    - retention_policies: 保留策略表 / Retention policies table
    - compliance_reports: 合规报告表 / Compliance reports table
    - legal_holds: 法律保留表 / Legal holds table
    """
    
    # 1. 创建审计记录表 / Create audit records table
    op.create_table(
        'audit_records',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('record_id', sa.String(100), nullable=False, unique=True),
        sa.Column('event_type', sa.String(50), nullable=False),
        sa.Column('resource_type', sa.String(50), nullable=False),
        sa.Column('resource_id', sa.String(100), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('user_ip', sa.String(50), nullable=True),
        sa.Column('session_id', sa.String(100), nullable=True),
        sa.Column('before_state', postgresql.JSONB, nullable=True),
        sa.Column('after_state', postgresql.JSONB, nullable=True),
        sa.Column('success', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('error_message', sa.Text, nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('hash', sa.String(64), nullable=False),
        sa.Column('previous_hash', sa.String(64), nullable=True),
        
        # 外键 / Foreign keys
        sa.ForeignKeyConstraint(['user_id'], ['users.id'],
                                name='fk_audit_records_user_id'),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "event_type IN ('login', 'logout', 'create', 'update', 'delete', "
            "'share', 'approve', 'reject', 'execute')",
            name='chk_audit_records_event_type'
        )
    )
    
    # 创建审计记录表索引 / Create audit records table indexes
    op.create_index('idx_audit_records_user', 'audit_records', ['user_id'])
    op.create_index('idx_audit_records_resource', 'audit_records',
                    ['resource_type', 'resource_id'])
    op.create_index('idx_audit_records_time', 'audit_records',
                    [sa.text('timestamp DESC')])
    op.create_index('idx_audit_records_event', 'audit_records', ['event_type'])
    
    # 2. 创建决策血缘表 / Create decision lineage table
    op.create_table(
        'decision_lineage',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('lineage_id', sa.String(100), nullable=False, unique=True),
        sa.Column('trade_id', sa.String(100), nullable=False),
        sa.Column('signal_id', sa.String(100), nullable=False),
        sa.Column('signal_source', sa.String(100), nullable=False),
        sa.Column('risk_check_id', sa.String(100), nullable=True),
        sa.Column('approval_id', sa.String(100), nullable=True),
        sa.Column('order_id', sa.String(100), nullable=False),
        sa.Column('participants', postgresql.JSONB, nullable=False,
                  server_default='[]'),
        sa.Column('steps', postgresql.JSONB, nullable=False, server_default='[]'),
        sa.Column('hash', sa.String(64), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()'))
    )
    
    # 创建决策血缘表索引 / Create decision lineage table indexes
    op.create_index('idx_lineage_trade', 'decision_lineage', ['trade_id'])
    op.create_index('idx_lineage_order', 'decision_lineage', ['order_id'])
    op.create_index('idx_lineage_signal', 'decision_lineage', ['signal_id'])
    
    # 3. 创建保留策略表 / Create retention policies table
    op.create_table(
        'retention_policies',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('policy_id', sa.String(100), nullable=False, unique=True),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('data_category', sa.String(50), nullable=False),
        sa.Column('retention_days', sa.Integer, nullable=False, server_default='180'),
        sa.Column('archive_after_days', sa.Integer, nullable=False,
                  server_default='90'),
        sa.Column('action_on_expiry', sa.String(20), nullable=False,
                  server_default='archive'),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "data_category IN ('audit_log', 'trade_record', 'strategy', "
            "'model', 'report')",
            name='chk_retention_policies_data_category'
        ),
        sa.CheckConstraint(
            "action_on_expiry IN ('keep', 'archive', 'delete')",
            name='chk_retention_policies_action'
        )
    )
    
    # 4. 创建合规报告表 / Create compliance reports table
    op.create_table(
        'compliance_reports',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('report_id', sa.String(100), nullable=False, unique=True),
        sa.Column('report_type', sa.String(50), nullable=False),
        sa.Column('template_id', sa.String(100), nullable=False),
        sa.Column('period_start', sa.DateTime(timezone=True), nullable=False),
        sa.Column('period_end', sa.DateTime(timezone=True), nullable=False),
        sa.Column('content', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('status', sa.String(20), nullable=False, server_default='draft'),
        sa.Column('generated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('generated_by', postgresql.UUID(as_uuid=True), nullable=True),
        
        # 外键 / Foreign keys
        sa.ForeignKeyConstraint(['generated_by'], ['users.id'],
                                name='fk_compliance_reports_generated_by'),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "status IN ('draft', 'generated', 'reviewed', 'published')",
            name='chk_compliance_reports_status'
        )
    )
    
    # 创建合规报告表索引 / Create compliance reports table indexes
    op.create_index('idx_reports_type', 'compliance_reports', ['report_type'])
    op.create_index('idx_reports_period', 'compliance_reports',
                    ['period_start', 'period_end'])
    
    # 5. 创建法律保留表 / Create legal holds table
    op.create_table(
        'legal_holds',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('hold_id', sa.String(100), nullable=False, unique=True),
        sa.Column('resource_type', sa.String(50), nullable=False),
        sa.Column('resource_id', sa.String(100), nullable=False),
        sa.Column('reason', sa.Text, nullable=False),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('released_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('released_by', postgresql.UUID(as_uuid=True), nullable=True),
        
        # 外键 / Foreign keys
        sa.ForeignKeyConstraint(['created_by'], ['users.id'],
                                name='fk_legal_holds_created_by'),
        sa.ForeignKeyConstraint(['released_by'], ['users.id'],
                                name='fk_legal_holds_released_by')
    )
    
    # 创建法律保留表索引 / Create legal holds table indexes
    op.create_index('idx_legal_holds_resource', 'legal_holds',
                    ['resource_type', 'resource_id'])
    op.create_index('idx_legal_holds_active', 'legal_holds', ['is_active'],
                    postgresql_where=sa.text('is_active = true'))


def downgrade() -> None:
    """
    删除合规审计相关表 / Drop compliance audit related tables
    """
    op.drop_table('legal_holds')
    op.drop_table('compliance_reports')
    op.drop_table('retention_policies')
    op.drop_table('decision_lineage')
    op.drop_table('audit_records')
