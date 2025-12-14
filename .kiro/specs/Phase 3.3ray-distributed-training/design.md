# Design Document: Ray Distributed Training

## Overview

Ray分布式训练是AI量化投资决策平台Phase 3的核心组件，通过Ray框架实现分布式超参数搜索和模型训练，大幅提升模型训练效率。该模块与MLflow深度集成，提供完整的实验追踪和模型管理能力。

### Key Design Goals

1. **高效分布式**: 充分利用集群资源，实现线性加速
2. **灵活搜索**: 支持多种超参数搜索算法，适应不同场景
3. **容错恢复**: 支持检查点保存和故障恢复，确保训练稳定性
4. **深度集成**: 与MLflow无缝集成，统一实验管理
5. **可观测性**: 完善的监控和日志，便于问题排查

### Integration Points

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                 Ray分布式训练架构 / Ray Distributed Training Architecture    │
└─────────────────────────────────────────────────────────────────────────────┘

  用户接口                                              Ray集群
  ┌─────────────┐                                     ┌─────────────────────┐
  │ Training    │──── 提交作业 ────────────────────▶ │ Ray Head Node       │
  │ API         │                                     │ • 作业调度           │
  │             │◀─── 状态/结果 ───────────────────  │ • 资源管理           │
  └─────────────┘                                     └──────────┬──────────┘
                                                                 │
                                                                 ▼
                                                    ┌─────────────────────────┐
                                                    │ Ray Worker Nodes        │
                                                    │ ┌─────┐ ┌─────┐ ┌─────┐│
                                                    │ │ W1  │ │ W2  │ │ W3  ││
                                                    │ │GPU  │ │GPU  │ │CPU  ││
                                                    │ └─────┘ └─────┘ └─────┘│
                                                    └──────────┬──────────────┘
                                                               │
  ┌─────────────┐                                              │
  │ MLflow      │◀─── 实验追踪 ────────────────────────────────┤
  │ Server      │                                              │
  │             │◀─── 模型注册 ────────────────────────────────┤
  └─────────────┘                                              │
                                                               │
  ┌─────────────┐                                              │
  │ Checkpoint  │◀─── 检查点保存 ──────────────────────────────┘
  │ Storage     │
  │ (S3/NFS)    │
  └─────────────┘
```


## Architecture

### Component Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          API Layer                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                      │
│  │ REST API     │  │ WebSocket    │  │ Health API   │                      │
│  │ /api/v1/     │  │ Real-time    │  │ /health      │                      │
│  │ training/    │  │ Progress     │  │ /metrics     │                      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘                      │
└─────────┼─────────────────┼─────────────────┼───────────────────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Service Layer                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ Job          │  │ Hyperparameter│  │ Checkpoint   │  │ MLflow       │    │
│  │ Manager      │  │ Search        │  │ Manager      │  │ Integration  │    │
│  │              │  │               │  │              │  │              │    │
│  │ • submit()   │  │ • search()    │  │ • save()     │  │ • log()      │    │
│  │ • status()   │  │ • tune()      │  │ • restore()  │  │ • register() │    │
│  │ • cancel()   │  │ • compare()   │  │ • list()     │  │ • query()    │    │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘    │
└─────────┼─────────────────┼─────────────────┼─────────────────┼─────────────┘
          │                 │                 │                 │
          ▼                 ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Ray Layer                                             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ Ray Cluster  │  │ Ray Tune     │  │ Ray Train    │  │ Ray Data     │    │
│  │ Manager      │  │              │  │              │  │              │    │
│  │              │  │ • Schedulers │  │ • Trainers   │  │ • Datasets   │    │
│  │ • nodes      │  │ • Searchers  │  │ • Callbacks  │  │ • Pipelines  │    │
│  │ • resources  │  │ • Reporters  │  │ • Checkpts   │  │ • Transforms │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
          │                 │                 │                 │
          ▼                 ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Infrastructure Layer                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ PostgreSQL   │  │ Redis        │  │ S3/NFS       │  │ Prometheus   │    │
│  │ Job Store    │  │ State Cache  │  │ Checkpoints  │  │ Metrics      │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Hyperparameter Search Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                 超参数搜索流程 / Hyperparameter Search Flow                  │
└─────────────────────────────────────────────────────────────────────────────┘

  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │ Define      │────▶│ Create      │────▶│ Execute     │────▶│ Aggregate   │
  │ Search Space│     │ Trials      │     │ Trials      │     │ Results     │
  └─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
        │                   │                   │                   │
        ▼                   ▼                   ▼                   ▼
  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │ Validate    │     │ Scheduler   │     │ Workers     │     │ Best Config │
  │ Parameters  │     │ • Grid      │     │ • Train     │     │ • Metrics   │
  │ • Ranges    │     │ • Random    │     │ • Evaluate  │     │ • Params    │
  │ • Types     │     │ • Bayesian  │     │ • Report    │     │ • Model     │
  └─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘

搜索算法 / Search Algorithms:
  • Grid Search: 穷举所有参数组合 / Exhaustive parameter combinations
  • Random Search: 随机采样参数空间 / Random sampling from search space
  • Bayesian Optimization: 基于历史结果指导搜索 / Guided by previous results
  • Population Based Training: 动态调整超参数 / Dynamic hyperparameter adjustment
```

