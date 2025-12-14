# Design Document: Monitoring Infrastructure

## Overview

监控基础设施模块为AI量化投资决策平台提供全面的可观测性能力，基于Prometheus + Grafana技术栈构建。本设计遵循云原生监控最佳实践，实现指标采集、可视化、告警和日志规范化。

### 核心目标
- 提供统一的服务健康检查机制
- 实现自动化指标采集与存储
- 构建直观的监控仪表盘
- 配置智能告警规则
- 规范结构化日志输出

### 技术选型
| 组件 | 技术 | 用途 |
|------|------|------|
| 指标采集 | Prometheus | 时序数据采集与存储 |
| 可视化 | Grafana | 仪表盘与图表 |
| 告警管理 | Alertmanager | 告警路由与通知 |
| 指标导出 | prometheus-fastapi-instrumentator | FastAPI指标暴露 |
| 日志格式化 | structlog | 结构化日志 |

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Monitoring Infrastructure                    │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐          │
│  │   Grafana    │◄───│  Prometheus  │◄───│ Alertmanager │          │
│  │  (可视化)    │    │  (指标存储)   │    │   (告警)     │          │
│  └──────────────┘    └──────┬───────┘    └──────────────┘          │
│                             │                                        │
│         ┌───────────────────┼───────────────────┐                   │
│         │                   │                   │                   │
│         ▼                   ▼                   ▼                   │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐          │
│  │ Data Service │    │Model Service │    │Backtest Svc  │          │
│  │  /metrics    │    │  /metrics    │    │  /metrics    │          │
│  │  /health     │    │  /health     │    │  /health     │          │
│  └──────────────┘    └──────────────┘    └──────────────┘          │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 数据流
1. 各服务通过 `/metrics` 端点暴露Prometheus格式指标
2. Prometheus以15秒间隔抓取所有服务指标
3. Alertmanager根据规则评估告警条件
4. Grafana从Prometheus查询数据并渲染仪表盘

## Components and Interfaces

### 1. Health Check Module (健康检查模块)

```python
# src/core/monitoring/health.py

from abc import ABC, abstractmethod
from enum import Enum
from typing import Dict, Optional
from pydantic import BaseModel

class HealthStatus(str, Enum):
    """
    健康状态枚举 / Health status enumeration
    """
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"

class DependencyHealth(BaseModel):
    """
    依赖项健康状态 / Dependency health status
    """
    name: str
    status: HealthStatus
    latency_ms: Optional[float] = None
    message: Optional[str] = None

class HealthCheckResponse(BaseModel):
    """
    健康检查响应 / Health check response
    """
    status: HealthStatus
    version: str
    uptime_seconds: float
    dependencies: Dict[str, DependencyHealth]

class HealthChecker(ABC):
    """
    健康检查器抽象接口 / Health checker abstract interface
    """
    @abstractmethod
    async def check(self) -> DependencyHealth:
        """执行健康检查 / Execute health check"""
        pass
```

### 2. Metrics Module (指标模块)

```python
# src/core/monitoring/metrics.py

from prometheus_client import Counter, Histogram, Gauge, Info
from typing import List, Optional

class MetricsRegistry:
    """
    指标注册表 / Metrics registry
    管理所有自定义指标的注册和访问
    """
    
    def __init__(self, namespace: str, subsystem: str):
        self.namespace = namespace
        self.subsystem = subsystem
        self._metrics = {}
    
    def counter(
        self, 
        name: str, 
        description: str, 
        labels: Optional[List[str]] = None
    ) -> Counter:
        """
        创建计数器指标 / Create counter metric
        """
        pass
    
    def histogram(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None,
        buckets: Optional[List[float]] = None
    ) -> Histogram:
        """
        创建直方图指标 / Create histogram metric
        """
        pass
    
    def gauge(
        self,
        name: str,
        description: str,
        labels: Optional[List[str]] = None
    ) -> Gauge:
        """
        创建仪表盘指标 / Create gauge metric
        """
        pass
```

