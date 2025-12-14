"""
风控服务API路由 / Risk Service API Routes

提供风控检查和规则管理的REST API端点
Provides REST API endpoints for risk checking and rule management
"""

from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
import uuid

from fastapi import APIRouter, HTTPException, Request, Query
from pydantic import BaseModel, Field

from src.services.trading.risk_service.service import RiskService
from src.services.trading.risk_service.models import (
    RiskRule,
    RiskRuleType,
    RiskRuleStatus,
    RiskCheckResult,
    RiskRuleCreate,
    RiskRuleUpdate,
)
from src.services.trading.risk_service.exceptions import (
    RuleNotFoundError,
    RuleValidationError,
    CircuitBreakerTriggeredError,
)

router = APIRouter(tags=["risk"])

# 服务实例(应通过依赖注入) / Service instance (should use DI)
_risk_service: Optional[RiskService] = None


def get_risk_service() -> RiskService:
    """获取风控服务实例 / Get risk service instance"""
    global _risk_service
    if _risk_service is None:
        _risk_service = RiskService()
    return _risk_service


# ==================== 请求/响应模型 / Request/Response Models ====================

class RiskCheckRequest(BaseModel):
    """
    风控检查请求 / Risk Check Request
    """
    account_id: str = Field(..., description="账户ID / Account ID")
    symbol: str = Field(..., description="标的代码 / Symbol code")
    side: str = Field(..., description="买卖方向 / Side (buy/sell)")
    quantity: float = Field(..., gt=0, description="数量 / Quantity")
    price: float = Field(..., gt=0, description="价格 / Price")
    
    class Config:
        json_schema_extra = {
            "example": {
                "account_id": "acc-001",
                "symbol": "AAPL",
                "side": "buy",
                "quantity": 100,
                "price": 150.0
            }
        }


class RiskCheckResponse(BaseModel):
    """
    风控检查响应 / Risk Check Response
    """
    check_id: str
    account_id: str
    passed: bool
    rule_details: List[Dict[str, Any]]
    rejected_rules: List[str]
    latency_ms: float
    timestamp: datetime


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


# ==================== 风控检查端点 / Risk Check Endpoints ====================

@router.post("/check", response_model=ApiResponse)
async def check_risk(
    request: Request,
    body: RiskCheckRequest
) -> ApiResponse:
    """
    执行风控检查 / Execute Risk Check
    
    检查订单是否符合风控规则
    Checks if order complies with risk rules
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    try:
        service = get_risk_service()
        result = await service.check_risk(
            account_id=body.account_id,
            symbol=body.symbol,
            side=body.side,
            quantity=body.quantity,
            price=body.price
        )
        
        return ApiResponse(
            success=True,
            code=200,
            message="风控检查完成 / Risk check completed",
            data=_result_to_response(result),
            request_id=request_id
        )
        
    except CircuitBreakerTriggeredError as e:
        raise HTTPException(
            status_code=422,
            detail={
                "success": False,
                "code": 422,
                "message": str(e),
                "errors": [{
                    "field": "account_id",
                    "message": "Circuit breaker is active / 熔断器已激活",
                    "code": "CIRCUIT_BREAKER_ACTIVE"
                }],
                "request_id": request_id
            }
        )


@router.get("/status/{account_id}", response_model=ApiResponse)
async def get_account_status(
    request: Request,
    account_id: str
) -> ApiResponse:
    """
    获取账户风控状态 / Get Account Risk Status
    
    获取账户的风控状态信息
    Gets risk status information for account
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    service = get_risk_service()
    status = await service.get_account_status(account_id)
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data=status,
        request_id=request_id
    )


# ==================== 规则管理端点 / Rule Management Endpoints ====================

@router.post("/rules", response_model=ApiResponse, status_code=201)
async def create_rule(
    request: Request,
    body: RiskRuleCreate
) -> ApiResponse:
    """
    创建风控规则 / Create Risk Rule
    
    创建新的风控规则
    Creates a new risk rule
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    try:
        service = get_risk_service()
        
        rule = RiskRule(
            name=body.name,
            rule_type=body.rule_type,
            priority=body.priority,
            parameters=body.parameters,
            account_id=body.account_id,
            expression=body.expression,
            description=body.description,
        )
        
        created = await service.create_rule(rule)
        
        return ApiResponse(
            success=True,
            code=201,
            message="规则创建成功 / Rule created successfully",
            data=created.to_dict(),
            request_id=request_id
        )
        
    except RuleValidationError as e:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "code": 400,
                "message": str(e),
                "errors": e.details.get("validation_errors", []),
                "request_id": request_id
            }
        )


@router.get("/rules/{rule_id}", response_model=ApiResponse)
async def get_rule(
    request: Request,
    rule_id: str
) -> ApiResponse:
    """
    获取风控规则 / Get Risk Rule
    
    根据规则ID获取规则详情
    Gets rule details by rule ID
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    service = get_risk_service()
    rule = await service.get_rule(rule_id)
    
    if not rule:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "code": 404,
                "message": f"规则未找到 / Rule not found: {rule_id}",
                "request_id": request_id
            }
        )
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data=rule.to_dict(),
        request_id=request_id
    )