### Data Parallel Training Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                 数据并行训练流程 / Data Parallel Training Flow               │
└─────────────────────────────────────────────────────────────────────────────┘

                              ┌─────────────────┐
                              │ Training Data   │
                              │ (Full Dataset)  │
                              └────────┬────────┘
                                       │
                              ┌────────┴────────┐
                              │ Data Partitioner│
                              └────────┬────────┘
                                       │
              ┌────────────────────────┼────────────────────────┐
              │                        │                        │
              ▼                        ▼                        ▼
       ┌─────────────┐          ┌─────────────┐          ┌─────────────┐
       │ Worker 1    │          │ Worker 2    │          │ Worker 3    │
       │ Partition 1 │          │ Partition 2 │          │ Partition 3 │
       │ ┌─────────┐ │          │ ┌─────────┐ │          │ ┌─────────┐ │
       │ │ Forward │ │          │ │ Forward │ │          │ │ Forward │ │
       │ │ Pass    │ │          │ │ Pass    │ │          │ │ Pass    │ │
       │ └────┬────┘ │          │ └────┬────┘ │          │ └────┬────┘ │
       │      ▼      │          │      ▼      │          │      ▼      │
       │ ┌─────────┐ │          │ ┌─────────┐ │          │ ┌─────────┐ │
       │ │ Backward│ │          │ │ Backward│ │          │ │ Backward│ │
       │ │ Pass    │ │          │ │ Pass    │ │          │ │ Pass    │ │
       │ └────┬────┘ │          │ └────┬────┘ │          │ └────┬────┘ │
       │      │      │          │      │      │          │      │      │
       └──────┼──────┘          └──────┼──────┘          └──────┼──────┘
              │                        │                        │
              └────────────────────────┼────────────────────────┘
                                       │
                              ┌────────┴────────┐
                              │ Gradient        │
                              │ Aggregation     │
                              │ (All-Reduce)    │
                              └────────┬────────┘
                                       │
                              ┌────────┴────────┐
                              │ Model Update    │
                              │ (Synchronized)  │
                              └─────────────────┘
```


## Components and Interfaces

### Core Interfaces

```python
"""
Ray分布式训练核心接口 / Ray Distributed Training Core Interfaces
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable, Union
from enum import Enum
import uuid

# =============================================================================
# 枚举定义 / Enum Definitions
# =============================================================================

class JobStatus(Enum):
    """作业状态 / Job Status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class SearchAlgorithm(Enum):
    """搜索算法 / Search Algorithm"""
    GRID = "grid"
    RANDOM = "random"
    BAYESIAN = "bayesian"
    PBT = "pbt"  # Population Based Training
    HYPEROPT = "hyperopt"

