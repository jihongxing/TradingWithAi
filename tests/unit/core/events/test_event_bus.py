"""
事件总线单元测试 / Event Bus Unit Tests

测试事件总线的订阅、发布和中间件功能
Tests event bus subscription, publishing, and middleware functionality
"""
import pytest
import asyncio
from datetime import datetime
from hypothesis import given, settings
from hypothesis import strategies as st

from src.core.events import EventType, Event, EventBus


class TestEvent:
    """Event测试类 / Event test class"""
    
    def test_create_event(self):
        """
        测试创建Event / Test creating Event
        """
        event = Event(
            event_type=EventType.SIGNAL_GENERATED,
            payload={"symbol": "AAPL"},
        )
        
        assert event.event_type == EventType.SIGNAL_GENERATED
        assert event.payload == {"symbol": "AAPL"}
        assert event.event_id is not None
        assert event.timestamp is not None
    
    @given(st.integers(min_value=1, max_value=100))
    @settings(max_examples=100)
    @pytest.mark.property
    def test_event_id_uniqueness(self, count: int):
        """
        测试Event ID唯一性 / Test Event ID uniqueness
        
        Property 3: Event ID Uniqueness
        """
        events = [
            Event(event_type=EventType.SIGNAL_GENERATED)
            for _ in range(count)
        ]
        
        ids = [e.event_id for e in events]
        assert len(ids) == len(set(ids))  # 所有ID应该唯一 / All IDs should be unique
    
    def test_event_auto_timestamp(self):
        """
        测试Event自动生成时间戳 / Test Event auto-generates timestamp
        """
        from datetime import timezone
        before = datetime.now(timezone.utc)
        event = Event(event_type=EventType.SIGNAL_GENERATED)
        after = datetime.now(timezone.utc)
        
        assert before <= event.timestamp <= after


class TestEventBus:
    """EventBus测试类 / EventBus test class"""
    
    @pytest.fixture
    def bus(self) -> EventBus:
        """创建新的EventBus实例 / Create new EventBus instance"""
        return EventBus()
    
    @pytest.mark.asyncio
    async def test_subscribe_and_publish(self, bus: EventBus):
        """
        测试订阅和发布 / Test subscribe and publish
        """
        received_events = []
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler(event: Event):
            received_events.append(event)
        
        event = Event(
            event_type=EventType.SIGNAL_GENERATED,
            payload={"symbol": "AAPL"},
        )
        await bus.publish(event)
        
        assert len(received_events) == 1
        assert received_events[0].event_id == event.event_id
    
    @pytest.mark.asyncio
    async def test_multiple_subscribers(self, bus: EventBus):
        """
        测试多个订阅者 / Test multiple subscribers
        
        Property 4: Event Delivery to All Subscribers
        """
        received_1 = []
        received_2 = []
        received_3 = []
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler1(event: Event):
            received_1.append(event)
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler2(event: Event):
            received_2.append(event)
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler3(event: Event):
            received_3.append(event)
        
        event = Event(event_type=EventType.SIGNAL_GENERATED)
        await bus.publish(event)
        
        # 所有订阅者都应该收到事件 / All subscribers should receive event
        assert len(received_1) == 1
        assert len(received_2) == 1
        assert len(received_3) == 1
    
    @pytest.mark.asyncio
    async def test_handler_isolation(self, bus: EventBus):
        """
        测试处理器隔离 / Test handler isolation
        
        Property 5: Event Handler Isolation
        """
        received_before = []
        received_after = []
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler_before(event: Event):
            received_before.append(event)
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def failing_handler(event: Event):
            raise ValueError("Intentional failure")
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler_after(event: Event):
            received_after.append(event)
        
        event = Event(event_type=EventType.SIGNAL_GENERATED)
        await bus.publish(event)  # 不应该抛出异常 / Should not raise
        
        # 其他处理器应该正常执行 / Other handlers should execute normally
        assert len(received_before) == 1
        assert len(received_after) == 1
    
    @pytest.mark.asyncio
    async def test_no_subscribers(self, bus: EventBus):
        """
        测试无订阅者 / Test no subscribers
        """
        event = Event(event_type=EventType.SIGNAL_GENERATED)
        await bus.publish(event)  # 不应该抛出异常 / Should not raise
    
    @pytest.mark.asyncio
    async def test_different_event_types(self, bus: EventBus):
        """
        测试不同事件类型 / Test different event types
        """
        signal_events = []
        order_events = []
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def signal_handler(event: Event):
            signal_events.append(event)
        
        @bus.subscribe(EventType.ORDER_CREATED)
        async def order_handler(event: Event):
            order_events.append(event)
        
        await bus.publish(Event(event_type=EventType.SIGNAL_GENERATED))
        await bus.publish(Event(event_type=EventType.ORDER_CREATED))
        
        assert len(signal_events) == 1
        assert len(order_events) == 1
    
    def test_get_handlers(self, bus: EventBus):
        """
        测试获取处理器列表 / Test getting handlers list
        """
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler1(event: Event):
            pass
        
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler2(event: Event):
            pass
        
        handlers = bus.get_handlers(EventType.SIGNAL_GENERATED)
        assert len(handlers) == 2
    
    def test_clear(self, bus: EventBus):
        """
        测试清除订阅 / Test clearing subscriptions
        """
        @bus.subscribe(EventType.SIGNAL_GENERATED)
        async def handler(event: Event):
            pass
        
        bus.clear()
        
        handlers = bus.get_handlers(EventType.SIGNAL_GENERATED)
        assert len(handlers) == 0
