"""
交易网关API路由 / Trading Gateway API Routes

提供实时交易网关的REST API端点
Provides REST API endpoints for live trading gateway
"""

from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
import uuid

from fastapi import APIRouter, HTTPException, Request, Query, Depends
from pydantic import BaseModel, Field

from src.services.trading_gateway import (
    OrderRouter,
    RiskGateway,
    PositionManager,
    ExecutionReporter,
    TradingGateway,
    AuditLogger,
    GatewayOrder,
    OrderSide,
    OrderType,
    TimeInForce,
    BrokerConfig,
    BrokerProtocol,
    RiskLimit,
)
from src.services.trading_gateway.models import RiskCheckRequest
from src.services.trading_gateway.repository import (
    InMemoryOrderRepository,
    InMemoryFillRepository,
    InMemoryPositionRepository,
    InMemoryBrokerConfigRepository,
    InMemoryRiskLimitRepository,
)
from src.services.trading_gateway.exceptions import (
    OrderNotFoundError,
    OrderValidationError,
    OrderSubmissionError,
    OrderCancellationError,
    OrderModificationError,
    BrokerNotFoundError,
    RiskCheckFailedError,
    CircuitBreakerOpenError,
)

router = APIRouter(tags=["trading-gateway"])


# ==================== 服务实例 / Service Instances ====================
# 注意: 生产环境应使用依赖注入 / Note: Production should use DI

_order_repo = InMemoryOrderRepository()
_fill_repo = InMemoryFillRepository()
_position_repo = InMemoryPositionRepository()
_broker_config_repo = InMemoryBrokerConfigRepository()
_risk_limit_repo = InMemoryRiskLimitRepository()

_order_router: Optional[OrderRouter] = None
_risk_gateway: Optional[RiskGateway] = None
_position_manager: Optional[PositionManager] = None
_execution_reporter: Optional[ExecutionReporter] = None
_trading_gateway: Optional[TradingGateway] = None
_audit_logger: Optional[AuditLogger] = None


def get_services():
    """获取服务实例 / Get service instances"""
    global _order_router, _risk_gateway, _position_manager
    global _execution_reporter, _trading_gateway, _audit_logger
    
    if _order_router is None:
        _order_router = OrderRouter(_order_repo)
        _risk_gateway = RiskGateway(_risk_limit_repo)
        _position_manager = PositionManager(_position_repo)
        _execution_reporter = ExecutionReporter(_order_repo, _fill_repo)
        _trading_gateway = TradingGateway(_broker_config_repo)
        _audit_logger = AuditLogger()
    
    return {
        "order_router": _order_router,
        "risk_gateway": _risk_gateway,
        "position_manager": _position_manager,
        "execution_reporter": _execution_reporter,
        "trading_gateway": _trading_gateway,
        "audit_logger": _audit_logger,
    }


# ==================== 请求/响应模型 / Request/Response Models ====================

class ApiResponse(BaseModel):
    """统一API响应 / Unified API Response"""
    success: bool
    code: int
    message: str
    data: Optional[Any] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    request_id: str = ""


class SubmitOrderRequest(BaseModel):
    """提交订单请求 / Submit Order Request"""
    account_id: str = Field(..., description="账户ID / Account ID")
    broker_id: str = Field(..., description="券商ID / Broker ID")
    symbol: str = Field(..., description="标的代码 / Symbol code")
    side: str = Field(..., description="买卖方向 / Side (buy/sell)")
    order_type: str = Field(..., description="订单类型 / Order type")
    quantity: float = Field(..., gt=0, description="数量 / Quantity")
    price: Optional[float] = Field(None, gt=0, description="价格 / Price")
    stop_price: Optional[float] = Field(None, gt=0, description="止损价 / Stop price")
    time_in_force: str = Field("day", description="有效期 / Time in force")
    strategy_id: Optional[str] = Field(None, description="策略ID / Strategy ID")


class BatchOrderRequest(BaseModel):
    """批量订单请求 / Batch Order Request"""
    orders: List[SubmitOrderRequest] = Field(..., description="订单列表 / Order list")


class ModifyOrderRequest(BaseModel):
    """修改订单请求 / Modify Order Request"""
    quantity: Optional[float] = Field(None, gt=0, description="新数量 / New quantity")
    price: Optional[float] = Field(None, gt=0, description="新价格 / New price")


class AddBrokerRequest(BaseModel):
    """添加券商请求 / Add Broker Request"""
    name: str = Field(..., description="券商名称 / Broker name")
    protocol: str = Field(..., description="协议类型 / Protocol type")
    api_endpoint: str = Field(..., description="API端点 / API endpoint")
    credentials: Dict[str, str] = Field(default_factory=dict, description="认证凭据 / Credentials")
    is_paper_trading: bool = Field(False, description="是否模拟交易 / Paper trading")


