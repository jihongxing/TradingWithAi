"""
监控模块接口 / Monitoring Module Interfaces

定义监控组件的抽象接口
Defines abstract interfaces for monitoring components

接口列表 / Interface List:
- HealthCheckerInterface: 健康检查器接口 / Health checker interface
- MetricsCollectorInterface: 指标收集器接口 / Metrics collector interface
- LoggerInterface: 日志器接口 / Logger interface
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional


class HealthStatus(str, Enum):
    """
    健康状态枚举 / Health Status Enum
    
    定义服务或依赖的健康状态
    Defines health status of service or dependency
    """
    HEALTHY = "healthy"      # 健康 / Healthy
    DEGRADED = "degraded"    # 降级 / Degraded
    UNHEALTHY = "unhealthy"  # 不健康 / Unhealthy


class DependencyInfo:
    """
    依赖信息 / Dependency Information
    
    存储单个依赖的健康检查结果
    Stores health check result for a single dependency
    
    Attributes:
        name: 依赖名称 / Dependency name
        status: 健康状态 / Health status
        latency_ms: 检查延迟(毫秒) / Check latency in milliseconds
        message: 状态消息 / Status message
        details: 额外详情 / Additional details
        last_check: 最后检查时间 / Last check time
        consecutive_failures: 连续失败次数 / Consecutive failure count
    """
    
    def __init__(
        self,
        name: str,
        status: HealthStatus,
        latency_ms: float = 0.0,
        message: str = "",
        details: Optional[Dict[str, Any]] = None,
        last_check: Optional[datetime] = None,
        consecutive_failures: int = 0
    ):
        self.name = name
        self.status = status
        self.latency_ms = latency_ms
        self.message = message
        self.details = details or {}
        self.last_check = last_check or datetime.now(timezone.utc)
        self.consecutive_failures = consecutive_failures
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        
        Returns:
            Dict[str, Any]: 依赖信息字典 / Dependency info dictionary
        """
        return {
            "name": self.name,
            "status": self.status.value,
            "latency_ms": self.latency_ms,
            "message": self.message,
            "details": self.details,
            "last_check": self.last_check.isoformat() if self.last_check else None,
            "consecutive_failures": self.consecutive_failures
        }


class HealthCheckerInterface(ABC):
    """
    健康检查器接口 / Health Checker Interface
    
    定义健康检查器必须实现的方法
    Defines methods that health checkers must implement
    
    使用示例 / Usage Example:
        class PostgresHealthChecker(HealthCheckerInterface):
            async def check(self) -> DependencyInfo:
                # 实现数据库健康检查 / Implement database health check
                pass
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """
        获取检查器名称 / Get checker name
        
        Returns:
            str: 检查器名称 / Checker name
        """
        pass
    
    @abstractmethod
    async def check(self) -> DependencyInfo:
        """
        执行健康检查 / Execute health check
        
        Returns:
            DependencyInfo: 依赖健康信息 / Dependency health info
        """
        pass
    
    @abstractmethod
    async def is_healthy(self) -> bool:
        """
        快速健康检查 / Quick health check
        
        Returns:
            bool: 是否健康 / Whether healthy
        """
        pass


class MetricsCollectorInterface(ABC):
    """
    指标收集器接口 / Metrics Collector Interface
    
    定义指标收集器必须实现的方法
    Defines methods that metrics collectors must implement
    
    使用示例 / Usage Example:
        class PrometheusCollector(MetricsCollectorInterface):
            def counter(self, name: str, ...) -> Counter:
                # 创建计数器 / Create counter
                pass
    """
    
    @abstractmethod
    def counter(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ) -> Any:
        """
        创建计数器 / Create counter
        
        Args:
            name: 指标名称 / Metric name
            description: 指标描述 / Metric description
            labels: 标签列表 / Label list
        
        Returns:
            Counter: 计数器对象 / Counter object
        """
        pass
    
    @abstractmethod
    def gauge(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ) -> Any:
        """
        创建仪表盘 / Create gauge
        
        Args:
            name: 指标名称 / Metric name
            description: 指标描述 / Metric description
            labels: 标签列表 / Label list
        
        Returns:
            Gauge: 仪表盘对象 / Gauge object
        """
        pass
    
    @abstractmethod
    def histogram(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        buckets: Optional[List[float]] = None
    ) -> Any:
        """
        创建直方图 / Create histogram
        
        Args:
            name: 指标名称 / Metric name
            description: 指标描述 / Metric description
            labels: 标签列表 / Label list
            buckets: 桶边界 / Bucket boundaries
        
        Returns:
            Histogram: 直方图对象 / Histogram object
        """
        pass
    
    @abstractmethod
    def summary(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ) -> Any:
        """
        创建摘要 / Create summary
        
        Args:
            name: 指标名称 / Metric name
            description: 指标描述 / Metric description
            labels: 标签列表 / Label list
        
        Returns:
            Summary: 摘要对象 / Summary object
        """
        pass


class LoggerInterface(ABC):
    """
    日志器接口 / Logger Interface
    
    定义结构化日志器必须实现的方法
    Defines methods that structured loggers must implement
    
    使用示例 / Usage Example:
        class StructuredLogger(LoggerInterface):
            def info(self, message: str, **kwargs):
                # 记录信息日志 / Log info message
                pass
    """
    
    @abstractmethod
    def debug(self, message: str, **kwargs: Any) -> None:
        """
        记录调试日志 / Log debug message
        
        Args:
            message: 日志消息 / Log message
            **kwargs: 额外字段 / Additional fields
        """
        pass
    
    @abstractmethod
    def info(self, message: str, **kwargs: Any) -> None:
        """
        记录信息日志 / Log info message
        
        Args:
            message: 日志消息 / Log message
            **kwargs: 额外字段 / Additional fields
        """
        pass
    
    @abstractmethod
    def warning(self, message: str, **kwargs: Any) -> None:
        """
        记录警告日志 / Log warning message
        
        Args:
            message: 日志消息 / Log message
            **kwargs: 额外字段 / Additional fields
        """
        pass
    
    @abstractmethod
    def error(self, message: str, **kwargs: Any) -> None:
        """
        记录错误日志 / Log error message
        
        Args:
            message: 日志消息 / Log message
            **kwargs: 额外字段 / Additional fields
        """
        pass
    
    @abstractmethod
    def bind(self, **kwargs: Any) -> "LoggerInterface":
        """
        绑定上下文字段 / Bind context fields
        
        Args:
            **kwargs: 上下文字段 / Context fields
        
        Returns:
            LoggerInterface: 绑定后的日志器 / Logger with bound context
        """
        pass
