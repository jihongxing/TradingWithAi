"""
轻量化模型工具链异常 / Lightweight Model Toolchain Exceptions

提供模型优化、导出、推理相关的异常类
Provides exception classes for model optimization, export, and inference
"""
from enum import Enum
from typing import Optional, Dict, Any, List

from src.core.exceptions import ModelError


class ErrorCategory(str, Enum):
    """
    错误类别枚举 / Error Category Enum
    
    定义错误的分类
    Defines error categories
    """
    OPTIMIZATION = "optimization"   # 优化错误 / Optimization error
    EXPORT = "export"               # 导出错误 / Export error
    INFERENCE = "inference"         # 推理错误 / Inference error
    CACHE = "cache"                 # 缓存错误 / Cache error
    DRIFT = "drift"                 # 漂移错误 / Drift error
    BENCHMARK = "benchmark"         # 基准测试错误 / Benchmark error
    SERIALIZATION = "serialization" # 序列化错误 / Serialization error
    VALIDATION = "validation"       # 验证错误 / Validation error
    SYSTEM = "system"               # 系统错误 / System error


class ErrorCode(str, Enum):
    """
    错误代码枚举 / Error Code Enum
    
    定义具体的错误代码
    Defines specific error codes
    """
    # 优化相关 / Optimization related
    OPT_MODEL_LOAD_FAILED = "OPT_001"
    OPT_DISTILLATION_FAILED = "OPT_002"
    OPT_PRUNING_FAILED = "OPT_003"
    OPT_QUANTIZATION_FAILED = "OPT_004"
    OPT_ACCURACY_EXCEEDED = "OPT_005"
    OPT_REGISTRATION_FAILED = "OPT_006"
    
    # 导出相关 / Export related
    EXP_ONNX_FAILED = "EXP_001"
    EXP_TENSORRT_FAILED = "EXP_002"
    EXP_TORCHSCRIPT_FAILED = "EXP_003"
    EXP_VALIDATION_FAILED = "EXP_004"
    EXP_FORMAT_UNSUPPORTED = "EXP_005"
    
    # 推理相关 / Inference related
    INF_MODEL_NOT_LOADED = "INF_001"
    INF_PREDICTION_FAILED = "INF_002"
    INF_TIMEOUT = "INF_003"
    INF_BATCH_PARTIAL_FAILURE = "INF_004"
    INF_INPUT_INVALID = "INF_005"
    
    # 缓存相关 / Cache related
    CACHE_CONNECTION_FAILED = "CACHE_001"
    CACHE_SET_FAILED = "CACHE_002"
    CACHE_GET_FAILED = "CACHE_003"
    CACHE_INVALIDATE_FAILED = "CACHE_004"
    
    # 漂移相关 / Drift related
    DRIFT_DETECTION_FAILED = "DRIFT_001"
    DRIFT_ALERT_FAILED = "DRIFT_002"
    DRIFT_THRESHOLD_EXCEEDED = "DRIFT_003"
    
    # 序列化相关 / Serialization related
    SER_ENCODE_FAILED = "SER_001"
    SER_DECODE_FAILED = "SER_002"
    SER_CHECKSUM_MISMATCH = "SER_003"
    SER_VERSION_MISMATCH = "SER_004"
    SER_MAGIC_INVALID = "SER_005"
    
    # 系统相关 / System related
    SYS_CIRCUIT_BREAKER_OPEN = "SYS_001"
    SYS_RESOURCE_EXHAUSTED = "SYS_002"
    SYS_DEPENDENCY_UNAVAILABLE = "SYS_003"


class ToolchainError(ModelError):
    """
    工具链基础异常 / Toolchain Base Exception
    
    所有工具链异常的基类
    Base class for all toolchain exceptions
    
    Attributes:
        message: 错误消息 / Error message
        category: 错误类别 / Error category
        code: 错误代码 / Error code
        details: 错误详情 / Error details
        recoverable: 是否可恢复 / Whether recoverable
    """
    
    def __init__(
        self,
        message: str,
        category: ErrorCategory = ErrorCategory.SYSTEM,
        code: ErrorCode = ErrorCode.SYS_DEPENDENCY_UNAVAILABLE,
        details: Optional[Dict[str, Any]] = None,
        recoverable: bool = False
    ):
        """
        初始化异常 / Initialize exception
        
        Args:
            message: 错误消息 / Error message
            category: 错误类别 / Error category
            code: 错误代码 / Error code
            details: 错误详情 / Error details
            recoverable: 是否可恢复 / Whether recoverable
        """
        self.category = category
        self.code = code
        self.recoverable = recoverable
        error_details = details or {}
        error_details["category"] = category.value
        error_details["code"] = code.value
        error_details["recoverable"] = recoverable
        super().__init__(message, error_details)



