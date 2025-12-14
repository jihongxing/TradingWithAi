"""
智能体框架模块 / Agent Framework Module

提供多智能体协作框架，将模型预测信号转化为可执行的交易决策。
Provides multi-agent collaboration framework to transform model predictions into executable trading decisions.
"""

from src.services.agent_framework.models import (
    AgentType,
    AgentState,
    DecisionState,
    CircuitState,
    AgentConfig,
    AgentMessage,
    DecisionRecord,
    DecisionChain,
    CircuitBreakerConfig,
    CircuitBreakerState,
)
from src.services.agent_framework.interfaces import (
    AgentInterface,
    AgentManagerInterface,
    CoordinatorInterface,
    DecisionTrackerInterface,
    CircuitBreakerInterface,
    AuditServiceInterface,
)
from src.services.agent_framework.exceptions import (
    AgentErrorCategory,
    AgentErrorCode,
    AgentError,
)

__all__ = [
    # Enums
    "AgentType",
    "AgentState",
    "DecisionState",
    "CircuitState",
    # Data Models
    "AgentConfig",
    "AgentMessage",
    "DecisionRecord",
    "DecisionChain",
    "CircuitBreakerConfig",
    "CircuitBreakerState",
    # Interfaces
    "AgentInterface",
    "AgentManagerInterface",
    "CoordinatorInterface",
    "DecisionTrackerInterface",
    "CircuitBreakerInterface",
    "AuditServiceInterface",
    # Exceptions
    "AgentErrorCategory",
    "AgentErrorCode",
    "AgentError",
]
