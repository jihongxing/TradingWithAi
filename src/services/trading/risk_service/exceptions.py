"""
风控服务异常定义 / Risk Service Exception Definitions

定义风控服务相关的自定义异常
Defines custom exceptions for risk service
"""

from enum import Enum
from typing import Optional, Dict, Any, List

from src.core.exceptions.base import QuantPlatformError


class RiskErrorCode(str, Enum):
    """
    风控错误码枚举 / Risk Error Code Enum
    """
    RULE_NOT_FOUND = "RULE_NOT_FOUND"
    RULE_VALIDATION_FAILED = "RULE_VALIDATION_FAILED"
    RULE_EXECUTION_FAILED = "RULE_EXECUTION_FAILED"
    RISK_CHECK_FAILED = "RISK_CHECK_FAILED"
    POSITION_LIMIT_EXCEEDED = "POSITION_LIMIT_EXCEEDED"
    LOSS_LIMIT_EXCEEDED = "LOSS_LIMIT_EXCEEDED"
    TRADE_LIMIT_EXCEEDED = "TRADE_LIMIT_EXCEEDED"
    CIRCUIT_BREAKER_TRIGGERED = "CIRCUIT_BREAKER_TRIGGERED"
    STATE_UPDATE_FAILED = "STATE_UPDATE_FAILED"
    INVALID_RULE_EXPRESSION = "INVALID_RULE_EXPRESSION"


class RiskServiceError(QuantPlatformError):
    """
    风控服务基础异常 / Risk Service Base Exception
    """
    def __init__(
        self,
        message: str = "Risk service error / 风控服务错误",
        code: RiskErrorCode = RiskErrorCode.RISK_CHECK_FAILED,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message)
        self.code = code
        self.details = details or {}


class RuleNotFoundError(RiskServiceError):
    """
    规则未找到异常 / Rule Not Found Exception
    """
    def __init__(self, rule_id: str):
        super().__init__(
            message=f"Risk rule not found: {rule_id} / 风控规则未找到: {rule_id}",
            code=RiskErrorCode.RULE_NOT_FOUND,
            details={"rule_id": rule_id}
        )


class RuleValidationError(RiskServiceError):
    """
    规则验证异常 / Rule Validation Exception
    """
    def __init__(self, message: str, errors: Optional[List[Dict[str, Any]]] = None):
        super().__init__(
            message=message,
            code=RiskErrorCode.RULE_VALIDATION_FAILED,
            details={"validation_errors": errors or []}
        )


class RiskCheckRejectedError(RiskServiceError):
    """
    风控检查拒绝异常 / Risk Check Rejected Exception
    """
    def __init__(
        self,
        account_id: str,
        rejected_rules: List[str],
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            message=f"Risk check rejected for account {account_id}",
            code=RiskErrorCode.RISK_CHECK_FAILED,
            details={
                "account_id": account_id,
                "rejected_rules": rejected_rules,
                **(details or {})
            }
        )


class CircuitBreakerTriggeredError(RiskServiceError):
    """
    熔断器触发异常 / Circuit Breaker Triggered Exception
    """
    def __init__(self, account_id: str, reason: str, cumulative_loss: float):
        super().__init__(
            message=f"Circuit breaker triggered for account {account_id}: {reason}",
            code=RiskErrorCode.CIRCUIT_BREAKER_TRIGGERED,
            details={
                "account_id": account_id,
                "reason": reason,
                "cumulative_loss": cumulative_loss
            }
        )


class InvalidRuleExpressionError(RiskServiceError):
    """
    无效规则表达式异常 / Invalid Rule Expression Exception
    """
    def __init__(self, expression: str, error_message: str):
        super().__init__(
            message=f"Invalid rule expression: {error_message}",
            code=RiskErrorCode.INVALID_RULE_EXPRESSION,
            details={"expression": expression, "error": error_message}
        )
