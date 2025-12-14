"""
影子交易API路由 / Shadow Trading API Routes

提供影子交易的REST API接口
Provides REST API endpoints for shadow trading
"""
import logging
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from src.api.schemas.common import SuccessResponse
from src.services.simulation.shadow_engine.models import (
    ShadowSession,
    ShadowSessionStatus,
    ShadowOrder,
    ModeSwitchRequest,
)
from src.services.simulation.shadow_engine.service import ShadowService
from src.services.simulation.shadow_engine.mode_switch import ModeSwitchValidator

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/shadow", tags=["Shadow Trading"])

# 依赖注入 / Dependency injection
_shadow_service: Optional[ShadowService] = None
_mode_switch_validator: Optional[ModeSwitchValidator] = None


def get_shadow_service() -> ShadowService:
    """获取影子交易服务实例 / Get shadow service instance"""
    global _shadow_service
    if _shadow_service is None:
        _shadow_service = ShadowService()
    return _shadow_service


def get_mode_switch_validator() -> ModeSwitchValidator:
    """获取模式切换验证器 / Get mode switch validator"""
    global _mode_switch_validator
    if _mode_switch_validator is None:
        _mode_switch_validator = ModeSwitchValidator()
    return _mode_switch_validator


# ==================== Request/Response Schemas ====================

class CreateShadowSessionRequest(BaseModel):
    """创建影子会话请求 / Create shadow session request"""
    strategy_id: str = Field(..., description="策略ID / Strategy ID")
    symbols: List[str] = Field(..., min_length=1, description="标的列表 / Symbol list")
    initial_capital: float = Field(default=1000000.0, gt=0, description="初始资金 / Initial capital")
    account_id: Optional[str] = Field(None, description="关联账户ID / Related account ID")


class GenerateOrderRequest(BaseModel):
    """生成影子订单请求 / Generate shadow order request"""
    symbol: str = Field(..., description="标的代码 / Symbol code")
    side: str = Field(..., description="买卖方向 / Side (buy/sell)")
    quantity: float = Field(..., gt=0, description="数量 / Quantity")
    signal_price: float = Field(..., gt=0, description="信号时价格 / Signal price")
    signal_time: datetime = Field(..., description="信号时间 / Signal time")
    signal_id: Optional[str] = Field(None, description="信号ID / Signal ID")


class SwitchToLiveRequest(BaseModel):
    """切换到实盘请求 / Switch to live request"""
    target_account_id: str = Field(..., description="目标账户ID / Target account ID")
    preserve_positions: bool = Field(default=False, description="保留持仓 / Preserve positions")
    approval_note: Optional[str] = Field(None, description="审批备注 / Approval note")


# ==================== API Endpoints ====================

@router.post(
    "/sessions",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建影子会话 / Create shadow session"
)
async def create_session(
    request: CreateShadowSessionRequest,
    service: ShadowService = Depends(get_shadow_service)
):
    """
    创建新的影子交易会话
    Create a new shadow trading session
    """
    try:
        session = await service.create_session(
            strategy_id=request.strategy_id,
            symbols=request.symbols,
            initial_capital=request.initial_capital,
            account_id=request.account_id,
        )
        
        return SuccessResponse(
            code=201,
            message="影子会话创建成功 / Shadow session created",
            data={"session_id": str(session.session_id)}
        )
    except Exception as e:
        logger.error(f"Failed to create shadow session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/sessions",
    response_model=SuccessResponse,
    summary="列出影子会话 / List shadow sessions"
)
async def list_sessions(
    status: Optional[str] = Query(None, description="状态过滤 / Status filter"),
    strategy_id: Optional[str] = Query(None, description="策略ID过滤 / Strategy ID filter"),
    page: int = Query(1, ge=1, description="页码 / Page number"),
    page_size: int = Query(20, ge=1, le=100, description="每页大小 / Page size"),
    service: ShadowService = Depends(get_shadow_service)
):
    """
    列出影子交易会话
    List shadow trading sessions
    """
    try:
        status_enum = ShadowSessionStatus(status) if status else None
        sessions, total = await service.list_sessions(
            status=status_enum,
            strategy_id=strategy_id,
            page=page,
            page_size=page_size
        )
        
        return SuccessResponse(
            data={
                "items": [
                    {
                        "session_id": str(s.session_id),
                        "strategy_id": s.strategy_id,
                        "status": s.status.value,
                        "total_pnl": s.total_pnl,
                        "order_count": s.order_count,
                        "data_latency_avg_ms": s.data_latency_avg_ms,
                        "created_at": s.created_at.isoformat(),
                    }
                    for s in sessions
                ],
                "total": total,
                "page": page,
                "page_size": page_size,
            }
        )
    except Exception as e:
        logger.error(f"Failed to list shadow sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/sessions/{session_id}",
    response_model=SuccessResponse,
    summary="获取影子会话 / Get shadow session"
)
async def get_session(
    session_id: UUID,
    service: ShadowService = Depends(get_shadow_service)
):
    """
    获取影子会话详情
    Get shadow session details
    """
    session = await service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SuccessResponse(data=session.model_dump())