class UpdateRiskLimitRequest(BaseModel):
    """更新风控限制请求 / Update Risk Limit Request"""
    name: str = Field(..., description="限制名称 / Limit name")
    limit_type: str = Field(..., description="限制类型 / Limit type")
    max_value: float = Field(..., gt=0, description="最大值 / Max value")
    account_id: Optional[str] = Field(None, description="账户ID / Account ID")
    symbol: Optional[str] = Field(None, description="标的 / Symbol")


# ==================== 订单API / Order API ====================

@router.post("/orders", response_model=ApiResponse, status_code=201)
async def submit_order(request: Request, body: SubmitOrderRequest) -> ApiResponse:
    """
    提交订单 / Submit Order
    
    提交新订单到交易网关
    Submits new order to trading gateway
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    try:
        order = GatewayOrder(
            account_id=body.account_id,
            broker_id=body.broker_id,
            symbol=body.symbol,
            side=OrderSide(body.side),
            order_type=OrderType(body.order_type),
            quantity=body.quantity,
            price=body.price,
            stop_price=body.stop_price,
            time_in_force=TimeInForce(body.time_in_force),
            strategy_id=body.strategy_id or "",
        )
        
        # Log audit / 记录审计
        await services["audit_logger"].log(
            action="submit_order",
            entity_type="order",
            entity_id=order.order_id,
            after_state=order.to_dict(),
        )
        
        submitted = await services["order_router"].submit_order(order)
        
        return ApiResponse(
            success=True,
            code=201,
            message="订单提交成功 / Order submitted successfully",
            data=submitted.to_dict(),
            request_id=request_id
        )
        
    except OrderValidationError as e:
        raise HTTPException(status_code=400, detail={
            "success": False, "code": 400, "message": str(e),
            "errors": [{"field": "order", "message": err, "code": "VALIDATION"} for err in e.validation_errors],
            "request_id": request_id
        })
    except OrderSubmissionError as e:
        raise HTTPException(status_code=422, detail={
            "success": False, "code": 422, "message": str(e), "request_id": request_id
        })


@router.post("/orders/batch", response_model=ApiResponse, status_code=201)
async def submit_batch_orders(request: Request, body: BatchOrderRequest) -> ApiResponse:
    """
    批量提交订单 / Submit Batch Orders
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    orders = []
    for req in body.orders:
        order = GatewayOrder(
            account_id=req.account_id,
            broker_id=req.broker_id,
            symbol=req.symbol,
            side=OrderSide(req.side),
            order_type=OrderType(req.order_type),
            quantity=req.quantity,
            price=req.price,
            time_in_force=TimeInForce(req.time_in_force),
        )
        orders.append(order)
    
    results = await services["order_router"].submit_batch_orders(orders)
    
    return ApiResponse(
        success=True,
        code=201,
        message=f"批量提交完成 / Batch submitted: {len(results)} orders",
        data={"orders": [o.to_dict() for o in results]},
        request_id=request_id
    )


@router.delete("/orders/{order_id}", response_model=ApiResponse)
async def cancel_order(request: Request, order_id: str) -> ApiResponse:
    """取消订单 / Cancel Order"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    try:
        order = await services["order_router"].cancel_order(order_id)
        
        await services["audit_logger"].log(
            action="cancel_order",
            entity_type="order",
            entity_id=order_id,
            after_state=order.to_dict(),
        )
        
        return ApiResponse(
            success=True, code=200,
            message="订单取消成功 / Order cancelled",
            data=order.to_dict(), request_id=request_id
        )
    except OrderNotFoundError:
        raise HTTPException(status_code=404, detail={
            "success": False, "code": 404,
            "message": f"订单不存在 / Order not found: {order_id}",
            "request_id": request_id
        })
    except OrderCancellationError as e:
        raise HTTPException(status_code=422, detail={
            "success": False, "code": 422, "message": str(e), "request_id": request_id
        })


@router.patch("/orders/{order_id}", response_model=ApiResponse)
async def modify_order(request: Request, order_id: str, body: ModifyOrderRequest) -> ApiResponse:
    """修改订单 / Modify Order"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    try:
        order = await services["order_router"].modify_order(
            order_id, quantity=body.quantity, price=body.price
        )
        return ApiResponse(
            success=True, code=200,
            message="订单修改成功 / Order modified",
            data=order.to_dict(), request_id=request_id
        )
    except OrderNotFoundError:
        raise HTTPException(status_code=404, detail={
            "success": False, "code": 404,
            "message": f"订单不存在 / Order not found: {order_id}",
            "request_id": request_id
        })
    except OrderModificationError as e:
        raise HTTPException(status_code=422, detail={
            "success": False, "code": 422, "message": str(e), "request_id": request_id
        })


