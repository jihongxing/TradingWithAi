"""
订单服务异常定义 / Order Service Exception Definitions

定义订单服务相关的自定义异常
Defines custom exceptions for order service
"""

from enum import Enum
from typing import Optional, Dict, Any

from src.core.exceptions.base import QuantPlatformError


class OrderErrorCode(str, Enum):
    """
    订单错误码枚举 / Order Error Code Enum
    """
    ORDER_NOT_FOUND = "ORDER_NOT_FOUND"
    ORDER_CREATION_FAILED = "ORDER_CREATION_FAILED"
    ORDER_SUBMISSION_FAILED = "ORDER_SUBMISSION_FAILED"
    ORDER_CANCELLATION_FAILED = "ORDER_CANCELLATION_FAILED"
    INVALID_ORDER_STATE = "INVALID_ORDER_STATE"
    BROKER_CONNECTION_ERROR = "BROKER_CONNECTION_ERROR"
    BROKER_REJECTION = "BROKER_REJECTION"
    RETRY_EXHAUSTED = "RETRY_EXHAUSTED"
    TRANSFORMATION_ERROR = "TRANSFORMATION_ERROR"
    SHADOW_MODE_ERROR = "SHADOW_MODE_ERROR"


class OrderServiceError(QuantPlatformError):
    """
    订单服务基础异常 / Order Service Base Exception
    """
    def __init__(
        self,
        message: str = "Order service error / 订单服务错误",
        code: OrderErrorCode = OrderErrorCode.ORDER_CREATION_FAILED,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message)
        self.code = code
        self.details = details or {}


class OrderNotFoundError(OrderServiceError):
    """
    订单未找到异常 / Order Not Found Exception
    """
    def __init__(self, order_id: str):
        super().__init__(
            message=f"Order not found: {order_id} / 订单未找到: {order_id}",
            code=OrderErrorCode.ORDER_NOT_FOUND,
            details={"order_id": order_id}
        )


class InvalidOrderStateError(OrderServiceError):
    """
    无效订单状态异常 / Invalid Order State Exception
    """
    def __init__(self, order_id: str, current_state: str, target_state: str):
        super().__init__(
            message=f"Invalid state transition: {current_state} -> {target_state}",
            code=OrderErrorCode.INVALID_ORDER_STATE,
            details={
                "order_id": order_id,
                "current_state": current_state,
                "target_state": target_state
            }
        )


class BrokerConnectionError(OrderServiceError):
    """
    券商连接异常 / Broker Connection Exception
    """
    def __init__(self, broker_name: str, message: str):
        super().__init__(
            message=f"Broker connection error ({broker_name}): {message}",
            code=OrderErrorCode.BROKER_CONNECTION_ERROR,
            details={"broker": broker_name}
        )


class BrokerRejectionError(OrderServiceError):
    """
    券商拒绝异常 / Broker Rejection Exception
    """
    def __init__(self, order_id: str, reason: str):
        super().__init__(
            message=f"Order rejected by broker: {reason}",
            code=OrderErrorCode.BROKER_REJECTION,
            details={"order_id": order_id, "reason": reason}
        )


class RetryExhaustedError(OrderServiceError):
    """
    重试耗尽异常 / Retry Exhausted Exception
    """
    def __init__(self, order_id: str, attempts: int, last_error: str):
        super().__init__(
            message=f"Order submission failed after {attempts} attempts",
            code=OrderErrorCode.RETRY_EXHAUSTED,
            details={
                "order_id": order_id,
                "attempts": attempts,
                "last_error": last_error
            }
        )


class OrderTransformationError(OrderServiceError):
    """
    订单转换异常 / Order Transformation Exception
    """
    def __init__(self, signal_id: str, message: str):
        super().__init__(
            message=f"Failed to transform signal to order: {message}",
            code=OrderErrorCode.TRANSFORMATION_ERROR,
            details={"signal_id": signal_id}
        )


class ShadowModeError(OrderServiceError):
    """
    影子模式异常 / Shadow Mode Exception
    """
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=f"Shadow mode error: {message}",
            code=OrderErrorCode.SHADOW_MODE_ERROR,
            details=details
        )
