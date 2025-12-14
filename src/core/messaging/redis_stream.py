"""
Redis Stream 消息总线实现 / Redis Stream Message Bus Implementation

提供基于Redis Stream的发布/订阅消息传递
Provides publish/subscribe messaging based on Redis Stream
"""

import asyncio
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List, Callable, Awaitable
import uuid

logger = logging.getLogger(__name__)


@dataclass
class StreamMessage:
    """
    流消息数据结构 / Stream Message Data Structure
    
    Attributes:
        message_id: 消息ID / Message ID
        stream: 流名称 / Stream name
        data: 消息数据 / Message data
        timestamp: 时间戳 / Timestamp
        trace_id: 追踪ID / Trace ID
    """
    stream: str
    data: Dict[str, Any]
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    trace_id: str = ""
    
    def to_redis_data(self) -> Dict[str, str]:
        """
        转换为Redis存储格式 / Convert to Redis storage format
        """
        return {
            "message_id": self.message_id,
            "data": json.dumps(self.data),
            "timestamp": self.timestamp.isoformat(),
            "trace_id": self.trace_id,
        }
    
    @classmethod
    def from_redis_data(cls, stream: str, redis_id: str, data: Dict[bytes, bytes]) -> "StreamMessage":
        """
        从Redis数据创建 / Create from Redis data
        """
        decoded = {k.decode(): v.decode() for k, v in data.items()}
        return cls(
            stream=stream,
            message_id=decoded.get("message_id", redis_id),
            data=json.loads(decoded.get("data", "{}")),
            timestamp=datetime.fromisoformat(decoded["timestamp"]) if "timestamp" in decoded else datetime.now(timezone.utc),
            trace_id=decoded.get("trace_id", ""),
        )


@dataclass
class ConsumerGroup:
    """
    消费者组配置 / Consumer Group Configuration
    
    Attributes:
        name: 组名称 / Group name
        consumer_name: 消费者名称 / Consumer name
        streams: 订阅的流列表 / Subscribed streams
    """
    name: str
    consumer_name: str
    streams: List[str] = field(default_factory=list)


# 消息处理器类型 / Message handler type
MessageHandler = Callable[[StreamMessage], Awaitable[None]]