@router.get("/orders/{order_id}", response_model=ApiResponse)
async def get_order(request: Request, order_id: str) -> ApiResponse:
    """获取订单 / Get Order"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    order = await services["order_router"].get_order(order_id)
    if not order:
        raise HTTPException(status_code=404, detail={
            "success": False, "code": 404,
            "message": f"订单不存在 / Order not found: {order_id}",
            "request_id": request_id
        })
    
    return ApiResponse(
        success=True, code=200, message="获取成功 / Retrieved",
        data=order.to_dict(), request_id=request_id
    )


@router.get("/orders", response_model=ApiResponse)
async def list_orders(
    request: Request,
    account_id: Optional[str] = Query(None),
    broker_id: Optional[str] = Query(None),
    symbol: Optional[str] = Query(None),
) -> ApiResponse:
    """列出订单 / List Orders"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    orders = await services["order_router"].get_open_orders(
        account_id=account_id, broker_id=broker_id, symbol=symbol
    )
    
    return ApiResponse(
        success=True, code=200, message="获取成功 / Retrieved",
        data={"items": [o.to_dict() for o in orders], "total": len(orders)},
        request_id=request_id
    )


# ==================== 持仓API / Position API ====================

@router.get("/positions", response_model=ApiResponse)
async def list_positions(
    request: Request,
    account_id: Optional[str] = Query(None),
    broker_id: Optional[str] = Query(None),
) -> ApiResponse:
    """列出持仓 / List Positions"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    positions = await services["position_manager"].get_positions(
        account_id=account_id, broker_id=broker_id
    )
    
    return ApiResponse(
        success=True, code=200, message="获取成功 / Retrieved",
        data={"items": [p.to_dict() for p in positions], "total": len(positions)},
        request_id=request_id
    )


@router.get("/positions/{symbol}", response_model=ApiResponse)
async def get_position(
    request: Request,
    symbol: str,
    account_id: str = Query(...),
    broker_id: Optional[str] = Query(None),
) -> ApiResponse:
    """获取持仓 / Get Position"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    position = await services["position_manager"].get_position(
        account_id=account_id, symbol=symbol, broker_id=broker_id
    )
    
    if not position:
        raise HTTPException(status_code=404, detail={
            "success": False, "code": 404,
            "message": f"持仓不存在 / Position not found: {symbol}",
            "request_id": request_id
        })
    
    return ApiResponse(
        success=True, code=200, message="获取成功 / Retrieved",
        data=position.to_dict(), request_id=request_id
    )


@router.post("/positions/reconcile", response_model=ApiResponse)
async def reconcile_positions(
    request: Request,
    account_id: str = Query(...),
    broker_id: str = Query(...),
) -> ApiResponse:
    """对账持仓 / Reconcile Positions"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    result = await services["position_manager"].reconcile_positions(
        account_id=account_id, broker_id=broker_id
    )
    
    return ApiResponse(
        success=True, code=200,
        message="对账完成 / Reconciliation complete",
        data=result, request_id=request_id
    )


@router.get("/positions/snapshot", response_model=ApiResponse)
async def export_position_snapshot(
    request: Request,
    account_id: Optional[str] = Query(None),
) -> ApiResponse:
    """导出持仓快照 / Export Position Snapshot"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    snapshot = await services["position_manager"].export_snapshot(account_id=account_id)
    
    return ApiResponse(
        success=True, code=200,
        message="快照导出成功 / Snapshot exported",
        data=snapshot, request_id=request_id
    )


# ==================== 风控API / Risk API ====================

@router.get("/risk/status", response_model=ApiResponse)
async def get_risk_status(
    request: Request,
    account_id: Optional[str] = Query(None),
) -> ApiResponse:
    """获取风控状态 / Get Risk Status"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    status = await services["risk_gateway"].get_risk_status(account_id=account_id)
    
    return ApiResponse(
        success=True, code=200, message="获取成功 / Retrieved",
        data=status, request_id=request_id
    )


@router.post("/risk/limits", response_model=ApiResponse, status_code=201)
async def update_risk_limits(
    request: Request,
    body: UpdateRiskLimitRequest,
) -> ApiResponse:
    """更新风控限制 / Update Risk Limits"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    limit = RiskLimit(
        name=body.name,
        limit_type=body.limit_type,
        max_value=body.max_value,
        account_id=body.account_id or "",
        symbol=body.symbol or "",
    )
    
    await _risk_limit_repo.create(limit)
    await services["risk_gateway"].reload_rules()
    
    return ApiResponse(
        success=True, code=201,
        message="风控限制已更新 / Risk limit updated",
        data=limit.to_dict(), request_id=request_id
    )