class TrialStatus(Enum):
    """试验状态 / Trial Status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    EARLY_STOPPED = "early_stopped"
    FAILED = "failed"

class ResourceType(Enum):
    """资源类型 / Resource Type"""
    CPU = "cpu"
    GPU = "gpu"
    MEMORY = "memory"

class GradientStrategy(Enum):
    """梯度聚合策略 / Gradient Aggregation Strategy"""
    ALL_REDUCE = "all_reduce"
    PARAMETER_SERVER = "parameter_server"
    RING_ALL_REDUCE = "ring_all_reduce"


# =============================================================================
# 数据模型 / Data Models
# =============================================================================

@dataclass
class ResourceRequirement:
    """
    资源需求 / Resource Requirement
    """
    cpu: float = 1.0
    gpu: float = 0.0
    memory_gb: float = 4.0
    custom_resources: Dict[str, float] = field(default_factory=dict)


@dataclass
class SearchSpace:
    """
    搜索空间 / Search Space
    """
    parameters: Dict[str, Any] = field(default_factory=dict)
    # 参数类型: uniform, loguniform, choice, randint, quniform
    # Parameter types: uniform, loguniform, choice, randint, quniform


@dataclass
class TrialConfig:
    """
    试验配置 / Trial Configuration
    """
    trial_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    hyperparameters: Dict[str, Any] = field(default_factory=dict)
    resources: ResourceRequirement = field(default_factory=ResourceRequirement)
    max_epochs: int = 100
    checkpoint_interval: int = 10


@dataclass
class TrialResult:
    """
    试验结果 / Trial Result
    """
    trial_id: str
    status: TrialStatus
    hyperparameters: Dict[str, Any]
    metrics: Dict[str, float]
    best_metric: float
    epochs_completed: int
    duration_seconds: float
    checkpoint_path: Optional[str] = None
    error_message: Optional[str] = None


@dataclass
class JobConfig:
    """
    作业配置 / Job Configuration
    """
    job_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    model_type: str = ""
    # 训练配置 / Training config
    training_script: str = ""
    training_params: Dict[str, Any] = field(default_factory=dict)
    # 资源配置 / Resource config
    resources: ResourceRequirement = field(default_factory=ResourceRequirement)
    num_workers: int = 1
    # 超参数搜索配置 / Hyperparameter search config
    search_space: Optional[SearchSpace] = None
    search_algorithm: SearchAlgorithm = SearchAlgorithm.RANDOM
    num_trials: int = 10
    # 检查点配置 / Checkpoint config
    checkpoint_dir: str = ""
    checkpoint_interval: int = 10
    max_checkpoints: int = 5
    # MLflow配置 / MLflow config
    mlflow_experiment: str = ""
    mlflow_tracking_uri: str = ""
    # 元数据 / Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""


@dataclass
class JobProgress:
    """
    作业进度 / Job Progress
    """
    job_id: str
    status: JobStatus
    current_epoch: int = 0
    total_epochs: int = 0
    current_trial: int = 0
    total_trials: int = 0
    best_metric: float = 0.0
    best_hyperparameters: Dict[str, Any] = field(default_factory=dict)
    elapsed_seconds: float = 0.0
    estimated_remaining_seconds: float = 0.0
    resource_usage: Dict[str, float] = field(default_factory=dict)


@dataclass
class Checkpoint:
    """
    检查点 / Checkpoint
    """
    checkpoint_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    job_id: str = ""
    trial_id: str = ""
    epoch: int = 0
    path: str = ""
    metrics: Dict[str, float] = field(default_factory=dict)
    model_state_size_bytes: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ClusterNode:
    """
    集群节点 / Cluster Node
    """
    node_id: str
    hostname: str
    ip_address: str
    is_head: bool = False
    # 资源信息 / Resource info
    total_cpu: float = 0.0
    total_gpu: float = 0.0
    total_memory_gb: float = 0.0
    available_cpu: float = 0.0
    available_gpu: float = 0.0
    available_memory_gb: float = 0.0
    # 状态 / Status
    is_healthy: bool = True
    last_heartbeat: datetime = field(default_factory=datetime.utcnow)


@dataclass
class PipelineStage:
    """
    管道阶段 / Pipeline Stage
    """
    stage_id: str
    name: str
    stage_type: str  # "data_load", "preprocess", "train", "evaluate", "export"
    config: Dict[str, Any] = field(default_factory=dict)
    retry_count: int = 0
    skip_on_failure: bool = False


@dataclass
class TrainingPipeline:
    """
    训练管道 / Training Pipeline
    """
    pipeline_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    stages: List[PipelineStage] = field(default_factory=list)
    # 执行状态 / Execution status
    current_stage: int = 0
    status: JobStatus = JobStatus.PENDING
    stage_results: Dict[str, Any] = field(default_factory=dict)
    # 元数据 / Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)


# =============================================================================
# 服务接口 / Service Interfaces
# =============================================================================

class JobManagerInterface(ABC):
    """
    作业管理器接口 / Job Manager Interface
    """
    
    @abstractmethod
    async def submit(self, config: JobConfig) -> str:
        """
        提交作业 / Submit job
        返回作业ID / Returns job ID
        """
        pass
    
    @abstractmethod
    async def get_status(self, job_id: str) -> JobProgress:
        """
        获取作业状态 / Get job status
        """
        pass
    
    @abstractmethod
    async def cancel(self, job_id: str) -> bool:
        """
        取消作业 / Cancel job
        """
        pass
    
    @abstractmethod
    async def list_jobs(
        self,
        status: Optional[JobStatus] = None,
        user: Optional[str] = None
    ) -> List[JobConfig]:
        """
        列出作业 / List jobs
        """
        pass
    
    @abstractmethod
    async def get_logs(self, job_id: str, lines: int = 100) -> str:
        """
        获取作业日志 / Get job logs
        """
        pass


class HyperparameterSearchInterface(ABC):
    """
    超参数搜索接口 / Hyperparameter Search Interface
    """
    
    @abstractmethod
    async def create_search(
        self,
        search_space: SearchSpace,
        algorithm: SearchAlgorithm,
        num_trials: int,
        optimization_metric: str,
        optimization_mode: str = "max"
    ) -> str:
        """
        创建搜索任务 / Create search task
        返回搜索ID / Returns search ID
        """
        pass
    
    @abstractmethod
    async def get_best_config(self, search_id: str) -> Dict[str, Any]:
        """
        获取最优配置 / Get best configuration
        """
        pass
    
    @abstractmethod
    async def list_trials(self, search_id: str) -> List[TrialResult]:
        """
        列出所有试验 / List all trials
        """
        pass
    
    @abstractmethod
    async def compare_trials(
        self,
        search_id: str,
        metric: str
    ) -> List[TrialResult]:
        """
        比较试验结果 / Compare trial results
        返回按指标排序的结果 / Returns results sorted by metric
        """
        pass
    
    @abstractmethod
    async def stop_trial(self, trial_id: str) -> bool:
        """
        停止试验 / Stop trial
        """
        pass


class CheckpointManagerInterface(ABC):
    """
    检查点管理器接口 / Checkpoint Manager Interface
    """
    
    @abstractmethod
    async def save(
        self,
        job_id: str,
        trial_id: str,
        epoch: int,
        model_state: bytes,
        optimizer_state: bytes,
        metrics: Dict[str, float]
    ) -> str:
        """
        保存检查点 / Save checkpoint
        返回检查点ID / Returns checkpoint ID
        """
        pass
    
    @abstractmethod
    async def restore(self, checkpoint_id: str) -> Dict[str, Any]:
        """
        恢复检查点 / Restore checkpoint
        返回模型状态和优化器状态 / Returns model and optimizer state
        """
        pass
    
    @abstractmethod
    async def list_checkpoints(
        self,
        job_id: str,
        trial_id: Optional[str] = None
    ) -> List[Checkpoint]:
        """
        列出检查点 / List checkpoints
        """
        pass
    
    @abstractmethod
    async def delete_checkpoint(self, checkpoint_id: str) -> bool:
        """
        删除检查点 / Delete checkpoint
        """
        pass
    
    @abstractmethod
    async def cleanup_old_checkpoints(
        self,
        job_id: str,
        keep_count: int
    ) -> int:
        """
        清理旧检查点 / Cleanup old checkpoints
        返回删除的数量 / Returns number deleted
        """
        pass


class ClusterManagerInterface(ABC):
    """
    集群管理器接口 / Cluster Manager Interface
    """
    
    @abstractmethod
    async def get_nodes(self) -> List[ClusterNode]:
        """
        获取所有节点 / Get all nodes
        """
        pass
    
    @abstractmethod
    async def get_available_resources(self) -> Dict[str, float]:
        """
        获取可用资源 / Get available resources
        """
        pass
    
    @abstractmethod
    async def scale_cluster(self, num_workers: int) -> bool:
        """
        扩缩集群 / Scale cluster
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """
        健康检查 / Health check
        """
        pass


