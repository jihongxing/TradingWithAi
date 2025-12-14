"""
智能体框架异常定义 / Agent Framework Exception Definitions

定义智能体框架的自定义异常和错误处理。
Defines custom exceptions and error handling for the agent framework.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class AgentErrorCategory(Enum):
    """
    错误类别 / Error Category
    
    定义错误的分类。
    Defines error categories.
    """
    VALIDATION = "validation"           # 配置验证错误 / Configuration validation error
    DEPLOYMENT = "deployment"           # 部署错误 / Deployment error
    COMMUNICATION = "communication"     # 通信错误 / Communication error
    PROCESSING = "processing"           # 处理错误 / Processing error
    SANDBOX = "sandbox"                 # 沙箱错误 / Sandbox error
    CIRCUIT_BREAKER = "circuit_breaker" # 熔断错误 / Circuit breaker error
    SYSTEM = "system"                   # 系统错误 / System error


class AgentErrorCode(Enum):
    """
    错误代码 / Error Code
    
    定义具体的错误代码。
    Defines specific error codes.
    """
    # 验证错误 / Validation errors (1xxx)
    INVALID_CONFIG = 1001
    INVALID_AGENT_TYPE = 1002
    MISSING_REQUIRED_FIELD = 1003
    INVALID_CHANNEL_CONFIG = 1004
    INVALID_PARAMETER = 1005
    SCHEMA_VALIDATION_FAILED = 1006
    
    # 部署错误 / Deployment errors (2xxx)
    AGENT_NOT_FOUND = 2001
    DEPLOYMENT_FAILED = 2002
    CONNECTION_FAILED = 2003
    ALREADY_DEPLOYED = 2004
    NOT_DEPLOYED = 2005
    AGENT_ALREADY_EXISTS = 2006
    
    # 通信错误 / Communication errors (3xxx)
    MESSAGE_DELIVERY_FAILED = 3001
    CHANNEL_NOT_FOUND = 3002
    TIMEOUT = 3003
    RETRY_EXHAUSTED = 3004
    INVALID_MESSAGE = 3005
    ROUTING_FAILED = 3006
    
    # 处理错误 / Processing errors (4xxx)
    PROCESSING_FAILED = 4001
    INVALID_INPUT = 4002
    RULE_EVALUATION_FAILED = 4003
    DECISION_FAILED = 4004
    AGENT_PAUSED = 4005
    
    # 沙箱错误 / Sandbox errors (5xxx)
    SANDBOX_VIOLATION = 5001
    RESOURCE_LIMIT_EXCEEDED = 5002
    FORBIDDEN_ACCESS = 5003
    CODE_VALIDATION_FAILED = 5004
    EXECUTION_TIMEOUT = 5005
    MEMORY_LIMIT_EXCEEDED = 5006
    
    # 熔断错误 / Circuit breaker errors (6xxx)
    CIRCUIT_OPEN = 6001
    CONFIDENCE_TOO_LOW = 6002
    CIRCUIT_HALF_OPEN = 6003
    
    # 系统错误 / System errors (9xxx)
    INTERNAL_ERROR = 9001
    RESOURCE_EXHAUSTED = 9002
    DATABASE_ERROR = 9003
    REDIS_ERROR = 9004


# 错误代码到类别的映射 / Error code to category mapping
ERROR_CODE_CATEGORY_MAP: Dict[AgentErrorCode, AgentErrorCategory] = {
    # Validation errors
    AgentErrorCode.INVALID_CONFIG: AgentErrorCategory.VALIDATION,
    AgentErrorCode.INVALID_AGENT_TYPE: AgentErrorCategory.VALIDATION,
    AgentErrorCode.MISSING_REQUIRED_FIELD: AgentErrorCategory.VALIDATION,
    AgentErrorCode.INVALID_CHANNEL_CONFIG: AgentErrorCategory.VALIDATION,
    AgentErrorCode.INVALID_PARAMETER: AgentErrorCategory.VALIDATION,
    AgentErrorCode.SCHEMA_VALIDATION_FAILED: AgentErrorCategory.VALIDATION,
    # Deployment errors
    AgentErrorCode.AGENT_NOT_FOUND: AgentErrorCategory.DEPLOYMENT,
    AgentErrorCode.DEPLOYMENT_FAILED: AgentErrorCategory.DEPLOYMENT,
    AgentErrorCode.CONNECTION_FAILED: AgentErrorCategory.DEPLOYMENT,
    AgentErrorCode.ALREADY_DEPLOYED: AgentErrorCategory.DEPLOYMENT,
    AgentErrorCode.NOT_DEPLOYED: AgentErrorCategory.DEPLOYMENT,
    AgentErrorCode.AGENT_ALREADY_EXISTS: AgentErrorCategory.DEPLOYMENT,
    # Communication errors
    AgentErrorCode.MESSAGE_DELIVERY_FAILED: AgentErrorCategory.COMMUNICATION,
    AgentErrorCode.CHANNEL_NOT_FOUND: AgentErrorCategory.COMMUNICATION,
    AgentErrorCode.TIMEOUT: AgentErrorCategory.COMMUNICATION,
    AgentErrorCode.RETRY_EXHAUSTED: AgentErrorCategory.COMMUNICATION,
    AgentErrorCode.INVALID_MESSAGE: AgentErrorCategory.COMMUNICATION,
    AgentErrorCode.ROUTING_FAILED: AgentErrorCategory.COMMUNICATION,
    # Processing errors
    AgentErrorCode.PROCESSING_FAILED: AgentErrorCategory.PROCESSING,
    AgentErrorCode.INVALID_INPUT: AgentErrorCategory.PROCESSING,
    AgentErrorCode.RULE_EVALUATION_FAILED: AgentErrorCategory.PROCESSING,
    AgentErrorCode.DECISION_FAILED: AgentErrorCategory.PROCESSING,
    AgentErrorCode.AGENT_PAUSED: AgentErrorCategory.PROCESSING,
    # Sandbox errors
    AgentErrorCode.SANDBOX_VIOLATION: AgentErrorCategory.SANDBOX,
    AgentErrorCode.RESOURCE_LIMIT_EXCEEDED: AgentErrorCategory.SANDBOX,
    AgentErrorCode.FORBIDDEN_ACCESS: AgentErrorCategory.SANDBOX,
    AgentErrorCode.CODE_VALIDATION_FAILED: AgentErrorCategory.SANDBOX,
    AgentErrorCode.EXECUTION_TIMEOUT: AgentErrorCategory.SANDBOX,
    AgentErrorCode.MEMORY_LIMIT_EXCEEDED: AgentErrorCategory.SANDBOX,
    # Circuit breaker errors
    AgentErrorCode.CIRCUIT_OPEN: AgentErrorCategory.CIRCUIT_BREAKER,
    AgentErrorCode.CONFIDENCE_TOO_LOW: AgentErrorCategory.CIRCUIT_BREAKER,
    AgentErrorCode.CIRCUIT_HALF_OPEN: AgentErrorCategory.CIRCUIT_BREAKER,
    # System errors
    AgentErrorCode.INTERNAL_ERROR: AgentErrorCategory.SYSTEM,
    AgentErrorCode.RESOURCE_EXHAUSTED: AgentErrorCategory.SYSTEM,
    AgentErrorCode.DATABASE_ERROR: AgentErrorCategory.SYSTEM,
    AgentErrorCode.REDIS_ERROR: AgentErrorCategory.SYSTEM,
}


@dataclass
class AgentError(Exception):
    """
    智能体错误基类 / Agent Error Base Class
    
    所有智能体框架异常的基类。
    Base class for all agent framework exceptions.
    
    Attributes:
        code: 错误代码 / Error code
        message: 错误消息 / Error message
        category: 错误类别 / Error category
        agent_id: 相关智能体ID / Related agent ID
        details: 错误详情 / Error details
    """
    code: AgentErrorCode
    message: str
    category: AgentErrorCategory = field(init=False)
    agent_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    
    def __post_init__(self):
        """
        初始化后处理 / Post-initialization processing
        
        自动设置错误类别。
        Automatically set error category.
        """
        self.category = ERROR_CODE_CATEGORY_MAP.get(
            self.code, AgentErrorCategory.SYSTEM
        )
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        
        Returns:
            字典表示 / Dictionary representation
        """
        return {
            "code": self.code.value,
            "message": self.message,
            "category": self.category.value,
            "agent_id": self.agent_id,
            "details": self.details or {},
        }
    
    def __str__(self) -> str:
        """
        字符串表示 / String representation
        
        Returns:
            错误描述字符串 / Error description string
        """
        parts = [f"[{self.code.name}] {self.message}"]
        if self.agent_id:
            parts.append(f"(agent: {self.agent_id})")
        return " ".join(parts)


