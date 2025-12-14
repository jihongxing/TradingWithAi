"""
回测API路由 / Backtest API Routes

提供回测相关的REST API端点
Provides REST API endpoints for backtest operations
"""
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from src.services.backtest_service import (
    BacktestService,
    BacktestConfig,
    BacktestResult,
    BacktestStatus,
    BacktestProgress,
    MarketType,
    CommissionConfig,
    SlippageConfig,
    CostModelService,
    CostTemplate,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["backtests"])


# ============================================================================
# Request/Response Schemas / 请求/响应模式
# ============================================================================

class BacktestCreateRequest(BaseModel):
    """
    创建回测请求 / Create Backtest Request
    """
    strategy_id: str = Field(..., description="策略ID / Strategy ID")
    symbols: List[str] = Field(..., min_length=1, description="标的列表 / Symbol list")
    start_date: datetime = Field(..., description="开始日期 / Start date")
    end_date: datetime = Field(..., description="结束日期 / End date")
    initial_capital: float = Field(default=1000000.0, gt=0, description="初始资金 / Initial capital")
    market_type: MarketType = Field(default=MarketType.A_SHARE, description="市场类型 / Market type")
    commission_rate: float = Field(default=0.0003, ge=0, description="佣金费率 / Commission rate")
    commission_min_fee: float = Field(default=5.0, ge=0, description="最低佣金 / Min commission")
    slippage_rate: float = Field(default=0.001, ge=0, description="滑点比例 / Slippage rate")
    stamp_duty_rate: float = Field(default=0.001, ge=0, description="印花税率 / Stamp duty rate")
    benchmark: Optional[str] = Field(None, description="基准标的 / Benchmark symbol")
    timeout_seconds: int = Field(default=300, gt=0, description="超时时间(秒) / Timeout seconds")
    model_id: Optional[str] = Field(None, description="模型ID / Model ID")
    model_version: Optional[int] = Field(None, description="模型版本 / Model version")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="策略参数 / Strategy parameters")


class BacktestResponse(BaseModel):
    """
    回测响应 / Backtest Response
    """
    success: bool = Field(..., description="是否成功 / Success")
    code: int = Field(..., description="状态码 / Status code")
    message: str = Field(..., description="消息 / Message")
    data: Optional[Dict[str, Any]] = Field(None, description="数据 / Data")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: Optional[str] = Field(None, description="请求ID / Request ID")


class BacktestListResponse(BaseModel):
    """
    回测列表响应 / Backtest List Response
    """
    items: List[Dict[str, Any]] = Field(..., description="回测列表 / Backtest list")
    total: int = Field(..., description="总数 / Total count")
    page: int = Field(..., description="页码 / Page number")
    page_size: int = Field(..., description="每页数量 / Page size")
    has_next: bool = Field(..., description="是否有下一页 / Has next page")
    has_prev: bool = Field(..., description="是否有上一页 / Has previous page")


class BacktestCompareRequest(BaseModel):
    """
    回测比较请求 / Backtest Compare Request
    """
    backtest_ids: List[UUID] = Field(..., min_length=2, description="回测ID列表 / Backtest ID list")


# ============================================================================
# Dependencies / 依赖注入
# ============================================================================

def get_backtest_service() -> BacktestService:
    """获取回测服务实例 / Get backtest service instance"""
    return BacktestService()


def get_cost_model_service() -> CostModelService:
    """获取成本模型服务实例 / Get cost model service instance"""
    return CostModelService()


# ============================================================================
# Backtest Routes / 回测路由
# ============================================================================

