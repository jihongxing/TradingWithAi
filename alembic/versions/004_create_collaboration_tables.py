"""
创建团队协作相关表 / Create team collaboration related tables

Revision ID: 004
Revises: 003
Create Date: 2024-12-13 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '004'
down_revision = '003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    创建团队协作相关表 / Create team collaboration related tables
    
    Tables:
    - teams: 团队表 / Teams table
    - workspaces: 工作空间表 / Workspaces table
    - team_members: 团队成员表 / Team members table
    - permission_policies: 权限策略表 / Permission policies table
    - strategy_shares: 策略分享表 / Strategy shares table
    - approval_workflows: 审批工作流表 / Approval workflows table
    - approval_requests: 审批请求表 / Approval requests table
    """
    
    # 1. 创建团队表 / Create teams table
    op.create_table(
        'teams',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('team_id', sa.String(100), nullable=False, unique=True),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('owner_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('storage_quota_gb', sa.Numeric(10, 2), nullable=False,
                  server_default='100'),
        sa.Column('compute_quota_hours', sa.Numeric(10, 2), nullable=False,
                  server_default='1000'),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        
        # 外键 / Foreign keys
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'],
                                name='fk_teams_owner_id'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'],
                                name='fk_teams_created_by')
    )
    
    # 创建团队表索引 / Create teams table indexes
    op.create_index('idx_teams_owner', 'teams', ['owner_id'])
    op.create_index('idx_teams_active', 'teams', ['is_active'],
                    postgresql_where=sa.text('deleted_at IS NULL'))
    
    # 2. 创建工作空间表 / Create workspaces table
    op.create_table(
        'workspaces',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('workspace_id', sa.String(100), nullable=False, unique=True),
        sa.Column('team_id', sa.String(100), nullable=False),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('storage_used_gb', sa.Numeric(10, 2), nullable=False,
                  server_default='0'),
        sa.Column('compute_used_hours', sa.Numeric(10, 2), nullable=False,
                  server_default='0'),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        
        # 外键 / Foreign keys
        sa.ForeignKeyConstraint(['team_id'], ['teams.team_id'],
                                name='fk_workspaces_team_id')
    )
    
    # 创建工作空间表索引 / Create workspaces table indexes
    op.create_index('idx_workspaces_team', 'workspaces', ['team_id'])
    
    # 3. 创建团队成员表 / Create team members table
    op.create_table(
        'team_members',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('member_id', sa.String(100), nullable=False, unique=True),
        sa.Column('team_id', sa.String(100), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('role', sa.String(20), nullable=False, server_default='member'),
        sa.Column('workspace_access', postgresql.JSONB, nullable=False,
                  server_default='[]'),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('joined_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        
        # 外键 / Foreign keys
        sa.ForeignKeyConstraint(['team_id'], ['teams.team_id'],
                                name='fk_team_members_team_id'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'],
                                name='fk_team_members_user_id'),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "role IN ('owner', 'admin', 'member', 'viewer')",
            name='chk_team_members_role'
        )
    )
    
    # 创建团队成员表索引 / Create team members table indexes
    op.create_index('idx_team_members_team', 'team_members', ['team_id'])
    op.create_index('idx_team_members_user', 'team_members', ['user_id'])

    
    # 4. 创建权限策略表 / Create permission policies table
    op.create_table(
        'permission_policies',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('policy_id', sa.String(100), nullable=False, unique=True),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('resource_type', sa.String(50), nullable=False),
        sa.Column('resource_id', sa.String(100), nullable=True),
        sa.Column('actions', postgresql.JSONB, nullable=False, server_default='[]'),
        sa.Column('effect', sa.String(10), nullable=False, server_default='allow'),
        sa.Column('conditions', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('principals', postgresql.JSONB, nullable=False, server_default='[]'),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        
        # 外键 / Foreign keys
        sa.ForeignKeyConstraint(['created_by'], ['users.id'],
                                name='fk_permission_policies_created_by'),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "effect IN ('allow', 'deny')",
            name='chk_permission_policies_effect'
        )
    )
    
    # 创建权限策略表索引 / Create permission policies table indexes
    op.create_index('idx_policies_resource', 'permission_policies',
                    ['resource_type', 'resource_id'])
    
    # 5. 创建策略分享表 / Create strategy shares table
    op.create_table(
        'strategy_shares',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('share_id', sa.String(100), nullable=False, unique=True),
        sa.Column('strategy_id', sa.String(100), nullable=False),
        sa.Column('owner_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('shared_with', postgresql.JSONB, nullable=False, server_default='[]'),
        sa.Column('is_public', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('allow_fork', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('version', sa.Integer, nullable=False, server_default='1'),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        
        # 外键 / Foreign keys
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'],
                                name='fk_strategy_shares_owner_id')
    )
    
    # 创建策略分享表索引 / Create strategy shares table indexes
    op.create_index('idx_shares_strategy', 'strategy_shares', ['strategy_id'])
    op.create_index('idx_shares_owner', 'strategy_shares', ['owner_id'])
    
    # 6. 创建审批工作流表 / Create approval workflows table
    op.create_table(
        'approval_workflows',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('workflow_id', sa.String(100), nullable=False, unique=True),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('trigger_actions', postgresql.JSONB, nullable=False,
                  server_default='[]'),
        sa.Column('trigger_conditions', postgresql.JSONB, nullable=False,
                  server_default='{}'),
        sa.Column('stages', postgresql.JSONB, nullable=False, server_default='[]'),
        sa.Column('timeout_hours', sa.Integer, nullable=False, server_default='24'),
        sa.Column('timeout_action', sa.String(20), nullable=False,
                  server_default='reject'),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        
        # 外键 / Foreign keys
        sa.ForeignKeyConstraint(['created_by'], ['users.id'],
                                name='fk_approval_workflows_created_by'),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "timeout_action IN ('reject', 'escalate', 'auto_approve')",
            name='chk_approval_workflows_timeout_action'
        )
    )
    
    # 7. 创建审批请求表 / Create approval requests table
    op.create_table(
        'approval_requests',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('request_id', sa.String(100), nullable=False, unique=True),
        sa.Column('workflow_id', sa.String(100), nullable=False),
        sa.Column('action_type', sa.String(50), nullable=False),
        sa.Column('action_data', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('requester_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('current_stage', sa.Integer, nullable=False, server_default='0'),
        sa.Column('approvals', postgresql.JSONB, nullable=False, server_default='[]'),
        
        # 时间字段 / Time fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text('NOW()')),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        
        # 外键 / Foreign keys
        sa.ForeignKeyConstraint(['workflow_id'], ['approval_workflows.workflow_id'],
                                name='fk_approval_requests_workflow_id'),
        sa.ForeignKeyConstraint(['requester_id'], ['users.id'],
                                name='fk_approval_requests_requester_id'),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected', 'escalated', 'expired')",
            name='chk_approval_requests_status'
        )
    )
    
    # 创建审批请求表索引 / Create approval requests table indexes
    op.create_index('idx_requests_workflow', 'approval_requests', ['workflow_id'])
    op.create_index('idx_requests_status', 'approval_requests', ['status'])
    op.create_index('idx_requests_requester', 'approval_requests', ['requester_id'])


def downgrade() -> None:
    """
    删除团队协作相关表 / Drop team collaboration related tables
    """
    op.drop_table('approval_requests')
    op.drop_table('approval_workflows')
    op.drop_table('strategy_shares')
    op.drop_table('permission_policies')
    op.drop_table('team_members')
    op.drop_table('workspaces')
    op.drop_table('teams')
