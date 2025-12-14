"""
智能体框架数据模型 / Agent Framework Data Models

定义智能体框架的核心数据结构和枚举类型。
Defines core data structures and enum types for the agent framework.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


# =============================================================================
# 枚举定义 / Enum Definitions
# =============================================================================


class AgentType(Enum):
    """
    智能体类型 / Agent Type
    
    定义系统支持的智能体类型。
    Defines the types of agents supported by the system.
    """
    SIGNAL = "signal"       # 信号智能体 / Signal agent
    RISK = "risk"           # 风控智能体 / Risk agent
    EXECUTION = "execution" # 执行智能体 / Execution agent
    CUSTOM = "custom"       # 自定义智能体 / Custom agent


class AgentState(Enum):
    """
    智能体状态 / Agent State
    
    定义智能体的生命周期状态。
    Defines the lifecycle states of an agent.
    """
    CREATED = "created"     # 已创建 / Created
    DEPLOYED = "deployed"   # 已部署 / Deployed
    RUNNING = "running"     # 运行中 / Running
    PAUSED = "paused"       # 已暂停 / Paused
    STOPPED = "stopped"     # 已停止 / Stopped
    ERROR = "error"         # 错误状态 / Error state


class DecisionState(Enum):
    """
    决策状态 / Decision State
    
    定义决策链中每个决策的状态。
    Defines the state of each decision in the decision chain.
    """
    PENDING = "pending"       # 等待处理 / Waiting for processing
    PROCESSING = "processing" # 处理中 / Being processed
    PASSED = "passed"         # 通过 / Passed
    REJECTED = "rejected"     # 拒绝 / Rejected
    EXECUTED = "executed"     # 已执行 / Executed
    FAILED = "failed"         # 失败 / Failed


class CircuitState(Enum):
    """
    熔断器状态 / Circuit Breaker State
    
    定义熔断器的三种状态。
    Defines the three states of a circuit breaker.
    """
    CLOSED = "closed"       # 关闭状态(正常) / Closed (normal)
    OPEN = "open"           # 打开状态(熔断) / Open (tripped)
    HALF_OPEN = "half_open" # 半开状态(恢复中) / Half-open (recovering)


# =============================================================================
# 数据模型 / Data Models
# =============================================================================


@dataclass
class AgentConfig:
    """
    智能体配置 / Agent Configuration
    
    定义智能体的配置参数。
    Defines configuration parameters for an agent.
    
    Attributes:
        agent_id: 智能体唯一标识 / Unique agent identifier
        agent_type: 智能体类型 / Agent type
        name: 智能体名称 / Agent name
        description: 智能体描述 / Agent description
        input_channels: 输入通道列表 / List of input channels
        output_channels: 输出通道列表 / List of output channels
        timeout_ms: 处理超时时间(毫秒) / Processing timeout in milliseconds
        retry_count: 重试次数 / Number of retries
        parameters: 自定义参数 / Custom parameters
        created_at: 创建时间 / Creation time
        created_by: 创建者ID / Creator ID
    """
    agent_id: str
    agent_type: AgentType
    name: str
    description: str = ""
    input_channels: List[str] = field(default_factory=list)
    output_channels: List[str] = field(default_factory=list)
    timeout_ms: int = 5000
    retry_count: int = 3
    parameters: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        
        Returns:
            字典表示 / Dictionary representation
        """
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type.value,
            "name": self.name,
            "description": self.description,
            "input_channels": self.input_channels,
            "output_channels": self.output_channels,
            "timeout_ms": self.timeout_ms,
            "retry_count": self.retry_count,
            "parameters": self.parameters,
            "created_at": self.created_at.isoformat(),
            "created_by": self.created_by,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentConfig":
        """
        从字典创建 / Create from dictionary
        
        Args:
            data: 字典数据 / Dictionary data
            
        Returns:
            AgentConfig实例 / AgentConfig instance
        """
        return cls(
            agent_id=data["agent_id"],
            agent_type=AgentType(data["agent_type"]),
            name=data["name"],
            description=data.get("description", ""),
            input_channels=data.get("input_channels", []),
            output_channels=data.get("output_channels", []),
            timeout_ms=data.get("timeout_ms", 5000),
            retry_count=data.get("retry_count", 3),
            parameters=data.get("parameters", {}),
            created_at=datetime.fromisoformat(data["created_at"]) if "created_at" in data else datetime.utcnow(),
            created_by=data.get("created_by", ""),
        )