class MLflowIntegrationInterface(ABC):
    """
    MLflow集成接口 / MLflow Integration Interface
    """
    
    @abstractmethod
    async def create_run(
        self,
        experiment_name: str,
        run_name: str,
        tags: Dict[str, str]
    ) -> str:
        """
        创建MLflow运行 / Create MLflow run
        返回运行ID / Returns run ID
        """
        pass
    
    @abstractmethod
    async def log_metrics(
        self,
        run_id: str,
        metrics: Dict[str, float],
        step: int
    ) -> bool:
        """
        记录指标 / Log metrics
        """
        pass
    
    @abstractmethod
    async def log_params(
        self,
        run_id: str,
        params: Dict[str, Any]
    ) -> bool:
        """
        记录参数 / Log parameters
        """
        pass
    
    @abstractmethod
    async def register_model(
        self,
        run_id: str,
        model_path: str,
        model_name: str
    ) -> str:
        """
        注册模型 / Register model
        返回模型版本 / Returns model version
        """
        pass
    
    @abstractmethod
    async def get_experiment_runs(
        self,
        experiment_name: str
    ) -> List[Dict[str, Any]]:
        """
        获取实验运行 / Get experiment runs
        """
        pass


class TrainingPipelineInterface(ABC):
    """
    训练管道接口 / Training Pipeline Interface
    """
    
    @abstractmethod
    async def create_pipeline(
        self,
        name: str,
        stages: List[PipelineStage]
    ) -> str:
        """
        创建管道 / Create pipeline
        返回管道ID / Returns pipeline ID
        """
        pass
    
    @abstractmethod
    async def execute_pipeline(self, pipeline_id: str) -> bool:
        """
        执行管道 / Execute pipeline
        """
        pass
    
    @abstractmethod
    async def get_pipeline_status(self, pipeline_id: str) -> TrainingPipeline:
        """
        获取管道状态 / Get pipeline status
        """
        pass
    
    @abstractmethod
    async def serialize_pipeline(self, pipeline_id: str) -> str:
        """
        序列化管道 / Serialize pipeline
        返回JSON字符串 / Returns JSON string
        """
        pass
    
    @abstractmethod
    async def deserialize_pipeline(self, config: str) -> str:
        """
        反序列化管道 / Deserialize pipeline
        返回管道ID / Returns pipeline ID
        """
        pass
