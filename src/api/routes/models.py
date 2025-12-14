"""
模型API路由 / Model API Routes

提供模型管理相关的REST API端点
Provides REST API endpoints for model management
"""
import logging
from datetime import datetime
from typing import List, Optional
from uuid import UUID

import numpy as np
from fastapi import APIRouter, HTTPException, Query, Depends

from src.api.schemas.common import ApiResponse, PaginatedResponse
from src.api.schemas.models import (
    CreateRunRequest,
    LogMetricsRequest,
    LogParamsRequest,
    ExperimentRunResponse,
    RegisterModelRequest,
    TransitionStageRequest,
    RegisteredModelResponse,
    ModelVersionResponse,
    ModelMetadataSchema,
    PredictRequest,
    BatchPredictRequest,
    AsyncPredictRequest,
    PredictionResponse,
    BatchPredictionResponse,
    AsyncJobResponse,
    ExportOnnxRequest,
    QuantizeRequest,
    BenchmarkRequest,
    QuantizationResultResponse,
    BenchmarkResultResponse,
)
from src.services.model_service.models import ModelStage, ModelMetadata
from src.services.model_service.service import (
    ExperimentService,
    ModelRegistryService,
    InferenceService,
    OptimizationService,
)
from src.services.model_service.exceptions import (
    ModelNotFoundError,
    ModelValidationError,
    ModelStageTransitionError,
    ModelInferenceError,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["models"])

# 服务实例 / Service instances
_experiment_service = ExperimentService()
_registry_service = ModelRegistryService()
_inference_service = InferenceService(registry_service=_registry_service)
_optimization_service = OptimizationService(registry_service=_registry_service)


def get_experiment_service() -> ExperimentService:
    """获取实验服务 / Get experiment service"""
    return _experiment_service


def get_registry_service() -> ModelRegistryService:
    """获取注册服务 / Get registry service"""
    return _registry_service


def get_inference_service() -> InferenceService:
    """获取推理服务 / Get inference service"""
    return _inference_service


def get_optimization_service() -> OptimizationService:
    """获取优化服务 / Get optimization service"""
    return _optimization_service


# ============================================================================
# Experiment Routes / 实验路由
# ============================================================================

@router.post(
    "/experiments/{experiment_name}/runs",
    response_model=ApiResponse,
    status_code=201,
    summary="创建实验运行 / Create experiment run"
)
async def create_run(
    experiment_name: str,
    request: CreateRunRequest,
    service: ExperimentService = Depends(get_experiment_service)
):
    """
    创建新的实验运行 / Create a new experiment run
    
    Args:
        experiment_name: 实验名称 / Experiment name
        request: 创建请求 / Create request
        
    Returns:
        ApiResponse: 包含运行信息的响应 / Response with run info
    """
    run = await service.create_run(experiment_name, request.tags)
    return ApiResponse(
        success=True,
        code=201,
        message="运行创建成功 / Run created successfully",
        data=ExperimentRunResponse(
            run_id=run.run_id,
            experiment_name=run.experiment_name,
            status=run.status,
            start_time=run.start_time,
            end_time=run.end_time,
            params=run.params,
            metrics=run.metrics,
            tags=run.tags
        ).model_dump()
    )


@router.get(
    "/experiments/{experiment_name}/runs",
    response_model=ApiResponse,
    summary="列出实验运行 / List experiment runs"
)
async def list_runs(
    experiment_name: str,
    max_results: int = Query(default=100, ge=1, le=1000),
    service: ExperimentService = Depends(get_experiment_service)
):
    """
    列出实验的所有运行 / List all runs for an experiment
    
    Args:
        experiment_name: 实验名称 / Experiment name
        max_results: 最大结果数 / Max results
        
    Returns:
        ApiResponse: 包含运行列表的响应 / Response with runs list
    """
    runs = await service.list_runs(experiment_name, max_results=max_results)
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data=[ExperimentRunResponse(
            run_id=r.run_id,
            experiment_name=r.experiment_name,
            status=r.status,
            start_time=r.start_time,
            end_time=r.end_time,
            params=r.params,
            metrics=r.metrics,
            tags=r.tags
        ).model_dump() for r in runs]
    )


