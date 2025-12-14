"""
模型服务数据模型 / Model Service Data Models

定义模型管理相关的数据结构
Defines data structures for model management
"""
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional, Union
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, ConfigDict


class ModelStage(str, Enum):
    """
    模型阶段枚举 / Model Stage Enum
    
    定义模型生命周期阶段
    Defines model lifecycle stages
    """
    NONE = "none"           # 未分配阶段 / No stage assigned
    STAGING = "staging"     # 预发布阶段 / Staging environment
    PRODUCTION = "production"  # 生产阶段 / Production environment
    ARCHIVED = "archived"   # 已归档 / Archived


class QuantizationPrecision(str, Enum):
    """
    量化精度枚举 / Quantization Precision Enum
    
    定义模型量化精度选项
    Defines model quantization precision options
    """
    FP32 = "fp32"   # 32位浮点 / 32-bit floating point
    FP16 = "fp16"   # 16位浮点 / 16-bit floating point
    INT8 = "int8"   # 8位整数 / 8-bit integer
    INT4 = "int4"   # 4位整数 / 4-bit integer


class DeploymentStatus(str, Enum):
    """
    部署状态枚举 / Deployment Status Enum
    
    定义模型部署状态
    Defines model deployment status
    """
    PENDING = "pending"       # 等待部署 / Pending deployment
    DEPLOYING = "deploying"   # 部署中 / Deploying
    RUNNING = "running"       # 运行中 / Running
    STOPPED = "stopped"       # 已停止 / Stopped
    FAILED = "failed"         # 部署失败 / Deployment failed


class AsyncJobStatus(str, Enum):
    """
    异步任务状态枚举 / Async Job Status Enum
    
    定义异步批量预测任务状态
    Defines async batch prediction job status
    """
    PENDING = "pending"       # 等待处理 / Pending
    RUNNING = "running"       # 处理中 / Running
    COMPLETED = "completed"   # 已完成 / Completed
    FAILED = "failed"         # 失败 / Failed
    CANCELLED = "cancelled"   # 已取消 / Cancelled


class ModelMetadata(BaseModel):
    """
    模型元数据 / Model Metadata
    
    存储模型的元信息，包括版本绑定
    Stores model metadata including version bindings
    
    Attributes:
        data_version: 数据版本(DVC) / Data version (DVC)
        code_version: 代码版本(Git commit) / Code version (Git commit)
        model_version: 模型版本(MLflow) / Model version (MLflow)
        framework: 模型框架 / Model framework
        input_schema: 输入数据模式 / Input data schema
        output_schema: 输出数据模式 / Output data schema
        hyperparameters: 超参数 / Hyperparameters
        metrics: 模型指标 / Model metrics
        tags: 标签 / Tags
        description: 描述 / Description
    """
    data_version: str = Field(..., description="数据版本(DVC) / Data version (DVC)")
    code_version: str = Field(..., description="代码版本(Git commit) / Code version (Git commit)")
    model_version: Optional[str] = Field(None, description="模型版本(MLflow) / Model version (MLflow)")
    framework: str = Field(default="pytorch", description="模型框架 / Model framework")
    input_schema: Dict[str, Any] = Field(default_factory=dict, description="输入数据模式 / Input schema")
    output_schema: Dict[str, Any] = Field(default_factory=dict, description="输出数据模式 / Output schema")
    hyperparameters: Dict[str, Any] = Field(default_factory=dict, description="超参数 / Hyperparameters")
    metrics: Dict[str, float] = Field(default_factory=dict, description="模型指标 / Model metrics")
    tags: Dict[str, str] = Field(default_factory=dict, description="标签 / Tags")
    description: str = Field(default="", description="描述 / Description")
    extra: Dict[str, Any] = Field(default_factory=dict, description="额外信息 / Extra info")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "data_version": "v20231027",
                "code_version": "abc123def",
                "framework": "pytorch",
                "hyperparameters": {"learning_rate": 0.001, "epochs": 100}
            }
        }
    )


