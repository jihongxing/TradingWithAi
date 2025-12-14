"""
Prometheus指标中间件 / Prometheus Metrics Middleware

收集API请求的性能指标
Collects performance metrics for API requests
"""

import time
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

try:
    from prometheus_client import Counter, Gauge, Histogram
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False


# 定义指标 / Define metrics
if PROMETHEUS_AVAILABLE:
    # 请求计数器 / Request counter
    REQUEST_COUNT = Counter(
        "http_requests_total",
        "Total HTTP requests / HTTP请求总数",
        ["method", "endpoint", "status_code"]
    )
    
    # 请求延迟直方图 / Request latency histogram
    REQUEST_LATENCY = Histogram(
        "http_request_duration_seconds",
        "HTTP request latency in seconds / HTTP请求延迟(秒)",
        ["method", "endpoint"],
        buckets=[0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0]
    )
    
    # 活跃请求数 / Active requests gauge
    ACTIVE_REQUESTS = Gauge(
        "http_requests_active",
        "Number of active HTTP requests / 活跃HTTP请求数",
        ["method", "endpoint"]
    )
    
    # ========== 数据管道指标 / Data Pipeline Metrics ==========
    
    # 数据新鲜度 / Data freshness
    DATA_FRESHNESS_SECONDS = Gauge(
        "data_freshness_seconds",
        "Time since last data update in seconds / 距离上次数据更新的秒数",
        ["source", "symbol"]
    )
    
    # 数据管道执行时长 / Data pipeline duration
    DATA_PIPELINE_DURATION_SECONDS = Histogram(
        "data_pipeline_duration_seconds",
        "Data pipeline execution duration in seconds / 数据管道执行时长(秒)",
        ["pipeline_name", "step"],
        buckets=[1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0, 1800.0, 3600.0]
    )
    
    # 数据缺失率 / Data missing rate
    DATA_MISSING_RATE = Gauge(
        "data_missing_rate",
        "Rate of missing data points / 数据缺失率",
        ["source", "symbol"]
    )
    
    # 数据异常率 / Data anomaly rate
    DATA_ANOMALY_RATE = Gauge(
        "data_anomaly_rate",
        "Rate of anomalous data points / 数据异常率",
        ["source", "symbol"]
    )
    
    # 数据管道执行计数 / Data pipeline execution count
    DATA_PIPELINE_RUNS_TOTAL = Counter(
        "data_pipeline_runs_total",
        "Total number of data pipeline runs / 数据管道执行总数",
        ["pipeline_name", "status"]
    )
    
    # 数据版本计数 / Data version count
    DATA_VERSIONS_TOTAL = Counter(
        "data_versions_total",
        "Total number of data versions created / 创建的数据版本总数",
        ["source"]
    )
else:
    # 如果prometheus_client未安装，使用空对象 / Use empty objects if prometheus_client not installed
    class DummyMetric:
        """空指标类 / Dummy metric class"""
        def labels(self, *args, **kwargs):
            return self
        def inc(self, *args, **kwargs):
            pass
        def dec(self, *args, **kwargs):
            pass
        def observe(self, *args, **kwargs):
            pass
        def set(self, *args, **kwargs):
            pass
    
    REQUEST_COUNT = DummyMetric()
    REQUEST_LATENCY = DummyMetric()
    ACTIVE_REQUESTS = DummyMetric()
    DATA_FRESHNESS_SECONDS = DummyMetric()
    DATA_PIPELINE_DURATION_SECONDS = DummyMetric()
    DATA_MISSING_RATE = DummyMetric()
    DATA_ANOMALY_RATE = DummyMetric()
    DATA_PIPELINE_RUNS_TOTAL = DummyMetric()
    DATA_VERSIONS_TOTAL = DummyMetric()


