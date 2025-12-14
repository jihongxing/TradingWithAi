# Design Document: Agent Framework Integration

## Overview

智能体框架集成是AI量化投资决策平台Phase 3的核心组件，通过多智能体协作将模型预测信号转化为可执行的交易决策。该框架采用简化的事件驱动架构，每个智能体负责决策链中的一个明确任务。

### Key Design Goals

1. **简化协作**: 初期采用线性决策链（Signal → Risk → Execution），避免复杂的多智能体协商
2. **可追溯性**: 完整记录决策链路，支持审计和问题排查
3. **可扩展性**: 支持自定义智能体逻辑，通过插件机制扩展功能
4. **安全隔离**: 自定义代码在沙箱中执行，防止恶意操作
5. **低延迟**: 智能体间消息传递延迟 < 10ms

### Integration Points

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     智能体框架架构 / Agent Framework Architecture            │
└─────────────────────────────────────────────────────────────────────────────┘

  外部服务                                              智能体框架
  ┌─────────────┐                                     ┌─────────────────────┐
  │ Model       │──── 预测信号 ────────────────────▶ │ Signal Agent        │
  │ Service     │                                     │ • 信号解析           │
  │             │                                     │ • 信号增强           │
  └─────────────┘                                     └──────────┬──────────┘
                                                                 │
  ┌─────────────┐                                                ▼
  │ Risk        │◀─── 风控请求 ─────────────────────  ┌─────────────────────┐
  │ Service     │                                     │ Risk Agent          │
  │             │──── 风控结果 ────────────────────▶ │ • 规则检查           │
  └─────────────┘                                     │ • 熔断判断           │
                                                      └──────────┬──────────┘
                                                                 │
  ┌─────────────┐                                                ▼
  │ Order       │◀─── 订单指令 ─────────────────────  ┌─────────────────────┐
  │ Service     │                                     │ Execution Agent     │
  │             │──── 执行结果 ────────────────────▶ │ • 订单生成           │
  └─────────────┘                                     │ • 执行策略           │
                                                      └─────────────────────┘
                                                                 │
                                                                 ▼
                                                      ┌─────────────────────┐
                                                      │ Agent Coordinator   │
                                                      │ • 消息路由           │
                                                      │ • 状态管理           │
                                                      │ • 审计记录           │
                                                      └─────────────────────┘
```

## Architecture

### Component Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          API Layer                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                      │
│  │ REST API     │  │ WebSocket    │  │ Health API   │                      │
│  │ /api/v1/     │  │ Real-time    │  │ /health      │                      │
│  │ agents/      │  │ Updates      │  │ /metrics     │                      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘                      │
└─────────┼─────────────────┼─────────────────┼───────────────────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Service Layer                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ Agent        │  │ Coordinator  │  │ Decision     │  │ Audit        │    │
│  │ Manager      │  │ Service      │  │ Tracker      │  │ Service      │    │
│  │              │  │              │  │              │  │              │    │
│  │ • register() │  │ • route()    │  │ • track()    │  │ • record()   │    │
│  │ • deploy()   │  │ • balance()  │  │ • query()    │  │ • query()    │    │
│  │ • pause()    │  │ • retry()    │  │ • export()   │  │ • export()   │    │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘    │
└─────────┼─────────────────┼─────────────────┼─────────────────┼─────────────┘
          │                 │                 │                 │
          ▼                 ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Agent Layer                                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ Signal       │  │ Risk         │  │ Execution    │  │ Custom       │    │
│  │ Agent        │  │ Agent        │  │ Agent        │  │ Agent        │    │
│  │              │  │              │  │              │  │              │    │
│  │ • process()  │  │ • check()    │  │ • execute()  │  │ • process()  │    │
│  │ • enhance()  │  │ • circuit()  │  │ • route()    │  │ (sandboxed)  │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
          │                 │                 │                 │
          ▼                 ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Infrastructure Layer                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ Redis        │  │ PostgreSQL   │  │ Prometheus   │  │ Event Bus    │    │
│  │ Message Bus  │  │ State Store  │  │ Metrics      │  │ (Internal)   │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Decision Chain Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     决策链流程 / Decision Chain Flow                         │
└─────────────────────────────────────────────────────────────────────────────┘

  ┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
  │ Model   │────▶│ Signal  │────▶│ Risk    │────▶│Execution│────▶│ Order   │
  │Prediction│    │ Agent   │     │ Agent   │     │ Agent   │     │ Service │
  └─────────┘     └─────────┘     └─────────┘     └─────────┘     └─────────┘
       │               │               │               │               │
       │               │               │               │               │
       ▼               ▼               ▼               ▼               ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │                        Decision Tracker                                  │
  │  记录每个步骤的输入、处理、输出 / Record input, processing, output       │
  │  生成完整的决策链追踪 / Generate complete decision chain trace           │
  └─────────────────────────────────────────────────────────────────────────┘

决策链状态 / Decision Chain States:
  • PENDING: 等待处理 / Waiting for processing
  • PROCESSING: 处理中 / Being processed
  • PASSED: 通过 / Passed
  • REJECTED: 拒绝 / Rejected
  • EXECUTED: 已执行 / Executed
  • FAILED: 失败 / Failed
```

