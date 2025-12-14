"""
异常体系模块 / Exception Hierarchy Module

提供标准化的异常类，用于一致的错误处理
Provides standardized exception classes for consistent error handling
"""
from .base import (
    QuantPlatformError,
    DataError,
    ModelError,
    TradingError,
    RiskError,
    ConfigurationError,
    ValidationError,
)

__all__ = [
    "QuantPlatformError",
    "DataError",
    "ModelError",
    "TradingError",
    "RiskError",
    "ConfigurationError",
    "ValidationError",
]