# =============================================================================
# 便捷异常类 / Convenience Exception Classes
# =============================================================================


class ValidationError(AgentError):
    """
    验证错误 / Validation Error
    
    配置或输入验证失败时抛出。
    Raised when configuration or input validation fails.
    """
    def __init__(
        self,
        message: str,
        code: AgentErrorCode = AgentErrorCode.INVALID_CONFIG,
        agent_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(code=code, message=message, agent_id=agent_id, details=details)


class DeploymentError(AgentError):
    """
    部署错误 / Deployment Error
    
    智能体部署失败时抛出。
    Raised when agent deployment fails.
    """
    def __init__(
        self,
        message: str,
        code: AgentErrorCode = AgentErrorCode.DEPLOYMENT_FAILED,
        agent_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(code=code, message=message, agent_id=agent_id, details=details)


class CommunicationError(AgentError):
    """
    通信错误 / Communication Error
    
    智能体间通信失败时抛出。
    Raised when inter-agent communication fails.
    """
    def __init__(
        self,
        message: str,
        code: AgentErrorCode = AgentErrorCode.MESSAGE_DELIVERY_FAILED,
        agent_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(code=code, message=message, agent_id=agent_id, details=details)


class ProcessingError(AgentError):
    """
    处理错误 / Processing Error
    
    消息处理失败时抛出。
    Raised when message processing fails.
    """
    def __init__(
        self,
        message: str,
        code: AgentErrorCode = AgentErrorCode.PROCESSING_FAILED,
        agent_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(code=code, message=message, agent_id=agent_id, details=details)


class SandboxError(AgentError):
    """
    沙箱错误 / Sandbox Error
    
    沙箱执行违规时抛出。
    Raised when sandbox execution violation occurs.
    """
    def __init__(
        self,
        message: str,
        code: AgentErrorCode = AgentErrorCode.SANDBOX_VIOLATION,
        agent_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(code=code, message=message, agent_id=agent_id, details=details)


class CircuitBreakerError(AgentError):
    """
    熔断器错误 / Circuit Breaker Error
    
    熔断器触发时抛出。
    Raised when circuit breaker is triggered.
    """
    def __init__(
        self,
        message: str,
        code: AgentErrorCode = AgentErrorCode.CIRCUIT_OPEN,
        agent_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(code=code, message=message, agent_id=agent_id, details=details)


# =============================================================================
# 错误恢复策略 / Error Recovery Strategies
# =============================================================================


class RecoveryStrategy(Enum):
    """
    恢复策略 / Recovery Strategy
    
    定义错误恢复策略。
    Defines error recovery strategies.
    """
    RETRY = "retry"                     # 重试 / Retry
    SKIP = "skip"                       # 跳过 / Skip
    FALLBACK = "fallback"               # 回退 / Fallback
    CIRCUIT_BREAK = "circuit_break"     # 熔断 / Circuit break
    RECONNECT = "reconnect"             # 重连 / Reconnect
    ABORT = "abort"                     # 中止 / Abort


# 错误类别到恢复策略的映射 / Error category to recovery strategy mapping
RECOVERY_STRATEGY_MAP: Dict[AgentErrorCategory, RecoveryStrategy] = {
    AgentErrorCategory.VALIDATION: RecoveryStrategy.ABORT,
    AgentErrorCategory.DEPLOYMENT: RecoveryStrategy.RETRY,
    AgentErrorCategory.COMMUNICATION: RecoveryStrategy.RETRY,
    AgentErrorCategory.PROCESSING: RecoveryStrategy.SKIP,
    AgentErrorCategory.SANDBOX: RecoveryStrategy.FALLBACK,
    AgentErrorCategory.CIRCUIT_BREAKER: RecoveryStrategy.CIRCUIT_BREAK,
    AgentErrorCategory.SYSTEM: RecoveryStrategy.ABORT,
}


# 错误类别到最大重试次数的映射 / Error category to max retry count mapping
MAX_RETRY_COUNT_MAP: Dict[AgentErrorCategory, int] = {
    AgentErrorCategory.VALIDATION: 0,
    AgentErrorCategory.DEPLOYMENT: 3,
    AgentErrorCategory.COMMUNICATION: 3,
    AgentErrorCategory.PROCESSING: 0,
    AgentErrorCategory.SANDBOX: 0,
    AgentErrorCategory.CIRCUIT_BREAKER: 0,
    AgentErrorCategory.SYSTEM: 0,
}


def get_recovery_strategy(error: AgentError) -> RecoveryStrategy:
    """
    获取恢复策略 / Get recovery strategy
    
    根据错误类型获取推荐的恢复策略。
    Get recommended recovery strategy based on error type.
    
    Args:
        error: 智能体错误 / Agent error
        
    Returns:
        恢复策略 / Recovery strategy
    """
    return RECOVERY_STRATEGY_MAP.get(error.category, RecoveryStrategy.ABORT)


def get_max_retry_count(error: AgentError) -> int:
    """
    获取最大重试次数 / Get max retry count
    
    根据错误类型获取最大重试次数。
    Get max retry count based on error type.
    
    Args:
        error: 智能体错误 / Agent error
        
    Returns:
        最大重试次数 / Max retry count
    """
    return MAX_RETRY_COUNT_MAP.get(error.category, 0)
