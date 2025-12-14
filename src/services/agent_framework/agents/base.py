"""
基础智能体实现 / Base Agent Implementation

提供智能体的基础实现类。
Provides base implementation class for agents.
"""

import asyncio
import logging
from abc import abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.services.agent_framework.exceptions import (
    AgentErrorCode,
    ProcessingError,
)
from src.services.agent_framework.interfaces import AgentInterface
from src.services.agent_framework.models import (
    AgentConfig,
    AgentMessage,
    AgentState,
    AgentType,
    DecisionRecord,
    DecisionState,
)

logger = logging.getLogger(__name__)


class BaseAgent(AgentInterface):
    """
    基础智能体 / Base Agent
    
    所有智能体的基类，提供通用功能实现。
    Base class for all agents, providing common functionality.
    
    Attributes:
        config: 智能体配置 / Agent configuration
        state: 当前状态 / Current state
        pending_messages: 待处理消息队列 / Pending message queue
    """
    
    def __init__(self, config: AgentConfig):
        """
        初始化基础智能体 / Initialize base agent
        
        Args:
            config: 智能体配置 / Agent configuration
        """
        self._config = config
        self._state = AgentState.CREATED
        self._pending_messages: List[AgentMessage] = []
        self._decision_history: List[DecisionRecord] = []
        self._max_history_size = 100
        self._processing_lock = asyncio.Lock()
        self._pause_event = asyncio.Event()
        self._pause_event.set()  # 初始为非暂停状态 / Initially not paused
    
    @property
    def agent_id(self) -> str:
        """获取智能体ID / Get agent ID"""
        return self._config.agent_id
    
    @property
    def agent_type(self) -> AgentType:
        """获取智能体类型 / Get agent type"""
        return self._config.agent_type
    
    @property
    def config(self) -> AgentConfig:
        """获取智能体配置 / Get agent configuration"""
        return self._config
    
    async def process(self, message: AgentMessage) -> AgentMessage:
        """
        处理消息 / Process message
        
        处理输入消息并返回处理后的消息。
        Process input message and return processed message.
        
        Args:
            message: 输入消息 / Input message
            
        Returns:
            处理后的消息 / Processed message
            
        Raises:
            ProcessingError: 处理失败 / Processing failed
        """
        # 检查是否暂停 / Check if paused
        if self._state == AgentState.PAUSED:
            self._pending_messages.append(message)
            raise ProcessingError(
                message="Agent is paused",
                code=AgentErrorCode.AGENT_PAUSED,
                agent_id=self.agent_id,
            )
        
        # 等待暂停事件 / Wait for pause event
        await self._pause_event.wait()
        
        async with self._processing_lock:
            started_at = datetime.utcnow()
            
            try:
                self._state = AgentState.RUNNING
                
                # 调用子类实现的处理逻辑 / Call subclass processing logic
                result = await self._process_impl(message)
                
                # 记录决策 / Record decision
                completed_at = datetime.utcnow()
                duration_ms = (completed_at - started_at).total_seconds() * 1000
                
                decision = DecisionRecord(
                    correlation_id=message.correlation_id,
                    agent_id=self.agent_id,
                    agent_type=self.agent_type,
                    input_data=message.payload,
                    output_data=result.payload,
                    state=DecisionState.PASSED,
                    started_at=started_at,
                    completed_at=completed_at,
                    duration_ms=duration_ms,
                )
                self._add_to_history(decision)
                
                logger.debug(
                    f"Agent {self.agent_id} processed message {message.message_id} "
                    f"in {duration_ms:.2f}ms"
                )
                
                return result
                
            except Exception as e:
                # 记录失败决策 / Record failed decision
                completed_at = datetime.utcnow()
                duration_ms = (completed_at - started_at).total_seconds() * 1000
                
                decision = DecisionRecord(
                    correlation_id=message.correlation_id,
                    agent_id=self.agent_id,
                    agent_type=self.agent_type,
                    input_data=message.payload,
                    state=DecisionState.FAILED,
                    reason=str(e),
                    started_at=started_at,
                    completed_at=completed_at,
                    duration_ms=duration_ms,
                )
                self._add_to_history(decision)
                
                logger.error(f"Agent {self.agent_id} failed to process message: {e}")
                raise ProcessingError(
                    message=f"Processing failed: {str(e)}",
                    code=AgentErrorCode.PROCESSING_FAILED,
                    agent_id=self.agent_id,
                    details={"message_id": message.message_id, "error": str(e)},
                )
            finally:
                if self._state == AgentState.RUNNING:
                    self._state = AgentState.DEPLOYED
    
    @abstractmethod
    async def _process_impl(self, message: AgentMessage) -> AgentMessage:
        """
        处理实现 / Processing implementation
        
        子类必须实现的处理逻辑。
        Processing logic that subclasses must implement.
        
        Args:
            message: 输入消息 / Input message
            
        Returns:
            处理后的消息 / Processed message
        """
        pass
    
    async def get_state(self) -> AgentState:
        """
        获取智能体状态 / Get agent state
        
        Returns:
            当前智能体状态 / Current agent state
        """
        return self._state
    
    async def pause(self) -> bool:
        """
        暂停智能体 / Pause agent
        
        暂停智能体处理新消息。
        Pause agent from processing new messages.
        
        Returns:
            是否成功暂停 / Whether pause was successful
        """
        if self._state in (AgentState.STOPPED, AgentState.ERROR):
            return False
        
        self._pause_event.clear()
        self._state = AgentState.PAUSED
        logger.info(f"Agent {self.agent_id} paused")
        return True
    
    async def resume(self) -> bool:
        """
        恢复智能体 / Resume agent
        
        恢复智能体处理消息，并处理暂停期间积累的消息。
        Resume agent to process messages, including messages accumulated during pause.
        
        Returns:
            是否成功恢复 / Whether resume was successful
        """
        if self._state != AgentState.PAUSED:
            return False
        
        self._state = AgentState.DEPLOYED
        self._pause_event.set()
        
        # 处理待处理消息 / Process pending messages
        pending = self._pending_messages.copy()
        self._pending_messages.clear()
        
        for message in pending:
            try:
                await self.process(message)
            except Exception as e:
                logger.error(f"Failed to process pending message: {e}")
        
        logger.info(
            f"Agent {self.agent_id} resumed, processed {len(pending)} pending messages"
        )
        return True
    
    def get_pending_count(self) -> int:
        """
        获取待处理消息数量 / Get pending message count
        
        Returns:
            待处理消息数量 / Number of pending messages
        """
        return len(self._pending_messages)
    
    def get_decision_history(self, limit: int = 10) -> List[DecisionRecord]:
        """
        获取决策历史 / Get decision history
        
        Args:
            limit: 返回的最大记录数 / Maximum number of records to return
            
        Returns:
            决策记录列表 / List of decision records
        """
        return self._decision_history[-limit:]
    
    def _add_to_history(self, decision: DecisionRecord) -> None:
        """
        添加到历史记录 / Add to history
        
        Args:
            decision: 决策记录 / Decision record
        """
        self._decision_history.append(decision)
        
        # 限制历史记录大小 / Limit history size
        if len(self._decision_history) > self._max_history_size:
            self._decision_history = self._decision_history[-self._max_history_size:]
    
    async def start(self) -> None:
        """
        启动智能体 / Start agent
        
        将智能体状态设置为已部署。
        Set agent state to deployed.
        """
        self._state = AgentState.DEPLOYED
        logger.info(f"Agent {self.agent_id} started")
    
    async def stop(self) -> None:
        """
        停止智能体 / Stop agent
        
        停止智能体并清理资源。
        Stop agent and clean up resources.
        """
        self._state = AgentState.STOPPED
        self._pending_messages.clear()
        logger.info(f"Agent {self.agent_id} stopped")
    
    def set_error_state(self, error: Exception) -> None:
        """
        设置错误状态 / Set error state
        
        Args:
            error: 错误异常 / Error exception
        """
        self._state = AgentState.ERROR
        logger.error(f"Agent {self.agent_id} entered error state: {error}")
