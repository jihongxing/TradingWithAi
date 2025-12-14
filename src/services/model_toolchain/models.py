"""
轻量化模型工具链数据模型 / Lightweight Model Toolchain Data Models

定义模型优化、导出、推理相关的数据结构
Defines data structures for model optimization, export, and inference
"""
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, ConfigDict


class OptimizationType(str, Enum):
    """
    优化类型枚举 / Optimization Type Enum
    
    定义模型优化方法类型
    Defines model optimization method types
    """
    DISTILLATION = "distillation"   # 知识蒸馏 / Knowledge distillation
    PRUNING = "pruning"             # 模型剪枝 / Model pruning
    QUANTIZATION = "quantization"   # 模型量化 / Model quantization
    NONE = "none"                   # 无优化 / No optimization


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


class ExportFormat(str, Enum):
    """
    导出格式枚举 / Export Format Enum
    
    定义模型导出格式
    Defines model export formats
    """
    ONNX = "onnx"               # ONNX格式 / ONNX format
    TENSORRT = "tensorrt"       # TensorRT格式 / TensorRT format
    TORCHSCRIPT = "torchscript" # TorchScript格式 / TorchScript format
    PYTORCH = "pytorch"         # PyTorch原生格式 / PyTorch native format


class CacheLevel(str, Enum):
    """
    缓存级别枚举 / Cache Level Enum
    
    定义多级缓存层级
    Defines multi-level cache tiers
    """
    L1 = "l1"   # Redis热缓存 / Redis hot cache
    L2 = "l2"   # SSD本地缓存 / SSD local cache
    L3 = "l3"   # 预计算结果 / Precomputed results


class AlertSeverity(str, Enum):
    """
    告警严重级别 / Alert Severity Level
    """
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class OptimizationConfig(BaseModel):
    """
    优化配置 / Optimization Configuration
    
    定义模型优化的配置参数
    Defines configuration parameters for model optimization
    
    Attributes:
        optimization_type: 优化类型 / Optimization type
        precision: 量化精度 / Quantization precision
        accuracy_tolerance: 准确率容忍度 / Accuracy tolerance
        temperature: 蒸馏温度 / Distillation temperature
        pruning_ratio: 剪枝比例 / Pruning ratio
        calibration_samples: 校准样本数 / Calibration samples count
    """
    optimization_type: OptimizationType = Field(
        default=OptimizationType.NONE,
        description="优化类型 / Optimization type"
    )
    precision: QuantizationPrecision = Field(
        default=QuantizationPrecision.FP32,
        description="量化精度 / Quantization precision"
    )
    accuracy_tolerance: float = Field(
        default=0.01,
        ge=0.0,
        le=1.0,
        description="准确率容忍度(0-1) / Accuracy tolerance (0-1)"
    )
    temperature: float = Field(
        default=3.0,
        ge=1.0,
        le=20.0,
        description="蒸馏温度 / Distillation temperature"
    )
    pruning_ratio: float = Field(
        default=0.3,
        ge=0.0,
        le=0.9,
        description="剪枝比例(0-0.9) / Pruning ratio (0-0.9)"
    )
    calibration_samples: int = Field(
        default=1000,
        ge=100,
        description="校准样本数 / Calibration samples count"
    )
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "optimization_type": "quantization",
                "precision": "int8",
                "accuracy_tolerance": 0.01,
                "calibration_samples": 1000
            }
        }
    )


class OptimizedModel(BaseModel):
    """
    优化后模型 / Optimized Model
    
    存储优化后模型的元信息
    Stores metadata of optimized model
    
    Attributes:
        id: 优化模型ID / Optimized model ID
        source_model_id: 源模型ID / Source model ID
        source_version: 源模型版本 / Source model version
        optimization_type: 优化类型 / Optimization type
        precision: 量化精度 / Quantization precision
        artifact_uri: 产物存储路径 / Artifact storage URI
        size_mb: 模型大小(MB) / Model size in MB
        accuracy_score: 准确率分数 / Accuracy score
        accuracy_degradation: 准确率下降 / Accuracy degradation
        mlflow_run_id: MLflow运行ID / MLflow run ID
    """
    id: UUID = Field(default_factory=uuid4, description="优化模型ID / Optimized model ID")
    source_model_id: UUID = Field(..., description="源模型ID / Source model ID")
    source_version: int = Field(..., ge=1, description="源模型版本 / Source model version")
    optimization_type: OptimizationType = Field(..., description="优化类型 / Optimization type")
    precision: QuantizationPrecision = Field(
        default=QuantizationPrecision.FP32,
        description="量化精度 / Quantization precision"
    )
    artifact_uri: str = Field(default="", description="产物存储路径 / Artifact storage URI")
    size_mb: float = Field(default=0.0, ge=0, description="模型大小(MB) / Model size in MB")
    original_size_mb: float = Field(default=0.0, ge=0, description="原始大小(MB) / Original size in MB")
    accuracy_score: float = Field(default=0.0, ge=0, le=1, description="准确率分数 / Accuracy score")
    accuracy_degradation: float = Field(default=0.0, description="准确率下降 / Accuracy degradation")
    mlflow_run_id: Optional[str] = Field(None, description="MLflow运行ID / MLflow run ID")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    created_by: Optional[UUID] = Field(None, description="创建者ID / Created by ID")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "optimization_type": "quantization",
                "precision": "int8",
                "size_mb": 25.0,
                "original_size_mb": 100.0,
                "accuracy_degradation": 0.005
            }
        }
    )


