"""
消息总线实现 / Message Bus Implementation

基于Redis Stream实现智能体间的消息传递。
Implements inter-agent message passing using Redis Stream.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from src.services.agent_framework.exceptions import (
    AgentErrorCode,
    CommunicationError,
)
from src.services.agent_framework.models import AgentMessage

logger = logging.getLogger(__name__)


class MessageBus:
    """
    消息总线 / Message Bus
    
    基于Redis Stream实现的消息总线，支持发布/订阅模式。
    Message bus implementation based on Redis Stream, supporting pub/sub pattern.
    
    Attributes:
        redis_client: Redis客户端 / Redis client
        stream_prefix: Stream名称前缀 / Stream name prefix
        consumer_group: 消费者组名称 / Consumer group name
    """
    
    def __init__(
        self,
        redis_client: Any = None,
        stream_prefix: str = "agent_framework",
        consumer_group: str = "agent_consumers"
    ):
        """
        初始化消息总线 / Initialize message bus
        
        Args:
            redis_client: Redis客户端实例 / Redis client instance
            stream_prefix: Stream名称前缀 / Stream name prefix
            consumer_group: 消费者组名称 / Consumer group name
        """
        self._redis = redis_client
        self._stream_prefix = stream_prefix
        self._consumer_group = consumer_group
        self._subscribers: Dict[str, List[Callable]] = {}
        self._running = False
        self._consumer_tasks: Dict[str, asyncio.Task] = {}
        # 内存队列用于无Redis时的测试 / In-memory queue for testing without Redis
        self._memory_queues: Dict[str, List[AgentMessage]] = {}
    
    def _get_stream_name(self, channel: str) -> str:
        """
        获取Stream名称 / Get stream name
        
        Args:
            channel: 通道名称 / Channel name
            
        Returns:
            完整的Stream名称 / Full stream name
        """
        return f"{self._stream_prefix}:{channel}"
    
    async def publish(
        self,
        channel: str,
        message: AgentMessage,
        max_len: int = 10000
    ) -> str:
        """
        发布消息 / Publish message
        
        将消息发布到指定通道。
        Publish message to specified channel.
        
        Args:
            channel: 目标通道 / Target channel
            message: 要发布的消息 / Message to publish
            max_len: Stream最大长度 / Maximum stream length
            
        Returns:
            消息ID / Message ID
            
        Raises:
            CommunicationError: 发布失败 / Publish failed
        """
        try:
            message_data = message.to_dict()
            message_json = json.dumps(message_data, default=str)
            
            if self._redis:
                # 使用Redis Stream / Use Redis Stream
                stream_name = self._get_stream_name(channel)
                message_id = await self._redis.xadd(
                    stream_name,
                    {"data": message_json},
                    maxlen=max_len
                )
                logger.debug(
                    f"Published message to {channel}: {message.message_id}"
                )
                return message_id
            else:
                # 使用内存队列 / Use in-memory queue
                if channel not in self._memory_queues:
                    self._memory_queues[channel] = []
                self._memory_queues[channel].append(message)
                
                # 触发订阅者 / Trigger subscribers
                if channel in self._subscribers:
                    for callback in self._subscribers[channel]:
                        try:
                            await callback(message)
                        except Exception as e:
                            logger.error(f"Subscriber callback error: {e}")
                
                logger.debug(
                    f"Published message to memory queue {channel}: {message.message_id}"
                )
                return message.message_id
                
        except Exception as e:
            logger.error(f"Failed to publish message: {e}")
            raise CommunicationError(
                message=f"Failed to publish message to {channel}: {str(e)}",
                code=AgentErrorCode.MESSAGE_DELIVERY_FAILED,
                details={"channel": channel, "error": str(e)},
            )
    
    async def subscribe(
        self,
        channel: str,
        callback: Callable[[AgentMessage], Any],
        consumer_name: Optional[str] = None
    ) -> None:
        """
        订阅通道 / Subscribe to channel
        
        订阅指定通道的消息。
        Subscribe to messages from specified channel.
        
        Args:
            channel: 要订阅的通道 / Channel to subscribe
            callback: 消息回调函数 / Message callback function
            consumer_name: 消费者名称 / Consumer name
        """
        if channel not in self._subscribers:
            self._subscribers[channel] = []
        self._subscribers[channel].append(callback)
        
        if self._redis:
            # 创建消费者组 / Create consumer group
            stream_name = self._get_stream_name(channel)
            try:
                await self._redis.xgroup_create(
                    stream_name,
                    self._consumer_group,
                    id="0",
                    mkstream=True
                )
            except Exception:
                # 组已存在 / Group already exists
                pass
            
            # 启动消费者任务 / Start consumer task
            if channel not in self._consumer_tasks:
                task = asyncio.create_task(
                    self._consume_loop(channel, consumer_name or "default")
                )
                self._consumer_tasks[channel] = task
        
        logger.info(f"Subscribed to channel: {channel}")
    
    async def unsubscribe(self, channel: str, callback: Callable) -> None:
        """
        取消订阅 / Unsubscribe
        
        取消订阅指定通道。
        Unsubscribe from specified channel.
        
        Args:
            channel: 要取消订阅的通道 / Channel to unsubscribe
            callback: 要移除的回调函数 / Callback function to remove
        """
        if channel in self._subscribers:
            if callback in self._subscribers[channel]:
                self._subscribers[channel].remove(callback)
            
            # 如果没有订阅者，停止消费者任务 / Stop consumer task if no subscribers
            if not self._subscribers[channel]:
                del self._subscribers[channel]
                if channel in self._consumer_tasks:
                    self._consumer_tasks[channel].cancel()
                    del self._consumer_tasks[channel]
        
        logger.info(f"Unsubscribed from channel: {channel}")
    
    async def acknowledge(self, channel: str, message_id: str) -> bool:
        """
        确认消息 / Acknowledge message
        
        确认消息已被处理。
        Acknowledge that message has been processed.
        
        Args:
            channel: 通道名称 / Channel name
            message_id: 消息ID / Message ID
            
        Returns:
            是否成功确认 / Whether acknowledgment was successful
        """
        if self._redis:
            try:
                stream_name = self._get_stream_name(channel)
                await self._redis.xack(
                    stream_name,
                    self._consumer_group,
                    message_id
                )
                return True
            except Exception as e:
                logger.error(f"Failed to acknowledge message: {e}")
                return False
        return True
    
    async def get_pending_messages(
        self,
        channel: str,
        count: int = 100
    ) -> List[AgentMessage]:
        """
        获取待处理消息 / Get pending messages
        
        获取指定通道的待处理消息。
        Get pending messages from specified channel.
        
        Args:
            channel: 通道名称 / Channel name
            count: 最大消息数量 / Maximum message count
            
        Returns:
            待处理消息列表 / List of pending messages
        """
        messages = []
        
        if self._redis:
            try:
                stream_name = self._get_stream_name(channel)
                pending = await self._redis.xpending_range(
                    stream_name,
                    self._consumer_group,
                    min="-",
                    max="+",
                    count=count
                )
                
                for item in pending:
                    msg_id = item["message_id"]
                    result = await self._redis.xrange(
                        stream_name,
                        min=msg_id,
                        max=msg_id
                    )
                    if result:
                        data = json.loads(result[0][1]["data"])
                        messages.append(AgentMessage.from_dict(data))
                        
            except Exception as e:
                logger.error(f"Failed to get pending messages: {e}")
        else:
            # 从内存队列获取 / Get from memory queue
            if channel in self._memory_queues:
                messages = self._memory_queues[channel][:count]
        
        return messages
    
    async def _consume_loop(self, channel: str, consumer_name: str) -> None:
        """
        消费循环 / Consume loop
        
        持续消费指定通道的消息。
        Continuously consume messages from specified channel.
        
        Args:
            channel: 通道名称 / Channel name
            consumer_name: 消费者名称 / Consumer name
        """
        stream_name = self._get_stream_name(channel)
        self._running = True
        
        while self._running:
            try:
                # 读取新消息 / Read new messages
                messages = await self._redis.xreadgroup(
                    self._consumer_group,
                    consumer_name,
                    {stream_name: ">"},
                    count=10,
                    block=1000
                )
                
                if messages:
                    for stream, stream_messages in messages:
                        for msg_id, msg_data in stream_messages:
                            try:
                                data = json.loads(msg_data["data"])
                                message = AgentMessage.from_dict(data)
                                
                                # 调用所有订阅者 / Call all subscribers
                                if channel in self._subscribers:
                                    for callback in self._subscribers[channel]:
                                        await callback(message)
                                
                                # 确认消息 / Acknowledge message
                                await self.acknowledge(channel, msg_id)
                                
                            except Exception as e:
                                logger.error(
                                    f"Error processing message {msg_id}: {e}"
                                )
                                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Consumer loop error: {e}")
                await asyncio.sleep(1)
        
        logger.info(f"Consumer loop stopped for channel: {channel}")
    
    async def close(self) -> None:
        """
        关闭消息总线 / Close message bus
        
        停止所有消费者任务并清理资源。
        Stop all consumer tasks and clean up resources.
        """
        self._running = False
        
        # 取消所有消费者任务 / Cancel all consumer tasks
        for task in self._consumer_tasks.values():
            task.cancel()
        
        # 等待任务完成 / Wait for tasks to complete
        if self._consumer_tasks:
            await asyncio.gather(
                *self._consumer_tasks.values(),
                return_exceptions=True
            )
        
        self._consumer_tasks.clear()
        self._subscribers.clear()
        self._memory_queues.clear()
        
        logger.info("Message bus closed")