### 3. Structured Logging Module (结构化日志模块)

```python
# src/core/monitoring/logging.py

import structlog
from typing import Any, Dict, Optional

class StructuredLogger:
    """
    结构化日志器 / Structured logger
    提供统一的JSON格式日志输出
    """
    
    def __init__(
        self,
        service_name: str,
        environment: str = "development"
    ):
        self.service_name = service_name
        self.environment = environment
        self._logger = self._configure_logger()
    
    def bind(self, **kwargs) -> "StructuredLogger":
        """
        绑定上下文信息 / Bind context information
        """
        pass
    
    def info(self, message: str, **kwargs) -> None:
        """记录信息日志 / Log info message"""
        pass
    
    def error(
        self, 
        message: str, 
        error_code: str,
        error_message: str,
        stack_trace: Optional[str] = None,
        **kwargs
    ) -> None:
        """记录错误日志 / Log error message"""
        pass
```

### 4. Alert Rules Configuration (告警规则配置)

```yaml
# docker/prometheus/alert_rules.yml

groups:
  - name: service_health
    rules:
      - alert: ServiceDown
        expr: up == 0
        for: 30s
        labels:
          severity: critical
        annotations:
          summary: "Service {{ $labels.job }} is down"
          
      - alert: HighErrorRate
        expr: |
          sum(rate(http_requests_total{status=~"5.."}[5m])) 
          / sum(rate(http_requests_total[5m])) > 0.05
        for: 1m
        labels:
          severity: warning
        annotations:
          summary: "High error rate detected"
```

## Data Models

### Health Check Models

```python
# src/api/schemas/monitoring.py

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Dict, List, Optional
from enum import Enum

class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"

class DependencyStatus(BaseModel):
    """
    依赖项状态 / Dependency status
    """
    name: str = Field(..., description="依赖项名称")
    status: HealthStatus = Field(..., description="健康状态")
    latency_ms: Optional[float] = Field(None, description="响应延迟(毫秒)")
    message: Optional[str] = Field(None, description="状态消息")
    checked_at: datetime = Field(default_factory=datetime.utcnow)

class HealthCheckResponse(BaseModel):
    """
    健康检查响应 / Health check response
    """
    status: HealthStatus = Field(..., description="整体健康状态")
    version: str = Field(..., description="服务版本")
    uptime_seconds: float = Field(..., description="运行时长(秒)")
    dependencies: Dict[str, DependencyStatus] = Field(
        default_factory=dict, 
        description="依赖项状态"
    )
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "uptime_seconds": 3600.5,
                "dependencies": {
                    "postgresql": {
                        "name": "postgresql",
                        "status": "healthy",
                        "latency_ms": 2.5
                    }
                }
            }
        }
```

### Structured Log Models

```python
# src/core/monitoring/log_models.py

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, Any, Dict

class BaseLogEntry(BaseModel):
    """
    基础日志条目 / Base log entry
    """
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    level: str = Field(..., description="日志级别")
    message: str = Field(..., description="日志消息")
    service: str = Field(..., description="服务名称")
    environment: str = Field(..., description="环境")

class RequestLogEntry(BaseLogEntry):
    """
    请求日志条目 / Request log entry
    """
    trace_id: str = Field(..., description="链路追踪ID")
    request_id: str = Field(..., description="请求ID")
    user_id: Optional[str] = Field(None, description="用户ID")
    method: str = Field(..., description="HTTP方法")
    path: str = Field(..., description="请求路径")
    status_code: int = Field(..., description="响应状态码")
    duration_ms: float = Field(..., description="请求耗时(毫秒)")

class ErrorLogEntry(BaseLogEntry):
    """
    错误日志条目 / Error log entry
    """
    error_code: str = Field(..., description="错误代码")
    error_message: str = Field(..., description="错误消息")
    stack_trace: Optional[str] = Field(None, description="堆栈跟踪")
    context: Dict[str, Any] = Field(default_factory=dict)

class BusinessEventLog(BaseLogEntry):
    """
    业务事件日志 / Business event log
    """
    event_type: str = Field(..., description="事件类型")
    resource_id: str = Field(..., description="资源ID")
    action: str = Field(..., description="操作")
    details: Dict[str, Any] = Field(default_factory=dict)
```

