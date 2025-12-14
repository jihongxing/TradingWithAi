"""
事件总线实现 / Event Bus Implementation

提供基于发布/订阅模式的事件通信机制
Provides publish/subscribe based event communication mechanism
"""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Dict, List, Any, Awaitable
import asyncio
import uuid
import logging

from .types import EventType

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    """获取当前UTC时间 / Get current UTC time"""
    return datetime.now(timezone.utc)


@dataclass
class Event:
    """
    事件基类 / Event Base Class
    
    用途: 封装事件数据和元信息
    Purpose: Encapsulate event data and metadata
    
    Fields:
        event_type: 事件类型 / Event type
        payload: 事件数据 / Event payload
        event_id: 事件唯一ID(自动生成) / Event unique ID (auto-generated)
        timestamp: 事件时间戳(自动生成) / Event timestamp (auto-generated)
        source: 事件来源 / Event source
        correlation_id: 关联ID(用于追踪) / Correlation ID (for tracing)
    """
    event_type: EventType
    payload: Dict[str, Any] = field(default_factory=dict)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=_utc_now)
    source: str = ""
    correlation_id: str = ""


# 类型别名 / Type aliases
EventHandler = Callable[[Event], Awaitable[None]]
Middleware = Callable[[Event, Callable[[Event], Awaitable[None]]], Awaitable[None]]


class EventBus:
    """
    事件总线 / Event Bus
    
    用途: 管理事件的发布和订阅
    Purpose: Manage event publishing and subscription
    
    Features:
        - 装饰器订阅 / Decorator-based subscription
        - 中间件支持 / Middleware support
        - 错误隔离 / Error isolation
        
    Example:
        >>> bus = EventBus()
        >>> @bus.subscribe(EventType.SIGNAL_GENERATED)
        ... async def handle_signal(event: Event):
        ...     print(f"Received signal: {event.payload}")
        >>> await bus.publish(Event(
        ...     event_type=EventType.SIGNAL_GENERATED,
        ...     payload={"symbol": "AAPL"}
        ... ))
    """
    
    def __init__(self):
        """初始化事件总线 / Initialize event bus"""
        self._handlers: Dict[EventType, List[EventHandler]] = {}
        self._middleware: List[Middleware] = []
    
    def subscribe(self, event_type: EventType):
        """
        订阅装饰器 / Subscribe decorator
        
        用法 / Usage:
            @bus.subscribe(EventType.SIGNAL_GENERATED)
            async def handle_signal(event: Event):
                ...
                
        Args:
            event_type: 要订阅的事件类型 / Event type to subscribe to
            
        Returns:
            装饰器函数 / Decorator function
        """
        def decorator(handler: EventHandler) -> EventHandler:
            if event_type not in self._handlers:
                self._handlers[event_type] = []
            self._handlers[event_type].append(handler)
            return handler
        return decorator
    
    def add_middleware(self, middleware: Middleware) -> None:
        """
        添加中间件 / Add middleware
        
        中间件按LIFO顺序执行(后添加的先执行)
        Middleware executes in LIFO order (last added executes first)
        
        Args:
            middleware: 中间件函数 / Middleware function
        """
        self._middleware.append(middleware)
    
    async def publish(self, event: Event) -> None:
        """
        发布事件 / Publish event
        
        执行中间件链后调用所有订阅者
        Execute middleware chain then call all subscribers
        
        Args:
            event: 要发布的事件 / Event to publish
        """
        async def dispatch(evt: Event) -> None:
            """分发事件到所有处理器 / Dispatch event to all handlers"""
            handlers = self._handlers.get(evt.event_type, [])
            results = await asyncio.gather(
                *[self._safe_call(h, evt) for h in handlers],
                return_exceptions=True
            )
            # 记录失败的处理器 / Log failed handlers
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(
                        f"Handler failed for {evt.event_type.value}: {result}",
                        exc_info=result
                    )
        
        # 构建中间件链 / Build middleware chain
        handler = dispatch
        for mw in reversed(self._middleware):
            handler = self._wrap_middleware(mw, handler)
        
        await handler(event)
    
    async def _safe_call(self, handler: EventHandler, event: Event) -> Any:
        """
        安全调用处理器 / Safely call handler
        
        捕获异常避免影响其他处理器
        Catch exceptions to avoid affecting other handlers
        """
        try:
            return await handler(event)
        except Exception as e:
            return e
    
    def _wrap_middleware(
        self, 
        middleware: Middleware, 
        next_handler: Callable[[Event], Awaitable[None]]
    ) -> Callable[[Event], Awaitable[None]]:
        """
        包装中间件 / Wrap middleware
        
        创建中间件调用链
        Create middleware call chain
        """
        async def wrapped(event: Event) -> None:
            await middleware(event, next_handler)
        return wrapped
    
    def get_handlers(self, event_type: EventType) -> List[EventHandler]:
        """
        获取事件处理器列表 / Get event handlers list
        
        Args:
            event_type: 事件类型 / Event type
            
        Returns:
            处理器列表 / List of handlers
        """
        return self._handlers.get(event_type, [])
    
    def clear(self) -> None:
        """清除所有订阅和中间件 / Clear all subscriptions and middleware"""
        self._handlers.clear()
        self._middleware.clear()


# 全局事件总线实例 / Global event bus instance
event_bus = EventBus()