class MetricsMiddleware(BaseHTTPMiddleware):
    """
    Prometheus指标收集中间件 / Prometheus Metrics Collection Middleware
    
    自动收集每个请求的以下指标:
    Automatically collects the following metrics for each request:
    - 请求计数 / Request count
    - 请求延迟 / Request latency
    - 活跃请求数 / Active request count
    
    使用示例 / Usage Example:
        from fastapi import FastAPI
        from src.api.middleware.metrics import MetricsMiddleware
        
        app = FastAPI()
        app.add_middleware(MetricsMiddleware)
    """
    
    def __init__(self, app: ASGIApp):
        """
        初始化中间件 / Initialize middleware
        
        Args:
            app: ASGI应用 / ASGI application
        """
        super().__init__(app)
    
    async def dispatch(
        self,
        request: Request,
        call_next: Callable
    ) -> Response:
        """
        处理请求并收集指标 / Process request and collect metrics
        
        Args:
            request: FastAPI请求对象 / FastAPI request object
            call_next: 下一个处理函数 / Next handler function
        
        Returns:
            Response: HTTP响应 / HTTP response
        """
        # 获取请求信息 / Get request info
        method = request.method
        endpoint = self._get_endpoint(request)
        
        # 增加活跃请求计数 / Increment active request count
        ACTIVE_REQUESTS.labels(method=method, endpoint=endpoint).inc()
        
        # 记录开始时间 / Record start time
        start_time = time.perf_counter()
        
        try:
            # 处理请求 / Process request
            response = await call_next(request)
            status_code = response.status_code
            
        except Exception as e:
            # 异常时记录500状态码 / Record 500 status code on exception
            status_code = 500
            raise
        
        finally:
            # 计算延迟 / Calculate latency
            latency = time.perf_counter() - start_time
            
            # 记录指标 / Record metrics
            REQUEST_COUNT.labels(
                method=method,
                endpoint=endpoint,
                status_code=str(status_code)
            ).inc()
            
            REQUEST_LATENCY.labels(
                method=method,
                endpoint=endpoint
            ).observe(latency)
            
            # 减少活跃请求计数 / Decrement active request count
            ACTIVE_REQUESTS.labels(method=method, endpoint=endpoint).dec()
        
        return response
    
    def _get_endpoint(self, request: Request) -> str:
        """
        获取端点路径 / Get endpoint path
        
        将路径参数替换为占位符，避免高基数问题
        Replace path parameters with placeholders to avoid high cardinality
        
        Args:
            request: FastAPI请求对象 / FastAPI request object
        
        Returns:
            str: 标准化的端点路径 / Normalized endpoint path
        """
        # 获取路由路径 / Get route path
        if request.scope.get("route"):
            return request.scope["route"].path
        
        # 如果没有路由信息，使用原始路径 / Use raw path if no route info
        path = request.url.path
        
        # 简单的路径标准化 / Simple path normalization
        # 将UUID和数字ID替换为占位符 / Replace UUIDs and numeric IDs with placeholders
        parts = path.split("/")
        normalized_parts = []
        
        for part in parts:
            if not part:
                normalized_parts.append(part)
                continue
            
            # 检查是否是UUID / Check if UUID
            if len(part) == 36 and part.count("-") == 4:
                normalized_parts.append("{id}")
            # 检查是否是纯数字 / Check if pure numeric
            elif part.isdigit():
                normalized_parts.append("{id}")
            else:
                normalized_parts.append(part)
        
        return "/".join(normalized_parts)


def setup_metrics_endpoint(app):
    """
    设置Prometheus指标端点 / Setup Prometheus metrics endpoint
    
    添加 /metrics 端点用于Prometheus抓取
    Add /metrics endpoint for Prometheus scraping
    
    Args:
        app: FastAPI应用 / FastAPI application
    """
    if not PROMETHEUS_AVAILABLE:
        return
    
    from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
    from fastapi import Response
    
    @app.get("/metrics", include_in_schema=False)
    async def metrics():
        """
        Prometheus指标端点 / Prometheus metrics endpoint
        """
        return Response(
            content=generate_latest(),
            media_type=CONTENT_TYPE_LATEST
        )
