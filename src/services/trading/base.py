"""
交易服务基类 / Trading Service Base Class

提供交易微服务的通用功能
Provides common functionality for trading microservices
"""

import asyncio
import logging
import uuid
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Callable, Awaitable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


# 追踪ID上下文变量 / Trace ID context variable
_trace_id_var: Optional[str] = None


def get_trace_id() -> str:
    """
    获取当前追踪ID / Get current trace ID
    
    Returns:
        str: 追踪ID / Trace ID
    """
    global _trace_id_var
    return _trace_id_var or str(uuid.uuid4())


def set_trace_id(trace_id: str) -> None:
    """
    设置当前追踪ID / Set current trace ID
    
    Args:
        trace_id: 追踪ID / Trace ID
    """
    global _trace_id_var
    _trace_id_var = trace_id


@dataclass
class HealthStatus:
    """
    健康状态数据结构 / Health Status Data Structure
    
    Attributes:
        status: 状态 (healthy/unhealthy/degraded) / Status
        service_name: 服务名称 / Service name
        version: 服务版本 / Service version
        uptime_seconds: 运行时间(秒) / Uptime in seconds
        checks: 各组件检查结果 / Component check results
        timestamp: 检查时间 / Check time
    """
    status: str  # healthy, unhealthy, degraded
    service_name: str
    version: str = "1.0.0"
    uptime_seconds: float = 0.0
    checks: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "status": self.status,
            "service_name": self.service_name,
            "version": self.version,
            "uptime_seconds": self.uptime_seconds,
            "checks": self.checks,
            "timestamp": self.timestamp.isoformat(),
        }