### Metrics Configuration Models

```python
# src/core/monitoring/metrics_config.py

from pydantic import BaseModel, Field, field_validator
from typing import List, Optional
import re

class MetricDefinition(BaseModel):
    """
    指标定义 / Metric definition
    """
    name: str = Field(..., description="指标名称")
    type: str = Field(..., description="指标类型: counter/gauge/histogram/summary")
    description: str = Field(..., description="指标描述")
    labels: List[str] = Field(default_factory=list, description="标签列表")
    buckets: Optional[List[float]] = Field(None, description="直方图桶边界")
    
    @field_validator('name')
    @classmethod
    def validate_metric_name(cls, v: str) -> str:
        """
        验证指标命名规范 / Validate metric naming convention
        格式: {namespace}_{subsystem}_{name}_{unit}
        """
        pattern = r'^[a-z][a-z0-9_]*$'
        if not re.match(pattern, v):
            raise ValueError(
                f"Metric name must match pattern: {pattern}"
            )
        return v
    
    @field_validator('labels')
    @classmethod
    def validate_label_cardinality(cls, v: List[str]) -> List[str]:
        """
        验证标签基数限制 / Validate label cardinality limit
        """
        if len(v) > 10:
            raise ValueError("Maximum 10 labels allowed per metric")
        return v
```



## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, the following correctness properties have been identified:

### Property 1: Health Check Response Format Consistency
*For any* health check request to any service, the response SHALL be valid JSON containing `status` field and return within 1 second timeout.
**Validates: Requirements 1.1**

### Property 2: Dependency Failure Propagation
*For any* service with unavailable dependencies (database, Redis, etc.), the health check endpoint SHALL return HTTP 503 status code with detailed dependency status information.
**Validates: Requirements 1.3**

### Property 3: Consecutive Failure State Transition
*For any* service, if health checks fail consecutively more than 3 times, the service SHALL be marked as unhealthy. This is an invariant that must hold after the state transition.
**Validates: Requirements 1.4**

### Property 4: Health Recovery State Transition
*For any* service transitioning from unhealthy to healthy state, the system SHALL record a recovery event and update the service status. This is a round-trip property: unhealthy → recovery → healthy.
**Validates: Requirements 1.5**

### Property 5: HTTP Metrics Recording
*For any* HTTP request processed by a monitored service, the metrics system SHALL increment request counter and record latency in histogram.
**Validates: Requirements 2.4**

### Property 6: Pipeline Task Metrics
*For any* data pipeline task execution, the metrics system SHALL record task status (success/failure), execution duration, and processed data volume.
**Validates: Requirements 3.1**

### Property 7: Inference Metrics Recording
*For any* model inference request, the metrics system SHALL record latency in histogram (for P50/P95/P99 calculation), throughput counter, and error rate.
**Validates: Requirements 3.2**

### Property 8: Backtest Metrics Recording
*For any* backtest task execution, the metrics system SHALL record execution duration, memory peak, and queue depth.
**Validates: Requirements 3.3**

### Property 9: Auth Metrics Recording
*For any* authentication request, the metrics system SHALL record login success/failure counter, token refresh counter, and failure reason labels.
**Validates: Requirements 3.4**

### Property 10: Structured Log Format Validity
*For any* log entry output by the system, the log SHALL be valid JSON containing `timestamp`, `level`, and `message` fields.
**Validates: Requirements 7.1**

### Property 11: Request Log Context Fields
*For any* HTTP request log entry, the log SHALL contain `trace_id`, `request_id`, and optionally `user_id` fields.
**Validates: Requirements 7.2**

### Property 12: Business Event Log Fields
*For any* business event log entry, the log SHALL contain `event_type`, `resource_id`, and `action` fields.
**Validates: Requirements 7.3**

