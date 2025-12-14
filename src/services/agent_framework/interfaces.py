"""
智能体框架接口定义 / Agent Framework Interface Definitions

定义智能体框架的抽象接口。
Defines abstract interfaces for the agent framework.
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.services.agent_framework.models import (
    AgentConfig,
    AgentMessage,
    AgentState,
    CircuitBreakerState,
    DecisionChain,
    DecisionRecord,
    DecisionState,
)


class AgentInterface(ABC):
    """
    智能体抽象接口 / Agent Abstract Interface
    
    所有智能体必须实现此接口。
    All agents must implement this interface.
    """
    
    @abstractmethod
    async def process(self, message: AgentMessage) -> AgentMessage:
        """
        处理消息 / Process message
        
        处理输入消息并返回处理后的消息。
        Process input message and return processed message.
        
        Args:
            message: 输入消息 / Input message
            
        Returns:
            处理后的消息 / Processed message
        """
        pass
    
    @abstractmethod
    async def get_state(self) -> AgentState:
        """
        获取智能体状态 / Get agent state
        
        Returns:
            当前智能体状态 / Current agent state
        """
        pass
    
    @abstractmethod
    async def pause(self) -> bool:
        """
        暂停智能体 / Pause agent
        
        暂停智能体处理新消息。
        Pause agent from processing new messages.
        
        Returns:
            是否成功暂停 / Whether pause was successful
        """
        pass
    
    @abstractmethod
    async def resume(self) -> bool:
        """
        恢复智能体 / Resume agent
        
        恢复智能体处理消息。
        Resume agent to process messages.
        
        Returns:
            是否成功恢复 / Whether resume was successful
        """
        pass


class AgentManagerInterface(ABC):
    """
    智能体管理器接口 / Agent Manager Interface
    
    负责智能体的注册、部署和生命周期管理。
    Responsible for agent registration, deployment, and lifecycle management.
    """
    
    @abstractmethod
    async def register(self, config: AgentConfig) -> str:
        """
        注册智能体 / Register agent
        
        注册新的智能体配置。
        Register a new agent configuration.
        
        Args:
            config: 智能体配置 / Agent configuration
            
        Returns:
            智能体ID / Agent ID
        """
        pass
    
    @abstractmethod
    async def deploy(self, agent_id: str) -> bool:
        """
        部署智能体 / Deploy agent
        
        部署已注册的智能体。
        Deploy a registered agent.
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            是否成功部署 / Whether deployment was successful
        """
        pass
    
    @abstractmethod
    async def undeploy(self, agent_id: str) -> bool:
        """
        卸载智能体 / Undeploy agent
        
        卸载已部署的智能体。
        Undeploy a deployed agent.
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            是否成功卸载 / Whether undeployment was successful
        """
        pass
    
    @abstractmethod
    async def get_agent(self, agent_id: str) -> Optional[AgentInterface]:
        """
        获取智能体实例 / Get agent instance
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            智能体实例或None / Agent instance or None
        """
        pass
    
    @abstractmethod
    async def list_agents(self) -> List[AgentConfig]:
        """
        列出所有智能体 / List all agents
        
        Returns:
            智能体配置列表 / List of agent configurations
        """
        pass


class CoordinatorInterface(ABC):
    """
    协调器接口 / Coordinator Interface
    
    负责智能体间的消息路由和协调。
    Responsible for message routing and coordination between agents.
    """
    
    @abstractmethod
    async def route(self, message: AgentMessage) -> bool:
        """
        路由消息 / Route message
        
        将消息路由到目标智能体。
        Route message to target agent.
        
        Args:
            message: 要路由的消息 / Message to route
            
        Returns:
            是否成功路由 / Whether routing was successful
        """
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass


class DecisionTrackerInterface(ABC):
    """
    决策追踪器接口 / Decision Tracker Interface
    
    负责记录和追踪决策链路。
    Responsible for recording and tracking decision chains.
    """
    
    @abstractmethod
    async def start_chain(self, signal: Dict[str, Any]) -> str:
        """
        开始决策链 / Start decision chain
        
        创建新的决策链。
        Create a new decision chain.
        
        Args:
            signal: 初始信号数据 / Initial signal data
            
        Returns:
            决策链ID / Decision chain ID
        """
        pass
    
    @abstractmethod
    async def record_decision(self, record: DecisionRecord) -> bool:
        """
        记录决策 / Record decision
        
        记录单个决策到决策链。
        Record a single decision to the decision chain.
        
        Args:
            record: 决策记录 / Decision record
            
        Returns:
            是否成功记录 / Whether recording was successful
        """
        pass
    
    @abstractmethod
    async def complete_chain(
        self,
        chain_id: str,
        state: DecisionState,
        order: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        完成决策链 / Complete decision chain
        
        标记决策链为完成状态。
        Mark decision chain as completed.
        
        Args:
            chain_id: 决策链ID / Decision chain ID
            state: 最终状态 / Final state
            order: 最终订单(可选) / Final order (optional)
            
        Returns:
            是否成功完成 / Whether completion was successful
        """
        pass
    
    @abstractmethod
    async def get_chain(self, chain_id: str) -> Optional[DecisionChain]:
        """
        获取决策链 / Get decision chain
        
        Args:
            chain_id: 决策链ID / Decision chain ID
            
        Returns:
            决策链或None / Decision chain or None
        """
        pass
    
    @abstractmethod
    async def query_chains(
        self,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        state: Optional[DecisionState] = None
    ) -> List[DecisionChain]:
        """
        查询决策链 / Query decision chains
        
        根据条件查询决策链。
        Query decision chains based on conditions.
        
        Args:
            agent_id: 智能体ID(可选) / Agent ID (optional)
            start_time: 开始时间(可选) / Start time (optional)
            end_time: 结束时间(可选) / End time (optional)
            state: 决策状态(可选) / Decision state (optional)
            
        Returns:
            决策链列表 / List of decision chains
        """
        pass