@dataclass
class AgentMessage:
    """
    智能体消息 / Agent Message
    
    定义智能体间通信的消息格式。
    Defines the message format for inter-agent communication.
    
    Attributes:
        message_id: 消息唯一标识 / Unique message identifier
        source_agent: 源智能体ID / Source agent ID
        target_agent: 目标智能体ID / Target agent ID
        message_type: 消息类型 / Message type
        payload: 消息负载 / Message payload
        correlation_id: 关联ID(用于追踪决策链) / Correlation ID for decision chain tracking
        timestamp: 时间戳 / Timestamp
        metadata: 元数据 / Metadata
    """
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source_agent: str = ""
    target_agent: str = ""
    message_type: str = ""
    payload: Dict[str, Any] = field(default_factory=dict)
    correlation_id: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        
        Returns:
            字典表示 / Dictionary representation
        """
        return {
            "message_id": self.message_id,
            "source_agent": self.source_agent,
            "target_agent": self.target_agent,
            "message_type": self.message_type,
            "payload": self.payload,
            "correlation_id": self.correlation_id,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentMessage":
        """
        从字典创建 / Create from dictionary
        
        Args:
            data: 字典数据 / Dictionary data
            
        Returns:
            AgentMessage实例 / AgentMessage instance
        """
        return cls(
            message_id=data.get("message_id", str(uuid.uuid4())),
            source_agent=data.get("source_agent", ""),
            target_agent=data.get("target_agent", ""),
            message_type=data.get("message_type", ""),
            payload=data.get("payload", {}),
            correlation_id=data.get("correlation_id", ""),
            timestamp=datetime.fromisoformat(data["timestamp"]) if "timestamp" in data else datetime.utcnow(),
            metadata=data.get("metadata", {}),
        )


@dataclass
class DecisionRecord:
    """
    决策记录 / Decision Record
    
    记录单个智能体的决策信息。
    Records decision information from a single agent.
    
    Attributes:
        decision_id: 决策唯一标识 / Unique decision identifier
        correlation_id: 决策链ID / Decision chain ID
        agent_id: 智能体ID / Agent ID
        agent_type: 智能体类型 / Agent type
        input_data: 输入数据 / Input data
        output_data: 输出数据 / Output data
        state: 决策状态 / Decision state
        applied_rules: 应用的规则列表 / List of applied rules
        confidence: 置信度 / Confidence score
        reason: 决策原因 / Decision reason
        started_at: 开始时间 / Start time
        completed_at: 完成时间 / Completion time
        duration_ms: 处理时长(毫秒) / Processing duration in milliseconds
        order_id: 关联订单ID / Associated order ID
    """
    decision_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    correlation_id: str = ""
    agent_id: str = ""
    agent_type: AgentType = AgentType.SIGNAL
    input_data: Dict[str, Any] = field(default_factory=dict)
    output_data: Dict[str, Any] = field(default_factory=dict)
    state: DecisionState = DecisionState.PENDING
    applied_rules: List[str] = field(default_factory=list)
    confidence: float = 0.0
    reason: str = ""
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    duration_ms: float = 0.0
    order_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        
        Returns:
            字典表示 / Dictionary representation
        """
        return {
            "decision_id": self.decision_id,
            "correlation_id": self.correlation_id,
            "agent_id": self.agent_id,
            "agent_type": self.agent_type.value,
            "input_data": self.input_data,
            "output_data": self.output_data,
            "state": self.state.value,
            "applied_rules": self.applied_rules,
            "confidence": self.confidence,
            "reason": self.reason,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "duration_ms": self.duration_ms,
            "order_id": self.order_id,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DecisionRecord":
        """
        从字典创建 / Create from dictionary
        
        Args:
            data: 字典数据 / Dictionary data
            
        Returns:
            DecisionRecord实例 / DecisionRecord instance
        """
        return cls(
            decision_id=data.get("decision_id", str(uuid.uuid4())),
            correlation_id=data.get("correlation_id", ""),
            agent_id=data.get("agent_id", ""),
            agent_type=AgentType(data.get("agent_type", "signal")),
            input_data=data.get("input_data", {}),
            output_data=data.get("output_data", {}),
            state=DecisionState(data.get("state", "pending")),
            applied_rules=data.get("applied_rules", []),
            confidence=data.get("confidence", 0.0),
            reason=data.get("reason", ""),
            started_at=datetime.fromisoformat(data["started_at"]) if "started_at" in data else datetime.utcnow(),
            completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
            duration_ms=data.get("duration_ms", 0.0),
            order_id=data.get("order_id"),
        )


@dataclass
class DecisionChain:
    """
    决策链 / Decision Chain
    
    记录从信号到订单的完整决策链路。
    Records the complete decision chain from signal to order.
    
    Attributes:
        chain_id: 决策链唯一标识 / Unique chain identifier
        decisions: 决策记录列表 / List of decision records
        state: 决策链状态 / Chain state
        initial_signal: 初始信号 / Initial signal
        final_order: 最终订单 / Final order
        started_at: 开始时间 / Start time
        completed_at: 完成时间 / Completion time
        total_duration_ms: 总处理时长(毫秒) / Total processing duration in milliseconds
    """
    chain_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    decisions: List[DecisionRecord] = field(default_factory=list)
    state: DecisionState = DecisionState.PENDING
    initial_signal: Dict[str, Any] = field(default_factory=dict)
    final_order: Optional[Dict[str, Any]] = None
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    total_duration_ms: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        
        Returns:
            字典表示 / Dictionary representation
        """
        return {
            "chain_id": self.chain_id,
            "decisions": [d.to_dict() for d in self.decisions],
            "state": self.state.value,
            "initial_signal": self.initial_signal,
            "final_order": self.final_order,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "total_duration_ms": self.total_duration_ms,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DecisionChain":
        """
        从字典创建 / Create from dictionary
        
        Args:
            data: 字典数据 / Dictionary data
            
        Returns:
            DecisionChain实例 / DecisionChain instance
        """
        return cls(
            chain_id=data.get("chain_id", str(uuid.uuid4())),
            decisions=[DecisionRecord.from_dict(d) for d in data.get("decisions", [])],
            state=DecisionState(data.get("state", "pending")),
            initial_signal=data.get("initial_signal", {}),
            final_order=data.get("final_order"),
            started_at=datetime.fromisoformat(data["started_at"]) if "started_at" in data else datetime.utcnow(),
            completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
            total_duration_ms=data.get("total_duration_ms", 0.0),
        )


@dataclass
class CircuitBreakerConfig:
    """
    熔断器配置 / Circuit Breaker Configuration
    
    定义熔断器的配置参数。
    Defines configuration parameters for the circuit breaker.
    
    Attributes:
        confidence_threshold: 置信度阈值 / Confidence threshold
        failure_threshold: 触发熔断的失败次数 / Number of failures to trigger circuit break
        recovery_timeout_seconds: 熔断恢复超时(秒) / Recovery timeout in seconds
        half_open_requests: 半开状态允许的请求数 / Number of requests allowed in half-open state
    """
    confidence_threshold: float = 0.3
    failure_threshold: int = 5
    recovery_timeout_seconds: int = 60
    half_open_requests: int = 3
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        
        Returns:
            字典表示 / Dictionary representation
        """
        return {
            "confidence_threshold": self.confidence_threshold,
            "failure_threshold": self.failure_threshold,
            "recovery_timeout_seconds": self.recovery_timeout_seconds,
            "half_open_requests": self.half_open_requests,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CircuitBreakerConfig":
        """
        从字典创建 / Create from dictionary
        
        Args:
            data: 字典数据 / Dictionary data
            
        Returns:
            CircuitBreakerConfig实例 / CircuitBreakerConfig instance
        """
        return cls(
            confidence_threshold=data.get("confidence_threshold", 0.3),
            failure_threshold=data.get("failure_threshold", 5),
            recovery_timeout_seconds=data.get("recovery_timeout_seconds", 60),
            half_open_requests=data.get("half_open_requests", 3),
        )


@dataclass
class CircuitBreakerState:
    """
    熔断器状态 / Circuit Breaker State
    
    记录熔断器的当前状态。
    Records the current state of the circuit breaker.
    
    Attributes:
        state: 熔断器状态 / Circuit breaker state
        failure_count: 失败计数 / Failure count
        last_failure_time: 最后失败时间 / Last failure time
        last_success_time: 最后成功时间 / Last success time
        half_open_success_count: 半开状态成功计数 / Success count in half-open state
    """
    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    last_failure_time: Optional[datetime] = None
    last_success_time: Optional[datetime] = None
    half_open_success_count: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        
        Returns:
            字典表示 / Dictionary representation
        """
        return {
            "state": self.state.value,
            "failure_count": self.failure_count,
            "last_failure_time": self.last_failure_time.isoformat() if self.last_failure_time else None,
            "last_success_time": self.last_success_time.isoformat() if self.last_success_time else None,
            "half_open_success_count": self.half_open_success_count,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CircuitBreakerState":
        """
        从字典创建 / Create from dictionary
        
        Args:
            data: 字典数据 / Dictionary data
            
        Returns:
            CircuitBreakerState实例 / CircuitBreakerState instance
        """
        return cls(
            state=CircuitState(data.get("state", "closed")),
            failure_count=data.get("failure_count", 0),
            last_failure_time=datetime.fromisoformat(data["last_failure_time"]) if data.get("last_failure_time") else None,
            last_success_time=datetime.fromisoformat(data["last_success_time"]) if data.get("last_success_time") else None,
            half_open_success_count=data.get("half_open_success_count", 0),
        )
