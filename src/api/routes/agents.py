"""
智能体管理API路由 / Agent Management API Routes

提供智能体的CRUD和管理操作API。
Provides CRUD and management operation APIs for agents.
"""

from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


# =============================================================================
# Pydantic Schemas
# =============================================================================


class AgentConfigCreate(BaseModel):
    """
    创建智能体配置请求 / Create Agent Configuration Request
    """
    agent_id: Optional[str] = Field(None, description="智能体ID(可选,自动生成)")
    agent_type: str = Field(..., description="智能体类型: signal/risk/execution/custom")
    name: str = Field(..., description="智能体名称")
    description: str = Field("", description="智能体描述")
    input_channels: List[str] = Field(default_factory=list, description="输入通道列表")
    output_channels: List[str] = Field(default_factory=list, description="输出通道列表")
    timeout_ms: int = Field(5000, ge=100, le=60000, description="处理超时(毫秒)")
    retry_count: int = Field(3, ge=0, le=10, description="重试次数")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="自定义参数")
    
    class Config:
        json_schema_extra = {
            "example": {
                "agent_type": "signal",
                "name": "Signal Agent 1",
                "description": "处理模型预测信号",
                "input_channels": ["model_predictions"],
                "output_channels": ["risk_agent"],
                "timeout_ms": 5000,
                "retry_count": 3,
                "parameters": {"min_confidence": 0.3}
            }
        }


class AgentConfigResponse(BaseModel):
    """
    智能体配置响应 / Agent Configuration Response
    """
    agent_id: str
    agent_type: str
    name: str
    description: str
    input_channels: List[str]
    output_channels: List[str]
    timeout_ms: int
    retry_count: int
    parameters: Dict[str, Any]
    created_at: datetime
    created_by: str


class AgentStatusResponse(BaseModel):
    """
    智能体状态响应 / Agent Status Response
    """
    agent_id: str
    agent_type: str
    name: str
    state: str
    deployed: bool
    pending_messages: int
    recent_decisions: List[Dict[str, Any]]


class DecisionChainResponse(BaseModel):
    """
    决策链响应 / Decision Chain Response
    """
    chain_id: str
    state: str
    initial_signal: Dict[str, Any]
    final_order: Optional[Dict[str, Any]]
    started_at: datetime
    completed_at: Optional[datetime]
    total_duration_ms: float
    decisions: List[Dict[str, Any]]


class AuditRecordResponse(BaseModel):
    """
    审计记录响应 / Audit Record Response
    """
    decision_id: str
    agent_id: str
    agent_type: str
    state: str
    confidence: float
    reason: str
    started_at: datetime
    completed_at: Optional[datetime]
    duration_ms: float


class ApiResponse(BaseModel):
    """
    统一API响应 / Unified API Response
    """
    success: bool
    code: int
    message: str
    data: Optional[Any] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    request_id: str = Field(default_factory=lambda: str(uuid.uuid4()))


class PaginatedResponse(BaseModel):
    """
    分页响应 / Paginated Response
    """
    items: List[Any]
    total: int
    page: int
    page_size: int
    has_next: bool
    has_prev: bool


# =============================================================================
# 依赖注入 / Dependency Injection
# =============================================================================


async def get_agent_manager():
    """
    获取智能体管理器 / Get agent manager
    
    实际使用时应从依赖注入容器获取。
    Should be obtained from dependency injection container in production.
    """
    # 这里应该返回实际的AgentManager实例
    # This should return actual AgentManager instance
    return None


async def get_decision_tracker():
    """获取决策追踪器 / Get decision tracker"""
    return None


async def get_audit_service():
    """获取审计服务 / Get audit service"""
    return None


# =============================================================================
# Agent Management Endpoints
# =============================================================================