class InferenceRequest(BaseModel):
    """
    推理请求 / Inference Request
    
    定义模型推理请求的数据结构
    Defines data structure for model inference request
    """
    model_id: UUID = Field(..., description="模型ID / Model ID")
    model_version: int = Field(..., ge=1, description="模型版本 / Model version")
    input_data: Dict[str, Any] = Field(..., description="输入数据 / Input data")
    use_cache: bool = Field(default=True, description="是否使用缓存 / Whether to use cache")
    timeout_ms: int = Field(default=100, ge=1, description="超时时间(毫秒) / Timeout in ms")
    request_id: Optional[str] = Field(None, description="请求ID / Request ID")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "model_version": 1,
                "input_data": {"features": [0.1, 0.2, 0.3]},
                "use_cache": True,
                "timeout_ms": 50
            }
        }
    )


class InferenceResponse(BaseModel):
    """
    推理响应 / Inference Response
    
    定义模型推理响应的数据结构
    Defines data structure for model inference response
    """
    prediction_id: UUID = Field(default_factory=uuid4, description="预测ID / Prediction ID")
    model_id: UUID = Field(..., description="模型ID / Model ID")
    model_version: int = Field(..., ge=1, description="模型版本 / Model version")
    output: Dict[str, Any] = Field(default_factory=dict, description="预测输出 / Prediction output")
    latency_ms: float = Field(..., ge=0, description="延迟(毫秒) / Latency in ms")
    cached: bool = Field(default=False, description="是否来自缓存 / Whether from cache")
    cache_level: Optional[CacheLevel] = Field(None, description="缓存级别 / Cache level")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    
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


class DriftMetrics(BaseModel):
    """
    漂移指标 / Drift Metrics
    
    定义模型漂移检测的指标
    Defines metrics for model drift detection
    """
    id: UUID = Field(default_factory=uuid4, description="记录ID / Record ID")
    model_id: UUID = Field(..., description="模型ID / Model ID")
    model_version: int = Field(..., ge=1, description="模型版本 / Model version")
    source_model_id: UUID = Field(..., description="源模型ID / Source model ID")
    source_version: int = Field(..., ge=1, description="源模型版本 / Source model version")
    mae: float = Field(..., ge=0, description="平均绝对误差 / Mean Absolute Error")
    mse: float = Field(..., ge=0, description="均方误差 / Mean Squared Error")
    correlation: float = Field(..., ge=-1, le=1, description="相关系数 / Correlation coefficient")
    sample_count: int = Field(..., ge=1, description="样本数量 / Sample count")
    drift_detected: bool = Field(default=False, description="是否检测到漂移 / Drift detected")
    threshold_exceeded: Optional[str] = Field(None, description="超过的阈值 / Exceeded threshold")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="检测时间 / Detection time")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "mae": 0.05,
                "mse": 0.003,
                "correlation": 0.95,
                "sample_count": 1000,
                "drift_detected": False
            }
        }
    )


class BenchmarkResult(BaseModel):
    """
    基准测试结果 / Benchmark Result
    
    定义模型性能基准测试结果
    Defines model performance benchmark result
    """
    id: UUID = Field(default_factory=uuid4, description="基准测试ID / Benchmark ID")
    model_id: UUID = Field(..., description="模型ID / Model ID")
    model_version: int = Field(..., ge=1, description="模型版本 / Model version")
    latency_p50_ms: float = Field(..., ge=0, description="P50延迟(毫秒) / P50 latency")
    latency_p95_ms: float = Field(..., ge=0, description="P95延迟(毫秒) / P95 latency")
    latency_p99_ms: float = Field(..., ge=0, description="P99延迟(毫秒) / P99 latency")
    throughput_qps: float = Field(..., ge=0, description="吞吐量(QPS) / Throughput")
    memory_mb: float = Field(default=0.0, ge=0, description="内存使用(MB) / Memory usage")
    cpu_percent: float = Field(default=0.0, ge=0, description="CPU使用率 / CPU usage percent")
    gpu_memory_mb: Optional[float] = Field(None, ge=0, description="GPU内存(MB) / GPU memory")
    sample_count: int = Field(..., ge=1, description="样本数量 / Sample count")
    warmup_iterations: int = Field(default=100, ge=0, description="预热迭代数 / Warmup iterations")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="测试时间 / Test time")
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


