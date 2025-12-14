"""
监控路由 / Monitoring Routes

提供健康检查和监控相关的API端点
Provides health check and monitoring related API endpoints

端点列表 / Endpoint List:
- GET /api/v1/monitoring/health - 详细健康检查 / Detailed health check
- GET /api/v1/monitoring/health/live - 存活检查 / Liveness check
- GET /api/v1/monitoring/health/ready - 就绪检查 / Readiness check
"""

import logging
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Response, status

from src.api.schemas.common import ApiResponse
from src.api.schemas.monitoring import (
    HealthStatus,
    DependencyStatus,
    HealthCheckResponse,
)
from src.core.monitoring.health import HealthAggregator

logger = logging.getLogger(__name__)

router = APIRouter(tags=["monitoring"])

# 全局健康聚合器实例 / Global health aggregator instance
_health_aggregator: Optional[HealthAggregator] = None


def get_health_aggregator() -> HealthAggregator:
    """
    获取健康聚合器 / Get health aggregator
    
    Returns:
        HealthAggregator: 健康聚合器实例 / Health aggregator instance
    """
    global _health_aggregator
    if _health_aggregator is None:
        _health_aggregator = HealthAggregator(version="1.0.0")
    return _health_aggregator


def set_health_aggregator(aggregator: HealthAggregator) -> None:
    """
    设置健康聚合器 / Set health aggregator
    
    用于依赖注入和测试
    Used for dependency injection and testing
    
    Args:
        aggregator: 健康聚合器实例 / Health aggregator instance
    """
    global _health_aggregator
    _health_aggregator = aggregator


@router.get(
    "/health",
    response_model=ApiResponse[HealthCheckResponse],
    summary="详细健康检查 / Detailed health check",
    description="""
    执行所有依赖的健康检查并返回详细状态
    Executes health checks for all dependencies and returns detailed status
    
    返回内容 / Returns:
    - 整体健康状态 / Overall health status
    - 服务版本 / Service version
    - 运行时间 / Uptime
    - 各依赖状态 / Individual dependency statuses
    """
)
async def health_check(
    response: Response,
    aggregator: HealthAggregator = Depends(get_health_aggregator)
) -> ApiResponse[HealthCheckResponse]:
    """
    详细健康检查端点 / Detailed health check endpoint
    
    Args:
        response: FastAPI响应对象 / FastAPI response object
        aggregator: 健康聚合器 / Health aggregator
    
    Returns:
        ApiResponse[HealthCheckResponse]: 健康检查响应 / Health check response
    """
    result = await aggregator.check_all()
    
    # 转换依赖状态 / Convert dependency statuses
    dependencies = [
        DependencyStatus(
            name=dep["name"],
            status=HealthStatus(dep["status"]),
            latency_ms=dep.get("latency_ms", 0.0),
            message=dep.get("message", ""),
            details=dep.get("details", {}),
            last_check=datetime.fromisoformat(dep["last_check"]) if dep.get("last_check") else None,
            consecutive_failures=dep.get("consecutive_failures", 0)
        )
        for dep in result["dependencies"]
    ]
    
    health_response = HealthCheckResponse(
        status=HealthStatus(result["status"]),
        version=result["version"],
        uptime_seconds=result["uptime_seconds"],
        timestamp=datetime.fromisoformat(result["timestamp"]),
        dependencies=dependencies
    )
    
    # 根据状态设置HTTP状态码 / Set HTTP status code based on status
    if health_response.status == HealthStatus.UNHEALTHY:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    elif health_response.status == HealthStatus.DEGRADED:
        response.status_code = status.HTTP_200_OK  # 降级但仍可用 / Degraded but still available
    
    return ApiResponse.success_response(
        data=health_response,
        message="健康检查完成 / Health check completed"
    )


@router.get(
    "/health/live",
    response_model=ApiResponse,
    summary="存活检查 / Liveness check",
    description="""
    简单的存活检查，用于Kubernetes liveness probe
    Simple liveness check for Kubernetes liveness probe
    
    只要服务进程在运行就返回成功
    Returns success as long as service process is running
    """
)
async def liveness_check() -> ApiResponse:
    """
    存活检查端点 / Liveness check endpoint
    
    Returns:
        ApiResponse: 存活状态响应 / Liveness status response
    """
    return ApiResponse.success_response(
        data={"alive": True, "timestamp": datetime.now(timezone.utc).isoformat()},
        message="服务存活 / Service alive"
    )


@router.get(
    "/health/ready",
    response_model=ApiResponse,
    summary="就绪检查 / Readiness check",
    description="""
    就绪检查，用于Kubernetes readiness probe
    Readiness check for Kubernetes readiness probe
    
    检查服务是否准备好接收请求
    Checks if service is ready to receive requests
    """
)
async def readiness_check(
    response: Response,
    aggregator: HealthAggregator = Depends(get_health_aggregator)
) -> ApiResponse:
    """
    就绪检查端点 / Readiness check endpoint
    
    Args:
        response: FastAPI响应对象 / FastAPI response object
        aggregator: 健康聚合器 / Health aggregator
    
    Returns:
        ApiResponse: 就绪状态响应 / Readiness status response
    """
    is_healthy = await aggregator.is_healthy()
    
    if not is_healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ApiResponse.error_response(
            message="服务未就绪 / Service not ready",
            code=503
        )
    
    return ApiResponse.success_response(
        data={"ready": True, "timestamp": datetime.now(timezone.utc).isoformat()},
        message="服务就绪 / Service ready"
    )
