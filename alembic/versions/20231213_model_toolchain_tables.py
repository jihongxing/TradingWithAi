"""
模型工具链数据库表迁移 / Model Toolchain Database Tables Migration

创建优化模型、漂移记录、基准测试结果、审计日志等表
Creates optimized_models, drift_records, benchmark_results, model_audit_logs tables

Revision ID: 20231213_model_toolchain
Revises: 
Create Date: 2023-12-13
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '20231213_model_toolchain'
down_revision = '006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    """创建模型工具链相关表 / Create model toolchain related tables"""
    
    # 优化模型表 / Optimized models table
    op.create_table(
        'optimized_models',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('source_model_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_version', sa.Integer(), nullable=False),
        sa.Column('optimization_type', sa.String(20), nullable=False),
        sa.Column('precision', sa.String(10), nullable=False, server_default='fp32'),
        sa.Column('artifact_uri', sa.String(500), nullable=True),
        sa.Column('size_mb', sa.Float(), nullable=False, server_default='0'),
        sa.Column('original_size_mb', sa.Float(), nullable=False, server_default='0'),
        sa.Column('accuracy_score', sa.Float(), nullable=True),
        sa.Column('accuracy_degradation', sa.Float(), nullable=True),
        sa.Column('mlflow_run_id', sa.String(100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("optimization_type IN ('distillation', 'pruning', 'quantization', 'none')", name='chk_optimized_models_type'),
        sa.CheckConstraint("precision IN ('fp32', 'fp16', 'int8', 'int4')", name='chk_optimized_models_precision'),
    )
    
    # 索引 / Indexes
    op.create_index('idx_optimized_models_source', 'optimized_models', ['source_model_id', 'source_version'])
    op.create_index('idx_optimized_models_type', 'optimized_models', ['optimization_type'])
    op.create_index('idx_optimized_models_created', 'optimized_models', ['created_at'])

    
    # 漂移记录表 / Drift records table
    op.create_table(
        'drift_records',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('model_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('model_version', sa.Integer(), nullable=False),
        sa.Column('source_model_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source_version', sa.Integer(), nullable=False),
        sa.Column('mae', sa.Float(), nullable=False),
        sa.Column('mse', sa.Float(), nullable=False),
        sa.Column('correlation', sa.Float(), nullable=False),
        sa.Column('sample_count', sa.Integer(), nullable=False),
        sa.Column('drift_detected', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('threshold_exceeded', sa.String(200), nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    
    op.create_index('idx_drift_records_model', 'drift_records', ['model_id', 'model_version'])
    op.create_index('idx_drift_records_timestamp', 'drift_records', ['timestamp'])
    op.create_index('idx_drift_records_detected', 'drift_records', ['drift_detected'], postgresql_where=sa.text('drift_detected = true'))
    
    # 基准测试结果表 / Benchmark results table
    op.create_table(
        'benchmark_results',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('model_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('model_version', sa.Integer(), nullable=False),
        sa.Column('latency_p50_ms', sa.Float(), nullable=False),
        sa.Column('latency_p95_ms', sa.Float(), nullable=False),
        sa.Column('latency_p99_ms', sa.Float(), nullable=False),
        sa.Column('throughput_qps', sa.Float(), nullable=False),
        sa.Column('memory_mb', sa.Float(), nullable=True),
        sa.Column('cpu_percent', sa.Float(), nullable=True),
        sa.Column('gpu_memory_mb', sa.Float(), nullable=True),
        sa.Column('sample_count', sa.Integer(), nullable=False),
        sa.Column('warmup_iterations', sa.Integer(), nullable=False, server_default='100'),
        sa.Column('config', postgresql.JSONB(), nullable=True, server_default='{}'),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    
    op.create_index('idx_benchmark_results_model', 'benchmark_results', ['model_id', 'model_version'])
    op.create_index('idx_benchmark_results_timestamp', 'benchmark_results', ['timestamp'])
    
    # 模型审计日志表 / Model audit logs table
    op.create_table(
        'model_audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('model_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('model_version', sa.Integer(), nullable=True),
        sa.Column('operation', sa.String(50), nullable=False),
        sa.Column('details', postgresql.JSONB(), nullable=True, server_default='{}'),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.String(500), nullable=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    
    op.create_index('idx_model_audit_logs_user', 'model_audit_logs', ['user_id'])
    op.create_index('idx_model_audit_logs_model', 'model_audit_logs', ['model_id'])
    op.create_index('idx_model_audit_logs_operation', 'model_audit_logs', ['operation'])
    op.create_index('idx_model_audit_logs_timestamp', 'model_audit_logs', ['timestamp'])
    
    # 缓存配置表 / Cache configs table
    op.create_table(
        'cache_configs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('model_id', postgresql.UUID(as_uuid=True), nullable=False, unique=True),
        sa.Column('l1_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('l1_ttl_seconds', sa.Integer(), nullable=False, server_default='300'),
        sa.Column('l2_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('l2_retention_days', sa.Integer(), nullable=False, server_default='7'),
        sa.Column('l3_enabled', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
    )
    
    op.create_index('idx_cache_configs_model', 'cache_configs', ['model_id'])


def downgrade() -> None:
    """删除模型工具链相关表 / Drop model toolchain related tables"""
    op.drop_table('cache_configs')
    op.drop_table('model_audit_logs')
    op.drop_table('benchmark_results')
    op.drop_table('drift_records')
    op.drop_table('optimized_models')
