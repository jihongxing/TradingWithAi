"""
Kronos预测API路由 / Kronos Prediction API Routes

提供Kronos模型预测和管理的API端点
Provides API endpoints for Kronos model prediction and management
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from src.adapters.models.kronos_adapter import KronosAdapter, KronosConfig


router = APIRouter(prefix="/kronos", tags=["kronos"])

# 全局适配器实例 / Global adapter instance
_adapter: Optional[KronosAdapter] = None


def get_adapter() -> KronosAdapter:
    """获取Kronos适配器实例 / Get Kronos adapter instance"""
    global _adapter
    if _adapter is None:
        _adapter = KronosAdapter(KronosConfig())
    return _adapter


# ============================================================================
# Request/Response Schemas / 请求响应模型
# ============================================================================

class PredictRequest(BaseModel):
    """
    预测请求 / Prediction Request
    """
    symbol: str = Field(..., description="标的代码 / Symbol code")
    data: List[Dict[str, float]] = Field(
        ..., 
        description="OHLCV数据列表 / OHLCV data list",
        min_length=1
    )
    model_version: Optional[str] = Field(
        None, 
        description="模型版本，为空使用最新版本 / Model version, empty for latest"
    )


class PredictResponse(BaseModel):
    """
    预测响应 / Prediction Response
    """
    success: bool = Field(..., description="是否成功 / Whether successful")
    code: int = Field(default=200, description="状态码 / Status code")
    message: str = Field(default="预测成功", description="消息 / Message")
    data: Dict[str, Any] = Field(default_factory=dict, description="预测结果 / Prediction result")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="请求ID / Request ID")


class ModelListResponse(BaseModel):
    """
    模型列表响应 / Model List Response
    """
    success: bool = Field(default=True, description="是否成功 / Whether successful")
    code: int = Field(default=200, description="状态码 / Status code")
    message: str = Field(default="获取成功", description="消息 / Message")
    data: Dict[str, Any] = Field(default_factory=dict, description="模型列表 / Model list")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="请求ID / Request ID")


class CompareRequest(BaseModel):
    """
    模型比较请求 / Model Comparison Request
    """
    test_data: List[Dict[str, float]] = Field(
        ..., 
        description="测试数据 / Test data",
        min_length=1
    )
    baseline_version: Optional[str] = Field(
        None, 
        description="基准模型版本 / Baseline model version"
    )


class CompareResponse(BaseModel):
    """
    模型比较响应 / Model Comparison Response
    """
    success: bool = Field(..., description="是否成功 / Whether successful")
    code: int = Field(default=200, description="状态码 / Status code")
    message: str = Field(default="比较完成", description="消息 / Message")
    data: Dict[str, Any] = Field(default_factory=dict, description="比较结果 / Comparison result")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="请求ID / Request ID")


# ============================================================================
# API Endpoints / API端点
# ============================================================================

@router.post("/predict", response_model=PredictResponse)
async def predict(request: PredictRequest, req: Request) -> PredictResponse:
    """
    执行Kronos模型预测 / Execute Kronos model prediction
    
    使用Kronos模型对输入数据进行预测，返回预测结果和置信度
    Use Kronos model to predict on input data, return prediction and confidence
    
    Args:
        request: 预测请求 / Prediction request
        req: FastAPI请求对象 / FastAPI request object
    
    Returns:
        PredictResponse: 预测结果 / Prediction result
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        adapter = get_adapter()
        
        # 执行预测 / Execute prediction
        result = await adapter.predict(
            data=request.data,
            model_version=request.model_version
        )
        
        return PredictResponse(
            success=True,
            code=200,
            message="预测成功 / Prediction successful",
            data={
                "symbol": request.symbol,
                "prediction": result.get("prediction"),
                "confidence": result.get("confidence"),
                "is_low_confidence": result.get("is_low_confidence", False),
                "model_version": result.get("model_version"),
                "predicted_at": datetime.utcnow().isoformat()
            },
            request_id=request_id
        )
        
    except Exception as e:
        return PredictResponse(
            success=False,
            code=500,
            message=f"预测失败 / Prediction failed: {str(e)}",
            data={},
            request_id=request_id
        )


@router.get("/models", response_model=ModelListResponse)
async def list_models(req: Request) -> ModelListResponse:
    """
    获取可用模型列表 / Get available model list
    
    返回所有已注册的Kronos模型版本及其元数据
    Return all registered Kronos model versions and their metadata
    
    Args:
        req: FastAPI请求对象 / FastAPI request object
    
    Returns:
        ModelListResponse: 模型列表 / Model list
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        adapter = get_adapter()
        models = await adapter.list_models()
        
        return ModelListResponse(
            success=True,
            code=200,
            message="获取成功 / Retrieved successfully",
            data={
                "models": models,
                "total": len(models)
            },
            request_id=request_id
        )
        
    except Exception as e:
        return ModelListResponse(
            success=False,
            code=500,
            message=f"获取失败 / Retrieval failed: {str(e)}",
            data={"models": [], "total": 0},
            request_id=request_id
        )


@router.post("/models/{version}/compare", response_model=CompareResponse)
async def compare_models(
    version: str, 
    request: CompareRequest, 
    req: Request
) -> CompareResponse:
    """
    比较模型性能 / Compare model performance
    
    将指定版本的模型与基准模型进行性能比较
    Compare specified model version with baseline model
    
    Args:
        version: 要比较的模型版本 / Model version to compare
        request: 比较请求 / Comparison request
        req: FastAPI请求对象 / FastAPI request object
    
    Returns:
        CompareResponse: 比较结果 / Comparison result
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        adapter = get_adapter()
        
        # 执行比较 / Execute comparison
        result = await adapter.compare_models(
            model_version=version,
            baseline_version=request.baseline_version,
            test_data=request.test_data
        )
        
        return CompareResponse(
            success=True,
            code=200,
            message="比较完成 / Comparison completed",
            data={
                "model_version": version,
                "baseline_version": request.baseline_version or "latest",
                "metrics": result.get("metrics", {}),
                "improvement": result.get("improvement", 0.0),
                "recommendation": result.get("recommendation", ""),
                "compared_at": datetime.utcnow().isoformat()
            },
            request_id=request_id
        )
        
    except Exception as e:
        return CompareResponse(
            success=False,
            code=500,
            message=f"比较失败 / Comparison failed: {str(e)}",
            data={},
            request_id=request_id
        )
