"""
Ray分布式训练异常定义 / Ray Distributed Training Exception Definitions

定义训练服务相关的自定义异常类
Defines custom exception classes for training service
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class TrainingErrorCategory(Enum):
    """
    错误类别 / Error Category
    
    定义训练错误的分类
    Defines categories for training errors
    """
    RESOURCE = "resource"          # 资源错误 / Resource errors
    CLUSTER = "cluster"            # 集群错误 / Cluster errors
    TRAINING = "training"          # 训练错误 / Training errors
    CHECKPOINT = "checkpoint"      # 检查点错误 / Checkpoint errors
    MLFLOW = "mlflow"              # MLflow错误 / MLflow errors
    VALIDATION = "validation"      # 验证错误 / Validation errors
    SYSTEM = "system"              # 系统错误 / System errors


class TrainingErrorCode(Enum):
    """
    错误代码 / Error Code
    
    定义具体的错误代码
    Defines specific error codes
    """
    # 资源错误 / Resource errors (1xxx)
    INSUFFICIENT_CPU = 1001
    INSUFFICIENT_GPU = 1002
    INSUFFICIENT_MEMORY = 1003
    RESOURCE_TIMEOUT = 1004
    RESOURCE_ALLOCATION_FAILED = 1005
    
    # 集群错误 / Cluster errors (2xxx)
    CLUSTER_UNAVAILABLE = 2001
    NODE_FAILURE = 2002
    WORKER_TIMEOUT = 2003
    TASK_REASSIGNMENT_FAILED = 2004
    CLUSTER_CONNECTION_FAILED = 2005
    NODE_NOT_FOUND = 2006
    
    # 训练错误 / Training errors (3xxx)
    TRAINING_FAILED = 3001
    GRADIENT_EXPLOSION = 3002
    LOSS_NAN = 3003
    EARLY_STOPPED = 3004
    JOB_NOT_FOUND = 3005
    JOB_ALREADY_RUNNING = 3006
    JOB_CANCELLED = 3007
    TRIAL_FAILED = 3008
    
    # 检查点错误 / Checkpoint errors (4xxx)
    CHECKPOINT_SAVE_FAILED = 4001
    CHECKPOINT_RESTORE_FAILED = 4002
    CHECKPOINT_NOT_FOUND = 4003
    CHECKPOINT_CORRUPTED = 4004
    CHECKPOINT_STORAGE_FULL = 4005
    
    # MLflow错误 / MLflow errors (5xxx)
    MLFLOW_CONNECTION_FAILED = 5001
    MLFLOW_LOG_FAILED = 5002
    MLFLOW_REGISTER_FAILED = 5003
    MLFLOW_EXPERIMENT_NOT_FOUND = 5004
    MLFLOW_RUN_NOT_FOUND = 5005
    
    # 验证错误 / Validation errors (6xxx)
    INVALID_SEARCH_SPACE = 6001
    INVALID_CONFIG = 6002
    INVALID_PIPELINE = 6003
    INVALID_PARAMETER = 6004
    INVALID_RESOURCE_REQUEST = 6005
    
    # 系统错误 / System errors (9xxx)
    INTERNAL_ERROR = 9001
    TIMEOUT = 9002
    DATABASE_ERROR = 9003


@dataclass
class TrainingError(Exception):
    """
    训练错误基类 / Training Error Base Class
    
    所有训练相关异常的基类
    Base class for all training-related exceptions
    
    Attributes:
        code: 错误代码 / Error code
        message: 错误消息 / Error message
        category: 错误类别 / Error category
        job_id: 相关作业ID / Related job ID
        trial_id: 相关试验ID / Related trial ID
        details: 详细信息 / Additional details
    """
    code: TrainingErrorCode
    message: str
    category: TrainingErrorCategory
    job_id: Optional[str] = None
    trial_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = field(default_factory=dict)
    
    def __post_init__(self):
        """初始化异常消息 / Initialize exception message"""
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        
        Returns:
            Dict[str, Any]: 错误信息字典 / Error information dictionary
        """
        return {
            "code": self.code.value,
            "message": self.message,
            "category": self.category.value,
            "job_id": self.job_id,
            "trial_id": self.trial_id,
            "details": self.details or {},
        }
    
    def __str__(self) -> str:
        """字符串表示 / String representation"""
        return f"[{self.code.name}] {self.message}"


class ResourceError(TrainingError):
    """
    资源错误 / Resource Error
    
    资源分配或使用相关的错误
    Errors related to resource allocation or usage
    """
    
    def __init__(
        self,
        code: TrainingErrorCode,
        message: str,
        job_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            code=code,
            message=message,
            category=TrainingErrorCategory.RESOURCE,
            job_id=job_id,
            details=details or {},
        )


