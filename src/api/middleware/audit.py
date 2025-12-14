"""
审计中间件 / Audit Middleware

自动注入trace_id和request_id到审计上下文
Automatically injects trace_id and request_id into audit context

功能 / Features:
- 自动生成或提取trace_id / Auto-generate or extract trace_id
- 自动生成或提取request_id / Auto-generate or extract request_id
- 设置用户上下文 / Set user context
- 设置客户端信息 / Set client info
"""

import uuid
from typing import Callable, Optional

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from src.core.audit.trace import TraceContext


class AuditMiddleware(BaseHTTPMiddleware):
    """
    审计中间件 / Audit Middleware
    
    自动为每个请求设置审计上下文
    Automatically sets audit context for each request
    
    功能 / Features:
    - 从请求头提取或生成trace_id / Extract or generate trace_id from headers
    - 从请求头提取或生成request_id / Extract or generate request_id from headers
    - 设置客户端IP和User-Agent / Set client IP and User-Agent
    - 请求结束后清理上下文 / Clean up context after request
    
    使用示例 / Usage Example:
        from fastapi import FastAPI
        from src.api.middleware.audit import AuditMiddleware
        
        app = FastAPI()
        app.add_middleware(AuditMiddleware)
    """
    
    # 请求头名称 / Header names
    TRACE_ID_HEADER = "X-Trace-ID"
    REQUEST_ID_HEADER = "X-Request-ID"
    
    def __init__(
        self,
        app: ASGIApp,
        exclude_paths: Optional[list] = None
    ):
        """
        初始化审计中间件 / Initialize audit middleware
        
        Args:
            app: ASGI应用 / ASGI application
            exclude_paths: 排除的路径列表 / List of paths to exclude
        """
        super().__init__(app)
        self._exclude_paths = exclude_paths or [
            "/health",
            "/metrics",
            "/health/live",
            "/health/ready"
        ]
    
    async def dispatch(
        self,
        request: Request,
        call_next: Callable
    ) -> Response:
        """
        处理请求并设置审计上下文 / Process request and set audit context
        
        Args:
            request: FastAPI请求对象 / FastAPI request object
            call_next: 下一个处理函数 / Next handler function
        
        Returns:
            Response: HTTP响应 / HTTP response
        """
        # 检查是否排除此路径 / Check if path is excluded
        if self._should_exclude(request.url.path):
            return await call_next(request)
        
        try:
            # 设置审计上下文 / Set audit context
            trace_id = self._get_or_generate_trace_id(request)
            request_id = self._get_or_generate_request_id(request)
            
            TraceContext.set_trace_id(trace_id)
            TraceContext.set_request_id(request_id)
            
            # 设置客户端信息 / Set client info
            client_ip = self._get_client_ip(request)
            user_agent = request.headers.get("User-Agent", "")
            
            TraceContext.set_ip_address(client_ip)
            if user_agent:
                TraceContext.set_user_agent(user_agent)
            
            # 处理请求 / Process request
            response = await call_next(request)
            
            # 在响应头中返回trace_id和request_id / Return trace_id and request_id in response headers
            response.headers[self.TRACE_ID_HEADER] = trace_id
            response.headers[self.REQUEST_ID_HEADER] = request_id
            
            return response
            
        finally:
            # 清理上下文 / Clean up context
            TraceContext.clear()
    
    def _should_exclude(self, path: str) -> bool:
        """
        检查是否应排除此路径 / Check if path should be excluded
        
        Args:
            path: 请求路径 / Request path
        
        Returns:
            bool: 是否排除 / Whether to exclude
        """
        return any(path.startswith(excluded) for excluded in self._exclude_paths)
    
    def _get_or_generate_trace_id(self, request: Request) -> str:
        """
        获取或生成trace_id / Get or generate trace_id
        
        Args:
            request: FastAPI请求对象 / FastAPI request object
        
        Returns:
            str: trace_id
        """
        trace_id = request.headers.get(self.TRACE_ID_HEADER)
        if not trace_id:
            trace_id = str(uuid.uuid4())
        return trace_id
    
    def _get_or_generate_request_id(self, request: Request) -> str:
        """
        获取或生成request_id / Get or generate request_id
        
        Args:
            request: FastAPI请求对象 / FastAPI request object
        
        Returns:
            str: request_id
        """
        request_id = request.headers.get(self.REQUEST_ID_HEADER)
        if not request_id:
            request_id = str(uuid.uuid4())
        return request_id
    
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


def setup_audit_middleware(app, **kwargs):
    """
    设置审计中间件 / Setup audit middleware
    
    Args:
        app: FastAPI应用 / FastAPI application
        **kwargs: 中间件参数 / Middleware parameters
    """
    app.add_middleware(AuditMiddleware, **kwargs)