class CircuitBreakerInterface(ABC):
    """
    熔断器接口 / Circuit Breaker Interface
    
    负责熔断机制的实现。
    Responsible for circuit breaker mechanism implementation.
    """
    
    @abstractmethod
    async def check(self, confidence: float) -> bool:
        """
        检查是否允许通过 / Check if allowed to pass
        
        检查当前请求是否允许通过熔断器。
        Check if current request is allowed to pass through circuit breaker.
        
        Args:
            confidence: 置信度 / Confidence score
            
        Returns:
            是否允许通过 / Whether allowed to pass
        """
        pass
    
    @abstractmethod
    async def record_success(self) -> None:
        """
        记录成功 / Record success
        
        记录一次成功的请求。
        Record a successful request.
        """
        pass
    
    @abstractmethod
    async def record_failure(self, reason: str) -> None:
        """
        记录失败 / Record failure
        
        记录一次失败的请求。
        Record a failed request.
        
        Args:
            reason: 失败原因 / Failure reason
        """
        pass
    
    @abstractmethod
    async def get_state(self) -> CircuitBreakerState:
        """
        获取熔断器状态 / Get circuit breaker state
        
        Returns:
            熔断器状态 / Circuit breaker state
        """
        pass
    
    @abstractmethod
    async def reset(self) -> None:
        """
        重置熔断器 / Reset circuit breaker
        
        将熔断器重置为初始状态。
        Reset circuit breaker to initial state.
        """
        pass


class AuditServiceInterface(ABC):
    """
    审计服务接口 / Audit Service Interface
    
    负责记录和查询审计日志。
    Responsible for recording and querying audit logs.
    """
    
    @abstractmethod
    async def record(self, record: DecisionRecord) -> bool:
        """
        记录审计 / Record audit
        
        记录决策审计日志。
        Record decision audit log.
        
        Args:
            record: 决策记录 / Decision record
            
        Returns:
            是否成功记录 / Whether recording was successful
        """
        pass
    
    @abstractmethod
    async def query(
        self,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        decision_type: Optional[str] = None,
        outcome: Optional[DecisionState] = None
    ) -> List[DecisionRecord]:
        """
        查询审计记录 / Query audit records
        
        根据条件查询审计记录。
        Query audit records based on conditions.
        
        Args:
            agent_id: 智能体ID(可选) / Agent ID (optional)
            start_time: 开始时间(可选) / Start time (optional)
            end_time: 结束时间(可选) / End time (optional)
            decision_type: 决策类型(可选) / Decision type (optional)
            outcome: 决策结果(可选) / Decision outcome (optional)
            
        Returns:
            审计记录列表 / List of audit records
        """
        pass
    
    @abstractmethod
    async def export(
        self,
        records: List[DecisionRecord],
        format: str = "csv"
    ) -> bytes:
        """
        导出审计记录 / Export audit records
        
        将审计记录导出为指定格式。
        Export audit records to specified format.
        
        Args:
            records: 审计记录列表 / List of audit records
            format: 导出格式(csv/json) / Export format (csv/json)
            
        Returns:
            导出的字节数据 / Exported byte data
        """
        pass
