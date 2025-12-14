"""
中间件单元测试 / Middleware Unit Tests

测试事件总线中间件功能
Tests event bus middleware functionality
"""
import pytest
from typing import List

from src.core.events import EventType, Event, EventBus, LoggingMiddleware


class TestMiddleware:
    """中间件测试类 / Middleware test class"""
    
    @pytest.fixture
    def bus(self) -> EventBus:
        """创建新的EventBus实例 / Create new EventBus instance"""
        return EventBus()
    
    @pytest.mark.asyncio
    async def test_middleware_execution(self, bus: EventBus):
        """
        测试中间件执行 / Test middleware execution
        
        中间件按添加顺序包装，先添加的在外层
        Middleware wraps in order added, first added is outermost
        """
        execution_order: List[str] = []
        
        async def middleware1(event: Event, next_handler):
            execution_order.append("mw1_before")
            await next_handler(event)
            execution_order.append("mw1_after")
        
        async def middleware2(event: Event, next_handler):
            execution_order.append("mw2_before")
            await next_handler(event)
            execution_order.append("mw2_after")
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler(event: Event):
            execution_order.append("handler")
        
        bus.add_middleware(middleware1)
        bus.add_middleware(middleware2)
        
        await bus.publish(Event(event_type=EventType.SIGNAL_GENERATED))
        
        # 先添加的中间件在外层执行 / First added middleware executes outermost
        assert execution_order == [
            "mw1_before",
            "mw2_before",
            "handler",
            "mw2_after",
            "mw1_after",
        ]
    
    @pytest.mark.asyncio
    async def test_middleware_lifo_order(self, bus: EventBus):
        """
        测试中间件执行顺序 / Test middleware execution order
        
        Property 6: Middleware Execution Order
        先添加的中间件在外层，后添加的在内层靠近handler
        First added middleware is outermost, later added is closer to handler
        """
        order: List[int] = []
        
        # 添加3个中间件 / Add 3 middleware
        for i in range(1, 4):
            async def mw(event: Event, next_handler, num=i):
                order.append(num)
                await next_handler(event)
            bus.add_middleware(mw)
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler(event: Event):
            order.append(0)  # handler标记为0 / handler marked as 0
        
        await bus.publish(Event(event_type=EventType.SIGNAL_GENERATED))
        
        # 先添加的中间件先执行(外层) / First added middleware executes first (outermost)
        assert order == [1, 2, 3, 0]
    
    @pytest.mark.asyncio
    async def test_logging_middleware(self, bus: EventBus, caplog):
        """
        测试日志中间件 / Test logging middleware
        """
        import logging
        caplog.set_level(logging.INFO)
        
        logging_mw = LoggingMiddleware(logger_name="test_event_bus")
        bus.add_middleware(logging_mw)
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler(event: Event):
            pass
        
        event = Event(
            event_type=EventType.SIGNAL_GENERATED,
            source="test",
        )
        await bus.publish(event)
        
        # 验证日志记录 / Verify logging
        assert any("Event received" in record.message for record in caplog.records)
        assert any("Event processed" in record.message for record in caplog.records)
    
    @pytest.mark.asyncio
    async def test_middleware_can_modify_event(self, bus: EventBus):
        """
        测试中间件可以修改事件 / Test middleware can modify event
        """
        received_payload = []
        
        async def enriching_middleware(event: Event, next_handler):
            event.payload["enriched"] = True
            await next_handler(event)
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler(event: Event):
            received_payload.append(event.payload.copy())
        
        bus.add_middleware(enriching_middleware)
        
        await bus.publish(Event(
            event_type=EventType.SIGNAL_GENERATED,
            payload={"original": True},
        ))
        
        assert received_payload[0]["enriched"] is True
        assert received_payload[0]["original"] is True
