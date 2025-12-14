"""
指标模块 / Metrics Module

提供Prometheus指标注册和管理功能
Provides Prometheus metrics registration and management

主要组件 / Main Components:
- MetricsRegistry: 指标注册表 / Metrics registry
- Counter, Gauge, Histogram, Summary: 指标类型包装器 / Metric type wrappers
"""

import re
from typing import Any, Dict, List, Optional, Tuple

from src.core.monitoring.exceptions import MetricsError
from src.core.monitoring.interfaces import MetricsCollectorInterface

# 尝试导入prometheus_client / Try to import prometheus_client
try:
    from prometheus_client import (
        Counter as PromCounter,
        Gauge as PromGauge,
        Histogram as PromHistogram,
        Summary as PromSummary,
        REGISTRY,
        CollectorRegistry,
    )
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False


# 指标命名规则 / Metric naming rules
# 必须匹配: [a-zA-Z_:][a-zA-Z0-9_:]*
METRIC_NAME_PATTERN = re.compile(r'^[a-zA-Z_:][a-zA-Z0-9_:]*$')

# 标签命名规则 / Label naming rules
# 必须匹配: [a-zA-Z_][a-zA-Z0-9_]*
LABEL_NAME_PATTERN = re.compile(r'^[a-zA-Z_][a-zA-Z0-9_]*$')

# 默认标签基数限制 / Default label cardinality limit
DEFAULT_MAX_LABEL_CARDINALITY = 100


def validate_metric_name(name: str) -> bool:
    """
    验证指标名称 / Validate metric name
    
    Args:
        name: 指标名称 / Metric name
    
    Returns:
        bool: 是否有效 / Whether valid
    """
    return bool(METRIC_NAME_PATTERN.match(name))


def validate_label_name(name: str) -> bool:
    """
    验证标签名称 / Validate label name
    
    Args:
        name: 标签名称 / Label name
    
    Returns:
        bool: 是否有效 / Whether valid
    """
    return bool(LABEL_NAME_PATTERN.match(name))


class MetricWrapper:
    """
    指标包装器基类 / Metric Wrapper Base Class
    
    提供标签基数控制和通用功能
    Provides label cardinality control and common functionality
    """
    
    def __init__(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        max_cardinality: int = DEFAULT_MAX_LABEL_CARDINALITY
    ):
        """
        初始化指标包装器 / Initialize metric wrapper
        
        Args:
            name: 指标名称 / Metric name
            description: 指标描述 / Metric description
            labels: 标签列表 / Label list
            max_cardinality: 最大标签基数 / Maximum label cardinality
        """
        self._name = name
        self._description = description
        self._labels = labels or []
        self._max_cardinality = max_cardinality
        self._label_values_seen: Dict[Tuple[str, ...], int] = {}
        self._metric: Any = None
    
    @property
    def name(self) -> str:
        """获取指标名称 / Get metric name"""
        return self._name
    
    @property
    def description(self) -> str:
        """获取指标描述 / Get metric description"""
        return self._description
    
    @property
    def labels(self) -> List[str]:
        """获取标签列表 / Get label list"""
        return self._labels.copy()
    
    def _check_cardinality(self, label_values: Tuple[str, ...]) -> None:
        """
        检查标签基数 / Check label cardinality
        
        Args:
            label_values: 标签值元组 / Label values tuple
        
        Raises:
            MetricsError: 超过基数限制 / Cardinality limit exceeded
        """
        if label_values not in self._label_values_seen:
            if len(self._label_values_seen) >= self._max_cardinality:
                raise MetricsError(
                    message=f"Label cardinality limit exceeded for metric {self._name}",
                    details={
                        "metric": self._name,
                        "max_cardinality": self._max_cardinality,
                        "current_cardinality": len(self._label_values_seen)
                    }
                )
            self._label_values_seen[label_values] = 1
        else:
            self._label_values_seen[label_values] += 1


