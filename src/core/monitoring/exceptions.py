"""
监控模块异常 / Monitoring Module Exceptions

定义监控相关的自定义异常类
Defines custom exception classes for monitoring

异常层次 / Exception Hierarchy:
- MonitoringError (基类 / Base)
  - HealthCheckError (健康检查 / Health check)
  - MetricsError (指标 / Metrics)
  - LoggingError (日志 / Logging)
"""

from typing import Optional, Dict, Any

from src.core.exceptions.base import QuantPlatformError


class MonitoringError(QuantPlatformError):
    """
    监控模块基础异常 / Monitoring Module Base Exception
    
    所有监控相关异常的基类
    Base class for all monitoring-related exceptions
    
    Attributes:
        message: 错误消息 / Error message
        error_code: 错误代码 / Error code
        details: 错误详情 / Error details
        
    Example:
        >>> raise MonitoringError(
        ...     message="Monitoring system unavailable",
        ...     details={"component": "prometheus"}
        ... )
    """
    
    def __init__(
        self,
        message: str,
        error_code: str = "MONITORING_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        """
        初始化异常 / Initialize exception
        
        Args:
            message: 错误消息 / Error message
            error_code: 错误代码 / Error code
            details: 错误详情字典 / Error details dictionary
        """
        super().__init__(message, error_code, details)


class HealthCheckError(MonitoringError):
    """
    健康检查异常 / Health Check Exception
    
    用途: 健康检查失败、依赖不可用等
    Purpose: Health check failures, dependency unavailable
    
    Example:
        >>> raise HealthCheckError(
        ...     message="Database health check failed",
        ...     details={"dependency": "postgres", "timeout": 5.0}
        ... )
    """
    
    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, "HEALTH_CHECK_ERROR", details)


class MetricsError(MonitoringError):
    """
    指标异常 / Metrics Exception
    
    用途: 指标注册失败、指标名称无效、标签基数过高等
    Purpose: Metric registration failure, invalid metric name, high label cardinality
    
    Example:
        >>> raise MetricsError(
        ...     message="Invalid metric name",
        ...     details={"name": "invalid-name", "reason": "contains hyphen"}
        ... )
    """
    
    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, "METRICS_ERROR", details)


class LoggingError(MonitoringError):
    """
    日志异常 / Logging Exception
    
    用途: 日志配置错误、日志写入失败等
    Purpose: Logging configuration error, log write failure
    
    Example:
        >>> raise LoggingError(
        ...     message="Failed to write log",
        ...     details={"destination": "file", "path": "/var/log/app.log"}
        ... )
    """
    
    def __init__(
        self,
        message: str,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, "LOGGING_ERROR", details)
