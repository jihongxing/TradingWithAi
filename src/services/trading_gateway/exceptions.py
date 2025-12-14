"""
交易网关异常定义 / Trading Gateway Exception Definitions

定义交易网关的自定义异常类
Defines custom exception classes for trading gateway
"""

from typing import Dict, Any, Optional, List


class TradingGatewayError(Exception):
    """
    交易网关基础异常 / Trading Gateway Base Exception
    
    所有交易网关异常的基类
    Base class for all trading gateway exceptions
    """
    
    def __init__(
        self,
        message: str,
        code: str = "TRADING_GATEWAY_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        """
        初始化异常 / Initialize exception
        
        Args:
            message: 错误消息 / Error message
            code: 错误代码 / Error code
            details: 详细信息 / Details
        """
        super().__init__(message)
        self.message = message
        self.code = code
        self.details = details or {}
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "code": self.code,
            "message": self.message,
            "details": self.details,
        }


# ============================================================================
# Order Exceptions / 订单异常
# ============================================================================

class OrderError(TradingGatewayError):
    """
    订单异常基类 / Order Exception Base Class
    """
    
    def __init__(
        self,
        message: str,
        order_id: str = "",
        code: str = "ORDER_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, code, details)
        self.order_id = order_id


class OrderNotFoundError(OrderError):
    """
    订单不存在异常 / Order Not Found Exception
    """
    
    def __init__(self, order_id: str):
        super().__init__(
            message=f"订单不存在 / Order not found: {order_id}",
            order_id=order_id,
            code="ORDER_NOT_FOUND"
        )


class OrderValidationError(OrderError):
    """
    订单验证异常 / Order Validation Exception
    """
    
    def __init__(
        self,
        message: str,
        order_id: str = "",
        validation_errors: Optional[List[str]] = None
    ):
        super().__init__(
            message=message,
            order_id=order_id,
            code="ORDER_VALIDATION_ERROR",
            details={"validation_errors": validation_errors or []}
        )
        self.validation_errors = validation_errors or []


class OrderStateError(OrderError):
    """
    订单状态异常 / Order State Exception
    """
    
    def __init__(
        self,
        order_id: str,
        current_status: str,
        target_status: str
    ):
        super().__init__(
            message=f"无效的状态转换 / Invalid state transition: {current_status} -> {target_status}",
            order_id=order_id,
            code="ORDER_STATE_ERROR",
            details={
                "current_status": current_status,
                "target_status": target_status
            }
        )


class OrderSubmissionError(OrderError):
    """
    订单提交异常 / Order Submission Exception
    """
    
    def __init__(
        self,
        message: str,
        order_id: str = "",
        broker_message: str = ""
    ):
        super().__init__(
            message=message,
            order_id=order_id,
            code="ORDER_SUBMISSION_ERROR",
            details={"broker_message": broker_message}
        )


class OrderCancellationError(OrderError):
    """
    订单取消异常 / Order Cancellation Exception
    """
    
    def __init__(
        self,
        message: str,
        order_id: str = "",
        reason: str = ""
    ):
        super().__init__(
            message=message,
            order_id=order_id,
            code="ORDER_CANCELLATION_ERROR",
            details={"reason": reason}
        )


class OrderModificationError(OrderError):
    """
    订单修改异常 / Order Modification Exception
    """
    
    def __init__(
        self,
        message: str,
        order_id: str = "",
        reason: str = ""
    ):
        super().__init__(
            message=message,
            order_id=order_id,
            code="ORDER_MODIFICATION_ERROR",
            details={"reason": reason}
        )


# ============================================================================
# Broker Exceptions / 券商异常
# ============================================================================

class BrokerError(TradingGatewayError):
    """
    券商异常基类 / Broker Exception Base Class
    """
    
    def __init__(
        self,
        message: str,
        broker_id: str = "",
        code: str = "BROKER_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, code, details)
        self.broker_id = broker_id


class BrokerNotFoundError(BrokerError):
    """
    券商不存在异常 / Broker Not Found Exception
    """
    
    def __init__(self, broker_id: str):
        super().__init__(
            message=f"券商不存在 / Broker not found: {broker_id}",
            broker_id=broker_id,
            code="BROKER_NOT_FOUND"
        )


class BrokerConnectionError(BrokerError):
    """
    券商连接异常 / Broker Connection Exception
    """
    
    def __init__(
        self,
        message: str,
        broker_id: str = "",
        retry_count: int = 0
    ):
        super().__init__(
            message=message,
            broker_id=broker_id,
            code="BROKER_CONNECTION_ERROR",
            details={"retry_count": retry_count}
        )


class BrokerAuthenticationError(BrokerError):
    """
    券商认证异常 / Broker Authentication Exception
    """
    
    def __init__(
        self,
        message: str,
        broker_id: str = ""
    ):
        super().__init__(
            message=message,
            broker_id=broker_id,
            code="BROKER_AUTHENTICATION_ERROR"
        )


class BrokerSessionError(BrokerError):
    """
    券商会话异常 / Broker Session Exception
    """
    
    def __init__(
        self,
        message: str,
        broker_id: str = "",
        session_id: str = ""
    ):
        super().__init__(
            message=message,
            broker_id=broker_id,
            code="BROKER_SESSION_ERROR",
            details={"session_id": session_id}
        )


class BrokerRateLimitError(BrokerError):
    """
    券商速率限制异常 / Broker Rate Limit Exception
    """
    
    def __init__(
        self,
        broker_id: str,
        retry_after_ms: int = 0
    ):
        super().__init__(
            message=f"券商速率限制 / Broker rate limit exceeded",
            broker_id=broker_id,
            code="BROKER_RATE_LIMIT_ERROR",
            details={"retry_after_ms": retry_after_ms}
        )


# ============================================================================
# Risk Exceptions / 风控异常
# ============================================================================

class RiskError(TradingGatewayError):
    """
    风控异常基类 / Risk Exception Base Class
    """
    
    def __init__(
        self,
        message: str,
        code: str = "RISK_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, code, details)


class RiskCheckFailedError(RiskError):
    """
    风控检查失败异常 / Risk Check Failed Exception
    """
    
    def __init__(
        self,
        message: str,
        violations: Optional[List[Dict[str, Any]]] = None
    ):
        super().__init__(
            message=message,
            code="RISK_CHECK_FAILED",
            details={"violations": violations or []}
        )
        self.violations = violations or []


class CircuitBreakerOpenError(RiskError):
    """
    熔断器打开异常 / Circuit Breaker Open Exception
    """
    
    def __init__(self, reason: str = ""):
        super().__init__(
            message=f"熔断器已打开 / Circuit breaker is open: {reason}",
            code="CIRCUIT_BREAKER_OPEN",
            details={"reason": reason}
        )


class RiskLimitBreachedError(RiskError):
    """
    风控限制突破异常 / Risk Limit Breached Exception
    """
    
    def __init__(
        self,
        limit_type: str,
        current_value: float,
        max_value: float
    ):
        super().__init__(
            message=f"风控限制突破 / Risk limit breached: {limit_type}",
            code="RISK_LIMIT_BREACHED",
            details={
                "limit_type": limit_type,
                "current_value": current_value,
                "max_value": max_value
            }
        )


# ============================================================================
# Position Exceptions / 持仓异常
# ============================================================================

class PositionError(TradingGatewayError):
    """
    持仓异常基类 / Position Exception Base Class
    """
    
    def __init__(
        self,
        message: str,
        code: str = "POSITION_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, code, details)


class PositionNotFoundError(PositionError):
    """
    持仓不存在异常 / Position Not Found Exception
    """
    
    def __init__(self, account_id: str, symbol: str):
        super().__init__(
            message=f"持仓不存在 / Position not found: {account_id}/{symbol}",
            code="POSITION_NOT_FOUND",
            details={"account_id": account_id, "symbol": symbol}
        )


class PositionReconciliationError(PositionError):
    """
    持仓对账异常 / Position Reconciliation Exception
    """
    
    def __init__(
        self,
        message: str,
        discrepancies: Optional[List[Dict[str, Any]]] = None
    ):
        super().__init__(
            message=message,
            code="POSITION_RECONCILIATION_ERROR",
            details={"discrepancies": discrepancies or []}
        )


# ============================================================================
# Audit Exceptions / 审计异常
# ============================================================================

class AuditError(TradingGatewayError):
    """
    审计异常基类 / Audit Exception Base Class
    """
    
    def __init__(
        self,
        message: str,
        code: str = "AUDIT_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, code, details)


class AuditIntegrityError(AuditError):
    """
    审计完整性异常 / Audit Integrity Exception
    """
    
    def __init__(
        self,
        message: str,
        entry_id: str = "",
        expected_hash: str = "",
        actual_hash: str = ""
    ):
        super().__init__(
            message=message,
            code="AUDIT_INTEGRITY_ERROR",
            details={
                "entry_id": entry_id,
                "expected_hash": expected_hash,
                "actual_hash": actual_hash
            }
        )


# ============================================================================
# Gateway Exceptions / 网关异常
# ============================================================================

class GatewayError(TradingGatewayError):
    """
    网关异常基类 / Gateway Exception Base Class
    """
    
    def __init__(
        self,
        message: str,
        code: str = "GATEWAY_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, code, details)


class BackpressureActiveError(GatewayError):
    """
    背压激活异常 / Backpressure Active Exception
    """
    
    def __init__(self):
        super().__init__(
            message="背压已激活，请稍后重试 / Backpressure active, please retry later",
            code="BACKPRESSURE_ACTIVE"
        )


class GatewayNotReadyError(GatewayError):
    """
    网关未就绪异常 / Gateway Not Ready Exception
    """
    
    def __init__(self, reason: str = ""):
        super().__init__(
            message=f"网关未就绪 / Gateway not ready: {reason}",
            code="GATEWAY_NOT_READY",
            details={"reason": reason}
        )
