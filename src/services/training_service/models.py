"""
Ray分布式训练数据模型 / Ray Distributed Training Data Models

定义训练作业、试验、检查点等核心数据结构
Defines core data structures for training jobs, trials, checkpoints, etc.
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


# =============================================================================
# 枚举定义 / Enum Definitions
# =============================================================================

class JobStatus(Enum):
    """
    作业状态 / Job Status
    
    定义训练作业的生命周期状态
    Defines lifecycle states for training jobs
    """
    PENDING = "pending"      # 等待资源 / Waiting for resources
    RUNNING = "running"      # 运行中 / Running
    COMPLETED = "completed"  # 已完成 / Completed
    FAILED = "failed"        # 失败 / Failed
    CANCELLED = "cancelled"  # 已取消 / Cancelled


class SearchAlgorithm(Enum):
    """
    搜索算法 / Search Algorithm
    
    支持的超参数搜索算法类型
    Supported hyperparameter search algorithm types
    """
    GRID = "grid"            # 网格搜索 / Grid search
    RANDOM = "random"        # 随机搜索 / Random search
    BAYESIAN = "bayesian"    # 贝叶斯优化 / Bayesian optimization
    PBT = "pbt"              # 基于种群的训练 / Population Based Training
    HYPEROPT = "hyperopt"    # HyperOpt算法 / HyperOpt algorithm


class TrialStatus(Enum):
    """
    试验状态 / Trial Status
    
    定义超参数搜索试验的状态
    Defines states for hyperparameter search trials
    """
    PENDING = "pending"            # 等待执行 / Waiting for execution
    RUNNING = "running"            # 运行中 / Running
    COMPLETED = "completed"        # 已完成 / Completed
    EARLY_STOPPED = "early_stopped"  # 提前停止 / Early stopped
    FAILED = "failed"              # 失败 / Failed


class ResourceType(Enum):
    """
    资源类型 / Resource Type
    
    定义计算资源类型
    Defines compute resource types
    """
    CPU = "cpu"        # CPU资源 / CPU resources
    GPU = "gpu"        # GPU资源 / GPU resources
    MEMORY = "memory"  # 内存资源 / Memory resources


class GradientStrategy(Enum):
    """
    梯度聚合策略 / Gradient Aggregation Strategy
    
    定义数据并行训练的梯度聚合方式
    Defines gradient aggregation methods for data parallel training
    """
    ALL_REDUCE = "all_reduce"              # 全规约 / All-reduce
    PARAMETER_SERVER = "parameter_server"  # 参数服务器 / Parameter server
    RING_ALL_REDUCE = "ring_all_reduce"    # 环形全规约 / Ring all-reduce


# =============================================================================
# 数据模型 / Data Models
# =============================================================================

@dataclass
class ResourceRequirement:
    """
    资源需求 / Resource Requirement
    
    定义训练作业所需的计算资源
    Defines compute resources required for training jobs
    
    Attributes:
        cpu: CPU核心数 / Number of CPU cores
        gpu: GPU数量 / Number of GPUs
        memory_gb: 内存大小(GB) / Memory size in GB
        custom_resources: 自定义资源 / Custom resources
    """
    cpu: float = 1.0
    gpu: float = 0.0
    memory_gb: float = 4.0
    custom_resources: Dict[str, float] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "cpu": self.cpu,
            "gpu": self.gpu,
            "memory_gb": self.memory_gb,
            "custom_resources": self.custom_resources,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ResourceRequirement":
        """从字典创建 / Create from dictionary"""
        return cls(
            cpu=data.get("cpu", 1.0),
            gpu=data.get("gpu", 0.0),
            memory_gb=data.get("memory_gb", 4.0),
            custom_resources=data.get("custom_resources", {}),
        )


@dataclass
class SearchSpace:
    """
    搜索空间 / Search Space
    
    定义超参数搜索的参数空间
    Defines parameter space for hyperparameter search
    
    参数类型 / Parameter types:
        - uniform: 均匀分布 / Uniform distribution
        - loguniform: 对数均匀分布 / Log-uniform distribution
        - choice: 离散选择 / Discrete choice
        - randint: 随机整数 / Random integer
        - quniform: 量化均匀分布 / Quantized uniform distribution
    
    Attributes:
        parameters: 参数定义字典 / Parameter definition dictionary
    """
    parameters: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {"parameters": self.parameters}
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SearchSpace":
        """从字典创建 / Create from dictionary"""
        return cls(parameters=data.get("parameters", {}))
    
    def validate(self) -> List[str]:
        """
        验证搜索空间 / Validate search space
        
        Returns:
            List[str]: 验证错误列表 / List of validation errors
        """
        errors = []
        valid_types = {"uniform", "loguniform", "choice", "randint", "quniform"}
        
        for param_name, param_config in self.parameters.items():
            if not isinstance(param_config, dict):
                errors.append(f"Parameter '{param_name}' must be a dictionary")
                continue
            
            param_type = param_config.get("type")
            if param_type not in valid_types:
                errors.append(
                    f"Parameter '{param_name}' has invalid type '{param_type}'. "
                    f"Valid types: {valid_types}"
                )
                continue
            
            # 验证范围参数 / Validate range parameters
            if param_type in {"uniform", "loguniform", "quniform"}:
                min_val = param_config.get("min")
                max_val = param_config.get("max")
                if min_val is None or max_val is None:
                    errors.append(
                        f"Parameter '{param_name}' requires 'min' and 'max' values"
                    )
                elif min_val >= max_val:
                    errors.append(
                        f"Parameter '{param_name}': min ({min_val}) must be < max ({max_val})"
                    )
            
            # 验证选择参数 / Validate choice parameters
            if param_type == "choice":
                values = param_config.get("values")
                if not values or not isinstance(values, list) or len(values) == 0:
                    errors.append(
                        f"Parameter '{param_name}' requires non-empty 'values' list"
                    )
            
            # 验证整数参数 / Validate integer parameters
            if param_type == "randint":
                min_val = param_config.get("min")
                max_val = param_config.get("max")
                if min_val is None or max_val is None:
                    errors.append(
                        f"Parameter '{param_name}' requires 'min' and 'max' values"
                    )
                elif not isinstance(min_val, int) or not isinstance(max_val, int):
                    errors.append(
                        f"Parameter '{param_name}': min and max must be integers"
                    )
        
        return errors


@dataclass
class TrialConfig:
    """
    试验配置 / Trial Configuration
    
    定义单次超参数搜索试验的配置
    Defines configuration for a single hyperparameter search trial
    
    Attributes:
        trial_id: 试验唯一标识 / Unique trial identifier
        hyperparameters: 超参数配置 / Hyperparameter configuration
        resources: 资源需求 / Resource requirements
        max_epochs: 最大训练轮数 / Maximum training epochs
        checkpoint_interval: 检查点保存间隔 / Checkpoint save interval
    """
    trial_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    hyperparameters: Dict[str, Any] = field(default_factory=dict)
    resources: ResourceRequirement = field(default_factory=ResourceRequirement)
    max_epochs: int = 100
    checkpoint_interval: int = 10
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "trial_id": self.trial_id,
            "hyperparameters": self.hyperparameters,
            "resources": self.resources.to_dict(),
            "max_epochs": self.max_epochs,
            "checkpoint_interval": self.checkpoint_interval,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TrialConfig":
        """从字典创建 / Create from dictionary"""
        resources_data = data.get("resources", {})
        return cls(
            trial_id=data.get("trial_id", str(uuid.uuid4())),
            hyperparameters=data.get("hyperparameters", {}),
            resources=ResourceRequirement.from_dict(resources_data) if resources_data else ResourceRequirement(),
            max_epochs=data.get("max_epochs", 100),
            checkpoint_interval=data.get("checkpoint_interval", 10),
        )


@dataclass
class TrialResult:
    """
    试验结果 / Trial Result
    
    记录超参数搜索试验的执行结果
    Records execution results of hyperparameter search trial
    
    Attributes:
        trial_id: 试验唯一标识 / Unique trial identifier
        status: 试验状态 / Trial status
        hyperparameters: 使用的超参数 / Hyperparameters used
        metrics: 评估指标 / Evaluation metrics
        best_metric: 最佳指标值 / Best metric value
        epochs_completed: 完成的训练轮数 / Completed training epochs
        duration_seconds: 执行时长(秒) / Execution duration in seconds
        checkpoint_path: 检查点路径 / Checkpoint path
        error_message: 错误信息 / Error message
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
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "trial_id": self.trial_id,
            "status": self.status.value,
            "hyperparameters": self.hyperparameters,
            "metrics": self.metrics,
            "best_metric": self.best_metric,
            "epochs_completed": self.epochs_completed,
            "duration_seconds": self.duration_seconds,
            "checkpoint_path": self.checkpoint_path,
            "error_message": self.error_message,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TrialResult":
        """从字典创建 / Create from dictionary"""
        return cls(
            trial_id=data["trial_id"],
            status=TrialStatus(data["status"]),
            hyperparameters=data["hyperparameters"],
            metrics=data["metrics"],
            best_metric=data["best_metric"],
            epochs_completed=data["epochs_completed"],
            duration_seconds=data["duration_seconds"],
            checkpoint_path=data.get("checkpoint_path"),
            error_message=data.get("error_message"),
        )


