"""
健康检查路由 / Health Check Routes

提供服务健康状态检查端点
Provides service health status check endpoints
"""
import logging
import time
from datetime import datetime, timezone
from typing import Dict, Any

from fastapi import APIRouter

from src.api.schemas.common import ApiResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])

# 服务启动时间 / Service start time
_service_start_time = datetime.now(timezone.utc)
_startup_time_ms: float = 0.0
_model_load_times: Dict[str, float] = {}


def set_startup_time(startup_ms: float) -> None:
    """
    设置启动时间 / Set startup time
    
    Args:
        startup_ms: 启动耗时(毫秒) / Startup time in milliseconds
    """
    global _startup_time_ms
    _startup_time_ms = startup_ms
    logger.info(f"Service startup time: {startup_ms:.2f}ms")


def record_model_load_time(model_name: str, version: int, load_time_ms: float) -> None:
    """
    记录模型加载时间 / Record model load time
    
    Args:
        model_name: 模型名称 / Model name
        version: 版本号 / Version number
        load_time_ms: 加载耗时(毫秒) / Load time in milliseconds
    """
    key = f"{model_name}:v{version}"
    _model_load_times[key] = load_time_ms
    logger.info(f"Model {key} load time: {load_time_ms:.2f}ms")


@router.get(
    "/health",
    response_model=ApiResponse,
    summary="健康检查 / Health check"
)
async def health_check():
    """
    健康检查端点 / Health check endpoint
    
    返回服务状态、启动时间和模型加载信息
    Returns service status, startup time and model load info
    
    Returns:
        ApiResponse: 健康状态响应 / Health status response
    """
    uptime_seconds = (datetime.now(timezone.utc) - _service_start_time).total_seconds()
    
    return ApiResponse(
        success=True,
        code=200,
        message="服务正常 / Service healthy",
        data={
            "status": "healthy",
            "uptime_seconds": uptime_seconds,
            "startup_time_ms": _startup_time_ms,
            "service_start_time": _service_start_time.isoformat(),
            "model_load_times": _model_load_times
        }
    )


@router.get(
    "/health/ready",
    response_model=ApiResponse,
    summary="就绪检查 / Readiness check"
)
async def readiness_check():
    """
    就绪检查端点 / Readiness check endpoint
    
    检查服务是否准备好接收请求
    Checks if service is ready to receive requests
    
    Returns:
        ApiResponse: 就绪状态响应 / Readiness status response
    """
    return ApiResponse(
        success=True,
        code=200,
        message="服务就绪 / Service ready",
        data={"ready": True}
    )


@router.get(
    "/health/live",
    response_model=ApiResponse,
    summary="存活检查 / Liveness check"
)
async def liveness_check():
    """
    存活检查端点 / Liveness check endpoint
    
    检查服务是否存活
    Checks if service is alive
    
    Returns:
        ApiResponse: 存活状态响应 / Liveness status response
    """
    return ApiResponse(
        success=True,
        code=200,
        message="服务存活 / Service alive",
        data={"alive": True}
    )
