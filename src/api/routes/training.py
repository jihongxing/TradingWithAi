"""
训练API路由 / Training API Routes

提供Ray分布式训练相关的REST API端点
Provides REST API endpoints for Ray distributed training operations
"""
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from src.services.training_service import (
    JobStatus,
    SearchAlgorithm,
    JobConfig,
    JobProgress,
    SearchSpace,
    ResourceRequirement,
    Checkpoint,
    ClusterNode,
    PipelineStage,
    TrainingPipeline,
)
from src.adapters.ray import (
    RayClusterManager,
    RayJobManager,
    RayHyperparameterSearch,
    RayCheckpointManager,
    RayTrainingPipeline,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/training", tags=["training"])


# ============================================================================
# Request/Response Schemas / 请求/响应模式
# ============================================================================

class TrainingResponse(BaseModel):
    """
    训练响应 / Training Response
    """
    success: bool = Field(..., description="是否成功 / Success")
    code: int = Field(..., description="状态码 / Status code")
    message: str = Field(..., description="消息 / Message")
    data: Optional[Dict[str, Any]] = Field(None, description="数据 / Data")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: Optional[str] = Field(None, description="请求ID / Request ID")


class PaginatedResponse(BaseModel):
    """
    分页响应 / Paginated Response
    """
    items: List[Dict[str, Any]] = Field(..., description="数据列表 / Data list")
    total: int = Field(..., description="总数 / Total count")
    page: int = Field(..., description="页码 / Page number")
    page_size: int = Field(..., description="每页数量 / Page size")
    has_next: bool = Field(..., description="是否有下一页 / Has next page")
    has_prev: bool = Field(..., description="是否有上一页 / Has previous page")


class JobCreateRequest(BaseModel):
    """
    创建作业请求 / Create Job Request
    """
    name: str = Field(..., description="作业名称 / Job name")
    model_type: str = Field(..., description="模型类型 / Model type")
    training_script: str = Field(..., description="训练脚本路径 / Training script path")
    training_params: Dict[str, Any] = Field(default_factory=dict, description="训练参数 / Training params")
    cpu: float = Field(default=1.0, gt=0, description="CPU核心数 / CPU cores")
    gpu: float = Field(default=0.0, ge=0, description="GPU数量 / GPU count")
    memory_gb: float = Field(default=4.0, gt=0, description="内存(GB) / Memory in GB")
    num_workers: int = Field(default=1, ge=1, description="工作节点数 / Number of workers")
    search_space: Optional[Dict[str, Any]] = Field(None, description="搜索空间 / Search space")
    search_algorithm: str = Field(default="random", description="搜索算法 / Search algorithm")
    num_trials: int = Field(default=10, ge=1, description="试验次数 / Number of trials")
    checkpoint_dir: str = Field(default="", description="检查点目录 / Checkpoint directory")
    checkpoint_interval: int = Field(default=10, ge=1, description="检查点间隔 / Checkpoint interval")
    max_checkpoints: int = Field(default=5, ge=1, description="最大检查点数 / Max checkpoints")
    mlflow_experiment: str = Field(default="", description="MLflow实验名称 / MLflow experiment")


class SearchCreateRequest(BaseModel):
    """
    创建搜索请求 / Create Search Request
    """
    search_space: Dict[str, Any] = Field(..., description="搜索空间 / Search space")
    algorithm: str = Field(default="random", description="搜索算法 / Search algorithm")
    num_trials: int = Field(default=10, ge=1, description="试验次数 / Number of trials")
    optimization_metric: str = Field(..., description="优化指标 / Optimization metric")
    optimization_mode: str = Field(default="max", description="优化模式(max/min) / Optimization mode")


class PipelineCreateRequest(BaseModel):
    """
    创建管道请求 / Create Pipeline Request
    """
    name: str = Field(..., description="管道名称 / Pipeline name")
    stages: List[Dict[str, Any]] = Field(..., description="阶段列表 / Stage list")


class RestoreCheckpointRequest(BaseModel):
    """
    恢复检查点请求 / Restore Checkpoint Request
    """
    checkpoint_id: str = Field(..., description="检查点ID / Checkpoint ID")


# ============================================================================
# Dependencies / 依赖注入
# ============================================================================

def get_cluster_manager() -> RayClusterManager:
    """获取集群管理器实例 / Get cluster manager instance"""
    return RayClusterManager()


def get_job_manager() -> RayJobManager:
    """获取作业管理器实例 / Get job manager instance"""
    return RayJobManager()


def get_search_service() -> RayHyperparameterSearch:
    """获取超参数搜索服务实例 / Get hyperparameter search service instance"""
    return RayHyperparameterSearch()


def get_checkpoint_manager() -> RayCheckpointManager:
    """获取检查点管理器实例 / Get checkpoint manager instance"""
    return RayCheckpointManager()


def get_pipeline_service() -> RayTrainingPipeline:
    """获取管道服务实例 / Get pipeline service instance"""
    return RayTrainingPipeline()


# ============================================================================
# Job Management Routes / 作业管理路由
# ============================================================================

@router.post("/jobs", response_model=TrainingResponse, status_code=status.HTTP_202_ACCEPTED)
async def submit_job(
    request: JobCreateRequest,
    service: RayJobManager = Depends(get_job_manager)
) -> TrainingResponse:
    """
    提交训练作业 / Submit training job
    
    创建并提交分布式训练作业
    Create and submit distributed training job
    """
    try:
        config = JobConfig(
            name=request.name,
            model_type=request.model_type,
            training_script=request.training_script,
            training_params=request.training_params,
            resources=ResourceRequirement(
                cpu=request.cpu,
                gpu=request.gpu,
                memory_gb=request.memory_gb,
            ),
            num_workers=request.num_workers,
            search_space=SearchSpace(parameters=request.search_space) if request.search_space else None,
            search_algorithm=SearchAlgorithm(request.search_algorithm),
            num_trials=request.num_trials,
            checkpoint_dir=request.checkpoint_dir,
            checkpoint_interval=request.checkpoint_interval,
            max_checkpoints=request.max_checkpoints,
            mlflow_experiment=request.mlflow_experiment,
        )
        
        job_id = await service.submit(config)
        
        return TrainingResponse(
            success=True,
            code=202,
            message="训练作业已提交 / Training job submitted",
            data={"job_id": job_id}
        )
        
    except Exception as e:
        logger.error(f"Failed to submit job: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/jobs/{job_id}", response_model=TrainingResponse)
async def get_job_status(
    job_id: str,
    service: RayJobManager = Depends(get_job_manager)
) -> TrainingResponse:
    """
    获取作业状态 / Get job status
    
    获取训练作业的当前状态和进度
    Get current status and progress of training job
    """
    try:
        progress = await service.get_status(job_id)
        
        return TrainingResponse(
            success=True,
            code=200,
            message="获取成功 / Success",
            data=progress.to_dict()
        )
        
    except Exception as e:
        logger.error(f"Failed to get job status: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.delete("/jobs/{job_id}", response_model=TrainingResponse)
async def cancel_job(
    job_id: str,
    service: RayJobManager = Depends(get_job_manager)
) -> TrainingResponse:
    """
    取消作业 / Cancel job
    
    取消正在运行或等待的训练作业
    Cancel running or pending training job
    """
    try:
        success = await service.cancel(job_id)
        
        return TrainingResponse(
            success=success,
            code=200,
            message="作业已取消 / Job cancelled" if success else "取消失败 / Cancel failed",
            data={"job_id": job_id, "cancelled": success}
        )
        
    except Exception as e:
        logger.error(f"Failed to cancel job: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/jobs", response_model=PaginatedResponse)
async def list_jobs(
    status_filter: Optional[str] = Query(None, alias="status", description="状态过滤 / Status filter"),
    user: Optional[str] = Query(None, description="用户过滤 / User filter"),
    page: int = Query(1, ge=1, description="页码 / Page number"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量 / Page size"),
    service: RayJobManager = Depends(get_job_manager)
) -> PaginatedResponse:
    """
    列出作业 / List jobs
    
    获取训练作业列表，支持分页和过滤
    Get training job list with pagination and filtering
    """
    job_status = JobStatus(status_filter) if status_filter else None
    jobs = await service.list_jobs(status=job_status, user=user, page=page, page_size=page_size)
    
    items = [job.to_dict() for job in jobs]
    total = len(items)  # 简化实现 / Simplified implementation
    
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        has_next=len(items) == page_size,
        has_prev=page > 1
    )


@router.get("/jobs/{job_id}/logs", response_model=TrainingResponse)
async def get_job_logs(
    job_id: str,
    lines: int = Query(100, ge=1, le=1000, description="日志行数 / Number of log lines"),
    service: RayJobManager = Depends(get_job_manager)
) -> TrainingResponse:
    """
    获取作业日志 / Get job logs
    
    获取训练作业的执行日志
    Get execution logs of training job
    """
    try:
        logs = await service.get_logs(job_id, lines)
        
        return TrainingResponse(
            success=True,
            code=200,
            message="获取成功 / Success",
            data={"job_id": job_id, "logs": logs}
        )
        
    except Exception as e:
        logger.error(f"Failed to get job logs: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )



# ============================================================================
# Hyperparameter Search Routes / 超参数搜索路由
# ============================================================================

@router.post("/search", response_model=TrainingResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_search(
    request: SearchCreateRequest,
    service: RayHyperparameterSearch = Depends(get_search_service)
) -> TrainingResponse:
    """
    创建超参数搜索 / Create hyperparameter search
    
    启动超参数搜索任务
    Start hyperparameter search task
    """
    try:
        search_space = SearchSpace(parameters=request.search_space)
        algorithm = SearchAlgorithm(request.algorithm)
        
        search_id = await service.create_search(
            search_space=search_space,
            algorithm=algorithm,
            num_trials=request.num_trials,
            optimization_metric=request.optimization_metric,
            optimization_mode=request.optimization_mode,
        )
        
        return TrainingResponse(
            success=True,
            code=202,
            message="超参数搜索已创建 / Hyperparameter search created",
            data={"search_id": search_id}
        )
        
    except Exception as e:
        logger.error(f"Failed to create search: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/search/{search_id}/best", response_model=TrainingResponse)
async def get_best_config(
    search_id: str,
    service: RayHyperparameterSearch = Depends(get_search_service)
) -> TrainingResponse:
    """
    获取最优配置 / Get best configuration
    
    获取超参数搜索的最优配置
    Get best configuration from hyperparameter search
    """
    try:
        best_config = await service.get_best_config(search_id)
        
        return TrainingResponse(
            success=True,
            code=200,
            message="获取成功 / Success",
            data=best_config
        )
        
    except Exception as e:
        logger.error(f"Failed to get best config: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get("/search/{search_id}/trials", response_model=PaginatedResponse)
async def list_trials(
    search_id: str,
    page: int = Query(1, ge=1, description="页码 / Page number"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量 / Page size"),
    service: RayHyperparameterSearch = Depends(get_search_service)
) -> PaginatedResponse:
    """
    列出试验 / List trials
    
    获取超参数搜索的所有试验
    Get all trials from hyperparameter search
    """
    trials = await service.list_trials(search_id)
    
    # 分页 / Pagination
    start = (page - 1) * page_size
    end = start + page_size
    paged_trials = trials[start:end]
    
    items = [trial.to_dict() for trial in paged_trials]
    
    return PaginatedResponse(
        items=items,
        total=len(trials),
        page=page,
        page_size=page_size,
        has_next=end < len(trials),
        has_prev=page > 1
    )


# ============================================================================
# Checkpoint Routes / 检查点路由
# ============================================================================

@router.get("/jobs/{job_id}/checkpoints", response_model=TrainingResponse)
async def list_checkpoints(
    job_id: str,
    trial_id: Optional[str] = Query(None, description="试验ID过滤 / Trial ID filter"),
    service: RayCheckpointManager = Depends(get_checkpoint_manager)
) -> TrainingResponse:
    """
    列出检查点 / List checkpoints
    
    获取作业的所有检查点
    Get all checkpoints for a job
    """
    checkpoints = await service.list_checkpoints(job_id, trial_id)
    
    return TrainingResponse(
        success=True,
        code=200,
        message="获取成功 / Success",
        data={
            "job_id": job_id,
            "checkpoints": [cp.to_dict() for cp in checkpoints]
        }
    )


@router.post("/jobs/{job_id}/restore", response_model=TrainingResponse)
async def restore_checkpoint(
    job_id: str,
    request: RestoreCheckpointRequest,
    service: RayCheckpointManager = Depends(get_checkpoint_manager)
) -> TrainingResponse:
    """
    恢复检查点 / Restore checkpoint
    
    从检查点恢复训练状态
    Restore training state from checkpoint
    """
    try:
        restored_data = await service.restore(request.checkpoint_id)
        
        return TrainingResponse(
            success=True,
            code=200,
            message="检查点已恢复 / Checkpoint restored",
            data={
                "checkpoint_id": request.checkpoint_id,
                "epoch": restored_data.get("epoch"),
                "metrics": restored_data.get("metrics"),
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to restore checkpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


# ============================================================================
# Cluster Routes / 集群路由
# ============================================================================

@router.get("/cluster/nodes", response_model=TrainingResponse)
async def get_cluster_nodes(
    service: RayClusterManager = Depends(get_cluster_manager)
) -> TrainingResponse:
    """
    获取集群节点 / Get cluster nodes
    
    获取Ray集群的所有节点信息
    Get all node information from Ray cluster
    """
    nodes = await service.get_nodes()
    
    return TrainingResponse(
        success=True,
        code=200,
        message="获取成功 / Success",
        data={
            "nodes": [node.to_dict() for node in nodes],
            "total_nodes": len(nodes)
        }
    )


@router.get("/cluster/resources", response_model=TrainingResponse)
async def get_cluster_resources(
    service: RayClusterManager = Depends(get_cluster_manager)
) -> TrainingResponse:
    """
    获取集群资源 / Get cluster resources
    
    获取Ray集群的可用资源
    Get available resources from Ray cluster
    """
    resources = await service.get_available_resources()
    
    return TrainingResponse(
        success=True,
        code=200,
        message="获取成功 / Success",
        data=resources
    )


# ============================================================================
# Pipeline Routes / 管道路由
# ============================================================================

@router.post("/pipelines", response_model=TrainingResponse, status_code=status.HTTP_201_CREATED)
async def create_pipeline(
    request: PipelineCreateRequest,
    service: RayTrainingPipeline = Depends(get_pipeline_service)
) -> TrainingResponse:
    """
    创建管道 / Create pipeline
    
    创建训练管道
    Create training pipeline
    """
    try:
        stages = [
            PipelineStage(
                stage_id=s.get("stage_id", str(i)),
                name=s["name"],
                stage_type=s["stage_type"],
                config=s.get("config", {}),
                retry_count=s.get("retry_count", 0),
                skip_on_failure=s.get("skip_on_failure", False),
            )
            for i, s in enumerate(request.stages)
        ]
        
        pipeline_id = await service.create_pipeline(request.name, stages)
        
        return TrainingResponse(
            success=True,
            code=201,
            message="管道已创建 / Pipeline created",
            data={"pipeline_id": pipeline_id}
        )
        
    except Exception as e:
        logger.error(f"Failed to create pipeline: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/pipelines/{pipeline_id}/execute", response_model=TrainingResponse, status_code=status.HTTP_202_ACCEPTED)
async def execute_pipeline(
    pipeline_id: str,
    service: RayTrainingPipeline = Depends(get_pipeline_service)
) -> TrainingResponse:
    """
    执行管道 / Execute pipeline
    
    执行训练管道
    Execute training pipeline
    """
    try:
        success = await service.execute_pipeline(pipeline_id)
        
        return TrainingResponse(
            success=success,
            code=202,
            message="管道执行已启动 / Pipeline execution started" if success else "执行失败 / Execution failed",
            data={"pipeline_id": pipeline_id, "started": success}
        )
        
    except Exception as e:
        logger.error(f"Failed to execute pipeline: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/pipelines/{pipeline_id}", response_model=TrainingResponse)
async def get_pipeline_status(
    pipeline_id: str,
    service: RayTrainingPipeline = Depends(get_pipeline_service)
) -> TrainingResponse:
    """
    获取管道状态 / Get pipeline status
    
    获取训练管道的当前状态
    Get current status of training pipeline
    """
    try:
        pipeline = await service.get_pipeline_status(pipeline_id)
        
        return TrainingResponse(
            success=True,
            code=200,
            message="获取成功 / Success",
            data=pipeline.to_dict()
        )
        
    except Exception as e:
        logger.error(f"Failed to get pipeline status: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get("/pipelines/{pipeline_id}/report", response_model=TrainingResponse)
async def get_pipeline_report(
    pipeline_id: str,
    service: RayTrainingPipeline = Depends(get_pipeline_service)
) -> TrainingResponse:
    """
    获取管道报告 / Get pipeline report
    
    获取训练管道的执行报告
    Get execution report of training pipeline
    """
    try:
        report = await service.get_pipeline_report(pipeline_id)
        
        return TrainingResponse(
            success=True,
            code=200,
            message="获取成功 / Success",
            data=report
        )
        
    except Exception as e:
        logger.error(f"Failed to get pipeline report: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


# ============================================================================
# Health Routes / 健康检查路由
# ============================================================================

@router.get("/health", response_model=TrainingResponse)
async def health_check(
    service: RayClusterManager = Depends(get_cluster_manager)
) -> TrainingResponse:
    """
    健康检查 / Health check
    
    检查训练服务的健康状态
    Check health status of training service
    """
    health = await service.health_check()
    
    return TrainingResponse(
        success=health.get("is_healthy", False),
        code=200 if health.get("is_healthy", False) else 503,
        message="服务健康 / Service healthy" if health.get("is_healthy", False) else "服务不健康 / Service unhealthy",
        data=health
    )


@router.get("/health/cluster", response_model=TrainingResponse)
async def cluster_health_check(
    service: RayClusterManager = Depends(get_cluster_manager)
) -> TrainingResponse:
    """
    集群健康检查 / Cluster health check
    
    检查Ray集群的健康状态
    Check health status of Ray cluster
    """
    health = await service.health_check()
    metrics = await service.get_metrics()
    
    return TrainingResponse(
        success=health.get("is_healthy", False),
        code=200 if health.get("is_healthy", False) else 503,
        message="集群健康 / Cluster healthy" if health.get("is_healthy", False) else "集群不健康 / Cluster unhealthy",
        data={
            **health,
            "metrics": metrics
        }
    )


@router.get("/metrics", response_model=TrainingResponse)
async def get_metrics(
    service: RayClusterManager = Depends(get_cluster_manager)
) -> TrainingResponse:
    """
    获取Prometheus指标 / Get Prometheus metrics
    
    获取训练服务的监控指标
    Get monitoring metrics of training service
    """
    metrics = await service.get_metrics()
    
    return TrainingResponse(
        success=True,
        code=200,
        message="获取成功 / Success",
        data=metrics
    )