class Counter(MetricWrapper):
    """
    计数器指标 / Counter Metric
    
    只能递增的指标，用于计数请求、错误等
    Monotonically increasing metric for counting requests, errors, etc.
    
    使用示例 / Usage Example:
        counter = Counter("http_requests_total", "Total HTTP requests", ["method", "status"])
        counter.inc(method="GET", status="200")
    """
    
    def __init__(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        max_cardinality: int = DEFAULT_MAX_LABEL_CARDINALITY,
        registry: Optional[Any] = None
    ):
        super().__init__(name, description, labels, max_cardinality)
        
        if PROMETHEUS_AVAILABLE:
            self._metric = PromCounter(
                name,
                description,
                labels or [],
                registry=registry
            )
    
    def inc(self, amount: float = 1.0, **label_values: str) -> None:
        """
        递增计数器 / Increment counter
        
        Args:
            amount: 递增量 / Increment amount
            **label_values: 标签值 / Label values
        """
        if not PROMETHEUS_AVAILABLE:
            return
        
        if self._labels:
            values = tuple(label_values.get(l, "") for l in self._labels)
            self._check_cardinality(values)
            self._metric.labels(**label_values).inc(amount)
        else:
            self._metric.inc(amount)
    
    def labels(self, **label_values: str) -> "Counter":
        """
        获取带标签的计数器 / Get counter with labels
        
        Args:
            **label_values: 标签值 / Label values
        
        Returns:
            Counter: 带标签的计数器 / Counter with labels
        """
        if PROMETHEUS_AVAILABLE and self._labels:
            values = tuple(label_values.get(l, "") for l in self._labels)
            self._check_cardinality(values)
        return self


class Gauge(MetricWrapper):
    """
    仪表盘指标 / Gauge Metric
    
    可增可减的指标，用于测量当前值
    Metric that can go up and down, for measuring current values
    
    使用示例 / Usage Example:
        gauge = Gauge("active_connections", "Active connections", ["service"])
        gauge.set(10, service="api")
        gauge.inc(service="api")
        gauge.dec(service="api")
    """
    
    def __init__(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        max_cardinality: int = DEFAULT_MAX_LABEL_CARDINALITY,
        registry: Optional[Any] = None
    ):
        super().__init__(name, description, labels, max_cardinality)
        
        if PROMETHEUS_AVAILABLE:
            self._metric = PromGauge(
                name,
                description,
                labels or [],
                registry=registry
            )
    
    def set(self, value: float, **label_values: str) -> None:
        """
        设置值 / Set value
        
        Args:
            value: 值 / Value
            **label_values: 标签值 / Label values
        """
        if not PROMETHEUS_AVAILABLE:
            return
        
        if self._labels:
            values = tuple(label_values.get(l, "") for l in self._labels)
            self._check_cardinality(values)
            self._metric.labels(**label_values).set(value)
        else:
            self._metric.set(value)
    
    def inc(self, amount: float = 1.0, **label_values: str) -> None:
        """
        递增 / Increment
        
        Args:
            amount: 递增量 / Increment amount
            **label_values: 标签值 / Label values
        """
        if not PROMETHEUS_AVAILABLE:
            return
        
        if self._labels:
            values = tuple(label_values.get(l, "") for l in self._labels)
            self._check_cardinality(values)
            self._metric.labels(**label_values).inc(amount)
        else:
            self._metric.inc(amount)
    
    def dec(self, amount: float = 1.0, **label_values: str) -> None:
        """
        递减 / Decrement
        
        Args:
            amount: 递减量 / Decrement amount
            **label_values: 标签值 / Label values
        """
        if not PROMETHEUS_AVAILABLE:
            return
        
        if self._labels:
            values = tuple(label_values.get(l, "") for l in self._labels)
            self._check_cardinality(values)
            self._metric.labels(**label_values).dec(amount)
        else:
            self._metric.dec(amount)


