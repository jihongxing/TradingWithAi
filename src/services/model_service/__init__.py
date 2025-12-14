"""
模型管理服务模块 / Model Management Service Module

提供模型实验跟踪、注册、推理和优化功能
Provides model experiment tracking, registry, inference and optimization capabilities
"""
from .models import (
    ModelStage,
    QuantizationPrecision,
    ModelMetadata,
    ExperimentRun,
    RegisteredModel,
    ModelVersion,
    ModelPrediction,
    BatchPredictionResult,
    BenchmarkResult,
    QuantizationResult,
    ModelDeployment,
    DeploymentStatus,
    AsyncJobStatus,
    AsyncJob,
)
from .exceptions import (
    ModelServiceError,
    ModelNotFoundError,
    ModelVersionError,
    ModelStageTransitionError,
    ModelValidationError,
    ModelInferenceError,
    ModelOptimizationError,
    ModelSerializationError,
    ModelCacheError,
)
from .interfaces import (
    IExperimentService,
    IModelRegistryService,
    IInferenceService,
    IOptimizationService,
    ISerializationService,
    ICacheService,
)

__all__ = [
    # Enums
    "ModelStage",
    "QuantizationPrecision",
    "DeploymentStatus",
    "AsyncJobStatus",
    # Models
    "ModelMetadata",
    "ExperimentRun",
    "RegisteredModel",
    "ModelVersion",
    "ModelPrediction",
    "BatchPredictionResult",
    "BenchmarkResult",
    "QuantizationResult",
    "ModelDeployment",
    "AsyncJob",
    # Exceptions
    "ModelServiceError",
    "ModelNotFoundError",
    "ModelVersionError",
    "ModelStageTransitionError",
    "ModelValidationError",
    "ModelInferenceError",
    "ModelOptimizationError",
    "ModelSerializationError",
    "ModelCacheError",
    # Interfaces
    "IExperimentService",
    "IModelRegistryService",
    "IInferenceService",
    "IOptimizationService",
    "ISerializationService",
    "ICacheService",
]