class RedisStreamBus:
    """
    Redis Stream 消息总线 / Redis Stream Message Bus
    
    提供基于Redis Stream的消息发布和订阅功能
    Provides message publishing and subscription based on Redis Stream
    
    Features:
        - 消费者组支持 / Consumer group support
        - 连接池管理 / Connection pool management
        - 错误处理和重试 / Error handling and retry
        - 消息确认 / Message acknowledgment
        
    Example:
        >>> bus = RedisStreamBus(redis_url="redis://localhost:6379")
        >>> await bus.connect()
        >>> await bus.publish("signals", {"symbol": "AAPL", "action": "buy"})
        >>> await bus.subscribe("signals", handler, group="signal_processors")
    """
    
    def __init__(
        self,
        redis_url: str = "redis://localhost:6379",
        max_connections: int = 10,
        decode_responses: bool = False
    ):
        """
        初始化消息总线 / Initialize message bus
        
        Args:
            redis_url: Redis连接URL / Redis connection URL
            max_connections: 最大连接数 / Maximum connections
            decode_responses: 是否解码响应 / Whether to decode responses
        """
        self._redis_url = redis_url
        self._max_connections = max_connections
        self._decode_responses = decode_responses
        self._redis: Optional[Any] = None
        self._handlers: Dict[str, List[MessageHandler]] = {}
        self._running = False
        self._consumer_tasks: List[asyncio.Task] = []
    
    async def connect(self) -> None:
        """
        建立Redis连接 / Establish Redis connection
        """
        try:
            import redis.asyncio as redis
            self._redis = redis.from_url(
                self._redis_url,
                max_connections=self._max_connections,
                decode_responses=self._decode_responses
            )
            # 测试连接 / Test connection
            await self._redis.ping()
            logger.info(f"Connected to Redis: {self._redis_url}")
        except ImportError:
            logger.warning("redis package not installed, using mock mode")
            self._redis = MockRedis()
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            # 使用Mock模式 / Use mock mode
            self._redis = MockRedis()
    
    async def disconnect(self) -> None:
        """
        断开Redis连接 / Disconnect from Redis
        """
        self._running = False
        
        # 取消所有消费者任务 / Cancel all consumer tasks
        for task in self._consumer_tasks:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        if self._redis and hasattr(self._redis, 'close'):
            await self._redis.close()
        
        logger.info("Disconnected from Redis")
    
    async def publish(
        self,
        stream: str,
        data: Dict[str, Any],
        trace_id: str = "",
        maxlen: int = 10000
    ) -> str:
        """
        发布消息到流 / Publish message to stream
        
        Args:
            stream: 流名称 / Stream name
            data: 消息数据 / Message data
            trace_id: 追踪ID / Trace ID
            maxlen: 流最大长度 / Stream max length
            
        Returns:
            str: 消息ID / Message ID
        """
        if not self._redis:
            await self.connect()
        
        message = StreamMessage(
            stream=stream,
            data=data,
            trace_id=trace_id or str(uuid.uuid4()),
        )
        
        try:
            redis_id = await self._redis.xadd(
                stream,
                message.to_redis_data(),
                maxlen=maxlen
            )
            logger.debug(f"Published message to {stream}: {redis_id}")
            return redis_id.decode() if isinstance(redis_id, bytes) else str(redis_id)
        except Exception as e:
            logger.error(f"Failed to publish message to {stream}: {e}")
            raise
    
    async def subscribe(
        self,
        stream: str,
        handler: MessageHandler,
        group: Optional[str] = None,
        consumer: Optional[str] = None,
        start_id: str = ">"
    ) -> None:
        """
        订阅流 / Subscribe to stream
        
        Args:
            stream: 流名称 / Stream name
            handler: 消息处理器 / Message handler
            group: 消费者组名称 / Consumer group name
            consumer: 消费者名称 / Consumer name
            start_id: 起始ID / Start ID
        """
        if stream not in self._handlers:
            self._handlers[stream] = []
        self._handlers[stream].append(handler)
        
        if group:
            # 创建消费者组 / Create consumer group
            await self._ensure_consumer_group(stream, group)
            
            # 启动消费者任务 / Start consumer task
            task = asyncio.create_task(
                self._consume_group(stream, group, consumer or f"consumer-{uuid.uuid4()}", start_id)
            )
            self._consumer_tasks.append(task)
    
    async def _ensure_consumer_group(self, stream: str, group: str) -> None:
        """
        确保消费者组存在 / Ensure consumer group exists
        """
        try:
            await self._redis.xgroup_create(stream, group, id="0", mkstream=True)
            logger.info(f"Created consumer group {group} for stream {stream}")
        except Exception as e:
            # 组已存在 / Group already exists
            if "BUSYGROUP" not in str(e):
                logger.warning(f"Failed to create consumer group: {e}")
    
    async def _consume_group(
        self,
        stream: str,
        group: str,
        consumer: str,
        start_id: str
    ) -> None:
        """
        消费者组消费循环 / Consumer group consumption loop
        """
        self._running = True
        
        while self._running:
            try:
                # 读取消息 / Read messages
                messages = await self._redis.xreadgroup(
                    group,
                    consumer,
                    {stream: start_id},
                    count=10,
                    block=1000
                )
                
                if messages:
                    for stream_name, stream_messages in messages:
                        stream_name = stream_name.decode() if isinstance(stream_name, bytes) else stream_name
                        for redis_id, data in stream_messages:
                            redis_id = redis_id.decode() if isinstance(redis_id, bytes) else redis_id
                            message = StreamMessage.from_redis_data(stream_name, redis_id, data)
                            
                            # 调用处理器 / Call handlers
                            await self._dispatch_message(stream_name, message)
                            
                            # 确认消息 / Acknowledge message
                            await self._redis.xack(stream_name, group, redis_id)
                            
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in consumer loop: {e}")
                await asyncio.sleep(1)
    
    async def _dispatch_message(self, stream: str, message: StreamMessage) -> None:
        """
        分发消息到处理器 / Dispatch message to handlers
        """
        handlers = self._handlers.get(stream, [])
        for handler in handlers:
            try:
                await handler(message)
            except Exception as e:
                logger.error(f"Handler error for stream {stream}: {e}")
    
    async def get_stream_info(self, stream: str) -> Dict[str, Any]:
        """
        获取流信息 / Get stream info
        """
        if not self._redis:
            return {}
        
        try:
            info = await self._redis.xinfo_stream(stream)
            return info
        except Exception:
            return {}
    
    async def get_pending_count(self, stream: str, group: str) -> int:
        """
        获取待处理消息数量 / Get pending message count
        """
        if not self._redis:
            return 0
        
        try:
            pending = await self._redis.xpending(stream, group)
            return pending.get("pending", 0) if isinstance(pending, dict) else 0
        except Exception:
            return 0


class MockRedis:
    """
    Mock Redis 实现 / Mock Redis Implementation
    
    用于测试和无Redis环境
    For testing and environments without Redis
    """
    
    def __init__(self):
        self._streams: Dict[str, List[tuple]] = {}
        self._groups: Dict[str, Dict[str, Any]] = {}
        self._counter = 0
    
    async def ping(self) -> bool:
        return True
    
    async def xadd(self, stream: str, data: Dict, maxlen: int = None) -> str:
        if stream not in self._streams:
            self._streams[stream] = []
        
        self._counter += 1
        msg_id = f"{self._counter}-0"
        self._streams[stream].append((msg_id, data))
        
        if maxlen and len(self._streams[stream]) > maxlen:
            self._streams[stream] = self._streams[stream][-maxlen:]
        
        return msg_id
    
    async def xgroup_create(self, stream: str, group: str, id: str = "0", mkstream: bool = False) -> None:
        if stream not in self._groups:
            self._groups[stream] = {}
        if group in self._groups[stream]:
            raise Exception("BUSYGROUP Consumer Group name already exists")
        self._groups[stream][group] = {"last_id": id}
    
    async def xreadgroup(
        self,
        group: str,
        consumer: str,
        streams: Dict[str, str],
        count: int = 1,
        block: int = 0
    ) -> List:
        result = []
        for stream, start_id in streams.items():
            if stream in self._streams:
                messages = []
                for msg_id, data in self._streams[stream]:
                    # 简化处理 / Simplified handling
                    encoded_data = {k.encode(): v.encode() if isinstance(v, str) else str(v).encode() for k, v in data.items()}
                    messages.append((msg_id.encode(), encoded_data))
                if messages:
                    result.append((stream.encode(), messages[-count:]))
        
        if not result and block > 0:
            await asyncio.sleep(block / 1000)
        
        return result
    
    async def xack(self, stream: str, group: str, message_id: str) -> int:
        return 1
    
    async def xinfo_stream(self, stream: str) -> Dict:
        return {"length": len(self._streams.get(stream, []))}
    
    async def xpending(self, stream: str, group: str) -> Dict:
        return {"pending": 0}
    
    async def close(self) -> None:
        pass