class CacheConfig(BaseModel):
    """
    缓存配置 / Cache Configuration
    
    定义多级缓存的配置参数
    Defines configuration parameters for multi-level cache
    """
    l1_enabled: bool = Field(default=True, description="L1缓存启用 / L1 cache enabled")
    l1_ttl_seconds: int = Field(default=300, ge=1, description="L1 TTL(秒) / L1 TTL in seconds")
    l2_enabled: bool = Field(default=True, description="L2缓存启用 / L2 cache enabled")
    l2_retention_days: int = Field(default=7, ge=1, description="L2保留天数 / L2 retention days")
    l3_enabled: bool = Field(default=True, description="L3缓存启用 / L3 cache enabled")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "l1_enabled": True,
                "l1_ttl_seconds": 300,
                "l2_enabled": True,
                "l2_retention_days": 7
            }
        }
    )


class CacheStats(BaseModel):
    """
    缓存统计 / Cache Statistics
    
    定义缓存命中率等统计信息
    Defines cache hit rate and other statistics
    """
    total_requests: int = Field(default=0, ge=0, description="总请求数 / Total requests")
    l1_hits: int = Field(default=0, ge=0, description="L1命中数 / L1 hits")
    l2_hits: int = Field(default=0, ge=0, description="L2命中数 / L2 hits")
    l3_hits: int = Field(default=0, ge=0, description="L3命中数 / L3 hits")
    misses: int = Field(default=0, ge=0, description="未命中数 / Misses")
    
    @property
    def hit_rate(self) -> float:
        """计算总命中率 / Calculate total hit rate"""
        if self.total_requests == 0:
            return 0.0
        return (self.l1_hits + self.l2_hits + self.l3_hits) / self.total_requests


class AuditLogEntry(BaseModel):
    """
    审计日志条目 / Audit Log Entry
    
    定义操作审计日志的数据结构
    Defines data structure for operation audit log
    """
    id: UUID = Field(default_factory=uuid4, description="日志ID / Log ID")
    user_id: UUID = Field(..., description="用户ID / User ID")
    model_id: UUID = Field(..., description="模型ID / Model ID")
    model_version: Optional[int] = Field(None, description="模型版本 / Model version")
    operation: str = Field(..., description="操作类型 / Operation type")
    details: Dict[str, Any] = Field(default_factory=dict, description="操作详情 / Operation details")
    ip_address: Optional[str] = Field(None, description="IP地址 / IP address")
    user_agent: Optional[str] = Field(None, description="用户代理 / User agent")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="操作时间 / Operation time")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "operation": "optimize",
                "details": {"optimization_type": "quantization", "precision": "int8"}
            }
        }
    )


class HealthStatus(BaseModel):
    """
    健康状态 / Health Status
    
    定义服务健康检查响应
    Defines service health check response
    """
    status: str = Field(default="healthy", description="状态 / Status")
    model_version: Optional[str] = Field(None, description="模型版本 / Model version")
    cache_status: str = Field(default="ok", description="缓存状态 / Cache status")
    cache_hit_rate: float = Field(default=0.0, ge=0, le=1, description="缓存命中率 / Cache hit rate")
    memory_usage_mb: float = Field(default=0.0, ge=0, description="内存使用(MB) / Memory usage")
    cpu_percent: float = Field(default=0.0, ge=0, description="CPU使用率 / CPU usage")
    uptime_seconds: float = Field(default=0.0, ge=0, description="运行时间(秒) / Uptime in seconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="检查时间 / Check time")


class AlertConfig(BaseModel):
    """
    告警配置 / Alert Configuration
    
    定义告警阈值配置
    Defines alert threshold configuration
    """
    latency_p99_threshold_ms: float = Field(default=50.0, ge=0, description="P99延迟阈值(ms)")
    error_rate_threshold: float = Field(default=0.01, ge=0, le=1, description="错误率阈值")
    cache_hit_rate_min: float = Field(default=0.8, ge=0, le=1, description="最低缓存命中率")
    drift_mae_threshold: float = Field(default=0.1, ge=0, description="漂移MAE阈值")
    drift_correlation_min: float = Field(default=0.9, ge=0, le=1, description="最低相关系数")