### Property 13: Error Log Fields
*For any* error log entry, the log SHALL contain `error_code`, `error_message`, and optionally `stack_trace` fields.
**Validates: Requirements 7.4**

### Property 14: Metric Type Support
*For any* of the four metric types (Counter, Gauge, Histogram, Summary), the metrics registry SHALL successfully create and register the metric.
**Validates: Requirements 8.2**

### Property 15: Metric Naming Validation
*For any* metric name that does not match the pattern `^[a-z][a-z0-9_]*$`, the metrics registry SHALL reject the metric creation with a validation error.
**Validates: Requirements 8.3**

### Property 16: Label Cardinality Enforcement
*For any* metric with more than 100 unique label value combinations, the metrics registry SHALL reject or warn about high cardinality.
**Validates: Requirements 8.4**

## Error Handling

### Health Check Errors

```python
# src/core/monitoring/exceptions.py

class MonitoringError(Exception):
    """
    监控模块基础异常 / Base monitoring exception
    """
    pass

class HealthCheckTimeoutError(MonitoringError):
    """
    健康检查超时 / Health check timeout
    """
    def __init__(self, service: str, timeout_ms: float):
        self.service = service
        self.timeout_ms = timeout_ms
        super().__init__(
            f"Health check for {service} timed out after {timeout_ms}ms"
        )

class DependencyUnavailableError(MonitoringError):
    """
    依赖项不可用 / Dependency unavailable
    """
    def __init__(self, dependency: str, reason: str):
        self.dependency = dependency
        self.reason = reason
        super().__init__(
            f"Dependency {dependency} is unavailable: {reason}"
        )

class MetricValidationError(MonitoringError):
    """
    指标验证错误 / Metric validation error
    """
    def __init__(self, metric_name: str, reason: str):
        self.metric_name = metric_name
        self.reason = reason
        super().__init__(
            f"Invalid metric '{metric_name}': {reason}"
        )

class HighCardinalityError(MonitoringError):
    """
    高基数错误 / High cardinality error
    """
    def __init__(self, metric_name: str, cardinality: int, limit: int):
        self.metric_name = metric_name
        self.cardinality = cardinality
        self.limit = limit
        super().__init__(
            f"Metric '{metric_name}' has cardinality {cardinality}, "
            f"exceeding limit {limit}"
        )
```

### Error Response Format

```python
# Health check error response
{
    "status": "unhealthy",
    "version": "1.0.0",
    "uptime_seconds": 3600.5,
    "dependencies": {
        "postgresql": {
            "name": "postgresql",
            "status": "unhealthy",
            "message": "Connection refused"
        },
        "redis": {
            "name": "redis",
            "status": "healthy",
            "latency_ms": 1.2
        }
    },
    "timestamp": "2024-01-15T10:30:00Z"
}
```

## Testing Strategy

### Property-Based Testing Framework

本项目使用 **Hypothesis** 作为属性测试框架，配合 pytest 进行测试执行。

```python
# pyproject.toml 配置
[tool.pytest.ini_options]
addopts = "-v --hypothesis-show-statistics"

[tool.hypothesis]
max_examples = 100
deadline = 5000
```

### Unit Tests

单元测试覆盖以下核心功能：

1. **Health Check Module**
   - 健康检查响应格式验证
   - 依赖项状态聚合逻辑
   - 超时处理

2. **Metrics Module**
   - 指标创建和注册
   - 指标命名验证
   - 标签基数检查

3. **Structured Logging Module**
   - 日志格式化
   - 上下文绑定
   - 字段验证

### Property-Based Tests

每个正确性属性对应一个属性测试：

