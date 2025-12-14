"""
RD-Agent API路由 / RD-Agent API Routes

提供RD-Agent自动化研究与开发的API端点
Provides API endpoints for RD-Agent automated research and development
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from src.adapters.models.rd_agent_adapter import (
    RDAgentAdapter,
    RDAgentConfig,
    FactorResult,
    ModelTuningResult,
)


router = APIRouter(prefix="/rdagent", tags=["rdagent"])

# 全局适配器实例 / Global adapter instance
_adapter: Optional[RDAgentAdapter] = None


async def get_adapter() -> RDAgentAdapter:
    """获取RD-Agent适配器实例 / Get RD-Agent adapter instance"""
    global _adapter
    if _adapter is None:
        _adapter = RDAgentAdapter(RDAgentConfig(mock_mode=True))
        await _adapter.initialize()
    return _adapter


# ============================================================================
# Request/Response Schemas / 请求响应模型
# ============================================================================

class PipelineRequest(BaseModel):
    """
    管道请求 / Pipeline Request
    """
    pipeline_type: str = Field(
        ..., 
        description="管道类型 / Pipeline type (factor_mining/model_tuning)"
    )
    config: Dict[str, Any] = Field(
        default_factory=dict, 
        description="管道配置 / Pipeline configuration"
    )


class PipelineResponse(BaseModel):
    """
    管道响应 / Pipeline Response
    """
    success: bool = Field(..., description="是否成功 / Whether successful")
    code: int = Field(default=202, description="状态码 / Status code")
    message: str = Field(default="任务已接受", description="消息 / Message")
    data: Dict[str, Any] = Field(default_factory=dict, description="管道结果 / Pipeline result")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="请求ID / Request ID")


class PipelineStatusResponse(BaseModel):
    """
    管道状态响应 / Pipeline Status Response
    """
    success: bool = Field(default=True, description="是否成功 / Whether successful")
    code: int = Field(default=200, description="状态码 / Status code")
    message: str = Field(default="获取成功", description="消息 / Message")
    data: Dict[str, Any] = Field(default_factory=dict, description="状态数据 / Status data")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="请求ID / Request ID")


class ScheduleRequest(BaseModel):
    """
    调度请求 / Schedule Request
    """
    schedule_id: str = Field(..., description="调度ID / Schedule ID")
    cron_expression: str = Field(..., description="Cron表达式 / Cron expression")
    pipeline_type: str = Field(..., description="管道类型 / Pipeline type")
    config: Dict[str, Any] = Field(default_factory=dict, description="管道配置 / Pipeline config")
    enabled: bool = Field(default=True, description="是否启用 / Whether enabled")


class ScheduleResponse(BaseModel):
    """
    调度响应 / Schedule Response
    """
    success: bool = Field(..., description="是否成功 / Whether successful")
    code: int = Field(default=201, description="状态码 / Status code")
    message: str = Field(default="调度创建成功", description="消息 / Message")
    data: Dict[str, Any] = Field(default_factory=dict, description="调度数据 / Schedule data")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="请求ID / Request ID")


# ============================================================================
# API Endpoints / API端点
# ============================================================================

@router.post("/pipelines", response_model=PipelineResponse)
async def create_pipeline(request: PipelineRequest, req: Request) -> PipelineResponse:
    """
    创建并执行管道 / Create and execute pipeline
    
    创建因子挖掘或模型调优管道并开始执行
    Create factor mining or model tuning pipeline and start execution
    
    Args:
        request: 管道请求 / Pipeline request
        req: FastAPI请求对象 / FastAPI request object
    
    Returns:
        PipelineResponse: 管道响应 / Pipeline response
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        adapter = await get_adapter()
        
        if request.pipeline_type == "factor_mining":
            # 执行因子挖掘 / Execute factor mining
            factors = await adapter.mine_factors(
                data=None,
                target=request.config.get("target", "returns"),
                n_factors=request.config.get("n_factors", 10),
                factor_types=request.config.get("factor_types"),
                constraints=request.config.get("constraints")
            )
            
            return PipelineResponse(
                success=True,
                code=200,
                message="因子挖掘完成 / Factor mining completed",
                data={
                    "pipeline_type": "factor_mining",
                    "factors": [f.model_dump() for f in factors],
                    "total_factors": len(factors)
                },
                request_id=request_id
            )
            
        elif request.pipeline_type == "model_tuning":
            # 执行模型调优 / Execute model tuning
            result = await adapter.tune_model(
                model_type=request.config.get("model_type", "lightgbm"),
                data=None,
                target=request.config.get("target", "returns"),
                param_space=request.config.get("param_space"),
                metric=request.config.get("metric", "ic")
            )
            
            return PipelineResponse(
                success=True,
                code=200,
                message="模型调优完成 / Model tuning completed",
                data={
                    "pipeline_type": "model_tuning",
                    "result": result.model_dump()
                },
                request_id=request_id
            )
        else:
            return PipelineResponse(
                success=False,
                code=400,
                message=f"不支持的管道类型 / Unsupported pipeline type: {request.pipeline_type}",
                data={},
                request_id=request_id
            )
            
    except Exception as e:
        return PipelineResponse(
            success=False,
            code=500,
            message=f"管道执行失败 / Pipeline execution failed: {str(e)}",
            data={},
            request_id=request_id
        )


