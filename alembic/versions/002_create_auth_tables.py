"""
创建认证相关表 / Create authentication related tables

Revision ID: 002
Revises: 001
Create Date: 2024-01-15 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    创建认证相关表 / Create authentication related tables
    
    Tables:
    - users: 用户表 / Users table
    - refresh_tokens: 刷新令牌表 / Refresh tokens table
    - token_blacklist: 令牌黑名单表 / Token blacklist table
    - audit_logs: 审计日志表 / Audit logs table
    """
    
    # 1. 创建用户表 / Create users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('username', sa.String(50), nullable=False, unique=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('role', sa.String(20), nullable=False, server_default='researcher'),
        sa.Column('status', sa.String(20), nullable=False, server_default='active'),
        sa.Column('failed_login_attempts', sa.Integer, nullable=False, server_default='0'),
        sa.Column('locked_until', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_login', sa.DateTime(timezone=True), nullable=True),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('version', sa.Integer, nullable=False, server_default='1'),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "role IN ('researcher', 'trader', 'risk_manager', 'auditor', 'admin')",
            name='chk_users_role'
        ),
        sa.CheckConstraint(
            "status IN ('active', 'disabled', 'locked')",
            name='chk_users_status'
        )
    )
    
    # 创建用户表索引 / Create users table indexes
    op.create_index('idx_users_username', 'users', ['username'],
                    postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_users_email', 'users', ['email'],
                    postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_users_role', 'users', ['role'],
                    postgresql_where=sa.text('deleted_at IS NULL'))
    op.create_index('idx_users_status', 'users', ['status'],
                    postgresql_where=sa.text('deleted_at IS NULL'))
    
    # 2. 创建刷新令牌表 / Create refresh tokens table
    op.create_table(
        'refresh_tokens',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('token_hash', sa.String(255), nullable=False, unique=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        
        # 外键 / Foreign key
        sa.ForeignKeyConstraint(['user_id'], ['users.id'],
                                name='fk_refresh_tokens_user_id',
                                ondelete='CASCADE')
    )
    
    # 创建刷新令牌表索引 / Create refresh tokens table indexes
    op.create_index('idx_refresh_tokens_user', 'refresh_tokens', ['user_id'])
    op.create_index('idx_refresh_tokens_token_hash', 'refresh_tokens', ['token_hash'])
    op.create_index('idx_refresh_tokens_expires', 'refresh_tokens', ['expires_at'])
    
    # 3. 创建令牌黑名单表 / Create token blacklist table
    op.create_table(
        'token_blacklist',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('jti', sa.String(255), nullable=False, unique=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()'))
    )
    
    # 创建令牌黑名单表索引 / Create token blacklist table indexes
    op.create_index('idx_token_blacklist_jti', 'token_blacklist', ['jti'])
    op.create_index('idx_token_blacklist_user', 'token_blacklist', ['user_id'])
    op.create_index('idx_token_blacklist_expires', 'token_blacklist', ['expires_at'])
    
    # 4. 创建审计日志表 / Create audit logs table
    op.create_table(
        'audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('username', sa.String(50), nullable=True),
        sa.Column('action', sa.String(50), nullable=False),
        sa.Column('resource', sa.String(100), nullable=False),
        sa.Column('resource_id', sa.String(100), nullable=True),
        sa.Column('request_method', sa.String(10), nullable=True),
        sa.Column('request_path', sa.Text, nullable=True),
        sa.Column('request_body', postgresql.JSONB, nullable=True),
        sa.Column('response_status', sa.Integer, nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.Text, nullable=True),
        sa.Column('duration_ms', sa.Float, nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()'))
    )
    
    # 创建审计日志表索引 / Create audit logs table indexes
    op.create_index('idx_audit_logs_user', 'audit_logs', ['user_id'])
    op.create_index('idx_audit_logs_action', 'audit_logs', ['action'])
    op.create_index('idx_audit_logs_resource', 'audit_logs', ['resource'])
    op.create_index('idx_audit_logs_timestamp', 'audit_logs', ['timestamp'])
    op.create_index('idx_audit_logs_user_timestamp', 'audit_logs', 
                    ['user_id', 'timestamp'])


def downgrade() -> None:
    """
    删除认证相关表 / Drop authentication related tables
    """
    op.drop_table('audit_logs')
    op.drop_table('token_blacklist')
    op.drop_table('refresh_tokens')
    op.drop_table('users')
