"""
订单服务API路由 / Order Service API Routes

提供订单管理的REST API端点
Provides REST API endpoints for order management
"""

from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
import uuid

from fastapi import APIRouter, HTTPException, Request, Query
from pydantic import BaseModel, Field

from src.services.trading.order_service.service import OrderService
from src.services.trading.order_service.models import Order, OrderStatus, OrderType, OrderSide
from src.services.trading.order_service.exceptions import (
    OrderNotFoundError,
    InvalidOrderStateError,
    BrokerRejectionError,
    RetryExhaustedError,
)

router = APIRouter(tags=["orders"])

# 服务实例(应通过依赖注入) / Service instance (should use DI)
_order_service: Optional[OrderService] = None


def get_order_service() -> OrderService:
    """获取订单服务实例 / Get order service instance"""
    global _order_service
    if _order_service is None:
        _order_service = OrderService()
    return _order_service


# ==================== 请求/响应模型 / Request/Response Models ====================

class CreateOrderRequest(BaseModel):
    """
    创建订单请求 / Create Order Request
    """
    account_id: str = Field(..., description="账户ID / Account ID")
    symbol: str = Field(..., description="标的代码 / Symbol code")
    side: str = Field(..., description="买卖方向 / Side (buy/sell)")
    order_type: str = Field(..., description="订单类型 / Order type (market/limit)")
    quantity: float = Field(..., gt=0, description="数量 / Quantity")
    price: Optional[float] = Field(None, gt=0, description="价格(限价单) / Price (for limit)")
    signal_id: Optional[str] = Field(None, description="关联信号ID / Related signal ID")
    
    class Config:
        json_schema_extra = {
            "example": {
                "account_id": "acc-001",
                "symbol": "AAPL",
                "side": "buy",
                "order_type": "market",
                "quantity": 100,
                "price": None,
                "signal_id": None
            }
        }


class OrderResponse(BaseModel):
    """
    订单响应 / Order Response
    """
    order_id: str
    account_id: str
    symbol: str
    side: str
    order_type: str
    quantity: float
    price: Optional[float]
    status: str
    filled_quantity: float
    filled_price: float
    broker_order_id: str
    signal_id: str
    created_at: datetime
    submitted_at: Optional[datetime]
    filled_at: Optional[datetime]


class ApiResponse(BaseModel):
    """
    统一API响应 / Unified API Response
    """
    success: bool
    code: int
    message: str
    data: Optional[Any] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    request_id: str = ""


# ==================== API端点 / API Endpoints ====================

@router.post("", response_model=ApiResponse, status_code=201)
async def create_order(
    request: Request,
    body: CreateOrderRequest
) -> ApiResponse:
    """
    创建订单 / Create Order
    
    创建新订单(不自动提交)
    Creates a new order (does not auto-submit)
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    try:
        service = get_order_service()
        order = await service.create_order(
            account_id=body.account_id,
            symbol=body.symbol,
            side=body.side,
            order_type=body.order_type,
            quantity=body.quantity,
            price=body.price,
            signal_id=body.signal_id
        )
        
        return ApiResponse(
            success=True,
            code=201,
            message="订单创建成功 / Order created successfully",
            data=_order_to_response(order),
            request_id=request_id
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "code": 500,
                "message": str(e),
                "request_id": request_id
            }
        )


@router.post("/{order_id}/submit", response_model=ApiResponse)
async def submit_order(
    request: Request,
    order_id: str
) -> ApiResponse:
    """
    提交订单 / Submit Order
    
    将订单提交到券商执行
    Submits order to broker for execution
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    try:
        service = get_order_service()
        order = await service.submit_order(order_id)
        
        return ApiResponse(
            success=True,
            code=200,
            message="订单提交成功 / Order submitted successfully",
            data=_order_to_response(order),
            request_id=request_id
        )
        
    except OrderNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "code": 404,
                "message": str(e),
                "request_id": request_id
            }
        )
    except InvalidOrderStateError as e:
        raise HTTPException(
            status_code=422,
            detail={
                "success": False,
                "code": 422,
                "message": str(e),
                "errors": [{"field": "status", "message": str(e), "code": "INVALID_STATE"}],
                "request_id": request_id
            }
        )
    except BrokerRejectionError as e:
        raise HTTPException(
            status_code=422,
            detail={
                "success": False,
                "code": 422,
                "message": str(e),
                "errors": [{"field": "order", "message": str(e), "code": "BROKER_REJECTION"}],
                "request_id": request_id
            }
        )
    except RetryExhaustedError as e:
        raise HTTPException(
            status_code=503,
            detail={
                "success": False,
                "code": 503,
                "message": str(e),
                "request_id": request_id
            }
        )


