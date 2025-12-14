"""
监控模块 / Monitoring Module

提供健康检查、指标收集、结构化日志等监控功能
Provides health check, metrics collection, structured logging capabilities

主要组件 / Main Components:
- HealthChecker: 健康检查器 / Health checker
- MetricsRegistry: 指标注册表 / Metrics registry
- StructuredLogger: 结构化日志 / Structured logger
- BusinessMetrics: 业务指标 / Business metrics
"""

from src.core.monitoring.exceptions import (
    MonitoringError,
    HealthCheckError,
    MetricsError,
    LoggingError,
)
from src.core.monitoring.interfaces import (
    HealthCheckerInterface,
    MetricsCollectorInterface,
    LoggerInterface,
    HealthStatus,
    DependencyInfo,
)
from src.core.monitoring.health import (
    HealthChecker,
    PostgresHealthChecker,
    RedisHealthChecker,
    HealthAggregator,
)
from src.core.monitoring.metrics import (
    MetricsRegistry,
    Counter,
    Gauge,
    Histogram,
    Summary,
    validate_metric_name,
    validate_label_name,
)
from src.core.monitoring.logging import (
    StructuredLogger,
    configure_logging,
    get_logger,
)
from src.core.monitoring.business_metrics import (
    DataPipelineMetrics,
    ModelServiceMetrics,
    BacktestMetrics,
    AuthMetrics,
    get_data_pipeline_metrics,
    get_model_service_metrics,
    get_backtest_metrics,
    get_auth_metrics,
)

__all__ = [
    # Exceptions
    "MonitoringError",
    "HealthCheckError",
    "MetricsError",
    "LoggingError",
    # Interfaces
    "HealthCheckerInterface",
    "MetricsCollectorInterface",
    "LoggerInterface",
    "HealthStatus",
    "DependencyInfo",
    # Health Check
    "HealthChecker",
    "PostgresHealthChecker",
    "RedisHealthChecker",
    "HealthAggregator",
    # Metrics
    "MetricsRegistry",
    "Counter",
    "Gauge",
    "Histogram",
    "Summary",
    "validate_metric_name",
    "validate_label_name",
    # Logging
    "StructuredLogger",
    "configure_logging",
    "get_logger",
    # Business Metrics
    "DataPipelineMetrics",
    "ModelServiceMetrics",
    "BacktestMetrics",
    "AuthMetrics",
    "get_data_pipeline_metrics",
    "get_model_service_metrics",
    "get_backtest_metrics",
    "get_auth_metrics",
]