@dataclass
class JobConfig:
    """
    作业配置 / Job Configuration
    
    定义训练作业的完整配置
    Defines complete configuration for a training job
    
    Attributes:
        job_id: 作业唯一标识 / Unique job identifier
        name: 作业名称 / Job name
        model_type: 模型类型 / Model type
        training_script: 训练脚本路径 / Training script path
        training_params: 训练参数 / Training parameters
        resources: 资源需求 / Resource requirements
        num_workers: 工作节点数 / Number of workers
        search_space: 超参数搜索空间 / Hyperparameter search space
        search_algorithm: 搜索算法 / Search algorithm
        num_trials: 试验次数 / Number of trials
        checkpoint_dir: 检查点目录 / Checkpoint directory
        checkpoint_interval: 检查点间隔 / Checkpoint interval
        max_checkpoints: 最大检查点数 / Maximum checkpoints
        mlflow_experiment: MLflow实验名称 / MLflow experiment name
        mlflow_tracking_uri: MLflow追踪URI / MLflow tracking URI
        created_at: 创建时间 / Creation time
        created_by: 创建者 / Created by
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
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "job_id": self.job_id,
            "name": self.name,
            "model_type": self.model_type,
            "training_script": self.training_script,
            "training_params": self.training_params,
            "resources": self.resources.to_dict(),
            "num_workers": self.num_workers,
            "search_space": self.search_space.to_dict() if self.search_space else None,
            "search_algorithm": self.search_algorithm.value,
            "num_trials": self.num_trials,
            "checkpoint_dir": self.checkpoint_dir,
            "checkpoint_interval": self.checkpoint_interval,
            "max_checkpoints": self.max_checkpoints,
            "mlflow_experiment": self.mlflow_experiment,
            "mlflow_tracking_uri": self.mlflow_tracking_uri,
            "created_at": self.created_at.isoformat(),
            "created_by": self.created_by,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "JobConfig":
        """从字典创建 / Create from dictionary"""
        search_space_data = data.get("search_space")
        created_at = data.get("created_at")
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)
        
        return cls(
            job_id=data.get("job_id", str(uuid.uuid4())),
            name=data.get("name", ""),
            model_type=data.get("model_type", ""),
            training_script=data.get("training_script", ""),
            training_params=data.get("training_params", {}),
            resources=ResourceRequirement.from_dict(data.get("resources", {})),
            num_workers=data.get("num_workers", 1),
            search_space=SearchSpace.from_dict(search_space_data) if search_space_data else None,
            search_algorithm=SearchAlgorithm(data.get("search_algorithm", "random")),
            num_trials=data.get("num_trials", 10),
            checkpoint_dir=data.get("checkpoint_dir", ""),
            checkpoint_interval=data.get("checkpoint_interval", 10),
            max_checkpoints=data.get("max_checkpoints", 5),
            mlflow_experiment=data.get("mlflow_experiment", ""),
            mlflow_tracking_uri=data.get("mlflow_tracking_uri", ""),
            created_at=created_at or datetime.utcnow(),
            created_by=data.get("created_by", ""),
        )


@dataclass
class JobProgress:
    """
    作业进度 / Job Progress
    
    记录训练作业的执行进度
    Records execution progress of training job
    
    Attributes:
        job_id: 作业唯一标识 / Unique job identifier
        status: 作业状态 / Job status
        current_epoch: 当前训练轮数 / Current training epoch
        total_epochs: 总训练轮数 / Total training epochs
        current_trial: 当前试验序号 / Current trial number
        total_trials: 总试验数 / Total trials
        best_metric: 最佳指标值 / Best metric value
        best_hyperparameters: 最佳超参数 / Best hyperparameters
        elapsed_seconds: 已用时间(秒) / Elapsed time in seconds
        estimated_remaining_seconds: 预计剩余时间(秒) / Estimated remaining time
        resource_usage: 资源使用情况 / Resource usage
        logs: 最近日志 / Recent logs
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
    logs: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "job_id": self.job_id,
            "status": self.status.value,
            "current_epoch": self.current_epoch,
            "total_epochs": self.total_epochs,
            "current_trial": self.current_trial,
            "total_trials": self.total_trials,
            "best_metric": self.best_metric,
            "best_hyperparameters": self.best_hyperparameters,
            "elapsed_seconds": self.elapsed_seconds,
            "estimated_remaining_seconds": self.estimated_remaining_seconds,
            "resource_usage": self.resource_usage,
            "logs": self.logs,
        }