```python
# tests/unit/monitoring/test_health_properties.py

from hypothesis import given, strategies as st, settings
import pytest

class TestHealthCheckProperties:
    """
    健康检查属性测试 / Health check property tests
    """
    
    @given(st.sampled_from(["healthy", "unhealthy", "degraded"]))
    @settings(max_examples=100)
    def test_health_response_format_consistency(self, status: str):
        """
        **Feature: monitoring-infrastructure, Property 1: Health Check Response Format Consistency**
        **Validates: Requirements 1.1**
        
        For any health status, response must be valid JSON with status field
        """
        pass
    
    @given(
        st.lists(
            st.tuples(
                st.text(min_size=1, max_size=20),
                st.booleans()
            ),
            min_size=1,
            max_size=5
        )
    )
    @settings(max_examples=100)
    def test_dependency_failure_propagation(self, dependencies):
        """
        **Feature: monitoring-infrastructure, Property 2: Dependency Failure Propagation**
        **Validates: Requirements 1.3**
        
        For any set of dependencies with at least one failure,
        health check should return 503
        """
        pass
```

```python
# tests/unit/monitoring/test_metrics_properties.py

from hypothesis import given, strategies as st, settings

class TestMetricsProperties:
    """
    指标模块属性测试 / Metrics module property tests
    """
    
    @given(st.sampled_from(["counter", "gauge", "histogram", "summary"]))
    @settings(max_examples=100)
    def test_metric_type_support(self, metric_type: str):
        """
        **Feature: monitoring-infrastructure, Property 14: Metric Type Support**
        **Validates: Requirements 8.2**
        
        For any of the four metric types, creation should succeed
        """
        pass
    
    @given(
        st.text(
            alphabet=st.characters(
                whitelist_categories=('Lu', 'Ll', 'Nd'),
                whitelist_characters='_-!@#'
            ),
            min_size=1,
            max_size=50
        )
    )
    @settings(max_examples=100)
    def test_metric_naming_validation(self, metric_name: str):
        """
        **Feature: monitoring-infrastructure, Property 15: Metric Naming Validation**
        **Validates: Requirements 8.3**
        
        For any metric name, validation should correctly accept/reject
        based on naming pattern
        """
        pass
```

```python
# tests/unit/monitoring/test_logging_properties.py

from hypothesis import given, strategies as st, settings
import json

class TestLoggingProperties:
    """
    日志模块属性测试 / Logging module property tests
    """
    
    @given(
        st.text(min_size=1, max_size=200),
        st.sampled_from(["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
    )
    @settings(max_examples=100)
    def test_structured_log_format_validity(self, message: str, level: str):
        """
        **Feature: monitoring-infrastructure, Property 10: Structured Log Format Validity**
        **Validates: Requirements 7.1**
        
        For any log message and level, output must be valid JSON
        with required fields
        """
        pass
    
    @given(
        st.uuids(),
        st.uuids(),
        st.one_of(st.none(), st.uuids())
    )
    @settings(max_examples=100)
    def test_request_log_context_fields(self, trace_id, request_id, user_id):
        """
        **Feature: monitoring-infrastructure, Property 11: Request Log Context Fields**
        **Validates: Requirements 7.2**
        
        For any HTTP request log, required context fields must be present
        """
        pass
```

### Integration Tests

集成测试验证组件间交互：

1. **Prometheus Integration**
   - 验证 `/metrics` 端点暴露
   - 验证指标格式符合Prometheus规范

2. **Health Check Integration**
   - 验证依赖项检查（PostgreSQL, Redis）
   - 验证健康状态聚合

### Test File Structure

```
tests/
├── unit/
│   └── monitoring/
│       ├── __init__.py
│       ├── test_health.py              # 健康检查单元测试
│       ├── test_health_properties.py   # 健康检查属性测试
│       ├── test_metrics.py             # 指标模块单元测试
│       ├── test_metrics_properties.py  # 指标模块属性测试
│       ├── test_logging.py             # 日志模块单元测试
│       └── test_logging_properties.py  # 日志模块属性测试
├── integration/
│   └── monitoring/
│       ├── __init__.py
│       ├── test_prometheus_integration.py
│       └── test_health_integration.py
└── fixtures/
    └── monitoring/
        ├── sample_metrics.py
        └── sample_logs.py
```
