"""
数据录制API路由 / Data Recording API Routes

提供数据录制的REST API接口
Provides REST API endpoints for data recording
"""
import logging
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.api.schemas.common import SuccessResponse
from src.services.simulation.recording_service.models import (
    RecordingConfig,
    RecordingStatus,
    RecordingType,
    ReplayConfig,
    ExportConfig,
    ExportFormat,
)
from src.services.simulation.recording_service.service import RecordingService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/recording", tags=["Recording"])

# 依赖注入 / Dependency injection
_recording_service: Optional[RecordingService] = None


def get_recording_service() -> RecordingService:
    """获取录制服务实例 / Get recording service instance"""
    global _recording_service
    if _recording_service is None:
        _recording_service = RecordingService()
    return _recording_service


# ==================== Request/Response Schemas ====================

class CreateRecordingRequest(BaseModel):
    """创建录制会话请求 / Create recording session request"""
    symbols: List[str] = Field(..., min_length=1, description="标的列表 / Symbol list")
    recording_types: List[str] = Field(
        default=["all"],
        description="录制类型 / Recording types (quote/signal/order/all)"
    )
    strategy_id: Optional[str] = Field(None, description="策略ID / Strategy ID")
    buffer_size: int = Field(default=1000, ge=100, description="缓冲区大小 / Buffer size")
    flush_interval_seconds: int = Field(default=60, ge=10, description="刷新间隔 / Flush interval")


class RecordQuoteRequest(BaseModel):
    """录制行情请求 / Record quote request"""
    symbol: str = Field(..., description="标的代码 / Symbol code")
    timestamp: datetime = Field(..., description="行情时间戳 / Quote timestamp")
    price: float = Field(..., ge=0, description="最新价 / Last price")
    open: Optional[float] = Field(None, ge=0, description="开盘价 / Open")
    high: Optional[float] = Field(None, ge=0, description="最高价 / High")
    low: Optional[float] = Field(None, ge=0, description="最低价 / Low")
    close: Optional[float] = Field(None, ge=0, description="收盘价 / Close")
    volume: float = Field(default=0, ge=0, description="成交量 / Volume")


class RecordSignalRequest(BaseModel):
    """录制信号请求 / Record signal request"""
    signal_id: str = Field(..., description="信号ID / Signal ID")
    symbol: str = Field(..., description="标的代码 / Symbol code")
    direction: int = Field(..., description="方向 / Direction")
    strength: float = Field(..., ge=0, le=1, description="强度 / Strength")
    confidence: float = Field(..., ge=0, le=1, description="置信度 / Confidence")
    signal_price: float = Field(..., gt=0, description="信号价格 / Signal price")
    timestamp: datetime = Field(..., description="信号时间 / Signal time")


class ExportRequest(BaseModel):
    """导出请求 / Export request"""
    format: str = Field(default="parquet", description="导出格式 / Export format")
    output_path: str = Field(..., description="输出路径 / Output path")
    start_time: Optional[datetime] = Field(None, description="开始时间 / Start time")
    end_time: Optional[datetime] = Field(None, description="结束时间 / End time")
    symbols: Optional[List[str]] = Field(None, description="标的过滤 / Symbol filter")
    include_quotes: bool = Field(default=True, description="包含行情 / Include quotes")
    include_signals: bool = Field(default=True, description="包含信号 / Include signals")
    include_orders: bool = Field(default=True, description="包含订单 / Include orders")
    compress: bool = Field(default=True, description="压缩 / Compress")


class ReplayRequest(BaseModel):
    """回放请求 / Replay request"""
    start_time: Optional[datetime] = Field(None, description="开始时间 / Start time")
    end_time: Optional[datetime] = Field(None, description="结束时间 / End time")
    speed_multiplier: float = Field(default=1.0, ge=0.1, le=100.0, description="回放速度 / Speed")
    symbols: Optional[List[str]] = Field(None, description="标的过滤 / Symbol filter")


# ==================== API Endpoints ====================