@router.post(
    "/runs/{run_id}/metrics",
    response_model=ApiResponse,
    summary="记录指标 / Log metrics"
)
async def log_metrics(
    run_id: UUID,
    request: LogMetricsRequest,
    service: ExperimentService = Depends(get_experiment_service)
):
    """
    记录运行指标 / Log run metrics
    
    Args:
        run_id: 运行ID / Run ID
        request: 指标请求 / Metrics request
        
    Returns:
        ApiResponse: 操作结果 / Operation result
    """
    try:
        await service.log_metrics(run_id, request.metrics, request.step)
        return ApiResponse(
            success=True,
            code=200,
            message="指标记录成功 / Metrics logged successfully",
            data={"run_id": str(run_id), "metrics": request.metrics}
        )
    except ModelNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/runs/{run_id}/params",
    response_model=ApiResponse,
    summary="记录参数 / Log params"
)
async def log_params(
    run_id: UUID,
    request: LogParamsRequest,
    service: ExperimentService = Depends(get_experiment_service)
):
    """
    记录运行参数 / Log run parameters
    
    Args:
        run_id: 运行ID / Run ID
        request: 参数请求 / Params request
        
    Returns:
        ApiResponse: 操作结果 / Operation result
    """
    try:
        await service.log_params(run_id, request.params)
        return ApiResponse(
            success=True,
            code=200,
            message="参数记录成功 / Params logged successfully",
            data={"run_id": str(run_id), "params": request.params}
        )
    except ModelNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ============================================================================
# Model Registry Routes / 模型注册路由
# ============================================================================

@router.post(
    "/models",
    response_model=ApiResponse,
    status_code=201,
    summary="注册模型 / Register model"
)
async def register_model(
    request: RegisterModelRequest,
    service: ModelRegistryService = Depends(get_registry_service)
):
    """
    注册新模型版本 / Register a new model version
    
    Args:
        request: 注册请求 / Register request
        
    Returns:
        ApiResponse: 包含版本信息的响应 / Response with version info
    """
    try:
        metadata = ModelMetadata(
            data_version=request.metadata.data_version,
            code_version=request.metadata.code_version,
            framework=request.metadata.framework,
            input_schema=request.metadata.input_schema or {},
            output_schema=request.metadata.output_schema or {},
            hyperparameters=request.metadata.hyperparameters,
            metrics=request.metadata.metrics,
            tags=request.metadata.tags,
            description=request.metadata.description
        )
        
        version = await service.register_model(
            name=request.name,
            artifact_uri=request.artifact_uri,
            metadata=metadata,
            run_id=request.run_id,
            description=request.description
        )
        
        return ApiResponse(
            success=True,
            code=201,
            message="模型注册成功 / Model registered successfully",
            data=ModelVersionResponse(
                id=version.id,
                model_id=version.model_id,
                model_name=version.model_name,
                version=version.version,
                stage=version.stage,
                artifact_uri=version.artifact_uri,
                metadata=ModelMetadataSchema(
                    data_version=version.metadata.data_version,
                    code_version=version.metadata.code_version,
                    framework=version.metadata.framework
                ),
                created_at=version.created_at
            ).model_dump()
        )
    except ModelValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.get(
    "/models",
    response_model=ApiResponse,
    summary="列出模型 / List models"
)
async def list_models(
    filter_string: Optional[str] = Query(None, description="过滤条件 / Filter string"),
    max_results: int = Query(default=100, ge=1, le=1000),
    service: ModelRegistryService = Depends(get_registry_service)
):
    """
    列出所有注册的模型 / List all registered models
    
    Args:
        filter_string: 过滤条件 / Filter string
        max_results: 最大结果数 / Max results
        
    Returns:
        ApiResponse: 包含模型列表的响应 / Response with models list
    """
    models = await service.list_models(filter_string, max_results)
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data=[RegisteredModelResponse(
            id=m.id,
            name=m.name,
            description=m.description,
            latest_version=m.latest_version,
            created_at=m.created_at,
            updated_at=m.updated_at,
            tags=m.tags
        ).model_dump() for m in models]
    )


@router.get(
    "/models/{name}/versions/{version}",
    response_model=ApiResponse,
    summary="获取模型版本 / Get model version"
)
async def get_model_version(
    name: str,
    version: int,
    service: ModelRegistryService = Depends(get_registry_service)
):
    """
    获取特定模型版本 / Get a specific model version
    
    Args:
        name: 模型名称 / Model name
        version: 版本号 / Version number
        
    Returns:
        ApiResponse: 包含版本信息的响应 / Response with version info
    """
    model_version = await service.get_model_version(name, version)
    if not model_version:
        raise HTTPException(status_code=404, detail=f"Model version {name} v{version} not found")
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data=ModelVersionResponse(
            id=model_version.id,
            model_id=model_version.model_id,
            model_name=model_version.model_name,
            version=model_version.version,
            stage=model_version.stage,
            artifact_uri=model_version.artifact_uri,
            metadata=ModelMetadataSchema(
                data_version=model_version.metadata.data_version,
                code_version=model_version.metadata.code_version,
                framework=model_version.metadata.framework
            ),
            created_at=model_version.created_at
        ).model_dump()
    )


