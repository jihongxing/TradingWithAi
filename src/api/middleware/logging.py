"""
日志中间件 / Logging Middleware

自动为每个请求注入trace_id和request_id
Automatically injects trace_id and request_id for each request

功能 / Features:
- 自动生成request_id / Auto-generate request_id
- 从请求头提取trace_id / Extract trace_id from headers
- 记录请求日志 / Log request details
"""

import time
import uuid
from typing import Callable, Optional

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from src.core.monitoring.logging import get_logger, StructuredLogger
from src.core.monitoring.log_models import RequestLogEntry, LogLevel


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    日志中间件 / Logging Middleware
    
    自动为每个请求记录结构化日志
    Automatically logs structured logs for each request
    
    功能 / Features:
    - 生成唯一request_id / Generate unique request_id
    - 提取X-Trace-ID头 / Extract X-Trace-ID header
    - 记录请求开始和结束 / Log request start and end
    - 记录请求时长 / Log request duration
    
    使用示例 / Usage Example:
        from fastapi import FastAPI
        from src.api.middleware.logging import LoggingMiddleware
        
        app = FastAPI()
        app.add_middleware(LoggingMiddleware)
    """
    
    # 请求头名称 / Header names
    TRACE_ID_HEADER = "X-Trace-ID"
    REQUEST_ID_HEADER = "X-Request-ID"
    
    def __init__(
        self,
        app: ASGIApp,
        logger: Optional[StructuredLogger] = None,
        log_request_body: bool = False,
        log_response_body: bool = False,
        exclude_paths: Optional[list] = None
    ):
        """
        初始化日志中间件 / Initialize logging middleware
        
        Args:
            app: ASGI应用 / ASGI application
            logger: 日志器实例 / Logger instance
            log_request_body: 是否记录请求体 / Whether to log request body
            log_response_body: 是否记录响应体 / Whether to log response body
            exclude_paths: 排除的路径列表 / List of paths to exclude
        """
        super().__init__(app)
        self._logger = logger or get_logger("http")
        self._log_request_body = log_request_body
        self._log_response_body = log_response_body
        self._exclude_paths = exclude_paths or ["/health", "/metrics", "/health/live", "/health/ready"]
    
    async def dispatch(
        self,
        request: Request,
        call_next: Callable
    ) -> Response:
        """
        处理请求并记录日志 / Process request and log
        
        Args:
            request: FastAPI请求对象 / FastAPI request object
            call_next: 下一个处理函数 / Next handler function
        
        Returns:
            Response: HTTP响应 / HTTP response
        """
        # 检查是否排除此路径 / Check if path is excluded
        if self._should_exclude(request.url.path):
            return await call_next(request)
        
        # 生成或提取ID / Generate or extract IDs
        request_id = self._get_or_generate_request_id(request)
        trace_id = self._get_trace_id(request)
        
        # 绑定上下文到日志器 / Bind context to logger
        logger = self._logger.bind(
            request_id=request_id,
            trace_id=trace_id
        )
        
        # 记录请求开始 / Log request start
        start_time = time.perf_counter()
        
        # 获取客户端信息 / Get client info
        client_ip = self._get_client_ip(request)
        user_agent = request.headers.get("User-Agent", "")
        
        logger.info(
            "Request started",
            method=request.method,
            path=request.url.path,
            query=str(request.query_params),
            client_ip=client_ip,
            user_agent=user_agent[:100] if user_agent else ""
        )
        
        # 处理请求 / Process request
        try:
            response = await call_next(request)
            status_code = response.status_code
            
        except Exception as e:
            # 记录异常 / Log exception
            duration_ms = (time.perf_counter() - start_time) * 1000
            logger.error(
                "Request failed with exception",
                method=request.method,
                path=request.url.path,
                duration_ms=duration_ms,
                error=str(e),
                error_type=type(e).__name__
            )
            raise
        
        # 计算时长 / Calculate duration
        duration_ms = (time.perf_counter() - start_time) * 1000
        
        # 记录请求完成 / Log request completion
        log_level = "info" if status_code < 400 else "warning" if status_code < 500 else "error"
        
        getattr(logger, log_level)(
            "Request completed",
            method=request.method,
            path=request.url.path,
            status_code=status_code,
            duration_ms=round(duration_ms, 2),
            client_ip=client_ip
        )
        
        # 添加响应头 / Add response headers
        response.headers[self.REQUEST_ID_HEADER] = request_id
        if trace_id:
            response.headers[self.TRACE_ID_HEADER] = trace_id
        
        return response
    
    def _should_exclude(self, path: str) -> bool:
        """
        检查是否应排除此路径 / Check if path should be excluded
        
        Args:
            path: 请求路径 / Request path
        
        Returns:
            bool: 是否排除 / Whether to exclude
        """
        return any(path.startswith(excluded) for excluded in self._exclude_paths)
    
    def _get_or_generate_request_id(self, request: Request) -> str:
        """
        获取或生成请求ID / Get or generate request ID
        
        Args:
            request: FastAPI请求对象 / FastAPI request object
        
        Returns:
            str: 请求ID / Request ID
        """
        request_id = request.headers.get(self.REQUEST_ID_HEADER)
        if not request_id:
            request_id = str(uuid.uuid4())
        return request_id
    
    def _get_trace_id(self, request: Request) -> Optional[str]:
        """
        获取追踪ID / Get trace ID
        
        Args:
            request: FastAPI请求对象 / FastAPI request object
        
        Returns:
            Optional[str]: 追踪ID / Trace ID
        """
        return request.headers.get(self.TRACE_ID_HEADER)
    
    def _get_client_ip(self, request: Request) -> str:
        """
        获取客户端IP / Get client IP
        
        支持代理头 / Supports proxy headers
        
        Args:
            request: FastAPI请求对象 / FastAPI request object
        
        Returns:
            str: 客户端IP / Client IP
        """
        # 检查代理头 / Check proxy headers
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        # 使用直接连接IP / Use direct connection IP
        if request.client:
            return request.client.host
        
        return "unknown"


def setup_logging_middleware(app, **kwargs):
    """
    设置日志中间件 / Setup logging middleware
    
    Args:
        app: FastAPI应用 / FastAPI application
        **kwargs: 中间件参数 / Middleware parameters
    """
    app.add_middleware(LoggingMiddleware, **kwargs)
