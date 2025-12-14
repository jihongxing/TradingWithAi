"""
Ray分布式训练服务数据库表 / Ray Distributed Training Service Database Tables

Revision ID: 20231213_training
Revises: 20231213_model_toolchain_tables
Create Date: 2023-12-13

创建训练作业、试验、检查点、集群节点、管道和审计日志表
Creates training jobs, trials, checkpoints, cluster nodes, pipelines and audit log tables
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20231213_training'
down_revision = '20231213_market_adapter'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    创建训练服务相关表 / Create training service related tables
    """
    
    # ==========================================================================
    # 训练作业表 / Training Jobs Table
    # ==========================================================================
    op.create_table(
        'training_jobs',
        # 主键 / Primary key
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        
        # 作业标识 / Job identification
        sa.Column('job_id', sa.String(100), nullable=False, unique=True, index=True),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('model_type', sa.String(100), nullable=False),
        
        # 训练配置 / Training config
        sa.Column('training_script', sa.Text, nullable=False),
        sa.Column('training_params', postgresql.JSONB, nullable=False, server_default='{}'),
        
        # 资源配置 / Resource config
        sa.Column('resources', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('num_workers', sa.Integer, nullable=False, server_default='1'),
        
        # 超参数搜索配置 / Hyperparameter search config
        sa.Column('search_space', postgresql.JSONB, nullable=True),
        sa.Column('search_algorithm', sa.String(20), nullable=True),
        sa.Column('num_trials', sa.Integer, server_default='1'),
        
        # 检查点配置 / Checkpoint config
        sa.Column('checkpoint_dir', sa.String(500), nullable=True),
        sa.Column('checkpoint_interval', sa.Integer, server_default='10'),
        sa.Column('max_checkpoints', sa.Integer, server_default='5'),
        
        # MLflow配置 / MLflow config
        sa.Column('mlflow_experiment', sa.String(200), nullable=True),
        sa.Column('mlflow_run_id', sa.String(100), nullable=True),
        
        # 状态 / Status
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('current_epoch', sa.Integer, server_default='0'),
        sa.Column('total_epochs', sa.Integer, server_default='0'),
        sa.Column('best_metric', sa.Numeric(10, 6), nullable=True),
        sa.Column('best_hyperparameters', postgresql.JSONB, nullable=True),
        
        # 时间信息 / Timing info
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('elapsed_seconds', sa.Numeric(10, 2), nullable=True),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('version', sa.Integer, server_default='1'),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed', 'cancelled')",
            name='chk_training_jobs_status'
        ),
        sa.CheckConstraint(
            "search_algorithm IS NULL OR search_algorithm IN ('grid', 'random', 'bayesian', 'pbt', 'hyperopt')",
            name='chk_training_jobs_search_algorithm'
        ),
    )
    
    # 索引 / Indexes
    op.create_index('idx_training_jobs_status', 'training_jobs', ['status'])
    op.create_index('idx_training_jobs_user', 'training_jobs', ['created_by'])
    op.create_index('idx_training_jobs_time', 'training_jobs', [sa.text('created_at DESC')])
    op.create_index(
        'idx_training_jobs_active',
        'training_jobs',
        ['created_by'],
        postgresql_where=sa.text("status IN ('pending', 'running') AND deleted_at IS NULL")
    )
    
    # ==========================================================================
    # 试验记录表 / Training Trials Table
    # ==========================================================================
    op.create_table(
        'training_trials',
        # 主键 / Primary key
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        
        # 试验标识 / Trial identification
        sa.Column('trial_id', sa.String(100), nullable=False, unique=True, index=True),
        sa.Column('job_id', sa.String(100), nullable=False),
        sa.Column('search_id', sa.String(100), nullable=True),
        
        # 超参数 / Hyperparameters
        sa.Column('hyperparameters', postgresql.JSONB, nullable=False),
        
        # 资源 / Resources
        sa.Column('resources', postgresql.JSONB, nullable=False, server_default='{}'),
        
        # 状态 / Status
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('epochs_completed', sa.Integer, server_default='0'),
        
        # 指标 / Metrics
        sa.Column('metrics', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('best_metric', sa.Numeric(10, 6), nullable=True),
        
        # 检查点 / Checkpoint
        sa.Column('checkpoint_path', sa.String(500), nullable=True),
        
        # 时间信息 / Timing info
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('duration_seconds', sa.Numeric(10, 2), nullable=True),
        
        # 错误信息 / Error info
        sa.Column('error_message', sa.Text, nullable=True),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        
        # 外键 / Foreign key
        sa.ForeignKeyConstraint(['job_id'], ['training_jobs.job_id'], name='fk_trials_job'),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'early_stopped', 'failed')",
            name='chk_training_trials_status'
        ),
    )
    
    # 索引 / Indexes
    op.create_index('idx_training_trials_job', 'training_trials', ['job_id'])
    op.create_index('idx_training_trials_search', 'training_trials', ['search_id'])
    op.create_index('idx_training_trials_status', 'training_trials', ['status'])
    
    # ==========================================================================
    # 检查点表 / Training Checkpoints Table
    # ==========================================================================
    op.create_table(
        'training_checkpoints',
        # 主键 / Primary key
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        
        # 检查点标识 / Checkpoint identification
        sa.Column('checkpoint_id', sa.String(100), nullable=False, unique=True, index=True),
        sa.Column('job_id', sa.String(100), nullable=False),
        sa.Column('trial_id', sa.String(100), nullable=True),
        
        # 检查点信息 / Checkpoint info
        sa.Column('epoch', sa.Integer, nullable=False),
        sa.Column('path', sa.String(500), nullable=False),
        sa.Column('metrics', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('model_state_size_bytes', sa.BigInteger, nullable=True),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        
        # 外键 / Foreign keys
        sa.ForeignKeyConstraint(['job_id'], ['training_jobs.job_id'], name='fk_checkpoints_job'),
        sa.ForeignKeyConstraint(['trial_id'], ['training_trials.trial_id'], name='fk_checkpoints_trial'),
    )
    
    # 索引 / Indexes
    op.create_index('idx_checkpoints_job', 'training_checkpoints', ['job_id'])
    op.create_index('idx_checkpoints_trial', 'training_checkpoints', ['trial_id'])
    op.create_index('idx_checkpoints_time', 'training_checkpoints', [sa.text('created_at DESC')])
    
    # ==========================================================================
    # 集群节点表 / Cluster Nodes Table
    # ==========================================================================
    op.create_table(
        'cluster_nodes',
        # 主键 / Primary key
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        
        # 节点标识 / Node identification
        sa.Column('node_id', sa.String(100), nullable=False, unique=True, index=True),
        sa.Column('hostname', sa.String(200), nullable=False),
        sa.Column('ip_address', sa.String(50), nullable=False),
        sa.Column('is_head', sa.Boolean, nullable=False, server_default='false'),
        
        # 资源信息 / Resource info
        sa.Column('total_cpu', sa.Numeric(10, 2), nullable=False),
        sa.Column('total_gpu', sa.Numeric(10, 2), nullable=False, server_default='0'),
        sa.Column('total_memory_gb', sa.Numeric(10, 2), nullable=False),
        sa.Column('available_cpu', sa.Numeric(10, 2), nullable=False),
        sa.Column('available_gpu', sa.Numeric(10, 2), nullable=False, server_default='0'),
        sa.Column('available_memory_gb', sa.Numeric(10, 2), nullable=False),
        
        # 状态 / Status
        sa.Column('is_healthy', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('last_heartbeat', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    
    # 索引 / Indexes
    op.create_index('idx_cluster_nodes_healthy', 'cluster_nodes', ['is_healthy'])
    
    # ==========================================================================
    # 训练管道表 / Training Pipelines Table
    # ==========================================================================
    op.create_table(
        'training_pipelines',
        # 主键 / Primary key
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        
        # 管道标识 / Pipeline identification
        sa.Column('pipeline_id', sa.String(100), nullable=False, unique=True, index=True),
        sa.Column('name', sa.String(200), nullable=False),
        
        # 阶段配置 / Stage config
        sa.Column('stages', postgresql.JSONB, nullable=False, server_default='[]'),
        
        # 执行状态 / Execution status
        sa.Column('current_stage', sa.Integer, server_default='0'),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('stage_results', postgresql.JSONB, nullable=False, server_default='{}'),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed', 'cancelled')",
            name='chk_training_pipelines_status'
        ),
    )
    
    # 索引 / Indexes
    op.create_index('idx_pipelines_status', 'training_pipelines', ['status'])
    
    # ==========================================================================
    # 作业审计日志表 / Training Audit Logs Table
    # ==========================================================================
    op.create_table(
        'training_audit_logs',
        # 主键 / Primary key
        sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), primary_key=True),
        
        # 操作信息 / Operation info
        sa.Column('operation_type', sa.String(50), nullable=False),
        sa.Column('job_id', sa.String(100), nullable=True),
        sa.Column('trial_id', sa.String(100), nullable=True),
        
        # 操作详情 / Operation details
        sa.Column('old_config', postgresql.JSONB, nullable=True),
        sa.Column('new_config', postgresql.JSONB, nullable=True),
        
        # 用户信息 / User info
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        
        # 审计字段 / Audit fields
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        
        # 约束 / Constraints
        sa.CheckConstraint(
            "operation_type IN ('submit', 'start', 'pause', 'resume', 'cancel', 'complete', 'fail', "
            "'checkpoint_save', 'checkpoint_restore', 'config_update')",
            name='chk_training_audit_operation'
        ),
    )
    
    # 索引 / Indexes
    op.create_index('idx_training_audit_job', 'training_audit_logs', ['job_id'])
    op.create_index('idx_training_audit_time', 'training_audit_logs', [sa.text('created_at DESC')])
    op.create_index('idx_training_audit_user', 'training_audit_logs', ['user_id'])


def downgrade() -> None:
    """
    删除训练服务相关表 / Drop training service related tables
    """
    # 删除审计日志表 / Drop audit logs table
    op.drop_index('idx_training_audit_user', table_name='training_audit_logs')
    op.drop_index('idx_training_audit_time', table_name='training_audit_logs')
    op.drop_index('idx_training_audit_job', table_name='training_audit_logs')
    op.drop_table('training_audit_logs')
    
    # 删除管道表 / Drop pipelines table
    op.drop_index('idx_pipelines_status', table_name='training_pipelines')
    op.drop_table('training_pipelines')
    
    # 删除集群节点表 / Drop cluster nodes table
    op.drop_index('idx_cluster_nodes_healthy', table_name='cluster_nodes')
    op.drop_table('cluster_nodes')
    
    # 删除检查点表 / Drop checkpoints table
    op.drop_index('idx_checkpoints_time', table_name='training_checkpoints')
    op.drop_index('idx_checkpoints_trial', table_name='training_checkpoints')
    op.drop_index('idx_checkpoints_job', table_name='training_checkpoints')
    op.drop_table('training_checkpoints')
    
    # 删除试验表 / Drop trials table
    op.drop_index('idx_training_trials_status', table_name='training_trials')
    op.drop_index('idx_training_trials_search', table_name='training_trials')
    op.drop_index('idx_training_trials_job', table_name='training_trials')
    op.drop_table('training_trials')
    
    # 删除作业表 / Drop jobs table
    op.drop_index('idx_training_jobs_active', table_name='training_jobs')
    op.drop_index('idx_training_jobs_time', table_name='training_jobs')
    op.drop_index('idx_training_jobs_user', table_name='training_jobs')
    op.drop_index('idx_training_jobs_status', table_name='training_jobs')
    op.drop_table('training_jobs')