@router.put("/rules/{rule_id}", response_model=ApiResponse)
async def update_rule(
    request: Request,
    rule_id: str,
    body: RiskRuleUpdate
) -> ApiResponse:
    """
    更新风控规则 / Update Risk Rule
    
    更新现有风控规则
    Updates an existing risk rule
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    try:
        service = get_risk_service()
        
        # 获取现有规则 / Get existing rule
        existing = await service.get_rule(rule_id)
        if not existing:
            raise HTTPException(
                status_code=404,
                detail={
                    "success": False,
                    "code": 404,
                    "message": f"规则未找到 / Rule not found: {rule_id}",
                    "request_id": request_id
                }
            )
        
        # 更新字段 / Update fields
        if body.name is not None:
            existing.name = body.name
        if body.priority is not None:
            existing.priority = body.priority
        if body.parameters is not None:
            existing.parameters = body.parameters
        if body.status is not None:
            existing.status = body.status
        if body.expression is not None:
            existing.expression = body.expression
        if body.description is not None:
            existing.description = body.description
        
        updated = await service.update_rule(existing)
        
        return ApiResponse(
            success=True,
            code=200,
            message="规则更新成功 / Rule updated successfully",
            data=updated.to_dict(),
            request_id=request_id
        )
        
    except RuleValidationError as e:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "code": 400,
                "message": str(e),
                "errors": e.details.get("validation_errors", []),
                "request_id": request_id
            }
        )


@router.delete("/rules/{rule_id}", response_model=ApiResponse)
async def delete_rule(
    request: Request,
    rule_id: str
) -> ApiResponse:
    """
    删除风控规则 / Delete Risk Rule
    
    删除指定的风控规则
    Deletes the specified risk rule
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    service = get_risk_service()
    result = await service.delete_rule(rule_id)
    
    if not result:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "code": 404,
                "message": f"规则未找到 / Rule not found: {rule_id}",
                "request_id": request_id
            }
        )
    
    return ApiResponse(
        success=True,
        code=200,
        message="规则删除成功 / Rule deleted successfully",
        data={"rule_id": rule_id},
        request_id=request_id
    )


@router.get("/rules", response_model=ApiResponse)
async def list_rules(
    request: Request,
    account_id: Optional[str] = Query(None, description="账户ID过滤 / Account ID filter"),
    rule_type: Optional[RiskRuleType] = Query(None, description="规则类型过滤 / Rule type filter"),
    enabled_only: bool = Query(True, description="仅启用的规则 / Only enabled rules")
) -> ApiResponse:
    """
    列出风控规则 / List Risk Rules
    
    获取风控规则列表
    Gets list of risk rules
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    service = get_risk_service()
    rules = await service.list_rules(
        account_id=account_id,
        rule_type=rule_type,
        enabled_only=enabled_only
    )
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data={
            "items": [r.to_dict() for r in rules],
            "total": len(rules),
        },
        request_id=request_id
    )


@router.post("/rules/reload", response_model=ApiResponse)
async def reload_rules(request: Request) -> ApiResponse:
    """
    热重载规则 / Hot Reload Rules
    
    重新加载所有风控规则
    Reloads all risk rules
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    service = get_risk_service()
    count = await service.reload_rules()
    
    return ApiResponse(
        success=True,
        code=200,
        message=f"规则重载成功 / Rules reloaded successfully: {count} rules",
        data={"reloaded_count": count},
        request_id=request_id
    )


# ==================== 辅助函数 / Helper Functions ====================

def _result_to_response(result: RiskCheckResult) -> Dict[str, Any]:
    """
    将检查结果转换为响应格式 / Convert check result to response format
    """
    return {
        "check_id": result.check_id,
        "account_id": result.account_id,
        "passed": result.passed,
        "rule_details": [d.to_dict() for d in result.rule_details],
        "rejected_rules": result.rejected_rules,
        "latency_ms": result.latency_ms,
        "timestamp": result.timestamp.isoformat(),
        "symbol": result.symbol,
        "side": result.side,
        "quantity": result.quantity,
        "price": result.price,
    }