class ExperimentRun(BaseModel):
    """
    实验运行记录 / Experiment Run Record
    
    记录单次实验运行的信息
    Records information for a single experiment run
    
    Attributes:
        run_id: 运行ID / Run ID
        experiment_name: 实验名称 / Experiment name
        status: 运行状态 / Run status
        start_time: 开始时间 / Start time
        end_time: 结束时间 / End time
        params: 参数 / Parameters
        metrics: 指标 / Metrics
        artifacts: 产物路径 / Artifact paths
        tags: 标签 / Tags
    """
    run_id: UUID = Field(default_factory=uuid4, description="运行ID / Run ID")
    experiment_name: str = Field(..., description="实验名称 / Experiment name")
    experiment_id: Optional[str] = Field(None, description="实验ID / Experiment ID")
    status: str = Field(default="running", description="运行状态 / Run status")
    start_time: datetime = Field(default_factory=datetime.utcnow, description="开始时间 / Start time")
    end_time: Optional[datetime] = Field(None, description="结束时间 / End time")
    params: Dict[str, Any] = Field(default_factory=dict, description="参数 / Parameters")
    metrics: Dict[str, float] = Field(default_factory=dict, description="指标 / Metrics")
    artifacts: List[str] = Field(default_factory=list, description="产物路径 / Artifact paths")
    tags: Dict[str, str] = Field(default_factory=dict, description="标签 / Tags")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "experiment_name": "lstm_price_prediction",
                "status": "completed",
                "params": {"learning_rate": 0.001},
                "metrics": {"mse": 0.05, "mae": 0.15}
            }
        }
    )


class RegisteredModel(BaseModel):
    """
    注册模型 / Registered Model
    
    模型注册表中的模型记录
    Model record in the model registry
    
    Attributes:
        id: 模型ID / Model ID
        name: 模型名称 / Model name
        description: 描述 / Description
        latest_version: 最新版本号 / Latest version number
        created_at: 创建时间 / Created at
        updated_at: 更新时间 / Updated at
        created_by: 创建者 / Created by
        tags: 标签 / Tags
    """
    id: UUID = Field(default_factory=uuid4, description="模型ID / Model ID")
    name: str = Field(..., min_length=1, max_length=255, description="模型名称 / Model name")
    description: str = Field(default="", description="描述 / Description")
    latest_version: int = Field(default=0, ge=0, description="最新版本号 / Latest version")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间 / Updated at")
    created_by: Optional[UUID] = Field(None, description="创建者ID / Created by ID")
    tags: Dict[str, str] = Field(default_factory=dict, description="标签 / Tags")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "lstm_price_predictor",
                "description": "LSTM model for stock price prediction",
                "latest_version": 3
            }
        }
    )


class ModelVersion(BaseModel):
    """
    模型版本 / Model Version
    
    模型的特定版本记录
    A specific version record of a model
    
    Attributes:
        id: 版本ID / Version ID
        model_id: 所属模型ID / Parent model ID
        version: 版本号 / Version number
        stage: 当前阶段 / Current stage
        artifact_uri: 产物存储路径 / Artifact storage URI
        metadata: 元数据 / Metadata
        created_at: 创建时间 / Created at
        updated_at: 更新时间 / Updated at
    """
    id: UUID = Field(default_factory=uuid4, description="版本ID / Version ID")
    model_id: UUID = Field(..., description="所属模型ID / Parent model ID")
    model_name: str = Field(..., description="模型名称 / Model name")
    version: int = Field(..., ge=1, description="版本号 / Version number")
    stage: ModelStage = Field(default=ModelStage.NONE, description="当前阶段 / Current stage")
    artifact_uri: str = Field(default="", description="产物存储路径 / Artifact storage URI")
    run_id: Optional[UUID] = Field(None, description="关联的实验运行ID / Associated run ID")
    metadata: ModelMetadata = Field(..., description="元数据 / Metadata")
    source_version_id: Optional[UUID] = Field(None, description="源版本ID(优化后模型) / Source version ID")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间 / Updated at")
    created_by: Optional[UUID] = Field(None, description="创建者ID / Created by ID")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "model_name": "lstm_price_predictor",
                "version": 1,
                "stage": "staging",
                "artifact_uri": "mlflow-artifacts:/0/abc123/artifacts/model"
            }
        }
    )


class ModelPrediction(BaseModel):
    """
    模型预测结果 / Model Prediction Result
    
    单次预测的结果
    Result of a single prediction
    
    Attributes:
        prediction_id: 预测ID / Prediction ID
        model_id: 模型ID / Model ID
        model_version: 模型版本 / Model version
        input_data: 输入数据 / Input data
        output: 预测输出 / Prediction output
        latency_ms: 延迟(毫秒) / Latency in milliseconds
        timestamp: 预测时间 / Prediction timestamp
        cached: 是否来自缓存 / Whether from cache
    """
    prediction_id: UUID = Field(default_factory=uuid4, description="预测ID / Prediction ID")
    model_id: UUID = Field(..., description="模型ID / Model ID")
    model_version: int = Field(..., ge=1, description="模型版本 / Model version")
    input_hash: str = Field(default="", description="输入数据哈希 / Input data hash")
    output: Dict[str, Any] = Field(default_factory=dict, description="预测输出 / Prediction output")
    latency_ms: float = Field(..., ge=0, description="延迟(毫秒) / Latency in ms")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="预测时间 / Timestamp")
    cached: bool = Field(default=False, description="是否来自缓存 / From cache")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "model_version": 1,
                "output": {"prediction": 0.85, "confidence": 0.92},
                "latency_ms": 15.5,
                "cached": False
            }
        }
    )


