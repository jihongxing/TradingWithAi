"""
监控API模型 / Monitoring API Models

定义健康检查和监控相关的Pydantic模型
Defines Pydantic models for health check and monitoring

模型列表 / Model List:
- HealthStatus: 健康状态枚举 / Health status enum
- DependencyStatus: 依赖状态 / Dependency status
- HealthCheckResponse: 健康检查响应 / Health check response
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class HealthStatus(str, Enum):
    """
    健康状态枚举 / Health Status Enum
    
    定义服务或依赖的健康状态
    Defines health status of service or dependency
    
    Values:
        HEALTHY: 所有依赖正常 / All dependencies normal
        DEGRADED: 部分依赖异常但服务可用 / Some dependencies abnormal but service available
        UNHEALTHY: 关键依赖异常，服务不可用 / Critical dependencies abnormal, service unavailable
    """
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class DependencyStatus(BaseModel):
    """
    依赖状态模型 / Dependency Status Model
    
    描述单个依赖的健康状态
    Describes health status of a single dependency
    
    使用示例 / Usage Example:
        status = DependencyStatus(
            name="postgres",
            status=HealthStatus.HEALTHY,
            latency_ms=5.2,
            message="Connection successful"
        )
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "postgres",
                "status": "healthy",
                "latency_ms": 5.2,
                "message": "Connection successful",
                "details": {"version": "15.2"},
                "last_check": "2023-10-27T10:30:00Z",
                "consecutive_failures": 0
            }
        }
    )
    
    # 依赖名称 / Dependency name
    name: str = Field(
        ...,
        description="依赖名称 / Dependency name",
        examples=["postgres", "redis", "mlflow"]
    )
    
    # 健康状态 / Health status
    status: HealthStatus = Field(
        ...,
        description="健康状态 / Health status"
    )
    
    # 检查延迟 / Check latency
    latency_ms: float = Field(
        default=0.0,
        ge=0,
        description="健康检查延迟(毫秒) / Health check latency in milliseconds"
    )
    
    # 状态消息 / Status message
    message: str = Field(
        default="",
        description="状态消息 / Status message"
    )
    
    # 额外详情 / Additional details
    details: Dict[str, Any] = Field(
        default_factory=dict,
        description="额外详情 / Additional details"
    )
    
    # 最后检查时间 / Last check time
    last_check: Optional[datetime] = Field(
        default=None,
        description="最后检查时间(UTC) / Last check time (UTC)"
    )
    
    # 连续失败次数 / Consecutive failure count
    consecutive_failures: int = Field(
        default=0,
        ge=0,
        description="连续失败次数 / Consecutive failure count"
    )


class HealthCheckResponse(BaseModel):
    """
    健康检查响应模型 / Health Check Response Model
    
    包含服务整体健康状态和各依赖状态
    Contains overall service health status and individual dependency statuses
    
    使用示例 / Usage Example:
        response = HealthCheckResponse(
            status=HealthStatus.HEALTHY,
            version="1.0.0",
            uptime_seconds=3600.5,
            dependencies=[
                DependencyStatus(name="postgres", status=HealthStatus.HEALTHY, ...),
                DependencyStatus(name="redis", status=HealthStatus.HEALTHY, ...)
            ]
        )
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "uptime_seconds": 3600.5,
                "timestamp": "2023-10-27T10:30:00Z",
                "dependencies": [
                    {
                        "name": "postgres",
                        "status": "healthy",
                        "latency_ms": 5.2,
                        "message": "Connection successful",
                        "details": {},
                        "last_check": "2023-10-27T10:30:00Z",
                        "consecutive_failures": 0
                    }
                ]
            }
        }
    )
    
    # 整体健康状态 / Overall health status
    status: HealthStatus = Field(
        ...,
        description="整体健康状态 / Overall health status"
    )
    
    # 服务版本 / Service version
    version: str = Field(
        default="unknown",
        description="服务版本 / Service version"
    )
    
    # 运行时间 / Uptime
    uptime_seconds: float = Field(
        default=0.0,
        ge=0,
        description="服务运行时间(秒) / Service uptime in seconds"
    )
    
    # 检查时间戳 / Check timestamp
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="检查时间戳(UTC) / Check timestamp (UTC)"
    )
    
    # 依赖状态列表 / Dependency status list
    dependencies: List[DependencyStatus] = Field(
        default_factory=list,
        description="依赖状态列表 / List of dependency statuses"
    )
    
    @property
    def is_healthy(self) -> bool:
        """
        检查是否健康 / Check if healthy
        
        Returns:
            bool: 是否健康 / Whether healthy
        """
        return self.status == HealthStatus.HEALTHY
    
    @property
    def unhealthy_dependencies(self) -> List[DependencyStatus]:
        """
        获取不健康的依赖 / Get unhealthy dependencies
        
        Returns:
            List[DependencyStatus]: 不健康的依赖列表 / List of unhealthy dependencies
        """
        return [
            dep for dep in self.dependencies
            if dep.status == HealthStatus.UNHEALTHY
        ]


class MetricInfo(BaseModel):
    """
    指标信息模型 / Metric Info Model
    
    描述单个指标的元数据
    Describes metadata for a single metric
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "http_requests_total",
                "type": "counter",
                "description": "Total HTTP requests",
                "labels": ["method", "endpoint", "status_code"]
            }
        }
    )
    
    # 指标名称 / Metric name
    name: str = Field(
        ...,
        description="指标名称 / Metric name"
    )
    
    # 指标类型 / Metric type
    type: str = Field(
        ...,
        description="指标类型 / Metric type (counter, gauge, histogram, summary)"
    )
    
    # 指标描述 / Metric description
    description: str = Field(
        default="",
        description="指标描述 / Metric description"
    )
    
    # 标签列表 / Label list
    labels: List[str] = Field(
        default_factory=list,
        description="标签列表 / Label list"
    )


class AlertInfo(BaseModel):
    """
    告警信息模型 / Alert Info Model
    
    描述单个告警的信息
    Describes information for a single alert
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "HighLatency",
                "severity": "warning",
                "status": "firing",
                "message": "P99 latency > 100ms",
                "started_at": "2023-10-27T10:30:00Z",
                "labels": {"service": "api", "endpoint": "/data"}
            }
        }
    )
    
    # 告警名称 / Alert name
    name: str = Field(
        ...,
        description="告警名称 / Alert name"
    )
    
    # 严重级别 / Severity level
    severity: str = Field(
        ...,
        description="严重级别 / Severity level (info, warning, critical)"
    )
    
    # 告警状态 / Alert status
    status: str = Field(
        ...,
        description="告警状态 / Alert status (firing, resolved)"
    )
    
    # 告警消息 / Alert message
    message: str = Field(
        default="",
        description="告警消息 / Alert message"
    )
    
    # 开始时间 / Start time
    started_at: Optional[datetime] = Field(
        default=None,
        description="告警开始时间(UTC) / Alert start time (UTC)"
    )
    
    # 标签 / Labels
    labels: Dict[str, str] = Field(
        default_factory=dict,
        description="告警标签 / Alert labels"
    )