### Circuit Breaker Mechanism

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     熔断机制 / Circuit Breaker Mechanism                     │
└─────────────────────────────────────────────────────────────────────────────┘

  正常状态 (CLOSED)                熔断状态 (OPEN)              半开状态 (HALF_OPEN)
  ┌─────────────────┐            ┌─────────────────┐          ┌─────────────────┐
  │ 正常处理信号     │            │ 拒绝所有新信号   │          │ 允许少量测试信号 │
  │                 │            │                 │          │                 │
  │ 监控置信度      │────────────▶│ 通知相关人员    │─────────▶│ 评估恢复条件    │
  │ confidence     │  触发条件:   │                 │ 超时后:   │                 │
  │ < threshold    │  连续N次低   │ 记录熔断事件    │          │ 成功则恢复      │
  └─────────────────┘  置信度     └─────────────────┘          └─────────────────┘
         ▲                                                            │
         │                                                            │
         └────────────────────────────────────────────────────────────┘
                                  恢复成功

熔断触发条件 / Circuit Breaker Triggers:
  • 模型置信度连续5次低于阈值 / Model confidence below threshold 5 times
  • 风控拒绝率超过50% / Risk rejection rate exceeds 50%
  • 系统错误率超过5% / System error rate exceeds 5%
```

## Components and Interfaces

### Core Interfaces

```python
"""
智能体框架核心接口 / Agent Framework Core Interfaces
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from enum import Enum
import uuid

# =============================================================================
# 枚举定义 / Enum Definitions
# =============================================================================

class AgentType(Enum):
    """智能体类型 / Agent Type"""
    SIGNAL = "signal"
    RISK = "risk"
    EXECUTION = "execution"
    CUSTOM = "custom"

class AgentState(Enum):
    """智能体状态 / Agent State"""
    CREATED = "created"
    DEPLOYED = "deployed"
    RUNNING = "running"
    PAUSED = "paused"
    STOPPED = "stopped"
    ERROR = "error"

class DecisionState(Enum):
    """决策状态 / Decision State"""
    PENDING = "pending"
    PROCESSING = "processing"
    PASSED = "passed"
    REJECTED = "rejected"
    EXECUTED = "executed"
    FAILED = "failed"

class CircuitState(Enum):
    """熔断器状态 / Circuit Breaker State"""
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


# =============================================================================
# 数据模型 / Data Models
# =============================================================================

@dataclass
class AgentConfig:
    """
    智能体配置 / Agent Configuration
    """
    agent_id: str
    agent_type: AgentType
    name: str
    description: str = ""
    # 连接配置 / Connection config
    input_channels: List[str] = field(default_factory=list)
    output_channels: List[str] = field(default_factory=list)
    # 处理配置 / Processing config
    timeout_ms: int = 5000
    retry_count: int = 3
    # 自定义参数 / Custom parameters
    parameters: Dict[str, Any] = field(default_factory=dict)
    # 元数据 / Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""


@dataclass
class AgentMessage:
    """
    智能体消息 / Agent Message
    """
    message_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    source_agent: str = ""
    target_agent: str = ""
    message_type: str = ""
    payload: Dict[str, Any] = field(default_factory=dict)
    # 追踪信息 / Tracing info
    correlation_id: str = ""  # 关联同一决策链的所有消息
    timestamp: datetime = field(default_factory=datetime.utcnow)
    # 元数据 / Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DecisionRecord:
    """
    决策记录 / Decision Record
    """
    decision_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    correlation_id: str = ""  # 决策链ID
    agent_id: str = ""
    agent_type: AgentType = AgentType.SIGNAL
    # 决策内容 / Decision content
    input_data: Dict[str, Any] = field(default_factory=dict)
    output_data: Dict[str, Any] = field(default_factory=dict)
    state: DecisionState = DecisionState.PENDING
    # 推理信息 / Reasoning info
    applied_rules: List[str] = field(default_factory=list)
    confidence: float = 0.0
    reason: str = ""
    # 时间信息 / Timing info
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    duration_ms: float = 0.0
    # 关联信息 / Association info
    order_id: Optional[str] = None


@dataclass
class DecisionChain:
    """
    决策链 / Decision Chain
    """
    chain_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    # 决策记录 / Decision records
    decisions: List[DecisionRecord] = field(default_factory=list)
    # 状态 / State
    state: DecisionState = DecisionState.PENDING
    # 输入输出 / Input/Output
    initial_signal: Dict[str, Any] = field(default_factory=dict)
    final_order: Optional[Dict[str, Any]] = None
    # 时间信息 / Timing info
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    total_duration_ms: float = 0.0


@dataclass
class CircuitBreakerConfig:
    """
    熔断器配置 / Circuit Breaker Configuration
    """
    confidence_threshold: float = 0.3  # 置信度阈值
    failure_threshold: int = 5  # 触发熔断的失败次数
    recovery_timeout_seconds: int = 60  # 熔断恢复超时
    half_open_requests: int = 3  # 半开状态允许的请求数


@dataclass
class CircuitBreakerState:
    """
    熔断器状态 / Circuit Breaker State
    """
    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    last_failure_time: Optional[datetime] = None
    last_success_time: Optional[datetime] = None
    half_open_success_count: int = 0


# =============================================================================
# 服务接口 / Service Interfaces
# =============================================================================

class AgentInterface(ABC):
    """
    智能体抽象接口 / Agent Abstract Interface
    
    所有智能体必须实现此接口
    All agents must implement this interface
    """
    
    @abstractmethod
    async def process(self, message: AgentMessage) -> AgentMessage:
        """
        处理消息 / Process message
        
        参数 / Parameters:
            message: 输入消息 / Input message
        
        返回 / Returns:
            处理后的消息 / Processed message
        """
        pass
    
    @abstractmethod
    async def get_state(self) -> AgentState:
        """获取智能体状态 / Get agent state"""
        pass
    
    @abstractmethod
    async def pause(self) -> bool:
        """暂停智能体 / Pause agent"""
        pass
    
    @abstractmethod
    async def resume(self) -> bool:
        """恢复智能体 / Resume agent"""
        pass


class AgentManagerInterface(ABC):
    """
    智能体管理器接口 / Agent Manager Interface
    """
    
    @abstractmethod
    async def register(self, config: AgentConfig) -> str:
        """
        注册智能体 / Register agent
        返回智能体ID / Returns agent ID
        """
        pass
    
    @abstractmethod
    async def deploy(self, agent_id: str) -> bool:
        """部署智能体 / Deploy agent"""
        pass
    
    @abstractmethod
    async def undeploy(self, agent_id: str) -> bool:
        """卸载智能体 / Undeploy agent"""
        pass
    
    @abstractmethod
    async def get_agent(self, agent_id: str) -> Optional[AgentInterface]:
        """获取智能体实例 / Get agent instance"""
        pass
    
    @abstractmethod
    async def list_agents(self) -> List[AgentConfig]:
        """列出所有智能体 / List all agents"""
        pass


class CoordinatorInterface(ABC):
    """
    协调器接口 / Coordinator Interface
    """
    
    @abstractmethod
    async def route(self, message: AgentMessage) -> bool:
        """
        路由消息 / Route message
        """
        pass
    
    @abstractmethod
    async def broadcast(self, message: AgentMessage, targets: List[str]) -> int:
        """
        广播消息 / Broadcast message
        返回成功发送的数量 / Returns number of successful sends
        """
        pass
    
    @abstractmethod
    async def get_pending_messages(self, agent_id: str) -> List[AgentMessage]:
        """获取待处理消息 / Get pending messages"""
        pass


class DecisionTrackerInterface(ABC):
    """
    决策追踪器接口 / Decision Tracker Interface
    """
    
    @abstractmethod
    async def start_chain(self, signal: Dict[str, Any]) -> str:
        """
        开始决策链 / Start decision chain
        返回链ID / Returns chain ID
        """
        pass
    
    @abstractmethod
    async def record_decision(self, record: DecisionRecord) -> bool:
        """记录决策 / Record decision"""
        pass
    
    @abstractmethod
    async def complete_chain(
        self, 
        chain_id: str, 
        state: DecisionState,
        order: Optional[Dict[str, Any]] = None
    ) -> bool:
        """完成决策链 / Complete decision chain"""
        pass
    
    @abstractmethod
    async def get_chain(self, chain_id: str) -> Optional[DecisionChain]:
        """获取决策链 / Get decision chain"""
        pass
    
    @abstractmethod
    async def query_chains(
        self,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        state: Optional[DecisionState] = None
    ) -> List[DecisionChain]:
        """查询决策链 / Query decision chains"""
        pass


class CircuitBreakerInterface(ABC):
    """
    熔断器接口 / Circuit Breaker Interface
    """
    
    @abstractmethod
    async def check(self, confidence: float) -> bool:
        """
        检查是否允许通过 / Check if allowed to pass
        返回True表示允许 / Returns True if allowed
        """
        pass
    
    @abstractmethod
    async def record_success(self) -> None:
        """记录成功 / Record success"""
        pass
    
    @abstractmethod
    async def record_failure(self, reason: str) -> None:
        """记录失败 / Record failure"""
        pass
    
    @abstractmethod
    async def get_state(self) -> CircuitBreakerState:
        """获取熔断器状态 / Get circuit breaker state"""
        pass
    
    @abstractmethod
    async def reset(self) -> None:
        """重置熔断器 / Reset circuit breaker"""
        pass


class AuditServiceInterface(ABC):
    """
    审计服务接口 / Audit Service Interface
    """
    
    @abstractmethod
    async def record(self, record: DecisionRecord) -> bool:
        """记录审计 / Record audit"""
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
        """查询审计记录 / Query audit records"""
        pass
    
    @abstractmethod
    async def export(
        self,
        records: List[DecisionRecord],
        format: str = "csv"
    ) -> bytes:
        """导出审计记录 / Export audit records"""
        pass
```



## Data Models

### Database Schema

```sql
-- =============================================================================
-- 智能体配置表 / Agent Configuration Table
-- =============================================================================
CREATE TABLE agent_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 智能体标识 / Agent identification
    agent_id VARCHAR(100) NOT NULL UNIQUE,
    agent_type VARCHAR(20) NOT NULL,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    
    -- 连接配置 / Connection config
    input_channels JSONB NOT NULL DEFAULT '[]',
    output_channels JSONB NOT NULL DEFAULT '[]',
    
    -- 处理配置 / Processing config
    timeout_ms INTEGER NOT NULL DEFAULT 5000,
    retry_count INTEGER NOT NULL DEFAULT 3,
    parameters JSONB NOT NULL DEFAULT '{}',
    
    -- 状态 / State
    state VARCHAR(20) NOT NULL DEFAULT 'created',
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    deleted_at TIMESTAMPTZ,
    version INTEGER DEFAULT 1,
    
    -- 约束 / Constraints
    CONSTRAINT chk_agent_type CHECK (
        agent_type IN ('signal', 'risk', 'execution', 'custom')
    ),
    CONSTRAINT chk_agent_state CHECK (
        state IN ('created', 'deployed', 'running', 'paused', 'stopped', 'error')
    )
);

CREATE INDEX idx_agent_configs_type ON agent_configs(agent_type);
CREATE INDEX idx_agent_configs_state ON agent_configs(state);


-- =============================================================================
-- 决策链表 / Decision Chain Table
-- =============================================================================
CREATE TABLE decision_chains (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 链标识 / Chain identification
    chain_id VARCHAR(100) NOT NULL UNIQUE,
    
    -- 状态 / State
    state VARCHAR(20) NOT NULL DEFAULT 'pending',
    
    -- 输入输出 / Input/Output
    initial_signal JSONB NOT NULL,
    final_order JSONB,
    
    -- 时间信息 / Timing info
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    total_duration_ms DECIMAL(10, 2),
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 约束 / Constraints
    CONSTRAINT chk_chain_state CHECK (
        state IN ('pending', 'processing', 'passed', 'rejected', 'executed', 'failed')
    )
);

CREATE INDEX idx_decision_chains_state ON decision_chains(state);
CREATE INDEX idx_decision_chains_time ON decision_chains(started_at DESC);


-- =============================================================================
-- 决策记录表 / Decision Record Table
-- =============================================================================
CREATE TABLE decision_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 决策标识 / Decision identification
    decision_id VARCHAR(100) NOT NULL UNIQUE,
    chain_id VARCHAR(100) NOT NULL REFERENCES decision_chains(chain_id),
    
    -- 智能体信息 / Agent info
    agent_id VARCHAR(100) NOT NULL,
    agent_type VARCHAR(20) NOT NULL,
    
    -- 决策内容 / Decision content
    input_data JSONB NOT NULL,
    output_data JSONB,
    state VARCHAR(20) NOT NULL DEFAULT 'pending',
    
    -- 推理信息 / Reasoning info
    applied_rules JSONB NOT NULL DEFAULT '[]',
    confidence DECIMAL(5, 4),
    reason TEXT,
    
    -- 时间信息 / Timing info
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    duration_ms DECIMAL(10, 2),
    
    -- 关联信息 / Association info
    order_id UUID,
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 约束 / Constraints
    CONSTRAINT chk_decision_state CHECK (
        state IN ('pending', 'processing', 'passed', 'rejected', 'executed', 'failed')
    )
);

CREATE INDEX idx_decision_records_chain ON decision_records(chain_id);
CREATE INDEX idx_decision_records_agent ON decision_records(agent_id);
CREATE INDEX idx_decision_records_time ON decision_records(started_at DESC);


-- =============================================================================
-- 熔断器状态表 / Circuit Breaker State Table
-- =============================================================================
CREATE TABLE circuit_breaker_states (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 标识 / Identification
    breaker_id VARCHAR(100) NOT NULL UNIQUE,
    agent_id VARCHAR(100) NOT NULL,
    
    -- 状态 / State
    state VARCHAR(20) NOT NULL DEFAULT 'closed',
    failure_count INTEGER NOT NULL DEFAULT 0,
    
    -- 时间信息 / Timing info
    last_failure_time TIMESTAMPTZ,
    last_success_time TIMESTAMPTZ,
    half_open_success_count INTEGER NOT NULL DEFAULT 0,
    
    -- 配置 / Config
    confidence_threshold DECIMAL(5, 4) NOT NULL DEFAULT 0.3,
    failure_threshold INTEGER NOT NULL DEFAULT 5,
    recovery_timeout_seconds INTEGER NOT NULL DEFAULT 60,
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 约束 / Constraints
    CONSTRAINT chk_circuit_state CHECK (
        state IN ('closed', 'open', 'half_open')
    )
);

CREATE INDEX idx_circuit_breaker_agent ON circuit_breaker_states(agent_id);


-- =============================================================================
-- 智能体审计日志表 / Agent Audit Log Table
-- =============================================================================
CREATE TABLE agent_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 操作信息 / Operation info
    operation_type VARCHAR(50) NOT NULL,
    agent_id VARCHAR(100) NOT NULL,
    
    -- 操作详情 / Operation details
    input_data JSONB,
    output_data JSONB,
    applied_rules JSONB,
    decision_state VARCHAR(20),
    
    -- 用户信息 / User info
    user_id UUID REFERENCES users(id),
    is_manual_override BOOLEAN NOT NULL DEFAULT FALSE,
    override_reason TEXT,
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 约束 / Constraints
    CONSTRAINT chk_audit_operation CHECK (
        operation_type IN (
            'register', 'deploy', 'undeploy', 'pause', 'resume',
            'process', 'decision', 'override', 'circuit_break'
        )
    )
);

CREATE INDEX idx_agent_audit_agent ON agent_audit_logs(agent_id);
CREATE INDEX idx_agent_audit_time ON agent_audit_logs(created_at DESC);
CREATE INDEX idx_agent_audit_operation ON agent_audit_logs(operation_type);
```

### Message Schema

```python
"""
消息格式定义 / Message Format Definition
"""
from dataclasses import dataclass, field
from typing import Dict, Any, List
from datetime import datetime
import json

@dataclass
class SignalMessage:
    """
    信号消息 / Signal Message
    
    从模型服务到Signal Agent的消息格式
    Message format from Model Service to Signal Agent
    """
    symbol: str
    timestamp: datetime
    direction: int  # 1=买, -1=卖, 0=持有
    strength: float  # 0-1
    confidence: float  # 0-1
    model_id: str
    model_version: str
    features: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RiskCheckMessage:
    """
    风控检查消息 / Risk Check Message
    
    从Signal Agent到Risk Agent的消息格式
    Message format from Signal Agent to Risk Agent
    """
    signal: SignalMessage
    position_size: float
    current_positions: Dict[str, float]
    account_value: float
    daily_pnl: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RiskResultMessage:
    """
    风控结果消息 / Risk Result Message
    
    从Risk Agent返回的消息格式
    Message format returned from Risk Agent
    """
    passed: bool
    signal: SignalMessage
    checked_rules: List[str]
    violated_rules: List[str]
    adjusted_size: float  # 调整后的仓位大小
    reason: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ExecutionMessage:
    """
    执行消息 / Execution Message
    
    从Risk Agent到Execution Agent的消息格式
    Message format from Risk Agent to Execution Agent
    """
    signal: SignalMessage
    approved_size: float
    execution_strategy: str  # "market", "limit", "twap", "vwap"
    urgency: str  # "low", "medium", "high"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class OrderMessage:
    """
    订单消息 / Order Message
    
    从Execution Agent到Order Service的消息格式
    Message format from Execution Agent to Order Service
    """
    order_id: str
    symbol: str
    side: str  # "buy", "sell"
    order_type: str  # "market", "limit"
    quantity: float
    price: float = None  # 限价单价格
    time_in_force: str = "day"
    metadata: Dict[str, Any] = field(default_factory=dict)
```

### Serialization Format

```python
"""
智能体配置序列化格式 / Agent Configuration Serialization Format
"""
from dataclasses import dataclass
from typing import Dict, Any, List
import json
import hashlib

@dataclass
class AgentPackage:
    """
    智能体配置打包格式 / Agent Configuration Package Format
    """
    # 配置信息 / Config info
    agent_id: str
    agent_type: str
    name: str
    description: str
    
    # 连接配置 / Connection config
    input_channels: List[str]
    output_channels: List[str]
    
    # 处理配置 / Processing config
    timeout_ms: int
    retry_count: int
    parameters: Dict[str, Any]
    
    # 自定义代码 / Custom code (for custom agents)
    custom_code: str = ""
    code_checksum: str = ""
    
    # 依赖信息 / Dependency info
    dependencies: Dict[str, str] = None
    
    def to_json(self) -> str:
        """序列化为JSON / Serialize to JSON"""
        return json.dumps({
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "name": self.name,
            "description": self.description,
            "input_channels": self.input_channels,
            "output_channels": self.output_channels,
            "timeout_ms": self.timeout_ms,
            "retry_count": self.retry_count,
            "parameters": self.parameters,
            "custom_code": self.custom_code,
            "code_checksum": self.code_checksum,
            "dependencies": self.dependencies or {}
        }, indent=2)
    
    @classmethod
    def from_json(cls, json_str: str) -> "AgentPackage":
        """从JSON反序列化 / Deserialize from JSON"""
        data = json.loads(json_str)
        return cls(**data)
    
    def validate_checksum(self) -> bool:
        """验证代码校验和 / Validate code checksum"""
        if not self.custom_code:
            return True
        computed = hashlib.sha256(self.custom_code.encode()).hexdigest()
        return computed == self.code_checksum
```



## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, the following correctness properties have been identified for property-based testing:

### Property 1: Configuration Validation Completeness

*For any* agent configuration, the validation process SHALL either accept a valid configuration and register the agent, or reject an invalid configuration with specific error messages indicating the validation failures.

**Validates: Requirements 1.1**

### Property 2: Communication Channel Establishment

*For any* complete decision chain with all agents deployed, the Agent_Framework SHALL establish bidirectional communication channels between consecutive agents in the chain.

**Validates: Requirements 1.5**

### Property 3: Decision Chain Traceability

*For any* message processed by an agent, the system SHALL record: (1) input data with timestamp, (2) processing steps, (3) output data with timestamp, (4) confidence scores, and (5) applied rules. The complete trace SHALL be queryable by chain ID.

**Validates: Requirements 2.1, 2.3, 2.4**

### Property 4: Agent Status Query Completeness

*For any* agent status query, the response SHALL include: current state, count of pending messages, and recent decision history (last N decisions).

**Validates: Requirements 2.2**

### Property 5: Risk Agent Routing Enforcement

*For any* trading signal generated by Signal_Agent, the signal SHALL be routed to Risk_Agent before reaching Execution_Agent. No signal SHALL bypass risk checking.

**Validates: Requirements 3.1**

### Property 6: Risk Rule Evaluation Completeness

*For any* signal received by Risk_Agent, all configured risk rules SHALL be evaluated, and the result SHALL include: pass/reject decision, list of checked rules, list of violated rules (if any), and rejection reason (if rejected).

**Validates: Requirements 3.2, 3.3**

### Property 7: Circuit Breaker Behavior

*For any* sequence of model predictions where confidence drops below the configured threshold for N consecutive times, the circuit breaker SHALL: (1) transition to OPEN state, (2) halt new signal processing, (3) notify designated personnel, and (4) log the event with details.

**Validates: Requirements 3.4, 3.5**

### Property 8: Sandbox Execution Isolation

*For any* custom agent code execution, the code SHALL run in a sandboxed environment where: (1) resource usage is limited, (2) non-whitelisted external resource access is blocked, and (3) exceptions are caught without affecting other agents.

**Validates: Requirements 4.2, 4.3, 4.4**

### Property 9: Message Delivery Latency

*For any* synchronous message sent between agents, the delivery latency SHALL be below 10ms under normal load conditions.

**Validates: Requirements 5.2**

### Property 10: Message Retry Behavior

*For any* failed message delivery, the system SHALL retry with exponential backoff (delays: 100ms, 200ms, 400ms, ...) up to the configured retry count, and notify on persistent failure.

**Validates: Requirements 5.3**

### Property 11: Agent Pause/Resume Behavior

*For any* pause request, the agent SHALL stop processing new messages within 1 second. *For any* resume request, the agent SHALL restore to active state and process all pending messages in order.

**Validates: Requirements 6.1, 6.2**

### Property 12: Manual Override Recording

*For any* manual override of an agent decision, the system SHALL record: user ID, timestamp, original decision, override action, and reason. The decision chain SHALL continue with the overridden result.

**Validates: Requirements 6.3, 6.4**

### Property 13: Audit Record Completeness

*For any* agent decision, the audit record SHALL include: input data, applied rules, output data, decision state, and timestamp. Audit queries SHALL support filtering by agent, time range, decision type, and outcome.

**Validates: Requirements 7.1, 7.2**

### Property 14: Decision-Order Bidirectional Linking

*For any* decision that leads to an order, the system SHALL maintain bidirectional links: decision record contains order_id, and order record contains decision_id.

**Validates: Requirements 7.4**

### Property 15: Backtest Data Leakage Prevention

*For any* backtest execution, the agent chain SHALL only have access to data with timestamps before the current simulation time. Future data access SHALL be blocked.

**Validates: Requirements 8.4**

### Property 16: Threshold-Based Alerting

*For any* monitored metric (processing latency, error rate) that exceeds its configured threshold, the system SHALL trigger an alert within 60 seconds and log detailed information.

**Validates: Requirements 9.2, 9.3**

### Property 17: Health Check Response Completeness

*For any* health check request, the response SHALL include: status of all registered agents, status of all communication channels, and overall system health.

**Validates: Requirements 9.4**

### Property 18: Configuration Serialization Round-Trip

*For any* agent configuration, serializing then deserializing SHALL produce a configuration that: (1) passes validation, (2) is deployable, and (3) behaves identically to the original when processing the same inputs.

**Validates: Requirements 10.3**


## Error Handling

### Error Categories

```python
"""
错误处理设计 / Error Handling Design
"""
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any

class AgentErrorCategory(Enum):
    """错误类别 / Error Category"""
    VALIDATION = "validation"      # 配置验证错误
    DEPLOYMENT = "deployment"      # 部署错误
    COMMUNICATION = "communication"  # 通信错误
    PROCESSING = "processing"      # 处理错误
    SANDBOX = "sandbox"            # 沙箱错误
    CIRCUIT_BREAKER = "circuit_breaker"  # 熔断错误
    SYSTEM = "system"              # 系统错误


class AgentErrorCode(Enum):
    """错误代码 / Error Code"""
    # 验证错误 / Validation errors (1xxx)
    INVALID_CONFIG = 1001
    INVALID_AGENT_TYPE = 1002
    MISSING_REQUIRED_FIELD = 1003
    INVALID_CHANNEL_CONFIG = 1004
    
    # 部署错误 / Deployment errors (2xxx)
    AGENT_NOT_FOUND = 2001
    DEPLOYMENT_FAILED = 2002
    CONNECTION_FAILED = 2003
    ALREADY_DEPLOYED = 2004
    
    # 通信错误 / Communication errors (3xxx)
    MESSAGE_DELIVERY_FAILED = 3001
    CHANNEL_NOT_FOUND = 3002
    TIMEOUT = 3003
    RETRY_EXHAUSTED = 3004
    
    # 处理错误 / Processing errors (4xxx)
    PROCESSING_FAILED = 4001
    INVALID_INPUT = 4002
    RULE_EVALUATION_FAILED = 4003
    
    # 沙箱错误 / Sandbox errors (5xxx)
    SANDBOX_VIOLATION = 5001
    RESOURCE_LIMIT_EXCEEDED = 5002
    FORBIDDEN_ACCESS = 5003
    CODE_VALIDATION_FAILED = 5004
    
    # 熔断错误 / Circuit breaker errors (6xxx)
    CIRCUIT_OPEN = 6001
    CONFIDENCE_TOO_LOW = 6002
    
    # 系统错误 / System errors (9xxx)
    INTERNAL_ERROR = 9001
    RESOURCE_EXHAUSTED = 9002


@dataclass
class AgentError(Exception):
    """
    智能体错误基类 / Agent Error Base Class
    """
    code: AgentErrorCode
    message: str
    category: AgentErrorCategory
    agent_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code.value,
            "message": self.message,
            "category": self.category.value,
            "agent_id": self.agent_id,
            "details": self.details or {}
        }
```

### Error Recovery Strategies

| 错误类型 | 恢复策略 | 重试次数 |
|---------|---------|---------|
| 消息投递失败 | 指数退避重试 | 3次 |
| 处理超时 | 跳过当前消息，记录错误 | 0次 |
| 沙箱违规 | 终止自定义代码，使用默认行为 | 0次 |
| 熔断触发 | 等待恢复超时，尝试半开状态 | 自动 |
| 连接失败 | 重新建立连接 | 5次 |

### Circuit Breaker Configuration

```python
"""
熔断器配置 / Circuit Breaker Configuration
"""

CIRCUIT_BREAKER_DEFAULTS = {
    "confidence_threshold": 0.3,
    "failure_threshold": 5,
    "recovery_timeout_seconds": 60,
    "half_open_requests": 3,
    "rejection_rate_threshold": 0.5,
    "error_rate_threshold": 0.05
}
```


## Testing Strategy

### Dual Testing Approach

本智能体框架采用单元测试和属性测试相结合的双重测试策略：

1. **单元测试**: 验证特定示例、边界情况和错误条件
2. **属性测试**: 验证应在所有输入上成立的通用属性

### Property-Based Testing Framework

**选用框架**: `hypothesis` (Python)

```python
"""
属性测试配置 / Property-Based Testing Configuration
"""
from hypothesis import settings, Verbosity

# 全局配置 / Global configuration
settings.register_profile(
    "default",
    max_examples=100,
    verbosity=Verbosity.normal,
    deadline=None
)

settings.register_profile(
    "ci",
    max_examples=50,
    verbosity=Verbosity.quiet
)
```

### Test Categories

#### Unit Tests

| 测试类别 | 覆盖范围 | 示例 |
|---------|---------|------|
| 配置验证 | AgentConfig验证 | 无效类型、缺失字段 |
| 消息路由 | Coordinator路由逻辑 | 正确路由、错误处理 |
| 熔断器 | CircuitBreaker状态转换 | 触发、恢复、半开 |
| 沙箱 | 资源限制、访问控制 | 超时、内存限制 |

#### Property-Based Tests

每个属性测试必须：
1. 使用 `hypothesis` 框架
2. 配置最少100次迭代
3. 标注对应的正确性属性编号
4. 标注验证的需求条款

```python
"""
属性测试示例 / Property-Based Test Example
"""
from hypothesis import given, strategies as st
from datetime import datetime

# **Feature: agent-framework, Property 18: Configuration Serialization Round-Trip**
# **Validates: Requirements 10.3**
@given(
    agent_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N'))),
    agent_type=st.sampled_from(["signal", "risk", "execution", "custom"]),
    name=st.text(min_size=1, max_size=100),
    timeout_ms=st.integers(min_value=100, max_value=60000),
    retry_count=st.integers(min_value=0, max_value=10)
)
def test_config_serialization_round_trip(agent_id, agent_type, name, timeout_ms, retry_count):
    """
    测试配置序列化往返一致性
    Test configuration serialization round-trip consistency
    """
    # 创建原始配置 / Create original config
    original = AgentPackage(
        agent_id=agent_id,
        agent_type=agent_type,
        name=name,
        description="Test agent",
        input_channels=["input"],
        output_channels=["output"],
        timeout_ms=timeout_ms,
        retry_count=retry_count,
        parameters={"key": "value"}
    )
    
    # 序列化然后反序列化 / Serialize then deserialize
    json_str = original.to_json()
    restored = AgentPackage.from_json(json_str)
    
    # 验证一致性 / Verify consistency
    assert restored.agent_id == original.agent_id
    assert restored.agent_type == original.agent_type
    assert restored.name == original.name
    assert restored.timeout_ms == original.timeout_ms
    assert restored.retry_count == original.retry_count
    assert restored.parameters == original.parameters
```

### Test Data Generation Strategies

```python
"""
测试数据生成策略 / Test Data Generation Strategies
"""
from hypothesis import strategies as st

# 智能体ID策略 / Agent ID strategy
agent_id_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('L', 'N'), whitelist_characters='-_'),
    min_size=1,
    max_size=100
)

# 信号消息策略 / Signal message strategy
signal_message_strategy = st.fixed_dictionaries({
    "symbol": st.text(min_size=1, max_size=10, alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
    "direction": st.sampled_from([-1, 0, 1]),
    "strength": st.floats(min_value=0.0, max_value=1.0),
    "confidence": st.floats(min_value=0.0, max_value=1.0),
    "model_id": st.text(min_size=1, max_size=50),
    "model_version": st.text(min_size=1, max_size=20)
})

# 风控规则策略 / Risk rule strategy
risk_rule_strategy = st.fixed_dictionaries({
    "rule_id": st.text(min_size=1, max_size=50),
    "rule_type": st.sampled_from(["position_limit", "loss_limit", "frequency_limit"]),
    "threshold": st.floats(min_value=0.0, max_value=1.0)
})

# 决策链策略 / Decision chain strategy
decision_chain_strategy = st.lists(
    st.fixed_dictionaries({
        "agent_type": st.sampled_from(["signal", "risk", "execution"]),
        "state": st.sampled_from(["passed", "rejected", "executed"]),
        "confidence": st.floats(min_value=0.0, max_value=1.0)
    }),
    min_size=1,
    max_size=5
)
```

### Performance Testing

```python
"""
性能测试配置 / Performance Testing Configuration
"""

PERFORMANCE_TEST_CONFIG = {
    "message_latency": {
        "test_iterations": 10000,
        "target_p99_ms": 10,
        "concurrent_senders": 10
    },
    "decision_chain": {
        "test_iterations": 1000,
        "target_p99_ms": 100,
        "chain_length": 3
    },
    "throughput": {
        "duration_seconds": 60,
        "target_messages_per_second": 1000
    }
}
```

