"""Add audit tables for secrets and code execution

Revision ID: 003_add_audit_tables
Revises: 
Create Date: 2024-12-13

添加密钥访问审计日志和代码执行审计日志表
Add secret access audit logs and code execution audit logs tables
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '003_add_audit_tables'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    创建审计日志表 / Create audit log tables
    """
    # 密钥访问审计日志表 / Secret access audit log table
    op.create_table(
        'secret_audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('secret_path', sa.String(500), nullable=False),
        sa.Column('operation', sa.String(20), nullable=False),
        sa.Column('accessor_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('accessor_type', sa.String(50), nullable=False),
        sa.Column('success', sa.Boolean(), nullable=False),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('client_ip', sa.String(45), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.CheckConstraint(
            "operation IN ('read', 'write', 'delete', 'rotate', 'list')",
            name='chk_secret_audit_operation'
        )
    )
    
    # 创建索引 / Create indexes
    op.create_index('idx_secret_audit_accessor', 'secret_audit_logs', ['accessor_id'])
    op.create_index('idx_secret_audit_path', 'secret_audit_logs', ['secret_path'])
    op.create_index('idx_secret_audit_created', 'secret_audit_logs', ['created_at'])

    
    # 代码执行审计日志表 / Code execution audit log table
    op.create_table(
        'code_execution_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('execution_id', sa.String(100), nullable=False, unique=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('code_hash', sa.String(64), nullable=False),
        sa.Column('analysis_result', sa.String(20), nullable=False),
        sa.Column('security_findings', postgresql.JSONB(), nullable=True),
        sa.Column('execution_status', sa.String(20), nullable=True),
        sa.Column('execution_time_seconds', sa.Float(), nullable=True),
        sa.Column('resource_usage', postgresql.JSONB(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.CheckConstraint(
            "analysis_result IN ('passed', 'rejected', 'flagged')",
            name='chk_code_analysis_result'
        ),
        sa.CheckConstraint(
            "execution_status IN ('success', 'error', 'timeout', 'not_executed')",
            name='chk_code_execution_status'
        )
    )
    
    # 创建索引 / Create indexes
    op.create_index('idx_code_execution_user', 'code_execution_logs', ['user_id'])
    op.create_index('idx_code_execution_created', 'code_execution_logs', ['created_at'])
    op.create_index('idx_code_execution_hash', 'code_execution_logs', ['code_hash'])


def downgrade() -> None:
    """
    删除审计日志表 / Drop audit log tables
    """
    op.drop_index('idx_code_execution_hash', table_name='code_execution_logs')
    op.drop_index('idx_code_execution_created', table_name='code_execution_logs')
    op.drop_index('idx_code_execution_user', table_name='code_execution_logs')
    op.drop_table('code_execution_logs')
    
    op.drop_index('idx_secret_audit_created', table_name='secret_audit_logs')
    op.drop_index('idx_secret_audit_path', table_name='secret_audit_logs')
    op.drop_index('idx_secret_audit_accessor', table_name='secret_audit_logs')
    op.drop_table('secret_audit_logs')