@router.post("", response_model=ApiResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    config: AgentConfigCreate,
    agent_manager=Depends(get_agent_manager)
):
    """
    创建智能体 / Create Agent
    
    注册新的智能体配置。
    Register a new agent configuration.
    """
    try:
        if not agent_manager:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Agent manager not available"
            )
        
        # 生成agent_id / Generate agent_id
        agent_id = config.agent_id or str(uuid.uuid4())
        
        # 创建配置 / Create configuration
        from src.services.agent_framework.models import AgentConfig, AgentType
        
        agent_config = AgentConfig(
            agent_id=agent_id,
            agent_type=AgentType(config.agent_type),
            name=config.name,
            description=config.description,
            input_channels=config.input_channels,
            output_channels=config.output_channels,
            timeout_ms=config.timeout_ms,
            retry_count=config.retry_count,
            parameters=config.parameters,
        )
        
        # 注册智能体 / Register agent
        registered_id = await agent_manager.register(agent_config)
        
        return ApiResponse(
            success=True,
            code=201,
            message="智能体创建成功 / Agent created successfully",
            data={"agent_id": registered_id},
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("", response_model=ApiResponse)
async def list_agents(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    agent_manager=Depends(get_agent_manager)
):
    """
    列出所有智能体 / List All Agents
    
    获取所有已注册的智能体配置。
    Get all registered agent configurations.
    """
    try:
        if not agent_manager:
            return ApiResponse(
                success=True,
                code=200,
                message="获取成功",
                data=PaginatedResponse(
                    items=[],
                    total=0,
                    page=page,
                    page_size=page_size,
                    has_next=False,
                    has_prev=False,
                ).model_dump(),
            )
        
        agents = await agent_manager.list_agents()
        
        # 分页 / Pagination
        total = len(agents)
        start = (page - 1) * page_size
        end = start + page_size
        items = [a.to_dict() for a in agents[start:end]]
        
        return ApiResponse(
            success=True,
            code=200,
            message="获取成功",
            data=PaginatedResponse(
                items=items,
                total=total,
                page=page,
                page_size=page_size,
                has_next=end < total,
                has_prev=page > 1,
            ).model_dump(),
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/{agent_id}", response_model=ApiResponse)
async def get_agent(
    agent_id: str,
    agent_manager=Depends(get_agent_manager)
):
    """
    获取智能体详情 / Get Agent Details
    
    获取指定智能体的配置和状态。
    Get configuration and status of specified agent.
    """
    try:
        if not agent_manager:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Agent manager not available"
            )
        
        status_info = await agent_manager.get_agent_status(agent_id)
        
        if "error" in status_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Agent {agent_id} not found"
            )
        
        return ApiResponse(
            success=True,
            code=200,
            message="获取成功",
            data=status_info,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.post("/{agent_id}/deploy", response_model=ApiResponse)
async def deploy_agent(
    agent_id: str,
    agent_manager=Depends(get_agent_manager)
):
    """
    部署智能体 / Deploy Agent
    
    部署指定的智能体。
    Deploy the specified agent.
    """
    try:
        if not agent_manager:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Agent manager not available"
            )
        
        success = await agent_manager.deploy(agent_id)
        
        return ApiResponse(
            success=success,
            code=200 if success else 400,
            message="部署成功" if success else "部署失败",
            data={"agent_id": agent_id, "deployed": success},
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{agent_id}/undeploy", response_model=ApiResponse)
async def undeploy_agent(
    agent_id: str,
    agent_manager=Depends(get_agent_manager)
):
    """
    卸载智能体 / Undeploy Agent
    
    卸载指定的智能体。
    Undeploy the specified agent.
    """
    try:
        if not agent_manager:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Agent manager not available"
            )
        
        success = await agent_manager.undeploy(agent_id)
        
        return ApiResponse(
            success=success,
            code=200 if success else 400,
            message="卸载成功" if success else "卸载失败",
            data={"agent_id": agent_id, "deployed": not success},
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{agent_id}/pause", response_model=ApiResponse)
async def pause_agent(
    agent_id: str,
    agent_manager=Depends(get_agent_manager)
):
    """
    暂停智能体 / Pause Agent
    """
    try:
        if not agent_manager:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Agent manager not available"
            )
        
        success = await agent_manager.pause_agent(agent_id)
        
        return ApiResponse(
            success=success,
            code=200 if success else 400,
            message="暂停成功" if success else "暂停失败",
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{agent_id}/resume", response_model=ApiResponse)
async def resume_agent(
    agent_id: str,
    agent_manager=Depends(get_agent_manager)
):
    """
    恢复智能体 / Resume Agent
    """
    try:
        if not agent_manager:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Agent manager not available"
            )
        
        success = await agent_manager.resume_agent(agent_id)
        
        return ApiResponse(
            success=success,
            code=200 if success else 400,
            message="恢复成功" if success else "恢复失败",
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{agent_id}", response_model=ApiResponse)
async def delete_agent(
    agent_id: str,
    agent_manager=Depends(get_agent_manager)
):
    """
    删除智能体 / Delete Agent
    """
    try:
        if not agent_manager:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Agent manager not available"
            )
        
        success = await agent_manager.unregister(agent_id)
        
        return ApiResponse(
            success=success,
            code=200 if success else 404,
            message="删除成功" if success else "智能体不存在",
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


# =============================================================================
# Decision Tracking Endpoints
# =============================================================================


@router.get("/decisions/chains", response_model=ApiResponse)
async def list_decision_chains(
    agent_id: Optional[str] = Query(None, description="智能体ID"),
    state: Optional[str] = Query(None, description="决策状态"),
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    decision_tracker=Depends(get_decision_tracker)
):
    """
    查询决策链 / Query Decision Chains
    """
    try:
        if not decision_tracker:
            return ApiResponse(
                success=True,
                code=200,
                message="获取成功",
                data=PaginatedResponse(
                    items=[],
                    total=0,
                    page=page,
                    page_size=page_size,
                    has_next=False,
                    has_prev=False,
                ).model_dump(),
            )
        
        from src.services.agent_framework.models import DecisionState
        
        chains = await decision_tracker.query_chains(
            agent_id=agent_id,
            start_time=start_time,
            end_time=end_time,
            state=DecisionState(state) if state else None,
        )
        
        # 分页 / Pagination
        total = len(chains)
        start = (page - 1) * page_size
        end = start + page_size
        items = [c.to_dict() for c in chains[start:end]]
        
        return ApiResponse(
            success=True,
            code=200,
            message="获取成功",
            data=PaginatedResponse(
                items=items,
                total=total,
                page=page,
                page_size=page_size,
                has_next=end < total,
                has_prev=page > 1,
            ).model_dump(),
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/decisions/chains/{chain_id}", response_model=ApiResponse)
async def get_decision_chain(
    chain_id: str,
    decision_tracker=Depends(get_decision_tracker)
):
    """
    获取决策链详情 / Get Decision Chain Details
    """
    try:
        if not decision_tracker:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Decision tracker not available"
            )
        
        trace = await decision_tracker.get_chain_trace(chain_id)
        
        if "error" in trace:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Decision chain {chain_id} not found"
            )
        
        return ApiResponse(
            success=True,
            code=200,
            message="获取成功",
            data=trace,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# =============================================================================
# Audit Endpoints
# =============================================================================


@router.get("/audit", response_model=ApiResponse)
async def query_audit_logs(
    agent_id: Optional[str] = Query(None, description="智能体ID"),
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间"),
    outcome: Optional[str] = Query(None, description="决策结果"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    audit_service=Depends(get_audit_service)
):
    """
    查询审计日志 / Query Audit Logs
    """
    try:
        if not audit_service:
            return ApiResponse(
                success=True,
                code=200,
                message="获取成功",
                data=PaginatedResponse(
                    items=[],
                    total=0,
                    page=page,
                    page_size=page_size,
                    has_next=False,
                    has_prev=False,
                ).model_dump(),
            )
        
        from src.services.agent_framework.models import DecisionState
        
        records = await audit_service.query(
            agent_id=agent_id,
            start_time=start_time,
            end_time=end_time,
            outcome=DecisionState(outcome) if outcome else None,
        )
        
        # 分页 / Pagination
        total = len(records)
        start = (page - 1) * page_size
        end = start + page_size
        items = [r.to_dict() for r in records[start:end]]
        
        return ApiResponse(
            success=True,
            code=200,
            message="获取成功",
            data=PaginatedResponse(
                items=items,
                total=total,
                page=page,
                page_size=page_size,
                has_next=end < total,
                has_prev=page > 1,
            ).model_dump(),
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


@router.get("/audit/export", response_model=ApiResponse)
async def export_audit_logs(
    format: str = Query("csv", description="导出格式: csv/json"),
    agent_id: Optional[str] = Query(None),
    start_time: Optional[datetime] = Query(None),
    end_time: Optional[datetime] = Query(None),
    audit_service=Depends(get_audit_service)
):
    """
    导出审计日志 / Export Audit Logs
    """
    from fastapi.responses import Response
    
    try:
        if not audit_service:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Audit service not available"
            )
        
        records = await audit_service.query(
            agent_id=agent_id,
            start_time=start_time,
            end_time=end_time,
        )
        
        data = await audit_service.export(records, format=format)
        
        content_type = "text/csv" if format == "csv" else "application/json"
        filename = f"audit_export.{format}"
        
        return Response(
            content=data,
            media_type=content_type,
            headers={"Content-Disposition": f"attachment; filename={filename}"},
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )


# =============================================================================
# Health & Metrics Endpoints
# =============================================================================


@router.get("/health", response_model=ApiResponse)
async def health_check(
    agent_manager=Depends(get_agent_manager)
):
    """
    健康检查 / Health Check
    """
    from src.services.agent_framework.monitoring.metrics import HealthChecker
    
    checker = HealthChecker(agent_manager=agent_manager)
    health = await checker.check_health()
    
    return ApiResponse(
        success=health["status"] != "unhealthy",
        code=200 if health["status"] != "unhealthy" else 503,
        message=f"Status: {health['status']}",
        data=health,
    )


@router.get("/metrics")
async def get_metrics():
    """
    获取Prometheus指标 / Get Prometheus Metrics
    """
    from fastapi.responses import PlainTextResponse
    from src.services.agent_framework.monitoring.metrics import MetricsCollector
    
    collector = MetricsCollector()
    metrics = collector.get_metrics_prometheus()
    
    return PlainTextResponse(content=metrics, media_type="text/plain")