@dataclass
class Checkpoint:
    """
    检查点 / Checkpoint
    
    记录训练过程中保存的模型状态快照
    Records model state snapshots saved during training
    
    Attributes:
        checkpoint_id: 检查点唯一标识 / Unique checkpoint identifier
        job_id: 所属作业ID / Parent job ID
        trial_id: 所属试验ID / Parent trial ID
        epoch: 保存时的训练轮数 / Training epoch when saved
        path: 检查点存储路径 / Checkpoint storage path
        metrics: 保存时的指标 / Metrics when saved
        model_state_size_bytes: 模型状态大小(字节) / Model state size in bytes
        created_at: 创建时间 / Creation time
    """
    checkpoint_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    job_id: str = ""
    trial_id: str = ""
    epoch: int = 0
    path: str = ""
    metrics: Dict[str, float] = field(default_factory=dict)
    model_state_size_bytes: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "checkpoint_id": self.checkpoint_id,
            "job_id": self.job_id,
            "trial_id": self.trial_id,
            "epoch": self.epoch,
            "path": self.path,
            "metrics": self.metrics,
            "model_state_size_bytes": self.model_state_size_bytes,
            "created_at": self.created_at.isoformat(),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Checkpoint":
        """从字典创建 / Create from dictionary"""
        created_at = data.get("created_at")
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)
        
        return cls(
            checkpoint_id=data.get("checkpoint_id", str(uuid.uuid4())),
            job_id=data.get("job_id", ""),
            trial_id=data.get("trial_id", ""),
            epoch=data.get("epoch", 0),
            path=data.get("path", ""),
            metrics=data.get("metrics", {}),
            model_state_size_bytes=data.get("model_state_size_bytes", 0),
            created_at=created_at or datetime.utcnow(),
        )


