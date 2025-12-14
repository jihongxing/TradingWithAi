"""
模型API模式 / Model API Schemas

定义模型管理API的请求和响应模式
Defines request and response schemas for model management API
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict

from src.services.model_service.models import (
    ModelStage,
    QuantizationPrecision,
    DeploymentStatus,
    AsyncJobStatus,
)


# ============================================================================
# Experiment Schemas / 实验模式
# ============================================================================

class CreateRunRequest(BaseModel):
    """
    创建运行请求 / Create Run Request
    """
    tags: Optional[Dict[str, str]] = Field(None, description="标签 / Tags")
    
    model_config = ConfigDict(json_schema_extra={"example": {"tags": {"version": "1.0"}}})


class LogMetricsRequest(BaseModel):
    """
    记录指标请求 / Log Metrics Request
    """
    metrics: Dict[str, float] = Field(..., description="指标字典 / Metrics dictionary")
    step: Optional[int] = Field(None, description="步骤号 / Step number")
    
    model_config = ConfigDict(json_schema_extra={"example": {"metrics": {"loss": 0.5, "accuracy": 0.9}}})


class LogParamsRequest(BaseModel):
    """
    记录参数请求 / Log Params Request
    """
    params: Dict[str, Any] = Field(..., description="参数字典 / Parameters dictionary")
    
    model_config = ConfigDict(json_schema_extra={"example": {"params": {"learning_rate": 0.001}}})


class ExperimentRunResponse(BaseModel):
    """
    实验运行响应 / Experiment Run Response
    """
    run_id: UUID = Field(..., description="运行ID / Run ID")
    experiment_name: str = Field(..., description="实验名称 / Experiment name")
    status: str = Field(..., description="运行状态 / Run status")
    start_time: datetime = Field(..., description="开始时间 / Start time")
    end_time: Optional[datetime] = Field(None, description="结束时间 / End time")
    params: Dict[str, Any] = Field(default_factory=dict, description="参数 / Parameters")
    metrics: Dict[str, float] = Field(default_factory=dict, description="指标 / Metrics")
    tags: Dict[str, str] = Field(default_factory=dict, description="标签 / Tags")


# ============================================================================
# Model Registry Schemas / 模型注册模式
# ============================================================================

class ModelMetadataSchema(BaseModel):
    """
    模型元数据模式 / Model Metadata Schema
    """
    data_version: str = Field(..., description="数据版本(DVC) / Data version")
    code_version: str = Field(..., description="代码版本(Git) / Code version")
    framework: str = Field(default="pytorch", description="模型框架 / Framework")
    input_schema: Optional[Dict[str, Any]] = Field(None, description="输入模式 / Input schema")
    output_schema: Optional[Dict[str, Any]] = Field(None, description="输出模式 / Output schema")
    hyperparameters: Dict[str, Any] = Field(default_factory=dict, description="超参数 / Hyperparameters")
    metrics: Dict[str, float] = Field(default_factory=dict, description="指标 / Metrics")
    tags: Dict[str, str] = Field(default_factory=dict, description="标签 / Tags")
    description: str = Field(default="", description="描述 / Description")
    
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "data_version": "v20231027",
            "code_version": "abc123def",
            "framework": "pytorch"
        }
    })


class RegisterModelRequest(BaseModel):
    """
    注册模型请求 / Register Model Request
    """
    name: str = Field(..., min_length=1, max_length=255, description="模型名称 / Model name")
    artifact_uri: str = Field(..., description="产物URI / Artifact URI")
    metadata: ModelMetadataSchema = Field(..., description="元数据 / Metadata")
    run_id: Optional[UUID] = Field(None, description="关联运行ID / Associated run ID")
    description: str = Field(default="", description="描述 / Description")
    
    model_config = ConfigDict(json_schema_extra={
        "example": {
            "name": "lstm_price_predictor",
            "artifact_uri": "s3://bucket/model",
            "metadata": {"data_version": "v1", "code_version": "abc"}
        }
    })


class TransitionStageRequest(BaseModel):
    """
    转换阶段请求 / Transition Stage Request
    """
    stage: ModelStage = Field(..., description="目标阶段 / Target stage")
    archive_existing: bool = Field(default=True, description="归档现有版本 / Archive existing")
    
    model_config = ConfigDict(json_schema_extra={"example": {"stage": "staging"}})


class RegisteredModelResponse(BaseModel):
    """
    注册模型响应 / Registered Model Response
    """
    id: UUID = Field(..., description="模型ID / Model ID")
    name: str = Field(..., description="模型名称 / Model name")
    description: str = Field(default="", description="描述 / Description")
    latest_version: int = Field(..., description="最新版本 / Latest version")
    created_at: datetime = Field(..., description="创建时间 / Created at")
    updated_at: datetime = Field(..., description="更新时间 / Updated at")
    tags: Dict[str, str] = Field(default_factory=dict, description="标签 / Tags")


class ModelVersionResponse(BaseModel):
    """
    模型版本响应 / Model Version Response
    """
    id: UUID = Field(..., description="版本ID / Version ID")
    model_id: UUID = Field(..., description="模型ID / Model ID")
    model_name: str = Field(..., description="模型名称 / Model name")
    version: int = Field(..., description="版本号 / Version number")
    stage: ModelStage = Field(..., description="阶段 / Stage")
    artifact_uri: str = Field(..., description="产物URI / Artifact URI")
    metadata: ModelMetadataSchema = Field(..., description="元数据 / Metadata")
    created_at: datetime = Field(..., description="创建时间 / Created at")


# ============================================================================
# Inference Schemas / 推理模式
# ============================================================================

class PredictRequest(BaseModel):
    """
    预测请求 / Predict Request
    """
    input_data: Dict[str, Any] = Field(..., description="输入数据 / Input data")
    
    model_config = ConfigDict(json_schema_extra={
        "example": {"input_data": {"feature1": 1.0, "feature2": 2.0}}
    })


class BatchPredictRequest(BaseModel):
    """
    批量预测请求 / Batch Predict Request
    """
    inputs: List[Dict[str, Any]] = Field(..., description="输入数据列表 / Input data list")
    batch_size: int = Field(default=32, ge=1, le=1000, description="批次大小 / Batch size")
    
    model_config = ConfigDict(json_schema_extra={
        "example": {"inputs": [{"x": 1}, {"x": 2}], "batch_size": 32}
    })


class AsyncPredictRequest(BaseModel):
    """
    异步预测请求 / Async Predict Request
    """
    inputs: List[Dict[str, Any]] = Field(..., description="输入数据列表 / Input data list")
    
    model_config = ConfigDict(json_schema_extra={
        "example": {"inputs": [{"x": i} for i in range(10)]}
    })


class PredictionResponse(BaseModel):
    """
    预测响应 / Prediction Response
    """
    prediction_id: UUID = Field(..., description="预测ID / Prediction ID")
    model_version: int = Field(..., description="模型版本 / Model version")
    output: Dict[str, Any] = Field(..., description="预测输出 / Prediction output")
    latency_ms: float = Field(..., description="延迟(毫秒) / Latency in ms")
    cached: bool = Field(default=False, description="是否来自缓存 / From cache")


class BatchPredictionResponse(BaseModel):
    """
    批量预测响应 / Batch Prediction Response
    """
    batch_id: UUID = Field(..., description="批次ID / Batch ID")
    total_count: int = Field(..., description="总数量 / Total count")
    success_count: int = Field(..., description="成功数量 / Success count")
    failed_count: int = Field(..., description="失败数量 / Failed count")
    predictions: List[PredictionResponse] = Field(default_factory=list, description="预测结果 / Predictions")
    errors: List[Dict[str, Any]] = Field(default_factory=list, description="错误列表 / Errors")
    avg_latency_ms: float = Field(..., description="平均延迟 / Avg latency")


class AsyncJobResponse(BaseModel):
    """
    异步任务响应 / Async Job Response
    """
    job_id: UUID = Field(..., description="任务ID / Job ID")
    status: AsyncJobStatus = Field(..., description="任务状态 / Job status")
    total_items: int = Field(..., description="总项目数 / Total items")
    processed_items: int = Field(default=0, description="已处理项目数 / Processed items")
    progress_pct: float = Field(default=0.0, description="进度百分比 / Progress %")
    created_at: datetime = Field(..., description="创建时间 / Created at")


# ============================================================================
# Optimization Schemas / 优化模式
# ============================================================================

class ExportOnnxRequest(BaseModel):
    """
    导出ONNX请求 / Export ONNX Request
    """
    optimization_level: int = Field(default=1, ge=0, le=2, description="优化级别 / Optimization level")
    output_path: Optional[str] = Field(None, description="输出路径 / Output path")


class QuantizeRequest(BaseModel):
    """
    量化请求 / Quantize Request
    """
    precision: QuantizationPrecision = Field(..., description="目标精度 / Target precision")
    accuracy_threshold: float = Field(default=0.01, ge=0, le=1, description="准确率阈值 / Accuracy threshold")
    
    model_config = ConfigDict(json_schema_extra={"example": {"precision": "int8"}})


class BenchmarkRequest(BaseModel):
    """
    基准测试请求 / Benchmark Request
    """
    num_iterations: int = Field(default=1000, ge=10, le=100000, description="迭代次数 / Iterations")
    warmup_iterations: int = Field(default=100, ge=0, le=1000, description="预热迭代 / Warmup iterations")


class QuantizationResultResponse(BaseModel):
    """
    量化结果响应 / Quantization Result Response
    """
    precision: QuantizationPrecision = Field(..., description="量化精度 / Precision")
    original_size_mb: float = Field(..., description="原始大小(MB) / Original size")
    quantized_size_mb: float = Field(..., description="量化后大小(MB) / Quantized size")
    size_reduction_pct: float = Field(..., description="大小减少% / Size reduction %")
    accuracy_degradation_pct: float = Field(..., description="准确率下降% / Accuracy degradation %")
    latency_improvement_pct: float = Field(..., description="延迟改善% / Latency improvement %")
    warning: Optional[str] = Field(None, description="警告信息 / Warning")


class BenchmarkResultResponse(BaseModel):
    """
    基准测试结果响应 / Benchmark Result Response
    """
    latency_p50_ms: float = Field(..., description="P50延迟 / P50 latency")
    latency_p95_ms: float = Field(..., description="P95延迟 / P95 latency")
    latency_p99_ms: float = Field(..., description="P99延迟 / P99 latency")
    throughput_qps: float = Field(..., description="吞吐量(QPS) / Throughput")
    memory_mb: float = Field(..., description="内存使用(MB) / Memory usage")
    sample_count: int = Field(..., description="样本数量 / Sample count")