```


## Data Models

### Database Schema

```sql
-- =============================================================================
-- 训练作业表 / Training Job Table
-- =============================================================================
CREATE TABLE training_jobs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 作业标识 / Job identification
    job_id VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    model_type VARCHAR(100) NOT NULL,
    
    -- 训练配置 / Training config
    training_script TEXT NOT NULL,
    training_params JSONB NOT NULL DEFAULT '{}',
    
    -- 资源配置 / Resource config
    resources JSONB NOT NULL DEFAULT '{}',
    num_workers INTEGER NOT NULL DEFAULT 1,
    
    -- 超参数搜索配置 / Hyperparameter search config
    search_space JSONB,
    search_algorithm VARCHAR(20),
    num_trials INTEGER DEFAULT 1,
    
    -- 检查点配置 / Checkpoint config
    checkpoint_dir VARCHAR(500),
    checkpoint_interval INTEGER DEFAULT 10,
    max_checkpoints INTEGER DEFAULT 5,
    
    -- MLflow配置 / MLflow config
    mlflow_experiment VARCHAR(200),
    mlflow_run_id VARCHAR(100),
    
    -- 状态 / Status
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    current_epoch INTEGER DEFAULT 0,
    total_epochs INTEGER DEFAULT 0,
    best_metric DECIMAL(10, 6),
    best_hyperparameters JSONB,
    
    -- 时间信息 / Timing info
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    elapsed_seconds DECIMAL(10, 2),
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    deleted_at TIMESTAMPTZ,
    version INTEGER DEFAULT 1,
    
    -- 约束 / Constraints
    CONSTRAINT chk_job_status CHECK (
        status IN ('pending', 'running', 'completed', 'failed', 'cancelled')
    ),
    CONSTRAINT chk_search_algorithm CHECK (
        search_algorithm IS NULL OR 
        search_algorithm IN ('grid', 'random', 'bayesian', 'pbt', 'hyperopt')
    )
);

CREATE INDEX idx_training_jobs_status ON training_jobs(status);
CREATE INDEX idx_training_jobs_user ON training_jobs(created_by);
CREATE INDEX idx_training_jobs_time ON training_jobs(created_at DESC);


-- =============================================================================
-- 试验记录表 / Trial Record Table
-- =============================================================================
CREATE TABLE training_trials (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 试验标识 / Trial identification
    trial_id VARCHAR(100) NOT NULL UNIQUE,
    job_id VARCHAR(100) NOT NULL REFERENCES training_jobs(job_id),
    
    -- 超参数 / Hyperparameters
    hyperparameters JSONB NOT NULL,
    
    -- 资源 / Resources
    resources JSONB NOT NULL DEFAULT '{}',
    
    -- 状态 / Status
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    epochs_completed INTEGER DEFAULT 0,
    
    -- 指标 / Metrics
    metrics JSONB NOT NULL DEFAULT '{}',
    best_metric DECIMAL(10, 6),
    
    -- 检查点 / Checkpoint
    checkpoint_path VARCHAR(500),
    
    -- 时间信息 / Timing info
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    duration_seconds DECIMAL(10, 2),
    
    -- 错误信息 / Error info
    error_message TEXT,
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 约束 / Constraints
    CONSTRAINT chk_trial_status CHECK (
        status IN ('pending', 'running', 'completed', 'early_stopped', 'failed')
    )
);

CREATE INDEX idx_training_trials_job ON training_trials(job_id);
CREATE INDEX idx_training_trials_status ON training_trials(status);


