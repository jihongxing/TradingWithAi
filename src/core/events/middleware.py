"""
事件中间件 / Event Middleware

提供事件处理的横切关注点实现
Provides cross-cutting concerns implementation for event processing
"""
import logging
import time
from typing import Callable, Awaitable

from .bus import Event

logger = logging.getLogger(__name__)


class LoggingMiddleware:
    """
    日志中间件 / Logging Middleware
    
    用途: 记录事件接收、处理时间和错误
    Purpose: Log event received, processing time, and errors
    
    Example:
        >>> bus = EventBus()
        >>> bus.add_middleware(LoggingMiddleware())
    """
    
    def __init__(self, logger_name: str = "event_bus"):
        """
        初始化日志中间件 / Initialize logging middleware
        
        Args:
            logger_name: 日志器名称 / Logger name
        """
        self._logger = logging.getLogger(logger_name)
    
    async def __call__(
        self, 
        event: Event, 
        next_handler: Callable[[Event], Awaitable[None]]
    ) -> None:
        """
        处理事件 / Process event
        
        记录事件开始、结束和耗时
        Log event start, end, and duration
        
        Args:
            event: 事件对象 / Event object
            next_handler: 下一个处理器 / Next handler
        """
        start_time = time.perf_counter()
        
        self._logger.info(
            "Event received",
            extra={
                "event_id": event.event_id,
                "event_type": event.event_type.value,
                "source": event.source,
                "correlation_id": event.correlation_id,
            }
        )
        
        try:
            await next_handler(event)
            
            elapsed = (time.perf_counter() - start_time) * 1000
            self._logger.info(
                "Event processed",
                extra={
                    "event_id": event.event_id,
                    "event_type": event.event_type.value,
                    "duration_ms": f"{elapsed:.2f}",
                }
            )
        except Exception as e:
            elapsed = (time.perf_counter() - start_time) * 1000
            self._logger.error(
                "Event processing failed",
                extra={
                    "event_id": event.event_id,
                    "event_type": event.event_type.value,
                    "duration_ms": f"{elapsed:.2f}",
                    "error": str(e),
                },
                exc_info=True
            )
            raise