@router.get("/pipelines/{pipeline_id}/status", response_model=PipelineStatusResponse)
async def get_pipeline_status(pipeline_id: str, req: Request) -> PipelineStatusResponse:
    """
    获取管道状态 / Get pipeline status
    
    获取指定管道的执行状态和进度
    Get execution status and progress of specified pipeline
    
    Args:
        pipeline_id: 管道ID / Pipeline ID
        req: FastAPI请求对象 / FastAPI request object
    
    Returns:
        PipelineStatusResponse: 状态响应 / Status response
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        adapter = await get_adapter()
        task = await adapter.get_task_status(pipeline_id)
        
        if task is None:
            return PipelineStatusResponse(
                success=False,
                code=404,
                message=f"管道不存在 / Pipeline not found: {pipeline_id}",
                data={},
                request_id=request_id
            )
        
        return PipelineStatusResponse(
            success=True,
            code=200,
            message="获取成功 / Retrieved successfully",
            data={
                "pipeline_id": task.task_id,
                "pipeline_type": task.task_type,
                "status": task.status,
                "progress": task.progress,
                "result": task.result,
                "error": task.error,
                "created_at": task.created_at.isoformat(),
                "updated_at": task.updated_at.isoformat()
            },
            request_id=request_id
        )
        
    except Exception as e:
        return PipelineStatusResponse(
            success=False,
            code=500,
            message=f"获取状态失败 / Failed to get status: {str(e)}",
            data={},
            request_id=request_id
        )


@router.post("/schedules", response_model=ScheduleResponse)
async def create_schedule(request: ScheduleRequest, req: Request) -> ScheduleResponse:
    """
    创建调度任务 / Create scheduled task
    
    创建定时执行的管道调度任务
    Create scheduled pipeline task for periodic execution
    
    Args:
        request: 调度请求 / Schedule request
        req: FastAPI请求对象 / FastAPI request object
    
    Returns:
        ScheduleResponse: 调度响应 / Schedule response
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        # 验证cron表达式 / Validate cron expression
        cron_parts = request.cron_expression.split()
        if len(cron_parts) != 5:
            return ScheduleResponse(
                success=False,
                code=400,
                message="无效的Cron表达式 / Invalid cron expression",
                data={},
                request_id=request_id
            )
        
        # 验证管道类型 / Validate pipeline type
        if request.pipeline_type not in ["factor_mining", "model_tuning"]:
            return ScheduleResponse(
                success=False,
                code=400,
                message=f"不支持的管道类型 / Unsupported pipeline type: {request.pipeline_type}",
                data={},
                request_id=request_id
            )
        
        # 创建调度配置 / Create schedule configuration
        schedule_config = {
            "schedule_id": request.schedule_id,
            "cron_expression": request.cron_expression,
            "pipeline_type": request.pipeline_type,
            "config": request.config,
            "enabled": request.enabled,
            "created_at": datetime.utcnow().isoformat()
        }
        
        return ScheduleResponse(
            success=True,
            code=201,
            message="调度创建成功 / Schedule created successfully",
            data=schedule_config,
            request_id=request_id
        )
        
    except Exception as e:
        return ScheduleResponse(
            success=False,
            code=500,
            message=f"创建调度失败 / Failed to create schedule: {str(e)}",
            data={},
            request_id=request_id
        )


@router.get("/tasks", response_model=PipelineStatusResponse)
async def list_tasks(req: Request) -> PipelineStatusResponse:
    """
    列出所有任务 / List all tasks
    
    获取所有管道任务的列表
    Get list of all pipeline tasks
    
    Args:
        req: FastAPI请求对象 / FastAPI request object
    
    Returns:
        PipelineStatusResponse: 任务列表响应 / Task list response
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        adapter = await get_adapter()
        tasks = await adapter.list_tasks()
        
        return PipelineStatusResponse(
            success=True,
            code=200,
            message="获取成功 / Retrieved successfully",
            data={
                "tasks": [
                    {
                        "task_id": t.task_id,
                        "task_type": t.task_type,
                        "status": t.status,
                        "progress": t.progress,
                        "created_at": t.created_at.isoformat()
                    }
                    for t in tasks
                ],
                "total": len(tasks)
            },
            request_id=request_id
        )
        
    except Exception as e:
        return PipelineStatusResponse(
            success=False,
            code=500,
            message=f"获取任务列表失败 / Failed to list tasks: {str(e)}",
            data={"tasks": [], "total": 0},
            request_id=request_id
        )
