"""
异常体系 / Exception Hierarchy

提供标准化的异常类，用于一致的错误处理
Provides standardized exception classes for consistent error handling
"""
from typing import Optional, Dict, Any


class QuantPlatformError(Exception):
    """
    平台基础异常 / Platform Base Exception
    
    所有自定义异常的基类
    Base class for all custom exceptions
    
    Attributes:
        message: 错误消息 / Error message
        error_code: 错误代码 / Error code
        details: 错误详情 / Error details
        
    Example:
        >>> raise QuantPlatformError(
        ...     message="Something went wrong",
        ...     error_code="UNKNOWN_ERROR",
        ...     details={"context": "additional info"}
        ... )
    """
    
    def __init__(
        self,
        message: str,
        error_code: str = "UNKNOWN_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        """
        初始化异常 / Initialize exception
        
        Args:
            message: 错误消息 / Error message
            error_code: 错误代码 / Error code
            details: 错误详情字典 / Error details dictionary
        """
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典用于日志/API响应 / Convert to dict for logging/API response
        
        Returns:
            Dict[str, Any]: 包含错误信息的字典 / Dictionary containing error info
        """
        return {
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details
        }


class DataError(QuantPlatformError):
    """
    数据相关错误 / Data-related errors
    
    用途: 数据获取、处理、验证等相关错误
    Purpose: Errors related to data fetching, processing, validation
    
    Example:
        >>> raise DataError("Failed to fetch market data", details={"symbol": "AAPL"})
    """
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "DATA_ERROR", details)


class ModelError(QuantPlatformError):
    """
    模型相关错误 / Model-related errors
    
    用途: 模型训练、预测、加载等相关错误
    Purpose: Errors related to model training, prediction, loading
    
    Example:
        >>> raise ModelError("Model prediction failed", details={"model_id": "lstm_v1"})
    """
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "MODEL_ERROR", details)


class TradingError(QuantPlatformError):
    """
    交易相关错误 / Trading-related errors
    
    用途: 订单提交、执行、取消等相关错误
    Purpose: Errors related to order submission, execution, cancellation
    
    Example:
        >>> raise TradingError("Order rejected", details={"order_id": "xxx", "reason": "insufficient funds"})
    """
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "TRADING_ERROR", details)


class RiskError(QuantPlatformError):
    """
    风控相关错误 / Risk-related errors
    
    用途: 风险检查、限制触发等相关错误
    Purpose: Errors related to risk checks, limit triggers
    
    Example:
        >>> raise RiskError("Position limit exceeded", details={"current": 100, "limit": 50})
    """
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "RISK_ERROR", details)


class ConfigurationError(QuantPlatformError):
    """
    配置相关错误 / Configuration-related errors
    
    用途: 配置加载、验证、缺失等相关错误
    Purpose: Errors related to configuration loading, validation, missing
    
    Example:
        >>> raise ConfigurationError("Missing required config", details={"key": "DB_HOST"})
    """
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "CONFIG_ERROR", details)


class ValidationError(QuantPlatformError):
    """
    验证相关错误 / Validation-related errors
    
    用途: 数据验证、参数验证等相关错误
    Purpose: Errors related to data validation, parameter validation
    
    Example:
        >>> raise ValidationError("Invalid parameter", details={"field": "quantity", "value": -1})
    """
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "VALIDATION_ERROR", details)