@router.post("", response_model=BacktestResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_backtest(
    request: BacktestCreateRequest,
    service: BacktestService = Depends(get_backtest_service)
) -> BacktestResponse:
    """
    提交回测 / Submit backtest
    
    创建并执行回测任务
    Create and execute backtest task
    """
    try:
        # 构建配置 / Build configuration
        config = BacktestConfig(
            strategy_id=request.strategy_id,
            symbols=request.symbols,
            start_date=request.start_date,
            end_date=request.end_date,
            initial_capital=request.initial_capital,
            market_type=request.market_type,
            commission=CommissionConfig(
                rate=request.commission_rate,
                min_fee=request.commission_min_fee
            ),
            slippage=SlippageConfig(rate=request.slippage_rate),
            stamp_duty_rate=request.stamp_duty_rate,
            benchmark=request.benchmark,
            timeout_seconds=request.timeout_seconds,
            model_id=request.model_id,
            model_version=request.model_version,
            parameters=request.parameters
        )
        
        # 执行回测 / Run backtest
        result = await service.run_backtest(config)
        
        return BacktestResponse(
            success=True,
            code=202,
            message="回测任务已提交 / Backtest task submitted",
            data={
                "backtest_id": str(result.backtest_id),
                "status": result.status.value,
                "created_at": result.created_at.isoformat()
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to create backtest: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/{backtest_id}", response_model=BacktestResponse)
async def get_backtest(
    backtest_id: UUID,
    service: BacktestService = Depends(get_backtest_service)
) -> BacktestResponse:
    """
    获取回测结果 / Get backtest result
    
    根据ID获取回测详情
    Get backtest details by ID
    """
    result = await service.get_backtest(backtest_id)
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Backtest {backtest_id} not found"
        )
    
    return BacktestResponse(
        success=True,
        code=200,
        message="获取成功 / Success",
        data=_serialize_backtest_result(result)
    )


@router.get("/{backtest_id}/progress", response_model=BacktestResponse)
async def get_backtest_progress(
    backtest_id: UUID,
    service: BacktestService = Depends(get_backtest_service)
) -> BacktestResponse:
    """
    获取回测进度 / Get backtest progress
    
    获取回测执行进度信息
    Get backtest execution progress
    """
    progress = await service._task_manager.get_progress(backtest_id)
    
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Progress for backtest {backtest_id} not found"
        )
    
    return BacktestResponse(
        success=True,
        code=200,
        message="获取成功 / Success",
        data={
            "backtest_id": str(progress.backtest_id),
            "status": progress.status.value,
            "progress_pct": progress.progress_pct,
            "current_date": progress.current_date.isoformat() if progress.current_date else None,
            "elapsed_time_ms": progress.elapsed_time_ms,
            "estimated_remaining_ms": progress.estimated_remaining_ms,
            "processed_bars": progress.processed_bars,
            "total_bars": progress.total_bars,
            "message": progress.message
        }
    )


@router.post("/{backtest_id}/reproduce", response_model=BacktestResponse, status_code=status.HTTP_202_ACCEPTED)
async def reproduce_backtest(
    backtest_id: UUID,
    service: BacktestService = Depends(get_backtest_service)
) -> BacktestResponse:
    """
    复现回测 / Reproduce backtest
    
    使用存储的版本绑定重新执行回测
    Re-execute backtest using stored version binding
    """
    try:
        result = await service.reproduce_backtest(backtest_id)
        
        return BacktestResponse(
            success=True,
            code=202,
            message="回测复现任务已提交 / Backtest reproduction submitted",
            data={
                "original_backtest_id": str(backtest_id),
                "new_backtest_id": str(result.backtest_id),
                "status": result.status.value
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to reproduce backtest: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.delete("/{backtest_id}", response_model=BacktestResponse)
async def delete_backtest(
    backtest_id: UUID,
    hard_delete: bool = Query(False, description="是否硬删除 / Hard delete"),
    service: BacktestService = Depends(get_backtest_service)
) -> BacktestResponse:
    """
    删除回测 / Delete backtest
    
    软删除或硬删除回测记录
    Soft delete or hard delete backtest record
    """
    success = await service.delete_backtest(backtest_id, hard_delete)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Backtest {backtest_id} not found"
        )
    
    return BacktestResponse(
        success=True,
        code=200,
        message="删除成功 / Deleted successfully",
        data={"backtest_id": str(backtest_id), "hard_delete": hard_delete}
    )


# ============================================================================
# History Routes / 历史记录路由
# ============================================================================

@router.get("", response_model=BacktestListResponse)
async def list_backtests(
    strategy_id: Optional[str] = Query(None, description="策略ID过滤 / Strategy ID filter"),
    status: Optional[BacktestStatus] = Query(None, description="状态过滤 / Status filter"),
    start_date: Optional[datetime] = Query(None, description="开始日期过滤 / Start date filter"),
    end_date: Optional[datetime] = Query(None, description="结束日期过滤 / End date filter"),
    page: int = Query(1, ge=1, description="页码 / Page number"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量 / Page size"),
    service: BacktestService = Depends(get_backtest_service)
) -> BacktestListResponse:
    """
    列出回测记录 / List backtest records
    
    支持分页和过滤
    Supports pagination and filtering
    """
    results, total = await service.list_backtests(
        strategy_id=strategy_id,
        status=status,
        start_date=start_date,
        end_date=end_date,
        page=page,
        page_size=page_size
    )
    
    items = [_serialize_backtest_result(r) for r in results]
    
    return BacktestListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        has_next=(page * page_size) < total,
        has_prev=page > 1
    )


@router.post("/compare", response_model=BacktestResponse)
async def compare_backtests(
    request: BacktestCompareRequest,
    service: BacktestService = Depends(get_backtest_service)
) -> BacktestResponse:
    """
    比较回测 / Compare backtests
    
    比较多个回测的性能指标
    Compare performance metrics of multiple backtests
    """
    comparison = await service.compare_backtests(request.backtest_ids)
    
    return BacktestResponse(
        success=True,
        code=200,
        message="比较成功 / Comparison successful",
        data=comparison
    )


# ============================================================================
# Template Routes / 模板路由
# ============================================================================

@router.get("/cost-templates", response_model=BacktestResponse)
async def list_cost_templates(
    service: CostModelService = Depends(get_cost_model_service)
) -> BacktestResponse:
    """
    列出成本模板 / List cost templates
    
    获取所有预定义的市场成本模板
    Get all predefined market cost templates
    """
    templates = service.list_templates()
    
    return BacktestResponse(
        success=True,
        code=200,
        message="获取成功 / Success",
        data={
            "templates": [
                {
                    "market_type": t.market_type.value,
                    "name": t.name,
                    "commission": {
                        "rate": t.commission.rate,
                        "min_fee": t.commission.min_fee,
                        "fixed_fee": t.commission.fixed_fee,
                        "per_share": t.commission.per_share
                    },
                    "slippage": {
                        "rate": t.slippage.rate,
                        "fixed": t.slippage.fixed
                    },
                    "stamp_duty_rate": t.stamp_duty_rate,
                    "description": t.description
                }
                for t in templates
            ]
        }
    )


@router.get("/cost-templates/{market_type}", response_model=BacktestResponse)
async def get_cost_template(
    market_type: MarketType,
    service: CostModelService = Depends(get_cost_model_service)
) -> BacktestResponse:
    """
    获取成本模板 / Get cost template
    
    获取指定市场的成本模板
    Get cost template for specified market
    """
    template = service.get_template(market_type)
    
    return BacktestResponse(
        success=True,
        code=200,
        message="获取成功 / Success",
        data={
            "market_type": template.market_type.value,
            "name": template.name,
            "commission": {
                "rate": template.commission.rate,
                "min_fee": template.commission.min_fee,
                "fixed_fee": template.commission.fixed_fee,
                "per_share": template.commission.per_share
            },
            "slippage": {
                "rate": template.slippage.rate,
                "fixed": template.slippage.fixed
            },
            "stamp_duty_rate": template.stamp_duty_rate,
            "description": template.description
        }
    )


# ============================================================================
# Status Routes / 状态路由
# ============================================================================

@router.get("/status", response_model=BacktestResponse)
async def get_system_status(
    service: BacktestService = Depends(get_backtest_service)
) -> BacktestResponse:
    """
    获取系统状态 / Get system status
    
    获取回测系统的当前状态
    Get current status of backtest system
    """
    queue_status = await service._task_manager.get_queue_status()
    
    return BacktestResponse(
        success=True,
        code=200,
        message="获取成功 / Success",
        data={
            "queue_depth": queue_status["queue_depth"],
            "active_tasks": queue_status["active_tasks"],
            "max_concurrent": queue_status["max_concurrent"],
            "max_queue_depth": queue_status["max_queue_depth"],
            "resource_utilization": queue_status["resource_utilization"]
        }
    )


# ============================================================================
# Helper Functions / 辅助函数
# ============================================================================

def _serialize_backtest_result(result: BacktestResult) -> Dict[str, Any]:
    """
    序列化回测结果 / Serialize backtest result
    
    Args:
        result: 回测结果 / Backtest result
        
    Returns:
        Dict[str, Any]: 序列化后的字典 / Serialized dictionary
    """
    data = {
        "backtest_id": str(result.backtest_id),
        "strategy_id": result.config.strategy_id,
        "symbols": result.config.symbols,
        "start_date": result.config.start_date.isoformat(),
        "end_date": result.config.end_date.isoformat(),
        "initial_capital": result.config.initial_capital,
        "market_type": result.config.market_type.value,
        "status": result.status.value,
        "created_at": result.created_at.isoformat(),
        "completed_at": result.completed_at.isoformat() if result.completed_at else None,
        "execution_time_ms": result.execution_time_ms,
        "error_message": result.error_message,
        "version_binding": {
            "strategy_version": result.version_binding.strategy_version,
            "data_version": result.version_binding.data_version,
            "model_version": result.version_binding.model_version,
            "model_id": result.version_binding.model_id
        }
    }
    
    if result.metrics:
        data["metrics"] = {
            "total_return": result.metrics.total_return,
            "annual_return": result.metrics.annual_return,
            "sharpe_ratio": result.metrics.sharpe_ratio,
            "sortino_ratio": result.metrics.sortino_ratio,
            "calmar_ratio": result.metrics.calmar_ratio,
            "max_drawdown": result.metrics.max_drawdown,
            "volatility": result.metrics.volatility,
            "win_rate": result.metrics.win_rate,
            "profit_factor": result.metrics.profit_factor,
            "total_trades": result.metrics.total_trades,
            "gross_return": result.metrics.gross_return,
            "net_return": result.metrics.net_return,
            "total_commission": result.metrics.total_commission,
            "total_slippage": result.metrics.total_slippage,
            "total_stamp_duty": result.metrics.total_stamp_duty
        }
    
    return data
