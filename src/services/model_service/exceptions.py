"""
模型服务异常 / Model Service Exceptions

提供模型管理相关的异常类
Provides exception classes for model management
"""
from typing import Optional, Dict, Any, List
from src.core.exceptions import ModelError


class ModelServiceError(ModelError):
    """
    模型服务基础异常 / Model Service Base Exception
    
    所有模型服务异常的基类
    Base class for all model service exceptions
    """
    
    def __init__(
        self,
        message: str,
        model_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        初始化异常 / Initialize exception
        
        Args:
            message: 错误消息 / Error message
            model_id: 模型ID / Model ID
            details: 错误详情 / Error details
        """
        self.model_id = model_id
        error_details = details or {}
        if model_id:
            error_details["model_id"] = model_id
        super().__init__(message, error_details)
        self.error_code = "MODEL_SERVICE_ERROR"


class ModelNotFoundError(ModelServiceError):
    """
    模型未找到异常 / Model Not Found Exception
    
    当请求的模型不存在时抛出
    Raised when requested model does not exist
    """
    
    def __init__(
        self,
        message: str,
        model_id: Optional[str] = None,
        model_name: Optional[str] = None,
        version: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.model_name = model_name
        self.version = version
        error_details = details or {}
        if model_name:
            error_details["model_name"] = model_name
        if version:
            error_details["version"] = version
        super().__init__(message, model_id, error_details)
        self.error_code = "MODEL_NOT_FOUND"


class ModelVersionError(ModelServiceError):
    """
    模型版本异常 / Model Version Exception
    
    当模型版本操作失败时抛出
    Raised when model version operation fails
    """
    
    def __init__(
        self,
        message: str,
        model_id: Optional[str] = None,
        version: Optional[str] = None,
        existing_versions: Optional[List[str]] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.version = version
        self.existing_versions = existing_versions or []
        error_details = details or {}
        if version:
            error_details["version"] = version
        if existing_versions:
            error_details["existing_versions"] = existing_versions
        super().__init__(message, model_id, error_details)
        self.error_code = "MODEL_VERSION_ERROR"


class ModelStageTransitionError(ModelServiceError):
    """
    模型阶段转换异常 / Model Stage Transition Exception
    
    当模型阶段转换无效时抛出
    Raised when model stage transition is invalid
    """
    
    def __init__(
        self,
        message: str,
        model_id: Optional[str] = None,
        current_stage: Optional[str] = None,
        target_stage: Optional[str] = None,
        allowed_transitions: Optional[List[str]] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.current_stage = current_stage
        self.target_stage = target_stage
        self.allowed_transitions = allowed_transitions or []
        error_details = details or {}
        if current_stage:
            error_details["current_stage"] = current_stage
        if target_stage:
            error_details["target_stage"] = target_stage
        if allowed_transitions:
            error_details["allowed_transitions"] = allowed_transitions
        super().__init__(message, model_id, error_details)
        self.error_code = "MODEL_STAGE_TRANSITION_ERROR"


class ModelValidationError(ModelServiceError):
    """
    模型验证异常 / Model Validation Exception
    
    当模型验证失败时抛出
    Raised when model validation fails
    """
    
    def __init__(
        self,
        message: str,
        model_id: Optional[str] = None,
        field: Optional[str] = None,
        value: Any = None,
        expected: Optional[str] = None,
        validation_errors: Optional[List[Dict[str, Any]]] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.field = field
        self.value = value
        self.expected = expected
        self.validation_errors = validation_errors or []
        error_details = details or {}
        if field:
            error_details["field"] = field
        if value is not None:
            error_details["value"] = str(value)
        if expected:
            error_details["expected"] = expected
        if validation_errors:
            error_details["validation_errors"] = validation_errors
        super().__init__(message, model_id, error_details)
        self.error_code = "MODEL_VALIDATION_ERROR"


class ModelInferenceError(ModelServiceError):
    """
    模型推理异常 / Model Inference Exception
    
    当模型推理失败时抛出
    Raised when model inference fails
    """
    
    def __init__(
        self,
        message: str,
        model_id: Optional[str] = None,
        input_shape: Optional[tuple] = None,
        expected_shape: Optional[tuple] = None,
        latency_ms: Optional[float] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.input_shape = input_shape
        self.expected_shape = expected_shape
        self.latency_ms = latency_ms
        error_details = details or {}
        if input_shape:
            error_details["input_shape"] = str(input_shape)
        if expected_shape:
            error_details["expected_shape"] = str(expected_shape)
        if latency_ms is not None:
            error_details["latency_ms"] = latency_ms
        super().__init__(message, model_id, error_details)
        self.error_code = "MODEL_INFERENCE_ERROR"


class ModelOptimizationError(ModelServiceError):
    """
    模型优化异常 / Model Optimization Exception
    
    当模型优化失败时抛出
    Raised when model optimization fails
    """
    
    def __init__(
        self,
        message: str,
        model_id: Optional[str] = None,
        optimization_type: Optional[str] = None,
        accuracy_degradation: Optional[float] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.optimization_type = optimization_type
        self.accuracy_degradation = accuracy_degradation
        error_details = details or {}
        if optimization_type:
            error_details["optimization_type"] = optimization_type
        if accuracy_degradation is not None:
            error_details["accuracy_degradation"] = accuracy_degradation
        super().__init__(message, model_id, error_details)
        self.error_code = "MODEL_OPTIMIZATION_ERROR"


class ModelSerializationError(ModelServiceError):
    """
    模型序列化异常 / Model Serialization Exception
    
    当模型序列化/反序列化失败时抛出
    Raised when model serialization/deserialization fails
    """
    
    def __init__(
        self,
        message: str,
        model_id: Optional[str] = None,
        data_type: Optional[str] = None,
        schema_errors: Optional[List[str]] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.data_type = data_type
        self.schema_errors = schema_errors or []
        error_details = details or {}
        if data_type:
            error_details["data_type"] = data_type
        if schema_errors:
            error_details["schema_errors"] = schema_errors
        super().__init__(message, model_id, error_details)
        self.error_code = "MODEL_SERIALIZATION_ERROR"


class ModelCacheError(ModelServiceError):
    """
    模型缓存异常 / Model Cache Exception
    
    当模型缓存操作失败时抛出
    Raised when model cache operation fails
    """
    
    def __init__(
        self,
        message: str,
        model_id: Optional[str] = None,
        cache_key: Optional[str] = None,
        operation: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.cache_key = cache_key
        self.operation = operation
        error_details = details or {}
        if cache_key:
            error_details["cache_key"] = cache_key
        if operation:
            error_details["operation"] = operation
        super().__init__(message, model_id, error_details)
        self.error_code = "MODEL_CACHE_ERROR"
