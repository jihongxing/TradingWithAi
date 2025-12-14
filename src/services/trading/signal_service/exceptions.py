"""
信号服务异常定义 / Signal Service Exception Definitions

定义信号服务相关的自定义异常
Defines custom exceptions for signal service
"""

from enum import Enum
from typing import Optional, Dict, Any

from src.core.exceptions.base import QuantPlatformError


class SignalErrorCode(str, Enum):
    """
    信号错误码枚举 / Signal Error Code Enum
    """
    SIGNAL_NOT_FOUND = "SIGNAL_NOT_FOUND"
    SIGNAL_GENERATION_FAILED = "SIGNAL_GENERATION_FAILED"
    SIGNAL_VALIDATION_FAILED = "SIGNAL_VALIDATION_FAILED"
    MODEL_PREDICTION_FAILED = "MODEL_PREDICTION_FAILED"
    MARKET_DATA_UNAVAILABLE = "MARKET_DATA_UNAVAILABLE"
    CIRCUIT_BREAKER_OPEN = "CIRCUIT_BREAKER_OPEN"
    KAFKA_CONNECTION_ERROR = "KAFKA_CONNECTION_ERROR"
    REDIS_PUBLISH_ERROR = "REDIS_PUBLISH_ERROR"
    LOW_CONFIDENCE = "LOW_CONFIDENCE"


class SignalServiceError(QuantPlatformError):
    """
    信号服务基础异常 / Signal Service Base Exception
    """
    def __init__(
        self,
        message: str = "Signal service error / 信号服务错误",
        code: SignalErrorCode = SignalErrorCode.SIGNAL_GENERATION_FAILED,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message)
        self.code = code
        self.details = details or {}


class SignalNotFoundError(SignalServiceError):
    """
    信号未找到异常 / Signal Not Found Exception
    """
    def __init__(self, signal_id: str):
        super().__init__(
            message=f"Signal not found: {signal_id} / 信号未找到: {signal_id}",
            code=SignalErrorCode.SIGNAL_NOT_FOUND,
            details={"signal_id": signal_id}
        )


class SignalGenerationError(SignalServiceError):
    """
    信号生成异常 / Signal Generation Exception
    """
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            code=SignalErrorCode.SIGNAL_GENERATION_FAILED,
            details=details
        )


class ModelPredictionError(SignalServiceError):
    """
    模型预测异常 / Model Prediction Exception
    """
    def __init__(self, model_id: str, message: str):
        super().__init__(
            message=f"Model prediction failed for {model_id}: {message}",
            code=SignalErrorCode.MODEL_PREDICTION_FAILED,
            details={"model_id": model_id}
        )


class CircuitBreakerOpenError(SignalServiceError):
    """
    熔断器打开异常 / Circuit Breaker Open Exception
    """
    def __init__(self, reason: str = "Low confidence threshold"):
        super().__init__(
            message=f"Circuit breaker is open: {reason} / 熔断器已打开: {reason}",
            code=SignalErrorCode.CIRCUIT_BREAKER_OPEN,
            details={"reason": reason}
        )


class LowConfidenceError(SignalServiceError):
    """
    低置信度异常 / Low Confidence Exception
    """
    def __init__(self, confidence: float, threshold: float):
        super().__init__(
            message=f"Confidence {confidence} below threshold {threshold}",
            code=SignalErrorCode.LOW_CONFIDENCE,
            details={"confidence": confidence, "threshold": threshold}
        )