class ClusterError(TrainingError):
    """
    集群错误 / Cluster Error
    
    Ray集群相关的错误
    Errors related to Ray cluster
    """
    
    def __init__(
        self,
        code: TrainingErrorCode,
        message: str,
        job_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            code=code,
            message=message,
            category=TrainingErrorCategory.CLUSTER,
            job_id=job_id,
            details=details or {},
        )


class CheckpointError(TrainingError):
    """
    检查点错误 / Checkpoint Error
    
    检查点保存或恢复相关的错误
    Errors related to checkpoint save or restore
    """
    
    def __init__(
        self,
        code: TrainingErrorCode,
        message: str,
        job_id: Optional[str] = None,
        trial_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            code=code,
            message=message,
            category=TrainingErrorCategory.CHECKPOINT,
            job_id=job_id,
            trial_id=trial_id,
            details=details or {},
        )


class MLflowIntegrationError(TrainingError):
    """
    MLflow集成错误 / MLflow Integration Error
    
    MLflow集成相关的错误
    Errors related to MLflow integration
    """
    
    def __init__(
        self,
        code: TrainingErrorCode,
        message: str,
        job_id: Optional[str] = None,
        trial_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            code=code,
            message=message,
            category=TrainingErrorCategory.MLFLOW,
            job_id=job_id,
            trial_id=trial_id,
            details=details or {},
        )


class ValidationError(TrainingError):
    """
    验证错误 / Validation Error
    
    配置或参数验证相关的错误
    Errors related to configuration or parameter validation
    """
    
    def __init__(
        self,
        code: TrainingErrorCode,
        message: str,
        job_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            code=code,
            message=message,
            category=TrainingErrorCategory.VALIDATION,
            job_id=job_id,
            details=details or {},
        )


# =============================================================================
# 便捷异常创建函数 / Convenience Exception Factory Functions
# =============================================================================

def insufficient_resources(
    resource_type: str,
    required: float,
    available: float,
    job_id: Optional[str] = None,
) -> ResourceError:
    """
    创建资源不足异常 / Create insufficient resources exception
    
    Args:
        resource_type: 资源类型 / Resource type
        required: 需要的数量 / Required amount
        available: 可用的数量 / Available amount
        job_id: 作业ID / Job ID
        
    Returns:
        ResourceError: 资源错误异常 / Resource error exception
    """
    code_map = {
        "cpu": TrainingErrorCode.INSUFFICIENT_CPU,
        "gpu": TrainingErrorCode.INSUFFICIENT_GPU,
        "memory": TrainingErrorCode.INSUFFICIENT_MEMORY,
    }
    code = code_map.get(resource_type.lower(), TrainingErrorCode.RESOURCE_ALLOCATION_FAILED)
    
    return ResourceError(
        code=code,
        message=f"Insufficient {resource_type}: required {required}, available {available}",
        job_id=job_id,
        details={
            "resource_type": resource_type,
            "required": required,
            "available": available,
        },
    )


def job_not_found(job_id: str) -> TrainingError:
    """
    创建作业未找到异常 / Create job not found exception
    
    Args:
        job_id: 作业ID / Job ID
        
    Returns:
        TrainingError: 训练错误异常 / Training error exception
    """
    return TrainingError(
        code=TrainingErrorCode.JOB_NOT_FOUND,
        message=f"Job not found: {job_id}",
        category=TrainingErrorCategory.TRAINING,
        job_id=job_id,
    )


def checkpoint_not_found(checkpoint_id: str, job_id: Optional[str] = None) -> CheckpointError:
    """
    创建检查点未找到异常 / Create checkpoint not found exception
    
    Args:
        checkpoint_id: 检查点ID / Checkpoint ID
        job_id: 作业ID / Job ID
        
    Returns:
        CheckpointError: 检查点错误异常 / Checkpoint error exception
    """
    return CheckpointError(
        code=TrainingErrorCode.CHECKPOINT_NOT_FOUND,
        message=f"Checkpoint not found: {checkpoint_id}",
        job_id=job_id,
        details={"checkpoint_id": checkpoint_id},
    )


def invalid_search_space(errors: list) -> ValidationError:
    """
    创建无效搜索空间异常 / Create invalid search space exception
    
    Args:
        errors: 验证错误列表 / List of validation errors
        
    Returns:
        ValidationError: 验证错误异常 / Validation error exception
    """
    return ValidationError(
        code=TrainingErrorCode.INVALID_SEARCH_SPACE,
        message=f"Invalid search space: {'; '.join(errors)}",
        details={"validation_errors": errors},
    )