-- =============================================================================
-- 检查点表 / Checkpoint Table
-- =============================================================================
CREATE TABLE training_checkpoints (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 检查点标识 / Checkpoint identification
    checkpoint_id VARCHAR(100) NOT NULL UNIQUE,
    job_id VARCHAR(100) NOT NULL REFERENCES training_jobs(job_id),
    trial_id VARCHAR(100) REFERENCES training_trials(trial_id),
    
    -- 检查点信息 / Checkpoint info
    epoch INTEGER NOT NULL,
    path VARCHAR(500) NOT NULL,
    metrics JSONB NOT NULL DEFAULT '{}',
    model_state_size_bytes BIGINT,
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_checkpoints_job ON training_checkpoints(job_id);
CREATE INDEX idx_checkpoints_trial ON training_checkpoints(trial_id);
CREATE INDEX idx_checkpoints_time ON training_checkpoints(created_at DESC);


-- =============================================================================
-- 集群节点表 / Cluster Node Table
-- =============================================================================
CREATE TABLE cluster_nodes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 节点标识 / Node identification
    node_id VARCHAR(100) NOT NULL UNIQUE,
    hostname VARCHAR(200) NOT NULL,
    ip_address VARCHAR(50) NOT NULL,
    is_head BOOLEAN NOT NULL DEFAULT FALSE,
    
    -- 资源信息 / Resource info
    total_cpu DECIMAL(10, 2) NOT NULL,
    total_gpu DECIMAL(10, 2) NOT NULL DEFAULT 0,
    total_memory_gb DECIMAL(10, 2) NOT NULL,
    available_cpu DECIMAL(10, 2) NOT NULL,
    available_gpu DECIMAL(10, 2) NOT NULL DEFAULT 0,
    available_memory_gb DECIMAL(10, 2) NOT NULL,
    
    -- 状态 / Status
    is_healthy BOOLEAN NOT NULL DEFAULT TRUE,
    last_heartbeat TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_cluster_nodes_healthy ON cluster_nodes(is_healthy);


-- =============================================================================
-- 训练管道表 / Training Pipeline Table
-- =============================================================================
CREATE TABLE training_pipelines (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 管道标识 / Pipeline identification
    pipeline_id VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    
    -- 阶段配置 / Stage config
    stages JSONB NOT NULL DEFAULT '[]',
    
    -- 执行状态 / Execution status
    current_stage INTEGER DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    stage_results JSONB NOT NULL DEFAULT '{}',
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    
    -- 约束 / Constraints
    CONSTRAINT chk_pipeline_status CHECK (
        status IN ('pending', 'running', 'completed', 'failed', 'cancelled')
    )
);

CREATE INDEX idx_pipelines_status ON training_pipelines(status);


-- =============================================================================
-- 作业审计日志表 / Job Audit Log Table
-- =============================================================================
CREATE TABLE training_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 操作信息 / Operation info
    operation_type VARCHAR(50) NOT NULL,
    job_id VARCHAR(100),
    trial_id VARCHAR(100),
    
    -- 操作详情 / Operation details
    old_config JSONB,
    new_config JSONB,
    
    -- 用户信息 / User info
    user_id UUID REFERENCES users(id),
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 约束 / Constraints
    CONSTRAINT chk_audit_operation CHECK (
        operation_type IN (
            'submit', 'start', 'pause', 'resume', 'cancel', 'complete', 'fail',
            'checkpoint_save', 'checkpoint_restore', 'config_update'
        )
    )
);

CREATE INDEX idx_training_audit_job ON training_audit_logs(job_id);
CREATE INDEX idx_training_audit_time ON training_audit_logs(created_at DESC);
CREATE INDEX idx_training_audit_user ON training_audit_logs(user_id);
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. 
Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, the following correctness properties have been identified for property-based testing:

### Property 1: Workload Distribution

*For any* training job submitted to a cluster with N available workers, the workload SHALL be distributed across workers such that no single worker handles more than ceil(total_work / N) units of work.

**Validates: Requirements 1.1**

### Property 2: Job Status Completeness

*For any* job status query, the response SHALL include: current state, current epoch, total epochs, resource usage (CPU, GPU, memory), and logs. All fields SHALL be present and valid.

**Validates: Requirements 1.2, 1.5**

### Property 3: Fault Tolerance

*For any* worker node failure during training, if other workers are available, the failed task SHALL be reassigned to an available worker within the configured timeout period.

**Validates: Requirements 1.3**

### Property 4: MLflow Model Registration

*For any* completed training job, the trained model SHALL be saved to MLflow with: model artifacts, hyperparameters, final metrics, and training metadata.

**Validates: Requirements 1.4**

### Property 5: Search Space Validation

*For any* search space definition, the system SHALL validate that: (1) all parameter types are supported, (2) ranges are valid (min < max), and (3) choice lists are non-empty.

**Validates: Requirements 2.1**

### Property 6: Trial Creation Correctness

*For any* hyperparameter search with N trials, the system SHALL create exactly N trials, each with a unique combination of hyperparameters sampled from the search space.

**Validates: Requirements 2.2**

### Property 7: Trial Recording Completeness

*For any* completed trial, the record SHALL include: trial ID, hyperparameters, all logged metrics, final metric value, duration, and checkpoint path (if saved).

