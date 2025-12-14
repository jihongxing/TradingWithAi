"""
信号服务API路由 / Signal Service API Routes

提供交易信号相关的REST API端点
Provides REST API endpoints for trading signals
"""

from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
import uuid

from fastapi import APIRouter, HTTPException, Request, Query
from pydantic import BaseModel, Field

from src.services.trading.signal_service.service import SignalService
from src.services.trading.signal_service.models import TradingSignal, SignalAction, SignalStatus
from src.services.trading.signal_service.exceptions import (
    SignalNotFoundError,
    CircuitBreakerOpenError,
    LowConfidenceError,
    ModelPredictionError,
)

router = APIRouter(prefix="/api/v1/signals", tags=["signals"])

# 服务实例(应通过依赖注入) / Service instance (should use DI)
_signal_service: Optional[SignalService] = None


def get_signal_service() -> SignalService:
    """获取信号服务实例 / Get signal service instance"""
    global _signal_service
    if _signal_service is None:
        _signal_service = SignalService()
    return _signal_service


# ==================== 请求/响应模型 / Request/Response Models ====================

class GenerateSignalRequest(BaseModel):
    """
    生成信号请求 / Generate Signal Request
    """
    symbol: str = Field(..., description="标的代码 / Symbol code")
    model_id: str = Field(..., description="模型ID / Model ID")
    market_data: Dict[str, Any] = Field(..., description="市场数据 / Market data")
    
    class Config:
        json_schema_extra = {
            "example": {
                "symbol": "AAPL",
                "model_id": "lstm_v1",
                "market_data": {"close": 150.0, "volume": 1000000}
            }
        }


class SignalResponse(BaseModel):
    """
    信号响应 / Signal Response
    """
    signal_id: str
    symbol: str
    action: str
    direction: int
    strength: float
    confidence: float
    target_price: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    model_id: str
    status: str
    timestamp: datetime
    expires_at: Optional[datetime] = None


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

@router.post("/generate", response_model=ApiResponse, status_code=201)
async def generate_signal(
    request: Request,
    body: GenerateSignalRequest
) -> ApiResponse:
    """
    生成交易信号 / Generate Trading Signal
    
    根据市场数据和模型生成交易信号
    Generates trading signal based on market data and model
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    try:
        service = get_signal_service()
        signal = await service.generate_signal(
            symbol=body.symbol,
            model_id=body.model_id,
            market_data=body.market_data
        )
        
        return ApiResponse(
            success=True,
            code=201,
            message="信号生成成功 / Signal generated successfully",
            data=_signal_to_response(signal),
            request_id=request_id
        )
        
    except CircuitBreakerOpenError as e:
        raise HTTPException(
            status_code=503,
            detail={
                "success": False,
                "code": 503,
                "message": str(e),
                "request_id": request_id
            }
        )
    except LowConfidenceError as e:
        raise HTTPException(
            status_code=422,
            detail={
                "success": False,
                "code": 422,
                "message": str(e),
                "errors": [{"field": "confidence", "message": str(e), "code": "LOW_CONFIDENCE"}],
                "request_id": request_id
            }
        )
    except ModelPredictionError as e:
        raise HTTPException(
            status_code=500,
            detail={
                "success": False,
                "code": 500,
                "message": str(e),
                "request_id": request_id
            }
        )


@router.get("/{signal_id}", response_model=ApiResponse)
async def get_signal(
    request: Request,
    signal_id: str
) -> ApiResponse:
    """
    获取信号详情 / Get Signal Details
    
    根据信号ID获取信号详细信息
    Gets signal details by signal ID
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    service = get_signal_service()
    signal = await service.get_signal(signal_id)
    
    if not signal:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "code": 404,
                "message": f"信号未找到 / Signal not found: {signal_id}",
                "request_id": request_id
            }
        )
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data=_signal_to_response(signal),
        request_id=request_id
    )


@router.get("/latest", response_model=ApiResponse)
async def get_latest_signals(
    request: Request,
    symbol: Optional[str] = Query(None, description="标的代码过滤 / Symbol filter"),
    limit: int = Query(10, ge=1, le=100, description="返回数量 / Return limit")
) -> ApiResponse:
    """
    获取最新信号 / Get Latest Signals
    
    获取最新的交易信号列表
    Gets list of latest trading signals
    """
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    
    service = get_signal_service()
    signals = await service.get_latest_signals(symbol=symbol, limit=limit)
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data={
            "items": [_signal_to_response(s) for s in signals],
            "total": len(signals),
        },
        request_id=request_id
    )


# ==================== 辅助函数 / Helper Functions ====================

def _signal_to_response(signal: TradingSignal) -> Dict[str, Any]:
    """
    将信号转换为响应格式 / Convert signal to response format
    """
    return {
        "signal_id": signal.signal_id,
        "symbol": signal.symbol,
        "action": signal.action.value,
        "direction": signal.direction,
        "strength": signal.strength,
        "confidence": signal.confidence,
        "target_price": signal.target_price,
        "stop_loss": signal.stop_loss,
        "take_profit": signal.take_profit,
        "model_id": signal.model_id,
        "model_version": signal.model_version,
        "status": signal.status.value,
        "timestamp": signal.timestamp.isoformat(),
        "expires_at": signal.expires_at.isoformat() if signal.expires_at else None,
    }