@router.post(
    "/models/{name}/versions/{version}/stage",
    response_model=ApiResponse,
    summary="转换模型阶段 / Transition model stage"
)
async def transition_stage(
    name: str,
    version: int,
    request: TransitionStageRequest,
    service: ModelRegistryService = Depends(get_registry_service)
):
    """
    转换模型版本阶段 / Transition model version stage
    
    有效转换: None → Staging → Production
    Valid transitions: None → Staging → Production
    
    Args:
        name: 模型名称 / Model name
        version: 版本号 / Version number
        request: 转换请求 / Transition request
        
    Returns:
        ApiResponse: 包含更新后版本的响应 / Response with updated version
    """
    try:
        updated = await service.transition_stage(
            name, version, request.stage, request.archive_existing
        )
        return ApiResponse(
            success=True,
            code=200,
            message=f"阶段转换成功 / Stage transitioned to {request.stage.value}",
            data={"name": name, "version": version, "stage": updated.stage.value}
        )
    except ModelNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ModelStageTransitionError as e:
        raise HTTPException(status_code=422, detail=str(e))


# ============================================================================
# Inference Routes / 推理路由
# ============================================================================

@router.post(
    "/models/{model_id}/predict",
    response_model=ApiResponse,
    summary="单次预测 / Single prediction"
)
async def predict(
    model_id: str,
    request: PredictRequest,
    version: int = Query(default=1, ge=1, description="模型版本 / Model version"),
    service: InferenceService = Depends(get_inference_service)
):
    """
    执行单次模型预测 / Execute single model prediction
    
    Args:
        model_id: 模型名称 / Model name
        request: 预测请求 / Predict request
        version: 模型版本 / Model version
        
    Returns:
        ApiResponse: 包含预测结果的响应 / Response with prediction result
    """
    try:
        prediction = await service.predict(model_id, version, request.input_data)
        return ApiResponse(
            success=True,
            code=200,
            message="预测成功 / Prediction successful",
            data=PredictionResponse(
                prediction_id=prediction.prediction_id,
                model_version=prediction.model_version,
                output=prediction.output,
                latency_ms=prediction.latency_ms,
                cached=prediction.cached
            ).model_dump()
        )
    except ModelNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ModelInferenceError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.post(
    "/models/{model_id}/batch-predict",
    response_model=ApiResponse,
    summary="批量预测 / Batch prediction"
)
async def batch_predict(
    model_id: str,
    request: BatchPredictRequest,
    version: int = Query(default=1, ge=1, description="模型版本 / Model version"),
    service: InferenceService = Depends(get_inference_service)
):
    """
    执行批量模型预测 / Execute batch model prediction
    
    Args:
        model_id: 模型名称 / Model name
        request: 批量预测请求 / Batch predict request
        version: 模型版本 / Model version
        
    Returns:
        ApiResponse: 包含批量预测结果的响应 / Response with batch prediction result
    """
    try:
        result = await service.batch_predict(
            model_id, version, request.inputs, request.batch_size
        )
        return ApiResponse(
            success=True,
            code=200,
            message=f"批量预测完成 / Batch prediction completed: {result.success_count}/{result.total_count}",
            data=BatchPredictionResponse(
                batch_id=result.batch_id,
                total_count=result.total_count,
                success_count=result.success_count,
                failed_count=result.failed_count,
                predictions=[PredictionResponse(
                    prediction_id=p.prediction_id,
                    model_version=p.model_version,
                    output=p.output,
                    latency_ms=p.latency_ms,
                    cached=p.cached
                ) for p in result.predictions],
                errors=result.errors,
                avg_latency_ms=result.avg_latency_ms
            ).model_dump()
        )
    except ModelNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ModelInferenceError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.post(
    "/models/{model_id}/async-predict",
    response_model=ApiResponse,
    status_code=202,
    summary="异步批量预测 / Async batch prediction"
)
async def async_predict(
    model_id: str,
    request: AsyncPredictRequest,
    version: int = Query(default=1, ge=1, description="模型版本 / Model version"),
    service: InferenceService = Depends(get_inference_service)
):
    """
    提交异步批量预测任务 / Submit async batch prediction job
    
    Args:
        model_id: 模型名称 / Model name
        request: 异步预测请求 / Async predict request
        version: 模型版本 / Model version
        
    Returns:
        ApiResponse: 包含任务信息的响应 / Response with job info
    """
    try:
        job = await service.submit_async_batch(model_id, version, request.inputs)
        return ApiResponse(
            success=True,
            code=202,
            message="异步任务已提交 / Async job submitted",
            data=AsyncJobResponse(
                job_id=job.job_id,
                status=job.status,
                total_items=job.total_items,
                processed_items=job.processed_items,
                progress_pct=job.progress_pct,
                created_at=job.created_at
            ).model_dump()
        )
    except ModelNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get(
    "/jobs/{job_id}",
    response_model=ApiResponse,
    summary="获取任务状态 / Get job status"
)
async def get_job_status(
    job_id: UUID,
    service: InferenceService = Depends(get_inference_service)
):
    """
    获取异步任务状态 / Get async job status
    
    Args:
        job_id: 任务ID / Job ID
        
    Returns:
        ApiResponse: 包含任务状态的响应 / Response with job status
    """
    job = await service.get_job_status(job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    return ApiResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data=AsyncJobResponse(
            job_id=job.job_id,
            status=job.status,
            total_items=job.total_items,
            processed_items=job.processed_items,
            progress_pct=job.progress_pct,
            created_at=job.created_at
        ).model_dump()
    )