@dataclass
class ClusterNode:
    """
    集群节点 / Cluster Node
    
    记录Ray集群中的计算节点信息
    Records compute node information in Ray cluster
    
    Attributes:
        node_id: 节点唯一标识 / Unique node identifier
        hostname: 主机名 / Hostname
        ip_address: IP地址 / IP address
        is_head: 是否为头节点 / Whether it's head node
        total_cpu: 总CPU核心数 / Total CPU cores
        total_gpu: 总GPU数量 / Total GPUs
        total_memory_gb: 总内存(GB) / Total memory in GB
        available_cpu: 可用CPU核心数 / Available CPU cores
        available_gpu: 可用GPU数量 / Available GPUs
        available_memory_gb: 可用内存(GB) / Available memory in GB
        is_healthy: 是否健康 / Whether healthy
        last_heartbeat: 最后心跳时间 / Last heartbeat time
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
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "node_id": self.node_id,
            "hostname": self.hostname,
            "ip_address": self.ip_address,
            "is_head": self.is_head,
            "total_cpu": self.total_cpu,
            "total_gpu": self.total_gpu,
            "total_memory_gb": self.total_memory_gb,
            "available_cpu": self.available_cpu,
            "available_gpu": self.available_gpu,
            "available_memory_gb": self.available_memory_gb,
            "is_healthy": self.is_healthy,
            "last_heartbeat": self.last_heartbeat.isoformat(),
        }


@dataclass
class PipelineStage:
    """
    管道阶段 / Pipeline Stage
    
    定义训练管道中的单个执行阶段
    Defines a single execution stage in training pipeline
    
    Attributes:
        stage_id: 阶段唯一标识 / Unique stage identifier
        name: 阶段名称 / Stage name
        stage_type: 阶段类型 / Stage type
        config: 阶段配置 / Stage configuration
        retry_count: 重试次数 / Retry count
        skip_on_failure: 失败时是否跳过 / Whether to skip on failure
    """
    stage_id: str
    name: str
    stage_type: str  # "data_load", "preprocess", "train", "evaluate", "export"
    config: Dict[str, Any] = field(default_factory=dict)
    retry_count: int = 0
    skip_on_failure: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "stage_id": self.stage_id,
            "name": self.name,
            "stage_type": self.stage_type,
            "config": self.config,
            "retry_count": self.retry_count,
            "skip_on_failure": self.skip_on_failure,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PipelineStage":
        """从字典创建 / Create from dictionary"""
        return cls(
            stage_id=data["stage_id"],
            name=data["name"],
            stage_type=data["stage_type"],
            config=data.get("config", {}),
            retry_count=data.get("retry_count", 0),
            skip_on_failure=data.get("skip_on_failure", False),
        )


@dataclass
class TrainingPipeline:
    """
    训练管道 / Training Pipeline
    
    定义完整的训练管道配置和执行状态
    Defines complete training pipeline configuration and execution status
    
    Attributes:
        pipeline_id: 管道唯一标识 / Unique pipeline identifier
        name: 管道名称 / Pipeline name
        stages: 管道阶段列表 / List of pipeline stages
        current_stage: 当前执行阶段索引 / Current execution stage index
        status: 管道状态 / Pipeline status
        stage_results: 各阶段执行结果 / Stage execution results
        created_at: 创建时间 / Creation time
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
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "pipeline_id": self.pipeline_id,
            "name": self.name,
            "stages": [s.to_dict() for s in self.stages],
            "current_stage": self.current_stage,
            "status": self.status.value,
            "stage_results": self.stage_results,
            "created_at": self.created_at.isoformat(),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TrainingPipeline":
        """从字典创建 / Create from dictionary"""
        created_at = data.get("created_at")
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)
        
        return cls(
            pipeline_id=data.get("pipeline_id", str(uuid.uuid4())),
            name=data.get("name", ""),
            stages=[PipelineStage.from_dict(s) for s in data.get("stages", [])],
            current_stage=data.get("current_stage", 0),
            status=JobStatus(data.get("status", "pending")),
            stage_results=data.get("stage_results", {}),
            created_at=created_at or datetime.utcnow(),
        )
    
    def to_json(self) -> str:
        """
        序列化为JSON字符串 / Serialize to JSON string
        
        Returns:
            str: JSON字符串 / JSON string
        """
        import json
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> "TrainingPipeline":
        """
        从JSON字符串反序列化 / Deserialize from JSON string
        
        Args:
            json_str: JSON字符串 / JSON string
            
        Returns:
            TrainingPipeline: 管道实例 / Pipeline instance
        """
        import json
        data = json.loads(json_str)
        return cls.from_dict(data)