class Histogram(MetricWrapper):
    """
    直方图指标 / Histogram Metric
    
    用于测量值的分布，如请求延迟
    For measuring distribution of values, like request latency
    
    使用示例 / Usage Example:
        histogram = Histogram(
            "http_request_duration_seconds",
            "HTTP request duration",
            ["method", "endpoint"],
            buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 5.0]
        )
        histogram.observe(0.25, method="GET", endpoint="/api/data")
    """
    
    # 默认桶边界 / Default bucket boundaries
    DEFAULT_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0)
    
    def __init__(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        buckets: Optional[List[float]] = None,
        max_cardinality: int = DEFAULT_MAX_LABEL_CARDINALITY,
        registry: Optional[Any] = None
    ):
        super().__init__(name, description, labels, max_cardinality)
        self._buckets = tuple(buckets) if buckets else self.DEFAULT_BUCKETS
        
        if PROMETHEUS_AVAILABLE:
            self._metric = PromHistogram(
                name,
                description,
                labels or [],
                buckets=self._buckets,
                registry=registry
            )
    
    def observe(self, value: float, **label_values: str) -> None:
        """
        观察值 / Observe value
        
        Args:
            value: 观察值 / Observed value
            **label_values: 标签值 / Label values
        """
        if not PROMETHEUS_AVAILABLE:
            return
        
        if self._labels:
            values = tuple(label_values.get(l, "") for l in self._labels)
            self._check_cardinality(values)
            self._metric.labels(**label_values).observe(value)
        else:
            self._metric.observe(value)
    
    def time(self, **label_values: str):
        """
        计时上下文管理器 / Timing context manager
        
        Args:
            **label_values: 标签值 / Label values
        
        Returns:
            Context manager for timing
        """
        if PROMETHEUS_AVAILABLE:
            if self._labels:
                values = tuple(label_values.get(l, "") for l in self._labels)
                self._check_cardinality(values)
                return self._metric.labels(**label_values).time()
            return self._metric.time()
        
        # 返回空上下文管理器 / Return empty context manager
        from contextlib import nullcontext
        return nullcontext()


class Summary(MetricWrapper):
    """
    摘要指标 / Summary Metric
    
    用于测量值的分位数
    For measuring quantiles of values
    
    使用示例 / Usage Example:
        summary = Summary("request_size_bytes", "Request size", ["method"])
        summary.observe(1024, method="POST")
    """
    
    def __init__(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        max_cardinality: int = DEFAULT_MAX_LABEL_CARDINALITY,
        registry: Optional[Any] = None
    ):
        super().__init__(name, description, labels, max_cardinality)
        
        if PROMETHEUS_AVAILABLE:
            self._metric = PromSummary(
                name,
                description,
                labels or [],
                registry=registry
            )
    
    def observe(self, value: float, **label_values: str) -> None:
        """
        观察值 / Observe value
        
        Args:
            value: 观察值 / Observed value
            **label_values: 标签值 / Label values
        """
        if not PROMETHEUS_AVAILABLE:
            return
        
        if self._labels:
            values = tuple(label_values.get(l, "") for l in self._labels)
            self._check_cardinality(values)
            self._metric.labels(**label_values).observe(value)
        else:
            self._metric.observe(value)