@router.post("/risk/circuit-breaker/reset", response_model=ApiResponse)
async def reset_circuit_breaker(request: Request) -> ApiResponse:
    """重置熔断器 / Reset Circuit Breaker"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    await services["risk_gateway"].reset_circuit_breaker()
    
    return ApiResponse(
        success=True, code=200,
        message="熔断器已重置 / Circuit breaker reset",
        request_id=request_id
    )


# ==================== 券商API / Broker API ====================

@router.post("/brokers", response_model=ApiResponse, status_code=201)
async def add_broker(request: Request, body: AddBrokerRequest) -> ApiResponse:
    """添加券商 / Add Broker"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    config = BrokerConfig(
        name=body.name,
        protocol=BrokerProtocol(body.protocol),
        api_endpoint=body.api_endpoint,
        credentials=body.credentials,
        is_paper_trading=body.is_paper_trading,
    )
    
    broker_id = await services["trading_gateway"].add_broker(config)
    
    return ApiResponse(
        success=True, code=201,
        message="券商添加成功 / Broker added",
        data={"broker_id": broker_id}, request_id=request_id
    )


@router.delete("/brokers/{broker_id}", response_model=ApiResponse)
async def remove_broker(request: Request, broker_id: str) -> ApiResponse:
    """移除券商 / Remove Broker"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    try:
        await services["trading_gateway"].remove_broker(broker_id)
        return ApiResponse(
            success=True, code=200,
            message="券商已移除 / Broker removed",
            request_id=request_id
        )
    except BrokerNotFoundError:
        raise HTTPException(status_code=404, detail={
            "success": False, "code": 404,
            "message": f"券商不存在 / Broker not found: {broker_id}",
            "request_id": request_id
        })


@router.get("/brokers/{broker_id}/status", response_model=ApiResponse)
async def get_broker_status(request: Request, broker_id: str) -> ApiResponse:
    """获取券商状态 / Get Broker Status"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    try:
        status = await services["trading_gateway"].get_broker_status(broker_id)
        return ApiResponse(
            success=True, code=200, message="获取成功 / Retrieved",
            data=status, request_id=request_id
        )
    except BrokerNotFoundError:
        raise HTTPException(status_code=404, detail={
            "success": False, "code": 404,
            "message": f"券商不存在 / Broker not found: {broker_id}",
            "request_id": request_id
        })


@router.post("/brokers/{broker_id}/test", response_model=ApiResponse)
async def test_broker_connection(request: Request, broker_id: str) -> ApiResponse:
    """测试券商连接 / Test Broker Connection"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    result = await services["trading_gateway"].test_broker_connection(broker_id)
    
    return ApiResponse(
        success=True, code=200,
        message="测试完成 / Test complete",
        data=result, request_id=request_id
    )


# ==================== 审计API / Audit API ====================

@router.get("/audit", response_model=ApiResponse)
async def query_audit_logs(
    request: Request,
    entity_type: Optional[str] = Query(None),
    entity_id: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> ApiResponse:
    """查询审计日志 / Query Audit Logs"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    entries = await services["audit_logger"].query(
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        limit=limit,
        offset=offset,
    )
    
    return ApiResponse(
        success=True, code=200, message="获取成功 / Retrieved",
        data={"items": [e.to_dict() for e in entries], "total": len(entries)},
        request_id=request_id
    )


@router.get("/audit/export", response_model=ApiResponse)
async def export_audit_logs(
    request: Request,
    start_time: datetime = Query(...),
    end_time: datetime = Query(...),
) -> ApiResponse:
    """导出审计日志 / Export Audit Logs"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    export_data = await services["audit_logger"].export(
        start_time=start_time,
        end_time=end_time,
    )
    
    return ApiResponse(
        success=True, code=200,
        message="导出成功 / Export complete",
        data=export_data, request_id=request_id
    )


@router.post("/audit/verify", response_model=ApiResponse)
async def verify_audit_integrity(
    request: Request,
    start_sequence: Optional[int] = Query(None),
    end_sequence: Optional[int] = Query(None),
) -> ApiResponse:
    """验证审计完整性 / Verify Audit Integrity"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    try:
        result = await services["audit_logger"].verify_integrity(
            start_sequence=start_sequence,
            end_sequence=end_sequence,
        )
        return ApiResponse(
            success=True, code=200,
            message="验证通过 / Verification passed",
            data=result, request_id=request_id
        )
    except Exception as e:
        raise HTTPException(status_code=422, detail={
            "success": False, "code": 422,
            "message": str(e), "request_id": request_id
        })


# ==================== 健康API / Health API ====================

@router.get("/health", response_model=ApiResponse)
async def get_gateway_health(request: Request) -> ApiResponse:
    """获取网关健康状态 / Get Gateway Health"""
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    services = get_services()
    
    metrics = await services["trading_gateway"].get_health_metrics()
    
    return ApiResponse(
        success=True, code=200, message="获取成功 / Retrieved",
        data=metrics, request_id=request_id
    )