class TraceIdMiddleware(BaseHTTPMiddleware):
    """
    追踪ID中间件 / Trace ID Middleware
    
    从请求头提取或生成追踪ID，并传播到响应头
    Extracts or generates trace ID from request headers and propagates to response
    """
    
    TRACE_ID_HEADER = "X-Trace-ID"
    REQUEST_ID_HEADER = "X-Request-ID"
    
    async def dispatch(
        self,
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """
        处理请求 / Handle request
        """
        # 从请求头获取或生成追踪ID / Get or generate trace ID from headers
        trace_id = request.headers.get(self.TRACE_ID_HEADER) or str(uuid.uuid4())
        request_id = request.headers.get(self.REQUEST_ID_HEADER) or str(uuid.uuid4())
        
        # 设置上下文 / Set context
        set_trace_id(trace_id)
        
        # 存储到请求状态 / Store in request state
        request.state.trace_id = trace_id
        request.state.request_id = request_id
        
        # 记录请求开始 / Log request start
        logger.info(
            f"Request started",
            extra={
                "trace_id": trace_id,
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
            }
        )
        
        # 调用下一个处理器 / Call next handler
        response = await call_next(request)
        
        # 添加追踪ID到响应头 / Add trace ID to response headers
        response.headers[self.TRACE_ID_HEADER] = trace_id
        response.headers[self.REQUEST_ID_HEADER] = request_id
        
        return response


class BaseTradingService(ABC):
    """
    交易服务基类 / Trading Service Base Class
    
    提供交易微服务的通用功能:
    - 健康检查 / Health check
    - 追踪ID传播 / Trace ID propagation
    - 生命周期管理 / Lifecycle management
    
    Example:
        >>> class SignalService(BaseTradingService):
        ...     @property
        ...     def service_name(self) -> str:
        ...         return "signal-service"
        ...     
        ...     async def _check_dependencies(self) -> Dict[str, Dict[str, Any]]:
        ...         return {"redis": {"status": "healthy"}}
    """
    
    def __init__(self, version: str = "1.0.0"):
        """
        初始化服务 / Initialize service
        
        Args:
            version: 服务版本 / Service version
        """
        self._version = version
        self._start_time: Optional[datetime] = None
        self._is_running = False
    
    @property
    @abstractmethod
    def service_name(self) -> str:
        """
        服务名称 / Service name
        """
        pass
    
    @property
    def version(self) -> str:
        """
        服务版本 / Service version
        """
        return self._version
    
    @property
    def is_running(self) -> bool:
        """
        服务是否运行中 / Whether service is running
        """
        return self._is_running
    
    @property
    def uptime_seconds(self) -> float:
        """
        运行时间(秒) / Uptime in seconds
        """
        if not self._start_time:
            return 0.0
        return (datetime.now(timezone.utc) - self._start_time).total_seconds()
    
    async def start(self) -> None:
        """
        启动服务 / Start service
        """
        logger.info(f"Starting {self.service_name} v{self._version}")
        self._start_time = datetime.now(timezone.utc)
        self._is_running = True
        await self._on_start()
        logger.info(f"{self.service_name} started successfully")
    
    async def stop(self) -> None:
        """
        停止服务 / Stop service
        """
        logger.info(f"Stopping {self.service_name}")
        self._is_running = False
        await self._on_stop()
        logger.info(f"{self.service_name} stopped")
    
    async def health_check(self) -> HealthStatus:
        """
        执行健康检查 / Execute health check
        
        Returns:
            HealthStatus: 健康状态 / Health status
        """
        checks = await self._check_dependencies()
        
        # 确定整体状态 / Determine overall status
        all_healthy = all(
            check.get("status") == "healthy"
            for check in checks.values()
        )
        any_unhealthy = any(
            check.get("status") == "unhealthy"
            for check in checks.values()
        )
        
        if all_healthy:
            status = "healthy"
        elif any_unhealthy:
            status = "unhealthy"
        else:
            status = "degraded"
        
        return HealthStatus(
            status=status,
            service_name=self.service_name,
            version=self._version,
            uptime_seconds=self.uptime_seconds,
            checks=checks,
        )
    
    @abstractmethod
    async def _check_dependencies(self) -> Dict[str, Dict[str, Any]]:
        """
        检查依赖服务 / Check dependency services
        
        Returns:
            Dict[str, Dict[str, Any]]: 各依赖的检查结果 / Check results for each dependency
        """
        pass
    
    async def _on_start(self) -> None:
        """
        启动时的钩子方法 / Hook method on start
        
        子类可重写此方法执行启动逻辑
        Subclasses can override this method for startup logic
        """
        pass
    
    async def _on_stop(self) -> None:
        """
        停止时的钩子方法 / Hook method on stop
        
        子类可重写此方法执行清理逻辑
        Subclasses can override this method for cleanup logic
        """
        pass
    
    @asynccontextmanager
    async def trace_context(self, trace_id: Optional[str] = None):
        """
        追踪上下文管理器 / Trace context manager
        
        Args:
            trace_id: 追踪ID(可选) / Trace ID (optional)
            
        Yields:
            str: 追踪ID / Trace ID
        """
        original_trace_id = get_trace_id()
        new_trace_id = trace_id or str(uuid.uuid4())
        set_trace_id(new_trace_id)
        try:
            yield new_trace_id
        finally:
            set_trace_id(original_trace_id)


class CircuitBreaker:
    """
    熔断器实现 / Circuit Breaker Implementation
    
    实现熔断器模式，防止级联故障
    Implements circuit breaker pattern to prevent cascading failures
    
    States:
        - CLOSED: 正常状态，允许请求 / Normal state, allows requests
        - OPEN: 熔断状态，拒绝请求 / Open state, rejects requests
        - HALF_OPEN: 半开状态，允许部分请求测试 / Half-open state, allows test requests
    """
    
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"
    
    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        half_open_max_calls: int = 3
    ):
        """
        初始化熔断器 / Initialize circuit breaker
        
        Args:
            failure_threshold: 失败阈值 / Failure threshold
            recovery_timeout: 恢复超时(秒) / Recovery timeout in seconds
            half_open_max_calls: 半开状态最大调用数 / Max calls in half-open state
        """
        self._failure_threshold = failure_threshold
        self._recovery_timeout = recovery_timeout
        self._half_open_max_calls = half_open_max_calls
        
        self._state = self.CLOSED
        self._failure_count = 0
        self._last_failure_time: Optional[datetime] = None
        self._half_open_calls = 0
    
    @property
    def state(self) -> str:
        """当前状态 / Current state"""
        self._check_state_transition()
        return self._state
    
    @property
    def is_open(self) -> bool:
        """是否处于熔断状态 / Whether in open state"""
        return self.state == self.OPEN
    
    def _check_state_transition(self) -> None:
        """
        检查状态转换 / Check state transition
        """
        if self._state == self.OPEN and self._last_failure_time:
            elapsed = (datetime.now(timezone.utc) - self._last_failure_time).total_seconds()
            if elapsed >= self._recovery_timeout:
                self._state = self.HALF_OPEN
                self._half_open_calls = 0
                logger.info("Circuit breaker transitioned to HALF_OPEN")
    
    def record_success(self) -> None:
        """
        记录成功 / Record success
        """
        if self._state == self.HALF_OPEN:
            self._half_open_calls += 1
            if self._half_open_calls >= self._half_open_max_calls:
                self._state = self.CLOSED
                self._failure_count = 0
                logger.info("Circuit breaker transitioned to CLOSED")
        elif self._state == self.CLOSED:
            self._failure_count = 0
    
    def record_failure(self) -> None:
        """
        记录失败 / Record failure
        """
        self._failure_count += 1
        self._last_failure_time = datetime.now(timezone.utc)
        
        if self._state == self.HALF_OPEN:
            self._state = self.OPEN
            logger.warning("Circuit breaker transitioned to OPEN from HALF_OPEN")
        elif self._state == self.CLOSED and self._failure_count >= self._failure_threshold:
            self._state = self.OPEN
            logger.warning(f"Circuit breaker transitioned to OPEN after {self._failure_count} failures")
    
    def reset(self) -> None:
        """
        重置熔断器 / Reset circuit breaker
        """
        self._state = self.CLOSED
        self._failure_count = 0
        self._last_failure_time = None
        self._half_open_calls = 0
        logger.info("Circuit breaker reset to CLOSED")