**Validates: Requirements 2.3**

### Property 8: Best Configuration Selection

*For any* completed hyperparameter search, the returned best configuration SHALL have the optimal value for the specified metric among all completed trials.

**Validates: Requirements 2.4**

### Property 9: Trial Sorting Correctness

*For any* trial comparison query with metric M, the results SHALL be sorted by M in the specified order (ascending or descending), with ties broken consistently.

**Validates: Requirements 2.5**

### Property 10: Grid Search Completeness

*For any* grid search over a search space with K total combinations, the search SHALL evaluate exactly K trials, one for each unique parameter combination.

**Validates: Requirements 3.2**

### Property 11: Random Search Validity

*For any* random search trial, all sampled hyperparameters SHALL be within the defined search space bounds.

**Validates: Requirements 3.3**

### Property 12: Early Stopping Behavior

*For any* trial where the metric does not improve for N consecutive epochs (where N is the patience parameter), the trial SHALL be terminated with status "early_stopped".

**Validates: Requirements 3.5**

### Property 13: Resource Allocation Correctness

*For any* job with resource requirements R, the allocated resources SHALL be >= R for all resource types (CPU, GPU, memory).

**Validates: Requirements 4.1, 4.2**

### Property 14: Job Queuing Behavior

*For any* job submitted when available resources < required resources, the job SHALL be queued with status "pending" until sufficient resources become available.

**Validates: Requirements 4.3**

### Property 15: Resource Release

*For any* completed or cancelled job, all allocated resources SHALL be released within 10 seconds of job termination.

**Validates: Requirements 4.4**

### Property 16: Checkpoint Interval Correctness

*For any* training job with checkpoint interval I, checkpoints SHALL be saved at epochs I, 2I, 3I, ... (within a tolerance of 1 epoch).

**Validates: Requirements 5.1**

### Property 17: Checkpoint Restoration Correctness

*For any* checkpoint restoration, the restored state SHALL include: model weights, optimizer state, and training progress (epoch number). Training SHALL resume from the checkpointed epoch.

**Validates: Requirements 5.2**

### Property 18: Checkpoint Retention

*For any* job with max_checkpoints = N, the system SHALL retain at most N checkpoints, keeping the N most recent ones.

**Validates: Requirements 5.5**

### Property 19: MLflow Integration Completeness

*For any* trial, the system SHALL: (1) create an MLflow run at trial start, (2) log metrics in real-time, and (3) register the model at trial completion.

**Validates: Requirements 6.1, 6.2, 6.3**

### Property 20: Pipeline Execution Order

*For any* training pipeline with stages [S1, S2, ..., Sn], the stages SHALL execute in order, with Si completing before Si+1 starts.

**Validates: Requirements 7.2**

### Property 21: Pipeline Serialization Round-Trip

*For any* training pipeline, serializing then deserializing SHALL produce a pipeline that: (1) has identical stage configurations, and (2) executes identically to the original.

**Validates: Requirements 7.5**

### Property 22: Health Metrics Exposure

*For any* running Ray cluster, Prometheus metrics SHALL include: node count, active job count, total/available CPU, total/available GPU, and total/available memory.

**Validates: Requirements 8.1**

### Property 23: Data Partition Correctness

*For any* data parallel training with N workers and dataset size D, each worker SHALL receive approximately D/N data points (within a tolerance of batch_size).

**Validates: Requirements 9.1**

### Property 24: Gradient Aggregation Correctness

*For any* gradient aggregation step, the aggregated gradient SHALL equal the mean of all worker gradients (for all-reduce strategy).

**Validates: Requirements 9.2**

### Property 25: Audit Trail Completeness

*For any* job submission or configuration change, the audit log SHALL record: timestamp, user ID, operation type, old configuration (if applicable), and new configuration.

**Validates: Requirements 10.1, 10.4**


## Error Handling

### Error Categories