class BatchPredictionResult(BaseModel):
    """
    批量预测结果 / Batch Prediction Result
    
    批量预测的结果，包含成功和失败的预测
    Result of batch prediction, including successful and failed predictions
    
    Attributes:
        batch_id: 批次ID / Batch ID
        model_id: 模型ID / Model ID
        model_version: 模型版本 / Model version
        total_count: 总数量 / Total count
        success_count: 成功数量 / Success count
        failed_count: 失败数量 / Failed count
        predictions: 成功的预测结果 / Successful predictions
        errors: 失败的错误信息 / Failed error messages
        total_latency_ms: 总延迟 / Total latency
        avg_latency_ms: 平均延迟 / Average latency
    """
    batch_id: UUID = Field(default_factory=uuid4, description="批次ID / Batch ID")
    model_id: UUID = Field(..., description="模型ID / Model ID")
    model_version: int = Field(..., ge=1, description="模型版本 / Model version")
    total_count: int = Field(..., ge=0, description="总数量 / Total count")
    success_count: int = Field(default=0, ge=0, description="成功数量 / Success count")
    failed_count: int = Field(default=0, ge=0, description="失败数量 / Failed count")
    predictions: List[ModelPrediction] = Field(default_factory=list, description="成功的预测 / Successful predictions")
    errors: List[Dict[str, Any]] = Field(default_factory=list, description="失败的错误 / Failed errors")
    total_latency_ms: float = Field(default=0.0, ge=0, description="总延迟(毫秒) / Total latency")
    avg_latency_ms: float = Field(default=0.0, ge=0, description="平均延迟(毫秒) / Avg latency")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="批次时间 / Batch timestamp")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total_count": 100,
                "success_count": 98,
                "failed_count": 2,
                "avg_latency_ms": 12.5
            }
        }
    )


class BenchmarkResult(BaseModel):
    """
    基准测试结果 / Benchmark Result
    
    模型性能基准测试结果
    Model performance benchmark result
    
    Attributes:
        benchmark_id: 基准测试ID / Benchmark ID
        model_id: 模型ID / Model ID
        model_version: 模型版本 / Model version
        latency_p50_ms: P50延迟 / P50 latency
        latency_p95_ms: P95延迟 / P95 latency
        latency_p99_ms: P99延迟 / P99 latency
        throughput_qps: 吞吐量(QPS) / Throughput in QPS
        memory_mb: 内存使用(MB) / Memory usage in MB
        sample_count: 样本数量 / Sample count
    """
    benchmark_id: UUID = Field(default_factory=uuid4, description="基准测试ID / Benchmark ID")
    model_id: UUID = Field(..., description="模型ID / Model ID")
    model_version: int = Field(..., ge=1, description="模型版本 / Model version")
    latency_p50_ms: float = Field(..., ge=0, description="P50延迟(毫秒) / P50 latency")
    latency_p95_ms: float = Field(..., ge=0, description="P95延迟(毫秒) / P95 latency")
    latency_p99_ms: float = Field(..., ge=0, description="P99延迟(毫秒) / P99 latency")
    throughput_qps: float = Field(..., ge=0, description="吞吐量(QPS) / Throughput")
    memory_mb: float = Field(default=0.0, ge=0, description="内存使用(MB) / Memory usage")
    sample_count: int = Field(..., ge=1, description="样本数量 / Sample count")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="测试时间 / Test timestamp")
    config: Dict[str, Any] = Field(default_factory=dict, description="测试配置 / Test config")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "latency_p50_ms": 10.5,
                "latency_p95_ms": 25.0,
                "latency_p99_ms": 45.0,
                "throughput_qps": 1000.0,
                "sample_count": 10000
            }
        }
    )