@router.post(
    "/sessions",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="创建录制会话 / Create recording session"
)
async def create_session(
    request: CreateRecordingRequest,
    service: RecordingService = Depends(get_recording_service)
):
    """
    创建新的数据录制会话
    Create a new data recording session
    """
    try:
        config = RecordingConfig(
            symbols=request.symbols,
            recording_types=[RecordingType(t) for t in request.recording_types],
            strategy_id=request.strategy_id,
            buffer_size=request.buffer_size,
            flush_interval_seconds=request.flush_interval_seconds,
        )
        
        session = await service.create_session(config)
        
        return SuccessResponse(
            code=201,
            message="录制会话创建成功 / Recording session created",
            data={"session_id": str(session.session_id)}
        )
    except Exception as e:
        logger.error(f"Failed to create recording session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/sessions",
    response_model=SuccessResponse,
    summary="列出录制会话 / List recording sessions"
)
async def list_sessions(
    status: Optional[str] = Query(None, description="状态过滤 / Status filter"),
    page: int = Query(1, ge=1, description="页码 / Page number"),
    page_size: int = Query(20, ge=1, le=100, description="每页大小 / Page size"),
    service: RecordingService = Depends(get_recording_service)
):
    """
    列出数据录制会话
    List data recording sessions
    """
    try:
        status_enum = RecordingStatus(status) if status else None
        sessions, total = await service.list_sessions(
            status=status_enum,
            page=page,
            page_size=page_size
        )
        
        return SuccessResponse(
            data={
                "items": [
                    {
                        "session_id": str(s.session_id),
                        "status": s.status.value,
                        "quote_count": s.quote_count,
                        "signal_count": s.signal_count,
                        "order_count": s.order_count,
                        "avg_latency_ms": s.avg_latency_ms,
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
        logger.error(f"Failed to list recording sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get(
    "/sessions/{session_id}",
    response_model=SuccessResponse,
    summary="获取录制会话 / Get recording session"
)
async def get_session(
    session_id: UUID,
    service: RecordingService = Depends(get_recording_service)
):
    """
    获取录制会话详情
    Get recording session details
    """
    session = await service.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SuccessResponse(data=session.model_dump())


@router.post(
    "/sessions/{session_id}/start",
    response_model=SuccessResponse,
    summary="开始录制 / Start recording"
)
async def start_recording(
    session_id: UUID,
    service: RecordingService = Depends(get_recording_service)
):
    """
    开始数据录制
    Start data recording
    """
    try:
        session = await service.start_recording(session_id)
        return SuccessResponse(
            message="录制已开始 / Recording started",
            data={"session_id": str(session.session_id), "status": session.status.value}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to start recording: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/sessions/{session_id}/stop",
    response_model=SuccessResponse,
    summary="停止录制 / Stop recording"
)
async def stop_recording(
    session_id: UUID,
    service: RecordingService = Depends(get_recording_service)
):
    """
    停止数据录制
    Stop data recording
    """
    try:
        session = await service.stop_recording(session_id)
        return SuccessResponse(
            message="录制已停止 / Recording stopped",
            data={"session_id": str(session.session_id), "status": session.status.value}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to stop recording: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete(
    "/sessions/{session_id}",
    response_model=SuccessResponse,
    summary="删除录制会话 / Delete recording session"
)
async def delete_session(
    session_id: UUID,
    hard_delete: bool = Query(False, description="硬删除 / Hard delete"),
    service: RecordingService = Depends(get_recording_service)
):
    """
    删除数据录制会话
    Delete data recording session
    """
    success = await service.delete_session(session_id, hard_delete)
    if not success:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return SuccessResponse(message="录制会话已删除 / Recording session deleted")


@router.post(
    "/sessions/{session_id}/quotes",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="录制行情 / Record quote"
)
async def record_quote(
    session_id: UUID,
    request: RecordQuoteRequest,
    service: RecordingService = Depends(get_recording_service)
):
    """
    录制行情数据
    Record quote data
    """
    try:
        quote = await service.record_quote(session_id, request.model_dump())
        return SuccessResponse(
            code=201,
            message="行情已录制 / Quote recorded",
            data={"quote_id": str(quote.quote_id), "latency_ms": quote.latency_ms}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to record quote: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/sessions/{session_id}/signals",
    response_model=SuccessResponse,
    status_code=status.HTTP_201_CREATED,
    summary="录制信号 / Record signal"
)
async def record_signal(
    session_id: UUID,
    request: RecordSignalRequest,
    service: RecordingService = Depends(get_recording_service)
):
    """
    录制信号数据
    Record signal data
    """
    try:
        signal = await service.record_signal(session_id, request.model_dump())
        return SuccessResponse(
            code=201,
            message="信号已录制 / Signal recorded",
            data={"record_id": str(signal.record_id)}
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to record signal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/sessions/{session_id}/export",
    response_model=SuccessResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="导出数据 / Export data"
)
async def export_data(
    session_id: UUID,
    request: ExportRequest,
    service: RecordingService = Depends(get_recording_service)
):
    """
    导出录制数据
    Export recorded data
    """
    try:
        config = ExportConfig(
            session_id=session_id,
            format=ExportFormat(request.format),
            output_path=request.output_path,
            start_time=request.start_time,
            end_time=request.end_time,
            symbols=request.symbols,
            include_quotes=request.include_quotes,
            include_signals=request.include_signals,
            include_orders=request.include_orders,
            compress=request.compress,
        )
        
        result = await service.export(config)
        
        if result.success:
            return SuccessResponse(
                code=202,
                message="导出完成 / Export completed",
                data=result.model_dump()
            )
        else:
            return SuccessResponse(
                success=False,
                code=500,
                message=result.error_message or "导出失败 / Export failed",
                data=result.model_dump()
            )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to export data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/sessions/{session_id}/replay",
    response_model=SuccessResponse,
    summary="回放数据 / Replay data"
)
async def replay_data(
    session_id: UUID,
    request: ReplayRequest,
    service: RecordingService = Depends(get_recording_service)
):
    """
    回放录制数据(返回数据列表)
    Replay recorded data (returns data list)
    """
    try:
        config = ReplayConfig(
            session_id=session_id,
            start_time=request.start_time,
            end_time=request.end_time,
            speed_multiplier=request.speed_multiplier,
            symbols=request.symbols,
        )
        
        # 收集回放数据 / Collect replay data
        data = []
        async for record in service.replay(config):
            data.append(record)
            # 限制返回数量 / Limit return count
            if len(data) >= 1000:
                break
        
        return SuccessResponse(
            data={
                "items": data,
                "total": len(data),
                "truncated": len(data) >= 1000,
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to replay data: {e}")
        raise HTTPException(status_code=500, detail=str(e))