class MetricsRegistry(MetricsCollectorInterface):
    """
    指标注册表 / Metrics Registry
    
    管理所有指标的注册和访问
    Manages registration and access of all metrics
    
    使用示例 / Usage Example:
        registry = MetricsRegistry()
        counter = registry.counter("requests_total", "Total requests", ["method"])
        counter.inc(method="GET")
    """
    
    def __init__(self, prefix: str = "", registry: Optional[Any] = None):
        """
        初始化指标注册表 / Initialize metrics registry
        
        Args:
            prefix: 指标名称前缀 / Metric name prefix
            registry: Prometheus注册表 / Prometheus registry
        """
        self._prefix = prefix
        self._registry = registry
        self._metrics: Dict[str, MetricWrapper] = {}
    
    def _get_full_name(self, name: str) -> str:
        """
        获取完整指标名称 / Get full metric name
        
        Args:
            name: 指标名称 / Metric name
        
        Returns:
            str: 完整名称 / Full name
        """
        if self._prefix:
            return f"{self._prefix}_{name}"
        return name
    
    def _validate_and_register(
        self,
        name: str,
        labels: Optional[List[str]] = None
    ) -> str:
        """
        验证并注册指标 / Validate and register metric
        
        Args:
            name: 指标名称 / Metric name
            labels: 标签列表 / Label list
        
        Returns:
            str: 完整指标名称 / Full metric name
        
        Raises:
            MetricsError: 验证失败 / Validation failed
        """
        full_name = self._get_full_name(name)
        
        # 验证指标名称 / Validate metric name
        if not validate_metric_name(full_name):
            raise MetricsError(
                message=f"Invalid metric name: {full_name}",
                details={
                    "name": full_name,
                    "pattern": METRIC_NAME_PATTERN.pattern
                }
            )
        
        # 验证标签名称 / Validate label names
        if labels:
            for label in labels:
                if not validate_label_name(label):
                    raise MetricsError(
                        message=f"Invalid label name: {label}",
                        details={
                            "label": label,
                            "pattern": LABEL_NAME_PATTERN.pattern
                        }
                    )
        
        # 检查是否已注册 / Check if already registered
        if full_name in self._metrics:
            raise MetricsError(
                message=f"Metric already registered: {full_name}",
                details={"name": full_name}
            )
        
        return full_name
    
    def counter(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ) -> Counter:
        """
        创建计数器 / Create counter
        
        Args:
            name: 指标名称 / Metric name
            description: 指标描述 / Metric description
            labels: 标签列表 / Label list
        
        Returns:
            Counter: 计数器对象 / Counter object
        """
        full_name = self._validate_and_register(name, labels)
        counter = Counter(full_name, description, labels, registry=self._registry)
        self._metrics[full_name] = counter
        return counter
    
    def gauge(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ) -> Gauge:
        """
        创建仪表盘 / Create gauge
        
        Args:
            name: 指标名称 / Metric name
            description: 指标描述 / Metric description
            labels: 标签列表 / Label list
        
        Returns:
            Gauge: 仪表盘对象 / Gauge object
        """
        full_name = self._validate_and_register(name, labels)
        gauge = Gauge(full_name, description, labels, registry=self._registry)
        self._metrics[full_name] = gauge
        return gauge
    
    def histogram(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        buckets: Optional[List[float]] = None
    ) -> Histogram:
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
        full_name = self._validate_and_register(name, labels)
        histogram = Histogram(
            full_name, description, labels, buckets, registry=self._registry
        )
        self._metrics[full_name] = histogram
        return histogram
    
    def summary(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ) -> Summary:
        """
        创建摘要 / Create summary
        
        Args:
            name: 指标名称 / Metric name
            description: 指标描述 / Metric description
            labels: 标签列表 / Label list
        
        Returns:
            Summary: 摘要对象 / Summary object
        """
        full_name = self._validate_and_register(name, labels)
        summary = Summary(full_name, description, labels, registry=self._registry)
        self._metrics[full_name] = summary
        return summary
    
    def get_metric(self, name: str) -> Optional[MetricWrapper]:
        """
        获取指标 / Get metric
        
        Args:
            name: 指标名称 / Metric name
        
        Returns:
            Optional[MetricWrapper]: 指标对象或None / Metric object or None
        """
        full_name = self._get_full_name(name)
        return self._metrics.get(full_name)
    
    def list_metrics(self) -> List[Dict[str, Any]]:
        """
        列出所有指标 / List all metrics
        
        Returns:
            List[Dict[str, Any]]: 指标信息列表 / List of metric info
        """
        return [
            {
                "name": metric.name,
                "description": metric.description,
                "labels": metric.labels,
                "type": type(metric).__name__.lower()
            }
            for metric in self._metrics.values()
        ]