@router.delete("/{order_id}", response_model=ApiResponse)
async def cancel_order(
    request: Request,
    order_id: str
) -> ApiResponse:
    """
    取消订单 / Cancel Order
    
    取消指定订单
    Cancels the specified order
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    try:
        service = get_order_service()
        order = await service.cancel_order(order_id)
        
        return ApiResponse(
            success=True,
            code=200,
            message="订单取消成功 / Order cancelled successfully",
            data=_order_to_response(order),
            request_id=request_id
        )
        
    except OrderNotFoundError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "code": 404,
                "message": str(e),
                "request_id": request_id
            }
        )
    except InvalidOrderStateError as e:
        raise HTTPException(
            status_code=422,
            detail={
                "success": False,
                "code": 422,
                "message": str(e),
                "errors": [{"field": "status", "message": str(e), "code": "INVALID_STATE"}],
                "request_id": request_id
            }
        )


@router.get("/{order_id}", response_model=ApiResponse)
async def get_order(
    request: Request,
    order_id: str
) -> ApiResponse:
    """
    获取订单详情 / Get Order Details
    
    根据订单ID获取订单详细信息
    Gets order details by order ID
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    service = get_order_service()
    order = await service.get_order(order_id)
    
    if not order:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "code": 404,
                "message": f"订单未找到 / Order not found: {order_id}",
                "request_id": request_id
            }
        )
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data=_order_to_response(order),
        request_id=request_id
    )


@router.get("", response_model=ApiResponse)
async def list_orders(
    request: Request,
    account_id: Optional[str] = Query(None, description="账户ID过滤 / Account ID filter"),
    status: Optional[str] = Query(None, description="状态过滤 / Status filter"),
    symbol: Optional[str] = Query(None, description="标的过滤 / Symbol filter"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量 / Return limit")
) -> ApiResponse:
    """
    列出订单 / List Orders
    
    获取订单列表
    Gets list of orders
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    service = get_order_service()
    
    status_enum = OrderStatus(status) if status else None
    orders = await service.list_orders(
        account_id=account_id,
        status=status_enum,
        symbol=symbol,
        limit=limit
    )
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data={
            "items": [_order_to_response(o) for o in orders],
            "total": len(orders),
        },
        request_id=request_id
    )


# ==================== 影子交易端点 / Shadow Trading Endpoints ====================

@router.get("/shadow/orders", response_model=ApiResponse)
async def get_shadow_orders(
    request: Request,
    strategy_id: str = Query(..., description="策略ID / Strategy ID"),
    limit: int = Query(100, ge=1, le=1000, description="返回数量 / Return limit")
) -> ApiResponse:
    """
    获取影子订单 / Get Shadow Orders
    
    获取策略的影子订单列表
    Gets shadow orders for strategy
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    service = get_order_service()
    orders = await service.get_shadow_orders(strategy_id, limit)
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data={
            "items": [o.to_dict() for o in orders],
            "total": len(orders),
        },
        request_id=request_id
    )


@router.get("/shadow/pnl", response_model=ApiResponse)
async def get_shadow_pnl(
    request: Request,
    strategy_id: str = Query(..., description="策略ID / Strategy ID")
) -> ApiResponse:
    """
    获取影子盈亏 / Get Shadow P&L
    
    获取策略的影子交易盈亏统计
    Gets shadow trading P&L statistics for strategy
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    service = get_order_service()
    pnl = await service.get_shadow_pnl(strategy_id)
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data=pnl,
        request_id=request_id
    )


# ==================== 辅助函数 / Helper Functions ====================

def _order_to_response(order: Order) -> Dict[str, Any]:
    """
    将订单转换为响应格式 / Convert order to response format
    """
    return {
        "order_id": order.order_id,
        "account_id": order.account_id,
        "symbol": order.symbol,
        "side": order.side.value,
        "order_type": order.order_type.value,
        "quantity": order.quantity,
        "price": order.price,
        "status": order.status.value,
        "filled_quantity": order.filled_quantity,
        "filled_price": order.filled_price,
        "broker_order_id": order.broker_order_id,
        "signal_id": order.signal_id,
        "strategy_id": order.strategy_id,
        "slippage": order.slippage,
        "commission": order.commission,
        "reject_reason": order.reject_reason,
        "retry_count": order.retry_count,
        "created_at": order.created_at.isoformat(),
        "submitted_at": order.submitted_at.isoformat() if order.submitted_at else None,
        "filled_at": order.filled_at.isoformat() if order.filled_at else None,
        "cancelled_at": order.cancelled_at.isoformat() if order.cancelled_at else None,
    }
