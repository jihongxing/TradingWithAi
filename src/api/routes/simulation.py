"""
模拟交易API路由 / Simulation Trading API Routes

提供模拟交易的REST API接口
Provides REST API endpoints for simulation trading
"""
import logging
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from src.api.schemas.common import (
    SuccessResponse,
    ErrorResponse,
    PaginatedResponse,
)
from src.services.simulation.simulation_engine.models import (
    SimulationConfig,
    SimulationStatus,
    SimulationSession,
    SimulationReport,
    SimulatedOrder,
)
from src.services.simulation.simulation_engine.service import SimulationService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/simulation", tags=["Simulation"])

# 依赖注入 / Dependency injection
_simulation_service: Optional[SimulationService] = None


def get_simulation_service() -> SimulationService:
    """获取模拟服务实例 / Get simulation service instance"""
    global _simulation_service
    if _simulation_service is None:
        _simulation_service = SimulationService()
    return _simulation_service


# ==================== Request/Response Schemas ====================

class CreateSessionRequest(BaseModel):
    """创建会话请求 / Create session request"""
    strategy_id: str = Field(..., description="策略ID / Strategy ID")
    symbols: List[str] = Field(..., min_length=1, description="标的列表 / Symbol list")
    start_date: datetime = Field(..., description="开始日期 / Start date")
    end_date: datetime = Field(..., description="结束日期 / End date")
    initial_capital: float = Field(default=1000000.0, gt=0, description="初始资金 / Initial capital")
    replay_speed: float = Field(default=1.0, ge=1.0, le=100.0, description="回放速度 / Replay speed")
    data_version: Optional[str] = Field(None, description="数据版本 / Data version")


class SessionResponse(BaseModel):
    """会话响应 / Session response"""
    session_id: UUID
    status: str
    strategy_id: str
    progress_pct: float
    current_time: Optional[datetime]
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]


class OrderResponse(BaseModel):
    """订单响应 / Order response"""
    order_id: UUID
    symbol: str
    side: str
    quantity: float
    filled_price: float
    commission: float
    status: str
    simulation_time: datetime


# ==================== API Endpoints ====================

@router.post(
    "/sessions",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建模拟会话 / Create simulation session"
)
async def create_session(
    request: CreateSessionRequest,
    service: SimulationService = Depends(get_simulation_service)
):
    """
    创建新的模拟交易会话
    Create a new simulation trading session
    """
    try:
        config = SimulationConfig(
            strategy_id=request.strategy_id,
            symbols=request.symbols,
            start_date=request.start_date,
            end_date=request.end_date,
            initial_capital=request.initial_capital,
            replay_speed=request.replay_speed,
            data_version=request.data_version,
        )
        
        session = await service.create_session(config)
        
        return SuccessResponse(
            code=201,
            message="模拟会话创建成功 / Simulation session created",
            data={"session_id": str(session.session_id)}
        )
    except Exception as e:
        logger.error(f"Failed to create session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/sessions",
    response_model=SuccessResponse,
    summary="列出模拟会话 / List simulation sessions"
)
async def list_sessions(
    status: Optional[str] = Query(None, description="状态过滤 / Status filter"),
    strategy_id: Optional[str] = Query(None, description="策略ID过滤 / Strategy ID filter"),
    page: int = Query(1, ge=1, description="页码 / Page number"),
    page_size: int = Query(20, ge=1, le=100, description="每页大小 / Page size"),
    service: SimulationService = Depends(get_simulation_service)
):
    """
    列出模拟交易会话
    List simulation trading sessions
    """
    try:
        status_enum = SimulationStatus(status) if status else None
        sessions, total = await service.list_sessions(
            status=status_enum,
            strategy_id=strategy_id,
            page=page,
            page_size=page_size
        )
        
        return SuccessResponse(
            data={
                "items": [
                    SessionResponse(
                        session_id=s.session_id,
                        status=s.status.value,
                        strategy_id=s.config.strategy_id,
                        progress_pct=s.progress_pct,
                        current_time=s.current_time,
                        created_at=s.created_at,
                        started_at=s.started_at,
                        completed_at=s.completed_at,
                    ).model_dump()
                    for s in sessions
                ],
                "total": total,
                "page": page,
                "page_size": page_size,
                "has_next": page * page_size < total,
                "has_prev": page > 1,
            }
        )
    except Exception as e:
        logger.error(f"Failed to list sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/sessions/{session_id}",
    response_model=SuccessResponse,
    summary="获取模拟会话 / Get simulation session"
)
async def get_session(
    session_id: UUID,
    service: SimulationService = Depends(get_simulation_service)
):
    """
    获取模拟会话详情
    Get simulation session details
    """
    session = await service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SuccessResponse(
        data={
            "session_id": str(session.session_id),
            "status": session.status.value,
            "config": session.config.model_dump(),
            "progress_pct": session.progress_pct,
            "current_time": session.current_time.isoformat() if session.current_time else None,
            "account": session.account.model_dump() if session.account else None,
            "created_at": session.created_at.isoformat(),
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "completed_at": session.completed_at.isoformat() if session.completed_at else None,
        }
    )


@router.post(
    "/sessions/{session_id}/start",
    response_model=SuccessResponse,
    summary="启动模拟会话 / Start simulation session"
)
async def start_session(
    session_id: UUID,
    service: SimulationService = Depends(get_simulation_service)
):
    """
    启动模拟交易会话
    Start simulation trading session
    """
    try:
        session = await service.start_session(session_id)
        return SuccessResponse(
            message="模拟会话已启动 / Simulation session started",
            data={"session_id": str(session.session_id), "status": session.status.value}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to start session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/sessions/{session_id}/stop",
    response_model=SuccessResponse,
    summary="停止模拟会话 / Stop simulation session"
)
async def stop_session(
    session_id: UUID,
    service: SimulationService = Depends(get_simulation_service)
):
    """
    停止模拟交易会话
    Stop simulation trading session
    """
    try:
        session = await service.stop_session(session_id)
        return SuccessResponse(
            message="模拟会话已停止 / Simulation session stopped",
            data={"session_id": str(session.session_id), "status": session.status.value}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to stop session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete(
    "/sessions/{session_id}",
    response_model=SuccessResponse,
    summary="删除模拟会话 / Delete simulation session"
)
async def delete_session(
    session_id: UUID,
    hard_delete: bool = Query(False, description="硬删除 / Hard delete"),
    service: SimulationService = Depends(get_simulation_service)
):
    """
    删除模拟交易会话
    Delete simulation trading session
    """
    success = await service.delete_session(session_id, hard_delete)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SuccessResponse(message="模拟会话已删除 / Simulation session deleted")


@router.get(
    "/sessions/{session_id}/report",
    response_model=SuccessResponse,
    summary="获取模拟报告 / Get simulation report"
)
async def get_report(
    session_id: UUID,
    service: SimulationService = Depends(get_simulation_service)
):
    """
    获取模拟交易报告
    Get simulation trading report
    """
    try:
        report = await service.get_report(session_id)
        return SuccessResponse(data=report.model_dump())
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to get report: {e}")
        raise HTTPException(status_code=500, detail=str(e))
