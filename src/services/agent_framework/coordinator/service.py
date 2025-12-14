"""
协调器服务实现 / Coordinator Service Implementation

负责智能体间的消息路由和协调。
Responsible for message routing and coordination between agents.
"""

import asyncio
import logging
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from src.services.agent_framework.coordinator.message_bus import MessageBus
from src.services.agent_framework.exceptions import (
    AgentErrorCode,
    CommunicationError,
)
from src.services.agent_framework.interfaces import CoordinatorInterface
from src.services.agent_framework.models import AgentMessage

logger = logging.getLogger(__name__)


# 默认重试配置 / Default retry configuration
DEFAULT_RETRY_CONFIG = {
    "max_retries": 3,
    "base_delay_ms": 100,
    "max_delay_ms": 5000,
    "exponential_base": 2,
}


class CoordinatorService(CoordinatorInterface):
    """
    协调器服务 / Coordinator Service
    
    实现智能体间的消息路由、广播和负载均衡。
    Implements message routing, broadcasting, and load balancing between agents.
    
    Attributes:
        message_bus: 消息总线实例 / Message bus instance
        agent_channels: 智能体通道映射 / Agent channel mapping
        retry_config: 重试配置 / Retry configuration
    """
    
    def __init__(
        self,
        message_bus: Optional[MessageBus] = None,
        redis_client: Any = None,
        retry_config: Optional[Dict[str, Any]] = None,
        on_failure_callback: Optional[Callable[[str, AgentMessage, Exception], Any]] = None
    ):
        """
        初始化协调器服务 / Initialize coordinator service
        
        Args:
            message_bus: 消息总线实例 / Message bus instance
            redis_client: Redis客户端(用于创建消息总线) / Redis client (for creating message bus)
            retry_config: 重试配置 / Retry configuration
            on_failure_callback: 持续失败时的回调 / Callback on persistent failure
        """
        self._message_bus = message_bus or MessageBus(redis_client=redis_client)
        self._agent_channels: Dict[str, str] = {}
        self._agent_instances: Dict[str, List[str]] = {}  # agent_id -> [instance_ids]
        self._instance_load: Dict[str, int] = {}  # instance_id -> current_load
        self._retry_config = retry_config or DEFAULT_RETRY_CONFIG
        self._on_failure_callback = on_failure_callback
        self._load_threshold = 100  # 负载阈值 / Load threshold
    
    def register_agent_channel(self, agent_id: str, channel: str) -> None:
        """
        注册智能体通道 / Register agent channel
        
        将智能体ID与通道关联。
        Associate agent ID with channel.
        
        Args:
            agent_id: 智能体ID / Agent ID
            channel: 通道名称 / Channel name
        """
        self._agent_channels[agent_id] = channel
        logger.info(f"Registered channel {channel} for agent {agent_id}")
    
    def unregister_agent_channel(self, agent_id: str) -> None:
        """
        注销智能体通道 / Unregister agent channel
        
        移除智能体ID与通道的关联。
        Remove association between agent ID and channel.
        
        Args:
            agent_id: 智能体ID / Agent ID
        """
        if agent_id in self._agent_channels:
            del self._agent_channels[agent_id]
            logger.info(f"Unregistered channel for agent {agent_id}")
    
    def register_agent_instance(self, agent_id: str, instance_id: str) -> None:
        """
        注册智能体实例 / Register agent instance
        
        注册智能体的一个实例用于负载均衡。
        Register an agent instance for load balancing.
        
        Args:
            agent_id: 智能体ID / Agent ID
            instance_id: 实例ID / Instance ID
        """
        if agent_id not in self._agent_instances:
            self._agent_instances[agent_id] = []
        self._agent_instances[agent_id].append(instance_id)
        self._instance_load[instance_id] = 0
        logger.info(f"Registered instance {instance_id} for agent {agent_id}")
    
    def unregister_agent_instance(self, agent_id: str, instance_id: str) -> None:
        """
        注销智能体实例 / Unregister agent instance
        
        移除智能体的一个实例。
        Remove an agent instance.
        
        Args:
            agent_id: 智能体ID / Agent ID
            instance_id: 实例ID / Instance ID
        """
        if agent_id in self._agent_instances:
            if instance_id in self._agent_instances[agent_id]:
                self._agent_instances[agent_id].remove(instance_id)
        if instance_id in self._instance_load:
            del self._instance_load[instance_id]
        logger.info(f"Unregistered instance {instance_id} for agent {agent_id}")
    
    async def route(self, message: AgentMessage) -> bool:
        """
        路由消息 / Route message
        
        将消息路由到目标智能体，支持重试和负载均衡。
        Route message to target agent with retry and load balancing support.
        
        Args:
            message: 要路由的消息 / Message to route
            
        Returns:
            是否成功路由 / Whether routing was successful
            
        Raises:
            CommunicationError: 路由失败 / Routing failed
        """
        target_agent = message.target_agent
        
        if not target_agent:
            raise CommunicationError(
                message="Target agent not specified in message",
                code=AgentErrorCode.ROUTING_FAILED,
                details={"message_id": message.message_id},
            )
        
        # 获取目标通道 / Get target channel
        channel = self._agent_channels.get(target_agent)
        if not channel:
            raise CommunicationError(
                message=f"No channel registered for agent: {target_agent}",
                code=AgentErrorCode.CHANNEL_NOT_FOUND,
                agent_id=target_agent,
                details={"message_id": message.message_id},
            )
        
        # 选择实例(负载均衡) / Select instance (load balancing)
        instance_channel = self._select_instance(target_agent, channel)
        
        # 带重试的消息发送 / Message sending with retry
        last_error = None
        for attempt in range(self._retry_config["max_retries"] + 1):
            try:
                await self._message_bus.publish(instance_channel, message)
                
                # 更新负载计数 / Update load count
                if target_agent in self._agent_instances:
                    for inst_id in self._agent_instances[target_agent]:
                        if instance_channel.endswith(inst_id):
                            self._instance_load[inst_id] = self._instance_load.get(inst_id, 0) + 1
                            break
                
                logger.debug(
                    f"Routed message {message.message_id} to {target_agent} "
                    f"(attempt {attempt + 1})"
                )
                return True
                
            except Exception as e:
                last_error = e
                if attempt < self._retry_config["max_retries"]:
                    delay = self._calculate_retry_delay(attempt)
                    logger.warning(
                        f"Route attempt {attempt + 1} failed, retrying in {delay}ms: {e}"
                    )
                    await asyncio.sleep(delay / 1000)
        
        # 所有重试失败 / All retries failed
        logger.error(
            f"Failed to route message {message.message_id} after "
            f"{self._retry_config['max_retries'] + 1} attempts"
        )
        
        # 调用失败回调 / Call failure callback
        if self._on_failure_callback:
            try:
                await self._on_failure_callback(target_agent, message, last_error)
            except Exception as cb_error:
                logger.error(f"Failure callback error: {cb_error}")
        
        raise CommunicationError(
            message=f"Failed to route message after {self._retry_config['max_retries'] + 1} attempts",
            code=AgentErrorCode.RETRY_EXHAUSTED,
            agent_id=target_agent,
            details={
                "message_id": message.message_id,
                "last_error": str(last_error),
            },
        )
    
    async def broadcast(self, message: AgentMessage, targets: List[str]) -> int:
        """
        广播消息 / Broadcast message
        
        将消息广播到多个目标智能体。
        Broadcast message to multiple target agents.
        
        Args:
            message: 要广播的消息 / Message to broadcast
            targets: 目标智能体ID列表 / List of target agent IDs
            
        Returns:
            成功发送的数量 / Number of successful sends
        """
        success_count = 0
        
        for target in targets:
            try:
                # 创建目标特定的消息副本 / Create target-specific message copy
                target_message = AgentMessage(
                    message_id=f"{message.message_id}_{target}",
                    source_agent=message.source_agent,
                    target_agent=target,
                    message_type=message.message_type,
                    payload=message.payload.copy(),
                    correlation_id=message.correlation_id,
                    timestamp=message.timestamp,
                    metadata=message.metadata.copy(),
                )
                
                await self.route(target_message)
                success_count += 1
                
            except Exception as e:
                logger.error(f"Failed to broadcast to {target}: {e}")
        
        logger.info(
            f"Broadcast message {message.message_id} to {success_count}/{len(targets)} targets"
        )
        return success_count
    
    async def get_pending_messages(self, agent_id: str) -> List[AgentMessage]:
        """
        获取待处理消息 / Get pending messages
        
        获取指定智能体的待处理消息。
        Get pending messages for specified agent.
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            待处理消息列表 / List of pending messages
        """
        channel = self._agent_channels.get(agent_id)
        if not channel:
            return []
        
        return await self._message_bus.get_pending_messages(channel)
    
    async def subscribe_agent(
        self,
        agent_id: str,
        callback: Callable[[AgentMessage], Any]
    ) -> None:
        """
        订阅智能体消息 / Subscribe to agent messages
        
        订阅指定智能体的消息。
        Subscribe to messages for specified agent.
        
        Args:
            agent_id: 智能体ID / Agent ID
            callback: 消息回调函数 / Message callback function
        """
        channel = self._agent_channels.get(agent_id)
        if channel:
            await self._message_bus.subscribe(channel, callback, consumer_name=agent_id)
            logger.info(f"Agent {agent_id} subscribed to channel {channel}")
    
    def _select_instance(self, agent_id: str, base_channel: str) -> str:
        """
        选择实例 / Select instance
        
        基于负载均衡选择智能体实例。
        Select agent instance based on load balancing.
        
        Args:
            agent_id: 智能体ID / Agent ID
            base_channel: 基础通道名称 / Base channel name
            
        Returns:
            实例通道名称 / Instance channel name
        """
        instances = self._agent_instances.get(agent_id, [])
        
        if not instances:
            return base_channel
        
        # 选择负载最低的实例 / Select instance with lowest load
        min_load = float("inf")
        selected_instance = instances[0]
        
        for instance_id in instances:
            load = self._instance_load.get(instance_id, 0)
            if load < min_load:
                min_load = load
                selected_instance = instance_id
        
        return f"{base_channel}:{selected_instance}"
    
    def _calculate_retry_delay(self, attempt: int) -> int:
        """
        计算重试延迟 / Calculate retry delay
        
        使用指数退避计算重试延迟。
        Calculate retry delay using exponential backoff.
        
        Args:
            attempt: 当前尝试次数 / Current attempt number
            
        Returns:
            延迟时间(毫秒) / Delay time in milliseconds
        """
        base_delay = self._retry_config["base_delay_ms"]
        max_delay = self._retry_config["max_delay_ms"]
        exponential_base = self._retry_config["exponential_base"]
        
        delay = base_delay * (exponential_base ** attempt)
        return min(int(delay), max_delay)
    
    def get_agent_load(self, agent_id: str) -> Dict[str, int]:
        """
        获取智能体负载 / Get agent load
        
        获取智能体各实例的当前负载。
        Get current load of agent instances.
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            实例负载映射 / Instance load mapping
        """
        instances = self._agent_instances.get(agent_id, [])
        return {
            inst_id: self._instance_load.get(inst_id, 0)
            for inst_id in instances
        }
    
    def reset_instance_load(self, instance_id: str) -> None:
        """
        重置实例负载 / Reset instance load
        
        重置指定实例的负载计数。
        Reset load count for specified instance.
        
        Args:
            instance_id: 实例ID / Instance ID
        """
        if instance_id in self._instance_load:
            self._instance_load[instance_id] = 0
    
    async def close(self) -> None:
        """
        关闭协调器 / Close coordinator
        
        关闭消息总线并清理资源。
        Close message bus and clean up resources.
        """
        await self._message_bus.close()
        self._agent_channels.clear()
        self._agent_instances.clear()
        self._instance_load.clear()
        logger.info("Coordinator service closed")