```python
"""
错误处理设计 / Error Handling Design
"""
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any

class TrainingErrorCategory(Enum):
    """错误类别 / Error Category"""
    RESOURCE = "resource"          # 资源错误
    CLUSTER = "cluster"            # 集群错误
    TRAINING = "training"          # 训练错误
    CHECKPOINT = "checkpoint"      # 检查点错误
    MLFLOW = "mlflow"              # MLflow错误
    VALIDATION = "validation"      # 验证错误
    SYSTEM = "system"              # 系统错误


class TrainingErrorCode(Enum):
    """错误代码 / Error Code"""
    # 资源错误 / Resource errors (1xxx)
    INSUFFICIENT_CPU = 1001
    INSUFFICIENT_GPU = 1002
    INSUFFICIENT_MEMORY = 1003
    RESOURCE_TIMEOUT = 1004
    
    # 集群错误 / Cluster errors (2xxx)
    CLUSTER_UNAVAILABLE = 2001
    NODE_FAILURE = 2002
    WORKER_TIMEOUT = 2003
    TASK_REASSIGNMENT_FAILED = 2004
    
    # 训练错误 / Training errors (3xxx)
    TRAINING_FAILED = 3001
    GRADIENT_EXPLOSION = 3002
    LOSS_NAN = 3003
    EARLY_STOPPED = 3004
    
    # 检查点错误 / Checkpoint errors (4xxx)
    CHECKPOINT_SAVE_FAILED = 4001
    CHECKPOINT_RESTORE_FAILED = 4002
    CHECKPOINT_NOT_FOUND = 4003
    CHECKPOINT_CORRUPTED = 4004
    
    # MLflow错误 / MLflow errors (5xxx)
    MLFLOW_CONNECTION_FAILED = 5001
    MLFLOW_LOG_FAILED = 5002
    MLFLOW_REGISTER_FAILED = 5003
    
    # 验证错误 / Validation errors (6xxx)
    INVALID_SEARCH_SPACE = 6001
    INVALID_CONFIG = 6002
    INVALID_PIPELINE = 6003
    
    # 系统错误 / System errors (9xxx)
    INTERNAL_ERROR = 9001
    TIMEOUT = 9002


@dataclass
class TrainingError(Exception):
    """
    训练错误基类 / Training Error Base Class
    """
    code: TrainingErrorCode
    message: str
    category: TrainingErrorCategory
    job_id: Optional[str] = None
    trial_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code.value,
            "message": self.message,
            "category": self.category.value,
            "job_id": self.job_id,
            "trial_id": self.trial_id,
            "details": self.details or {}
        }
```

### Error Recovery Strategies

| 错误类型 | 恢复策略 | 重试次数 |
|---------|---------|---------|
| 节点故障 | 任务重新分配 | 3次 |
| 检查点保存失败 | 指数退避重试 | 5次 |
| MLflow连接失败 | 重连后重试 | 3次 |
| 梯度爆炸 | 降低学习率重试 | 1次 |
| 资源不足 | 排队等待 | 无限 |


## Testing Strategy

### Dual Testing Approach

本Ray分布式训练模块采用单元测试和属性测试相结合的双重测试策略：

1. **单元测试**: 验证特定示例、边界情况和错误条件
2. **属性测试**: 验证应在所有输入上成立的通用属性

### Property-Based Testing Framework

**选用框架**: `hypothesis` (Python)

```python
"""
属性测试配置 / Property-Based Testing Configuration
"""
from hypothesis import settings, Verbosity

# 全局配置 / Global configuration
settings.register_profile(
    "default",
    max_examples=100,
    verbosity=Verbosity.normal,
    deadline=None
)
```

### Test Categories

#### Unit Tests

| 测试类别 | 覆盖范围 | 示例 |
|---------|---------|------|
| 作业管理 | 提交、状态、取消 | 作业生命周期 |
| 超参数搜索 | 各搜索算法 | Grid/Random/Bayesian |
| 检查点 | 保存、恢复、清理 | 检查点生命周期 |
| 集群管理 | 节点、资源 | 资源分配 |

#### Property-Based Tests

```python
"""
属性测试示例 / Property-Based Test Example
"""
from hypothesis import given, strategies as st

# **Feature: ray-distributed-training, Property 10: Grid Search Completeness**
# **Validates: Requirements 3.2**
@given(
    param1_values=st.lists(st.integers(min_value=1, max_value=10), min_size=1, max_size=5),
    param2_values=st.lists(st.floats(min_value=0.0, max_value=1.0), min_size=1, max_size=5)
)
def test_grid_search_completeness(param1_values, param2_values):
    """
    测试Grid Search完整性
    Test Grid Search completeness
    """
    search_space = SearchSpace(parameters={
        "param1": {"type": "choice", "values": param1_values},
        "param2": {"type": "choice", "values": param2_values}
    })
    
    expected_trials = len(param1_values) * len(param2_values)
    
    # 执行搜索 / Execute search
    search = HyperparameterSearch(search_space, SearchAlgorithm.GRID)
    trials = search.generate_trials()
    
    # 验证试验数量 / Verify trial count
    assert len(trials) == expected_trials
    
    # 验证所有组合都被覆盖 / Verify all combinations covered
    seen_combinations = set()
    for trial in trials:
        combo = (trial.hyperparameters["param1"], trial.hyperparameters["param2"])
        assert combo not in seen_combinations
        seen_combinations.add(combo)
```
