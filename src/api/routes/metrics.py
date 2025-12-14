"""
指标路由 / Metrics Routes

提供Prometheus指标端点
Provides Prometheus metrics endpoints
"""
import logging
from typing import Optional

from fastapi import APIRouter, Query
from fastapi.responses import PlainTextResponse

from src.api.schemas.common import ApiResponse
from src.api.middleware.model_metrics import metrics_collector

logger = logging.getLogger(__name__)

router = APIRouter(tags=["metrics"])


@router.get(
    "/metrics",
    response_class=PlainTextResponse,
    summary="Prometheus指标 / Prometheus metrics"
)
async def get_prometheus_metrics():
    """
    获取Prometheus格式指标 / Get Prometheus format metrics
    
    返回Prometheus可抓取的指标文本
    Returns Prometheus-scrapable metrics text
    
    Returns:
        PlainTextResponse: Prometheus格式指标 / Prometheus format metrics
    """
    return PlainTextResponse(
        content=metrics_collector.get_prometheus_metrics(),
        media_type="text/plain"
    )


@router.get(
    "/api/v1/metrics/latency",
    response_model=ApiResponse,
    summary="延迟指标 / Latency metrics"
)
async def get_latency_metrics(
    model_name: Optional[str] = Query(None, description="模型名称 / Model name"),
    version: Optional[int] = Query(None, description="版本号 / Version number")
):
    """
    获取延迟指标 / Get latency metrics
    
    Args:
        model_name: 模型名称(可选) / Model name (optional)
        version: 版本号(可选) / Version number (optional)
        
    Returns:
        ApiResponse: 延迟指标响应 / Latency metrics response
    """
    latency = metrics_collector.get_latency_metrics(model_name, version)
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data={
            "p50_ms": latency.p50_ms,
            "p95_ms": latency.p95_ms,
            "p99_ms": latency.p99_ms,
            "avg_ms": latency.avg_ms,
            "count": latency.count,
            "model_name": model_name,
            "version": version
        }
    )


@router.get(
    "/api/v1/metrics/errors",
    response_model=ApiResponse,
    summary="错误指标 / Error metrics"
)
async def get_error_metrics(
    model_name: Optional[str] = Query(None, description="模型名称 / Model name"),
    version: Optional[int] = Query(None, description="版本号 / Version number")
):
    """
    获取错误指标 / Get error metrics
    
    Args:
        model_name: 模型名称(可选) / Model name (optional)
        version: 版本号(可选) / Version number (optional)
        
    Returns:
        ApiResponse: 错误指标响应 / Error metrics response
    """
    error_rate = metrics_collector.get_error_rate(model_name, version)
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data={
            "error_rate": error_rate,
            "model_name": model_name,
            "version": version
        }
    )


@router.get(
    "/api/v1/metrics/cache",
    response_model=ApiResponse,
    summary="缓存指标 / Cache metrics"
)
async def get_cache_metrics():
    """
    获取缓存指标 / Get cache metrics
    
    Returns:
        ApiResponse: 缓存指标响应 / Cache metrics response
    """
    hit_rate = metrics_collector.get_cache_hit_rate()
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data={
            "cache_hit_rate": hit_rate
        }
    )


@router.get(
    "/api/v1/metrics/alerts",
    response_model=ApiResponse,
    summary="告警检查 / Alert check"
)
async def check_alerts(
    environment: str = Query(default="research", description="环境 / Environment"),
    model_name: Optional[str] = Query(None, description="模型名称 / Model name"),
    version: Optional[int] = Query(None, description="版本号 / Version number")
):
    """
    检查告警 / Check alerts
    
    Args:
        environment: 环境(research/trading) / Environment
        model_name: 模型名称(可选) / Model name (optional)
        version: 版本号(可选) / Version number (optional)
        
    Returns:
        ApiResponse: 告警检查响应 / Alert check response
    """
    alerts = []
    
    # 检查延迟告警 / Check latency alert
    latency_alert = metrics_collector.check_latency_alert(environment, model_name, version)
    if latency_alert:
        alerts.append({"type": "latency", "message": latency_alert})
    
    # 检查错误率告警 / Check error rate alert
    error_alert = metrics_collector.check_error_rate_alert(0.01, model_name, version)
    if error_alert:
        alerts.append({"type": "error_rate", "message": error_alert})
    
    return ApiResponse(
        success=True,
        code=200,
        message="检查完成 / Check completed",
        data={
            "alerts": alerts,
            "alert_count": len(alerts),
            "environment": environment
        }
    )