class QuantizationResult(BaseModel):
    """
    量化结果 / Quantization Result
    
    模型量化操作的结果
    Result of model quantization operation
    
    Attributes:
        quantization_id: 量化ID / Quantization ID
        source_model_id: 源模型ID / Source model ID
        source_version: 源版本 / Source version
        target_version: 目标版本 / Target version
        precision: 量化精度 / Quantization precision
        original_size_mb: 原始大小(MB) / Original size
        quantized_size_mb: 量化后大小(MB) / Quantized size
        size_reduction_pct: 大小减少百分比 / Size reduction percentage
        accuracy_before: 量化前准确率 / Accuracy before
        accuracy_after: 量化后准确率 / Accuracy after
        accuracy_degradation_pct: 准确率下降百分比 / Accuracy degradation
        latency_improvement_pct: 延迟改善百分比 / Latency improvement
    """
    quantization_id: UUID = Field(default_factory=uuid4, description="量化ID / Quantization ID")
    source_model_id: UUID = Field(..., description="源模型ID / Source model ID")
    source_version: int = Field(..., ge=1, description="源版本 / Source version")
    target_version: Optional[int] = Field(None, ge=1, description="目标版本 / Target version")
    precision: QuantizationPrecision = Field(..., description="量化精度 / Precision")
    original_size_mb: float = Field(..., ge=0, description="原始大小(MB) / Original size")
    quantized_size_mb: float = Field(..., ge=0, description="量化后大小(MB) / Quantized size")
    size_reduction_pct: float = Field(default=0.0, description="大小减少% / Size reduction %")
    accuracy_before: float = Field(default=0.0, ge=0, le=1, description="量化前准确率 / Accuracy before")
    accuracy_after: float = Field(default=0.0, ge=0, le=1, description="量化后准确率 / Accuracy after")
    accuracy_degradation_pct: float = Field(default=0.0, description="准确率下降% / Accuracy degradation %")
    latency_improvement_pct: float = Field(default=0.0, description="延迟改善% / Latency improvement %")
    warning: Optional[str] = Field(None, description="警告信息 / Warning message")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="量化时间 / Quantization time")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "precision": "int8",
                "original_size_mb": 100.0,
                "quantized_size_mb": 25.0,
                "size_reduction_pct": 75.0,
                "accuracy_degradation_pct": 0.5
            }
        }
    )


class ModelDeployment(BaseModel):
    """
    模型部署 / Model Deployment
    
    模型部署记录
    Model deployment record
    
    Attributes:
        id: 部署ID / Deployment ID
        model_id: 模型ID / Model ID
        model_version: 模型版本 / Model version
        endpoint_url: 端点URL / Endpoint URL
        status: 部署状态 / Deployment status
        replicas: 副本数 / Number of replicas
        resources: 资源配置 / Resource configuration
        created_at: 创建时间 / Created at
        started_at: 启动时间 / Started at
    """
    id: UUID = Field(default_factory=uuid4, description="部署ID / Deployment ID")
    model_id: UUID = Field(..., description="模型ID / Model ID")
    model_name: str = Field(..., description="模型名称 / Model name")
    model_version: int = Field(..., ge=1, description="模型版本 / Model version")
    endpoint_url: str = Field(..., description="端点URL / Endpoint URL")
    status: DeploymentStatus = Field(default=DeploymentStatus.PENDING, description="部署状态 / Status")
    replicas: int = Field(default=1, ge=1, description="副本数 / Replicas")
    resources: Dict[str, Any] = Field(default_factory=dict, description="资源配置 / Resources")
    environment: str = Field(default="research", description="环境(research/trading) / Environment")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    started_at: Optional[datetime] = Field(None, description="启动时间 / Started at")
    startup_time_ms: Optional[float] = Field(None, description="启动耗时(毫秒) / Startup time")
    model_load_time_ms: Optional[float] = Field(None, description="模型加载耗时(毫秒) / Model load time")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "model_name": "lstm_price_predictor",
                "model_version": 1,
                "endpoint_url": "/api/v1/models/lstm_price_predictor/predict",
                "status": "running"
            }
        }
    )


class AsyncJob(BaseModel):
    """
    异步任务 / Async Job
    
    异步批量预测任务记录
    Async batch prediction job record
    
    Attributes:
        job_id: 任务ID / Job ID
        model_id: 模型ID / Model ID
        model_version: 模型版本 / Model version
        status: 任务状态 / Job status
        total_items: 总项目数 / Total items
        processed_items: 已处理项目数 / Processed items
        created_at: 创建时间 / Created at
        started_at: 开始时间 / Started at
        completed_at: 完成时间 / Completed at
        result: 结果 / Result
        error: 错误信息 / Error message
    """
    job_id: UUID = Field(default_factory=uuid4, description="任务ID / Job ID")
    model_id: UUID = Field(..., description="模型ID / Model ID")
    model_version: int = Field(..., ge=1, description="模型版本 / Model version")
    status: AsyncJobStatus = Field(default=AsyncJobStatus.PENDING, description="任务状态 / Status")
    total_items: int = Field(default=0, ge=0, description="总项目数 / Total items")
    processed_items: int = Field(default=0, ge=0, description="已处理项目数 / Processed items")
    progress_pct: float = Field(default=0.0, ge=0, le=100, description="进度百分比 / Progress %")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    started_at: Optional[datetime] = Field(None, description="开始时间 / Started at")
    completed_at: Optional[datetime] = Field(None, description="完成时间 / Completed at")
    result: Optional[BatchPredictionResult] = Field(None, description="结果 / Result")
    error: Optional[str] = Field(None, description="错误信息 / Error message")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "running",
                "total_items": 1000,
                "processed_items": 500,
                "progress_pct": 50.0
            }
        }
    )