# ============================================================================
# Optimization Routes / 优化路由
# ============================================================================

@router.post(
    "/models/{model_id}/export-onnx",
    response_model=ApiResponse,
    summary="导出ONNX / Export ONNX"
)
async def export_onnx(
    model_id: str,
    request: ExportOnnxRequest,
    version: int = Query(default=1, ge=1, description="模型版本 / Model version"),
    service: OptimizationService = Depends(get_optimization_service)
):
    """
    导出模型为ONNX格式 / Export model to ONNX format
    
    Args:
        model_id: 模型名称 / Model name
        request: 导出请求 / Export request
        version: 模型版本 / Model version
        
    Returns:
        ApiResponse: 包含ONNX路径的响应 / Response with ONNX path
    """
    try:
        onnx_path = await service.export_onnx(
            model_id, version, request.optimization_level, request.output_path
        )
        return ApiResponse(
            success=True,
            code=200,
            message="ONNX导出成功 / ONNX export successful",
            data={"onnx_path": onnx_path}
        )
    except ModelNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/models/{model_id}/quantize",
    response_model=ApiResponse,
    summary="量化模型 / Quantize model"
)
async def quantize(
    model_id: str,
    request: QuantizeRequest,
    version: int = Query(default=1, ge=1, description="模型版本 / Model version"),
    service: OptimizationService = Depends(get_optimization_service)
):
    """
    量化模型 / Quantize model
    
    Args:
        model_id: 模型名称 / Model name
        request: 量化请求 / Quantize request
        version: 模型版本 / Model version
        
    Returns:
        ApiResponse: 包含量化结果的响应 / Response with quantization result
    """
    try:
        result = await service.quantize(
            model_id, version, request.precision, request.accuracy_threshold
        )
        return ApiResponse(
            success=True,
            code=200,
            message="量化成功 / Quantization successful",
            data=QuantizationResultResponse(
                precision=result.precision,
                original_size_mb=result.original_size_mb,
                quantized_size_mb=result.quantized_size_mb,
                size_reduction_pct=result.size_reduction_pct,
                accuracy_degradation_pct=result.accuracy_degradation_pct,
                latency_improvement_pct=result.latency_improvement_pct,
                warning=result.warning
            ).model_dump()
        )
    except ModelNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/models/{model_id}/benchmark",
    response_model=ApiResponse,
    summary="基准测试 / Benchmark"
)
async def benchmark(
    model_id: str,
    request: BenchmarkRequest,
    version: int = Query(default=1, ge=1, description="模型版本 / Model version"),
    service: OptimizationService = Depends(get_optimization_service)
):
    """
    执行模型基准测试 / Execute model benchmark
    
    Args:
        model_id: 模型名称 / Model name
        request: 基准测试请求 / Benchmark request
        version: 模型版本 / Model version
        
    Returns:
        ApiResponse: 包含基准测试结果的响应 / Response with benchmark result
    """
    try:
        # 使用随机数据进行基准测试 / Use random data for benchmark
        sample_data = np.random.randn(100, 10)
        result = await service.benchmark(
            model_id, version, sample_data, 
            request.num_iterations, request.warmup_iterations
        )
        return ApiResponse(
            success=True,
            code=200,
            message="基准测试完成 / Benchmark completed",
            data=BenchmarkResultResponse(
                latency_p50_ms=result.latency_p50_ms,
                latency_p95_ms=result.latency_p95_ms,
                latency_p99_ms=result.latency_p99_ms,
                throughput_qps=result.throughput_qps,
                memory_mb=result.memory_mb,
                sample_count=result.sample_count
            ).model_dump()
        )
    except ModelNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