@router.post(
    "/sessions/{session_id}/start",
    response_model=SuccessResponse,
    summary="启动影子会话 / Start shadow session"
)
async def start_session(
    session_id: UUID,
    service: ShadowService = Depends(get_shadow_service)
):
    """
    启动影子交易会话
    Start shadow trading session
    """
    try:
        session = await service.start_session(session_id)
        return SuccessResponse(
            message="影子会话已启动 / Shadow session started",
            data={"session_id": str(session.session_id), "status": session.status.value}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to start shadow session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/sessions/{session_id}/stop",
    response_model=SuccessResponse,
    summary="停止影子会话 / Stop shadow session"
)
async def stop_session(
    session_id: UUID,
    service: ShadowService = Depends(get_shadow_service)
):
    """
    停止影子交易会话
    Stop shadow trading session
    """
    try:
        session = await service.stop_session(session_id)
        return SuccessResponse(
            message="影子会话已停止 / Shadow session stopped",
            data={"session_id": str(session.session_id), "status": session.status.value}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to stop shadow session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete(
    "/sessions/{session_id}",
    response_model=SuccessResponse,
    summary="删除影子会话 / Delete shadow session"
)
async def delete_session(
    session_id: UUID,
    hard_delete: bool = Query(False, description="硬删除 / Hard delete"),
    service: ShadowService = Depends(get_shadow_service)
):
    """
    删除影子交易会话
    Delete shadow trading session
    """
    success = await service.delete_session(session_id, hard_delete)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SuccessResponse(message="影子会话已删除 / Shadow session deleted")


@router.post(
    "/sessions/{session_id}/orders",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="生成影子订单 / Generate shadow order"
)
async def generate_order(
    session_id: UUID,
    request: GenerateOrderRequest,
    service: ShadowService = Depends(get_shadow_service)
):
    """
    生成影子订单
    Generate shadow order
    """
    try:
        order = await service.generate_shadow_order(
            session_id=session_id,
            symbol=request.symbol,
            side=request.side,
            quantity=request.quantity,
            signal_price=request.signal_price,
            signal_time=request.signal_time,
            signal_id=request.signal_id,
        )
        
        return SuccessResponse(
            code=201,
            message="影子订单已生成 / Shadow order generated",
            data=order.model_dump()
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to generate shadow order: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/sessions/{session_id}/orders",
    response_model=SuccessResponse,
    summary="获取影子订单 / Get shadow orders"
)
async def get_orders(
    session_id: UUID,
    service: ShadowService = Depends(get_shadow_service)
):
    """
    获取影子订单列表
    Get shadow order list
    """
    orders = await service.get_orders(session_id)
    return SuccessResponse(
        data={
            "items": [o.model_dump() for o in orders],
            "total": len(orders),
        }
    )


@router.get(
    "/sessions/{session_id}/pnl",
    response_model=SuccessResponse,
    summary="获取盈亏信息 / Get P&L information"
)
async def get_pnl(
    session_id: UUID,
    service: ShadowService = Depends(get_shadow_service)
):
    """
    获取影子交易盈亏信息
    Get shadow trading P&L information
    """
    pnl = await service.get_pnl(session_id)
    return SuccessResponse(data=pnl)


@router.post(
    "/sessions/{session_id}/switch-to-live",
    response_model=SuccessResponse,
    summary="切换到实盘 / Switch to live trading"
)
async def switch_to_live(
    session_id: UUID,
    request: SwitchToLiveRequest,
    service: ShadowService = Depends(get_shadow_service),
    validator: ModeSwitchValidator = Depends(get_mode_switch_validator)
):
    """
    从影子交易切换到实盘交易
    Switch from shadow trading to live trading
    """
    try:
        session = await service.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # 验证 / Validate
        validation = await validator.validate(session, request.target_account_id)
        
        if not validation.can_switch:
            return SuccessResponse(
                success=False,
                code=422,
                message="切换验证失败 / Switch validation failed",
                data={
                    "can_switch": False,
                    "errors": validation.validation_errors,
                    "warnings": validation.validation_warnings,
                }
            )
        
        # 执行切换 / Execute switch
        switch_request = ModeSwitchRequest(
            session_id=session_id,
            target_account_id=request.target_account_id,
            preserve_positions=request.preserve_positions,
            approval_note=request.approval_note,
        )
        
        result = await validator.execute_switch(switch_request, session)
        
        if result.success:
            return SuccessResponse(
                message="切换成功 / Switch successful",
                data=result.model_dump()
            )
        else:
            return SuccessResponse(
                success=False,
                code=500,
                message=result.error_message or "切换失败 / Switch failed",
                data=result.model_dump()
            )
            
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to switch to live: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/sessions/{session_id}/switch-validation",
    response_model=SuccessResponse,
    summary="验证切换条件 / Validate switch conditions"
)
async def validate_switch(
    session_id: UUID,
    target_account_id: str = Query(..., description="目标账户ID / Target account ID"),
    service: ShadowService = Depends(get_shadow_service),
    validator: ModeSwitchValidator = Depends(get_mode_switch_validator)
):
    """
    验证是否满足切换到实盘的条件
    Validate if conditions for live switch are met
    """
    session = await service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    validation = await validator.validate(session, target_account_id)
    
    return SuccessResponse(data=validation.model_dump())