class OptimizationError(ToolchainError):
    """
    优化异常 / Optimization Exception
    
    当模型优化失败时抛出
    Raised when model optimization fails
    """
    
    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.OPT_MODEL_LOAD_FAILED,
        model_id: Optional[str] = None,
        optimization_type: Optional[str] = None,
        accuracy_degradation: Optional[float] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if model_id:
            error_details["model_id"] = model_id
        if optimization_type:
            error_details["optimization_type"] = optimization_type
        if accuracy_degradation is not None:
            error_details["accuracy_degradation"] = accuracy_degradation
        super().__init__(
            message=message,
            category=ErrorCategory.OPTIMIZATION,
            code=code,
            details=error_details,
            recoverable=code != ErrorCode.OPT_ACCURACY_EXCEEDED
        )


class ExportError(ToolchainError):
    """
    导出异常 / Export Exception
    
    当模型导出失败时抛出
    Raised when model export fails
    """
    
    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.EXP_ONNX_FAILED,
        export_format: Optional[str] = None,
        output_path: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if export_format:
            error_details["export_format"] = export_format
        if output_path:
            error_details["output_path"] = output_path
        super().__init__(
            message=message,
            category=ErrorCategory.EXPORT,
            code=code,
            details=error_details,
            recoverable=True
        )


class InferenceError(ToolchainError):
    """
    推理异常 / Inference Exception
    
    当模型推理失败时抛出
    Raised when model inference fails
    """
    
    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.INF_PREDICTION_FAILED,
        model_id: Optional[str] = None,
        latency_ms: Optional[float] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if model_id:
            error_details["model_id"] = model_id
        if latency_ms is not None:
            error_details["latency_ms"] = latency_ms
        super().__init__(
            message=message,
            category=ErrorCategory.INFERENCE,
            code=code,
            details=error_details,
            recoverable=code == ErrorCode.INF_TIMEOUT
        )



class CacheError(ToolchainError):
    """
    缓存异常 / Cache Exception
    
    当缓存操作失败时抛出
    Raised when cache operation fails
    """
    
    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.CACHE_CONNECTION_FAILED,
        cache_key: Optional[str] = None,
        operation: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if cache_key:
            error_details["cache_key"] = cache_key
        if operation:
            error_details["operation"] = operation
        super().__init__(
            message=message,
            category=ErrorCategory.CACHE,
            code=code,
            details=error_details,
            recoverable=True
        )


class DriftError(ToolchainError):
    """
    漂移异常 / Drift Exception
    
    当漂移检测失败时抛出
    Raised when drift detection fails
    """
    
    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.DRIFT_DETECTION_FAILED,
        model_id: Optional[str] = None,
        drift_metrics: Optional[Dict[str, float]] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if model_id:
            error_details["model_id"] = model_id
        if drift_metrics:
            error_details["drift_metrics"] = drift_metrics
        super().__init__(
            message=message,
            category=ErrorCategory.DRIFT,
            code=code,
            details=error_details,
            recoverable=code != ErrorCode.DRIFT_THRESHOLD_EXCEEDED
        )


class SerializationError(ToolchainError):
    """
    序列化异常 / Serialization Exception
    
    当序列化/反序列化失败时抛出
    Raised when serialization/deserialization fails
    """
    
    def __init__(
        self,
        message: str,
        code: ErrorCode = ErrorCode.SER_ENCODE_FAILED,
        data_type: Optional[str] = None,
        expected_checksum: Optional[str] = None,
        actual_checksum: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if data_type:
            error_details["data_type"] = data_type
        if expected_checksum:
            error_details["expected_checksum"] = expected_checksum
        if actual_checksum:
            error_details["actual_checksum"] = actual_checksum
        super().__init__(
            message=message,
            category=ErrorCategory.SERIALIZATION,
            code=code,
            details=error_details,
            recoverable=False
        )


class CircuitBreakerOpenError(ToolchainError):
    """
    熔断器打开异常 / Circuit Breaker Open Exception
    
    当熔断器打开时抛出
    Raised when circuit breaker is open
    """
    
    def __init__(
        self,
        message: str = "Circuit breaker is open / 熔断器已打开",
        service_name: Optional[str] = None,
        retry_after_seconds: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        error_details = details or {}
        if service_name:
            error_details["service_name"] = service_name
        if retry_after_seconds is not None:
            error_details["retry_after_seconds"] = retry_after_seconds
        super().__init__(
            message=message,
            category=ErrorCategory.SYSTEM,
            code=ErrorCode.SYS_CIRCUIT_BREAKER_OPEN,
            details=error_details,
            recoverable=True
        )
