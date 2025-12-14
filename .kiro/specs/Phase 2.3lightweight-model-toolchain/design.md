# Design Document: Lightweight Model Toolchain

## Overview

轻量化模型工具链是AI量化投资决策平台Phase 2的核心组件，负责将研究环境中训练的大型模型转换为适合交易环境部署的高性能版本。该工具链通过模型蒸馏、剪枝、量化等优化技术，结合三级智能缓存策略，确保交易环境能够在50ms内完成模型推理。

### Key Design Goals

1. **低延迟推理**: P99延迟 < 50ms（缓存命中场景）
2. **精度保持**: 轻量化模型与原始模型预测误差在浮点数容差范围内
3. **多格式支持**: ONNX Runtime、TensorRT、TorchScript
4. **智能缓存**: 三级缓存策略（L1 Redis / L2 SSD / L3 预计算）
5. **可观测性**: 完整的监控指标和审计追踪

### Integration Points

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     轻量化模型工具链架构 / Lightweight Model Toolchain       │
└─────────────────────────────────────────────────────────────────────────────┘

  研究环境                                              交易环境
  ┌─────────────┐                                     ┌─────────────┐
  │ MLflow      │                                     │ 信号服务     │
  │ 模型注册中心 │                                     │ Signal Svc  │
  └──────┬──────┘                                     └──────▲──────┘
         │                                                   │
         ▼                                                   │
  ┌─────────────────────────────────────────────────────────────────────────┐
  │                     Model Toolchain Service                              │
  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │
  │  │ Optimizer   │  │ Exporter    │  │ Cache Mgr   │  │ Drift       │   │
  │  │ 模型优化器   │  │ 格式导出器   │  │ 缓存管理器   │  │ Monitor     │   │
  │  │             │  │             │  │             │  │ 漂移监控     │   │
  │  │ • Distill   │  │ • ONNX      │  │ • L1 Redis  │  │             │   │
  │  │ • Prune     │  │ • TensorRT  │  │ • L2 SSD    │  │ • Accuracy  │   │
  │  │ • Quantize  │  │ • TorchScript│ │ • L3 Precomp│  │ • Alert     │   │
  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘   │
  │                                                                         │
  │  ┌─────────────────────────────────────────────────────────────────┐   │
  │  │                    Inference Service                             │   │
  │  │              统一推理API / Unified Inference API                  │   │
  │  └─────────────────────────────────────────────────────────────────┘   │
  └─────────────────────────────────────────────────────────────────────────┘
         │                                                   │
         ▼                                                   ▼
  ┌─────────────┐                                     ┌─────────────┐
  │ PostgreSQL  │                                     │ Prometheus  │
  │ 审计日志     │                                     │ 监控指标     │
  └─────────────┘                                     └─────────────┘
```

## Architecture

### Component Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          API Layer                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                      │
│  │ REST API     │  │ gRPC API     │  │ Health API   │                      │
│  │ /api/v1/     │  │ Inference    │  │ /health      │                      │
│  │ models/      │  │ Service      │  │ /metrics     │                      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘                      │
└─────────┼─────────────────┼─────────────────┼───────────────────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Service Layer                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ Optimization │  │ Export       │  │ Inference    │  │ Monitoring   │    │
│  │ Service      │  │ Service      │  │ Service      │  │ Service      │    │
│  │              │  │              │  │              │  │              │    │
│  │ • distill()  │  │ • to_onnx()  │  │ • predict()  │  │ • check_drift│    │
│  │ • prune()    │  │ • to_trt()   │  │ • batch()    │  │ • get_metrics│    │
│  │ • quantize() │  │ • to_ts()    │  │ • warmup()   │  │ • alert()    │    │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘    │
└─────────┼─────────────────┼─────────────────┼─────────────────┼─────────────┘
          │                 │                 │                 │
          ▼                 ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Infrastructure Layer                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ MLflow       │  │ Redis        │  │ PostgreSQL   │  │ Prometheus   │    │
│  │ Registry     │  │ Cache        │  │ Audit Log    │  │ Metrics      │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                      │
│  │ Local SSD    │  │ Model Store  │  │ Alertmanager │                      │
│  │ L2 Cache     │  │ Artifacts    │  │ Notifications│                      │
│  └──────────────┘  └──────────────┘  └──────────────┘                      │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Optimization Pipeline

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     模型优化流水线 / Model Optimization Pipeline             │
└─────────────────────────────────────────────────────────────────────────────┘

  ┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐     ┌─────────┐
  │ Source  │────▶│ Distill │────▶│ Prune   │────▶│ Quantize│────▶│ Export  │
  │ Model   │     │ (可选)   │     │ (可选)   │     │ (可选)   │     │         │
  │         │     │         │     │         │     │         │     │ ONNX/   │
  │ MLflow  │     │ Teacher │     │ Remove  │     │ FP32→   │     │ TRT/    │
  │ Registry│     │ →Student│     │ Weights │     │ FP16/INT8│    │ TS      │
  └─────────┘     └─────────┘     └─────────┘     └─────────┘     └─────────┘
       │               │               │               │               │
       ▼               ▼               ▼               ▼               ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │                        Validation & Benchmark                            │
  │  • 精度验证: 与源模型对比预测差异 / Accuracy: Compare with source model   │
  │  • 性能测试: 推理延迟、吞吐量 / Performance: Latency, throughput          │
  │  • 资源评估: 模型大小、内存占用 / Resources: Model size, memory usage     │
  └─────────────────────────────────────────────────────────────────────────┘
       │
       ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │                        MLflow Registration                               │
  │  • 注册优化后模型 / Register optimized model                              │
  │  • 记录优化参数 / Record optimization parameters                          │
  │  • 关联源模型版本 / Link to source model version                          │
  └─────────────────────────────────────────────────────────────────────────┘
```

### Three-Level Cache Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     三级缓存架构 / Three-Level Cache Architecture            │
└─────────────────────────────────────────────────────────────────────────────┘

  推理请求 / Inference Request
       │
       ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │ L1 Cache (Redis)                                                         │
  │ • 存储: 高频实时推理结果 / Store: High-frequency real-time results        │
  │ • TTL: 1秒 (可配置) / TTL: 1 second (configurable)                       │
  │ • 延迟: < 1ms / Latency: < 1ms                                           │
  │ • 命中率目标: > 80% / Hit rate target: > 80%                              │
  └─────────────────────────────────────────────────────────────────────────┘
       │ Miss
       ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │ L2 Cache (Local NVMe SSD)                                                │
  │ • 存储: 预计算的批量信号 / Store: Precomputed batch signals               │
  │ • 保留: 24小时 / Retention: 24 hours                                      │
  │ • 延迟: < 5ms / Latency: < 5ms                                           │
  │ • 格式: Parquet / Format: Parquet                                        │
  └─────────────────────────────────────────────────────────────────────────┘
       │ Miss
       ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │ L3 Precompute Service                                                    │
  │ • 触发: 收盘后运行 / Trigger: Run after market close                      │
  │ • 内容: 次日全市场信号 / Content: Next day full market signals            │
  │ • 存储: PostgreSQL + Parquet / Storage: PostgreSQL + Parquet             │
  │ • 调度: Airflow DAG / Scheduler: Airflow DAG                             │
  └─────────────────────────────────────────────────────────────────────────┘
       │ Miss
       ▼
  ┌─────────────────────────────────────────────────────────────────────────┐
  │ Live Inference                                                           │
  │ • 执行: 实时模型推理 / Execute: Real-time model inference                 │
  │ • 延迟: < 50ms (P99) / Latency: < 50ms (P99)                             │
  │ • 结果: 写入L1缓存 / Result: Write to L1 cache                            │
  └─────────────────────────────────────────────────────────────────────────┘
```

## Components and Interfaces

### Core Interfaces

```python
"""
轻量化模型工具链核心接口 / Lightweight Model Toolchain Core Interfaces
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional
from enum import Enum
import numpy as np

# =============================================================================
# 枚举定义 / Enum Definitions
# =============================================================================

class OptimizationType(Enum):
    """优化类型 / Optimization Type"""
    DISTILLATION = "distillation"  # 模型蒸馏
    PRUNING = "pruning"            # 模型剪枝
    QUANTIZATION = "quantization"  # 模型量化

class QuantizationPrecision(Enum):
    """量化精度 / Quantization Precision"""
    FP32 = "fp32"
    FP16 = "fp16"
    INT8 = "int8"

class ExportFormat(Enum):
    """导出格式 / Export Format"""
    ONNX = "onnx"
    TENSORRT = "tensorrt"
    TORCHSCRIPT = "torchscript"

class CacheLevel(Enum):
    """缓存级别 / Cache Level"""
    L1_REDIS = "l1_redis"
    L2_SSD = "l2_ssd"
    L3_PRECOMPUTE = "l3_precompute"


# =============================================================================
# 数据模型 / Data Models
# =============================================================================

@dataclass
class OptimizationConfig:
    """
    优化配置 / Optimization Configuration
    """
    optimization_type: OptimizationType
    # 蒸馏配置 / Distillation config
    student_hidden_size: Optional[int] = None
    student_num_layers: Optional[int] = None
    temperature: float = 2.0
    # 剪枝配置 / Pruning config
    pruning_ratio: float = 0.3
    pruning_method: str = "magnitude"
    # 量化配置 / Quantization config
    precision: QuantizationPrecision = QuantizationPrecision.FP16
    calibration_samples: int = 1000
    # 通用配置 / Common config
    accuracy_tolerance: float = 0.01  # 允许的精度损失


@dataclass
class OptimizedModel:
    """
    优化后的模型 / Optimized Model
    """
    model_id: str
    source_model_id: str
    source_model_version: str
    optimization_type: OptimizationType
    optimization_config: Dict[str, Any]
    export_format: ExportFormat
    # 性能指标 / Performance metrics
    model_size_mb: float
    inference_latency_ms: float
    memory_usage_mb: float
    # 精度指标 / Accuracy metrics
    accuracy_diff: float  # 与源模型的精度差异
    # 元数据 / Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""
    mlflow_run_id: str = ""


@dataclass
class InferenceRequest:
    """
    推理请求 / Inference Request
    """
    request_id: str
    model_id: str
    model_version: str
    inputs: Dict[str, np.ndarray]
    # 缓存控制 / Cache control
    use_cache: bool = True
    cache_ttl: int = 1  # 秒


@dataclass
class InferenceResponse:
    """
    推理响应 / Inference Response
    """
    request_id: str
    model_id: str
    outputs: Dict[str, np.ndarray]
    # 性能信息 / Performance info
    latency_ms: float
    cache_hit: bool
    cache_level: Optional[CacheLevel] = None
    # 元数据 / Metadata
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class DriftMetrics:
    """
    漂移指标 / Drift Metrics
    """
    model_id: str
    timestamp: datetime
    # 精度指标 / Accuracy metrics
    mae: float  # Mean Absolute Error
    mse: float  # Mean Squared Error
    max_diff: float  # Maximum difference
    correlation: float  # Correlation with source model
    # 样本信息 / Sample info
    sample_count: int
    drift_detected: bool
    threshold: float


@dataclass
class BenchmarkResult:
    """
    基准测试结果 / Benchmark Result
    """
    model_id: str
    model_version: str
    # 性能指标 / Performance metrics
    latency_p50_ms: float
    latency_p95_ms: float
    latency_p99_ms: float
    throughput_qps: float
    # 资源指标 / Resource metrics
    model_size_mb: float
    memory_peak_mb: float
    gpu_utilization: Optional[float] = None
    # 精度指标 / Accuracy metrics
    accuracy_diff: float
    # 测试配置 / Test config
    batch_size: int = 1
    warmup_iterations: int = 100
    test_iterations: int = 1000


# =============================================================================
# 服务接口 / Service Interfaces
# =============================================================================

class ModelOptimizerInterface(ABC):
    """
    模型优化器接口 / Model Optimizer Interface
    """
    
    @abstractmethod
    async def distill(
        self,
        teacher_model_id: str,
        teacher_version: str,
        config: OptimizationConfig,
        validation_data: Any
    ) -> OptimizedModel:
        """
        执行模型蒸馏 / Execute model distillation
        """
        pass
    
    @abstractmethod
    async def prune(
        self,
        model_id: str,
        model_version: str,
        config: OptimizationConfig
    ) -> OptimizedModel:
        """
        执行模型剪枝 / Execute model pruning
        """
        pass
    
    @abstractmethod
    async def quantize(
        self,
        model_id: str,
        model_version: str,
        config: OptimizationConfig,
        calibration_data: Any
    ) -> OptimizedModel:
        """
        执行模型量化 / Execute model quantization
        """
        pass


class ModelExporterInterface(ABC):
    """
    模型导出器接口 / Model Exporter Interface
    """
    
    @abstractmethod
    async def export_to_onnx(
        self,
        model_id: str,
        model_version: str,
        input_shapes: Dict[str, List[int]]
    ) -> str:
        """
        导出为ONNX格式 / Export to ONNX format
        返回导出文件路径 / Returns exported file path
        """
        pass
    
    @abstractmethod
    async def export_to_tensorrt(
        self,
        model_id: str,
        model_version: str,
        precision: QuantizationPrecision,
        gpu_id: int = 0
    ) -> str:
        """
        导出为TensorRT格式 / Export to TensorRT format
        """
        pass
    
    @abstractmethod
    async def export_to_torchscript(
        self,
        model_id: str,
        model_version: str,
        optimize: bool = True
    ) -> str:
        """
        导出为TorchScript格式 / Export to TorchScript format
        """
        pass
    
    @abstractmethod
    async def validate_export(
        self,
        source_model_id: str,
        exported_path: str,
        test_inputs: Dict[str, np.ndarray],
        tolerance: float = 1e-5
    ) -> bool:
        """
        验证导出模型的正确性 / Validate exported model correctness
        """
        pass


class InferenceServiceInterface(ABC):
    """
    推理服务接口 / Inference Service Interface
    """
    
    @abstractmethod
    async def predict(
        self,
        request: InferenceRequest
    ) -> InferenceResponse:
        """
        执行推理 / Execute inference
        """
        pass
    
    @abstractmethod
    async def batch_predict(
        self,
        requests: List[InferenceRequest]
    ) -> List[InferenceResponse]:
        """
        批量推理 / Batch inference
        """
        pass
    
    @abstractmethod
    async def warmup(
        self,
        model_id: str,
        model_version: str
    ) -> bool:
        """
        预热模型 / Warmup model
        """
        pass


class CacheManagerInterface(ABC):
    """
    缓存管理器接口 / Cache Manager Interface
    """
    
    @abstractmethod
    async def get(
        self,
        cache_key: str
    ) -> Optional[Dict[str, np.ndarray]]:
        """
        获取缓存 / Get from cache
        """
        pass
    
    @abstractmethod
    async def set(
        self,
        cache_key: str,
        value: Dict[str, np.ndarray],
        ttl: int = 1,
        level: CacheLevel = CacheLevel.L1_REDIS
    ) -> bool:
        """
        设置缓存 / Set cache
        """
        pass
    
    @abstractmethod
    async def invalidate(
        self,
        pattern: str
    ) -> int:
        """
        失效缓存 / Invalidate cache
        返回失效的键数量 / Returns number of invalidated keys
        """
        pass
    
    @abstractmethod
    async def get_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计 / Get cache statistics
        """
        pass


class DriftMonitorInterface(ABC):
    """
    漂移监控接口 / Drift Monitor Interface
    """
    
    @abstractmethod
    async def check_drift(
        self,
        model_id: str,
        sample_inputs: List[Dict[str, np.ndarray]],
        threshold: float = 0.01
    ) -> DriftMetrics:
        """
        检查模型漂移 / Check model drift
        """
        pass
    
    @abstractmethod
    async def get_drift_history(
        self,
        model_id: str,
        start_time: datetime,
        end_time: datetime
    ) -> List[DriftMetrics]:
        """
        获取漂移历史 / Get drift history
        """
        pass
    
    @abstractmethod
    async def configure_alert(
        self,
        model_id: str,
        threshold: float,
        notification_channels: List[str]
    ) -> bool:
        """
        配置告警 / Configure alert
        """
        pass


class BenchmarkServiceInterface(ABC):
    """
    基准测试服务接口 / Benchmark Service Interface
    """
    
    @abstractmethod
    async def run_benchmark(
        self,
        model_id: str,
        model_version: str,
        test_data: Any,
        batch_sizes: List[int] = [1, 8, 32]
    ) -> List[BenchmarkResult]:
        """
        运行基准测试 / Run benchmark
        """
        pass
    
    @abstractmethod
    async def compare_models(
        self,
        model_ids: List[str],
        test_data: Any
    ) -> Dict[str, BenchmarkResult]:
        """
        比较多个模型 / Compare multiple models
        """
        pass
```



## Data Models

### Database Schema

```sql
-- =============================================================================
-- 优化模型表 / Optimized Models Table
-- =============================================================================
CREATE TABLE optimized_models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 模型标识 / Model identification
    model_id VARCHAR(100) NOT NULL,
    source_model_id VARCHAR(100) NOT NULL,
    source_model_version VARCHAR(50) NOT NULL,
    
    -- 优化信息 / Optimization info
    optimization_type VARCHAR(20) NOT NULL,
    optimization_config JSONB NOT NULL DEFAULT '{}',
    export_format VARCHAR(20) NOT NULL,
    
    -- 性能指标 / Performance metrics
    model_size_mb DECIMAL(10, 2) NOT NULL,
    inference_latency_ms DECIMAL(10, 2) NOT NULL,
    memory_usage_mb DECIMAL(10, 2) NOT NULL,
    
    -- 精度指标 / Accuracy metrics
    accuracy_diff DECIMAL(10, 6) NOT NULL,
    
    -- MLflow关联 / MLflow association
    mlflow_run_id VARCHAR(100),
    artifact_path VARCHAR(500),
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    deleted_at TIMESTAMPTZ,
    version INTEGER DEFAULT 1,
    
    -- 约束 / Constraints
    CONSTRAINT chk_optimization_type CHECK (
        optimization_type IN ('distillation', 'pruning', 'quantization')
    ),
    CONSTRAINT chk_export_format CHECK (
        export_format IN ('onnx', 'tensorrt', 'torchscript')
    )
);

-- 索引 / Indexes
CREATE INDEX idx_optimized_models_source ON optimized_models(source_model_id, source_model_version);
CREATE INDEX idx_optimized_models_type ON optimized_models(optimization_type);
CREATE INDEX idx_optimized_models_created ON optimized_models(created_at DESC);


-- =============================================================================
-- 漂移监控记录表 / Drift Monitoring Records Table
-- =============================================================================
CREATE TABLE drift_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 模型标识 / Model identification
    model_id VARCHAR(100) NOT NULL,
    model_version VARCHAR(50) NOT NULL,
    
    -- 漂移指标 / Drift metrics
    mae DECIMAL(10, 6) NOT NULL,
    mse DECIMAL(10, 6) NOT NULL,
    max_diff DECIMAL(10, 6) NOT NULL,
    correlation DECIMAL(10, 6) NOT NULL,
    
    -- 检测结果 / Detection result
    sample_count INTEGER NOT NULL,
    drift_detected BOOLEAN NOT NULL DEFAULT FALSE,
    threshold DECIMAL(10, 6) NOT NULL,
    
    -- 样本详情 / Sample details
    sample_inputs JSONB,
    sample_outputs JSONB,
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 索引 / Indexes
    CONSTRAINT idx_drift_model_time UNIQUE (model_id, created_at)
);

CREATE INDEX idx_drift_records_model ON drift_records(model_id);
CREATE INDEX idx_drift_records_detected ON drift_records(drift_detected) WHERE drift_detected = TRUE;


-- =============================================================================
-- 基准测试结果表 / Benchmark Results Table
-- =============================================================================
CREATE TABLE benchmark_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 模型标识 / Model identification
    model_id VARCHAR(100) NOT NULL,
    model_version VARCHAR(50) NOT NULL,
    
    -- 性能指标 / Performance metrics
    latency_p50_ms DECIMAL(10, 2) NOT NULL,
    latency_p95_ms DECIMAL(10, 2) NOT NULL,
    latency_p99_ms DECIMAL(10, 2) NOT NULL,
    throughput_qps DECIMAL(10, 2) NOT NULL,
    
    -- 资源指标 / Resource metrics
    model_size_mb DECIMAL(10, 2) NOT NULL,
    memory_peak_mb DECIMAL(10, 2) NOT NULL,
    gpu_utilization DECIMAL(5, 2),
    
    -- 精度指标 / Accuracy metrics
    accuracy_diff DECIMAL(10, 6) NOT NULL,
    
    -- 测试配置 / Test config
    batch_size INTEGER NOT NULL DEFAULT 1,
    warmup_iterations INTEGER NOT NULL DEFAULT 100,
    test_iterations INTEGER NOT NULL DEFAULT 1000,
    test_data_hash VARCHAR(64),
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id)
);

CREATE INDEX idx_benchmark_model ON benchmark_results(model_id, model_version);


-- =============================================================================
-- 模型操作审计日志表 / Model Operation Audit Log Table
-- =============================================================================
CREATE TABLE model_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 操作信息 / Operation info
    operation_type VARCHAR(50) NOT NULL,
    model_id VARCHAR(100) NOT NULL,
    model_version VARCHAR(50),
    
    -- 操作详情 / Operation details
    operation_params JSONB NOT NULL DEFAULT '{}',
    operation_result JSONB,
    success BOOLEAN NOT NULL DEFAULT TRUE,
    error_message TEXT,
    
    -- 用户信息 / User info
    user_id UUID REFERENCES users(id),
    user_ip VARCHAR(45),
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 约束 / Constraints
    CONSTRAINT chk_operation_type CHECK (
        operation_type IN (
            'optimize_distill', 'optimize_prune', 'optimize_quantize',
            'export_onnx', 'export_tensorrt', 'export_torchscript',
            'deploy', 'undeploy', 'benchmark', 'drift_check'
        )
    )
);

CREATE INDEX idx_audit_model ON model_audit_logs(model_id);
CREATE INDEX idx_audit_user ON model_audit_logs(user_id);
CREATE INDEX idx_audit_time ON model_audit_logs(created_at DESC);
CREATE INDEX idx_audit_operation ON model_audit_logs(operation_type);


-- =============================================================================
-- 缓存配置表 / Cache Configuration Table
-- =============================================================================
CREATE TABLE cache_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 配置标识 / Config identification
    config_name VARCHAR(100) NOT NULL UNIQUE,
    
    -- L1缓存配置 / L1 cache config
    l1_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    l1_ttl_seconds INTEGER NOT NULL DEFAULT 1,
    l1_max_size_mb INTEGER NOT NULL DEFAULT 1024,
    
    -- L2缓存配置 / L2 cache config
    l2_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    l2_retention_hours INTEGER NOT NULL DEFAULT 24,
    l2_max_size_gb INTEGER NOT NULL DEFAULT 100,
    
    -- L3预计算配置 / L3 precompute config
    l3_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    l3_schedule_cron VARCHAR(100) NOT NULL DEFAULT '0 16 * * 1-5',
    l3_symbols JSONB NOT NULL DEFAULT '[]',
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id)
);
```

### Cache Key Schema

```python
"""
缓存键设计 / Cache Key Design
"""

class CacheKeyBuilder:
    """
    缓存键构建器 / Cache Key Builder
    
    键格式 / Key Format:
        L1: inference:{model_id}:{version}:{input_hash}
        L2: precompute:{model_id}:{date}:{symbol}
        L3: batch:{model_id}:{date}
    """
    
    @staticmethod
    def build_l1_key(model_id: str, version: str, input_hash: str) -> str:
        """构建L1缓存键 / Build L1 cache key"""
        return f"inference:{model_id}:{version}:{input_hash}"
    
    @staticmethod
    def build_l2_key(model_id: str, date: str, symbol: str) -> str:
        """构建L2缓存键 / Build L2 cache key"""
        return f"precompute:{model_id}:{date}:{symbol}"
    
    @staticmethod
    def build_l3_key(model_id: str, date: str) -> str:
        """构建L3缓存键 / Build L3 cache key"""
        return f"batch:{model_id}:{date}"
    
    @staticmethod
    def compute_input_hash(inputs: Dict[str, np.ndarray]) -> str:
        """计算输入哈希 / Compute input hash"""
        import hashlib
        import json
        
        # 将numpy数组转换为可哈希的格式
        hashable = {k: v.tobytes().hex() for k, v in inputs.items()}
        content = json.dumps(hashable, sort_keys=True)
        return hashlib.sha256(content.encode()).hexdigest()[:16]
```

### Serialization Format

```python
"""
模型序列化格式 / Model Serialization Format
"""
from dataclasses import dataclass
from typing import Dict, Any, List
import json

@dataclass
class ModelPackage:
    """
    模型打包格式 / Model Package Format
    
    用于模型的序列化和反序列化
    Used for model serialization and deserialization
    """
    # 模型元数据 / Model metadata
    model_id: str
    model_version: str
    export_format: str
    
    # 优化信息 / Optimization info
    source_model_id: str
    source_model_version: str
    optimization_type: str
    optimization_config: Dict[str, Any]
    
    # 模型文件 / Model files
    model_bytes: bytes
    model_checksum: str  # SHA256
    
    # 依赖信息 / Dependency info
    dependencies: Dict[str, str]  # package: version
    runtime_version: str  # e.g., "onnxruntime==1.15.0"
    
    # 输入输出规格 / Input/output specs
    input_specs: Dict[str, Dict[str, Any]]  # name: {shape, dtype}
    output_specs: Dict[str, Dict[str, Any]]
    
    # 性能基准 / Performance baseline
    benchmark_results: Dict[str, float]
    
    def to_bytes(self) -> bytes:
        """序列化为字节 / Serialize to bytes"""
        import struct
        import zlib
        
        # 构建元数据JSON
        metadata = {
            "model_id": self.model_id,
            "model_version": self.model_version,
            "export_format": self.export_format,
            "source_model_id": self.source_model_id,
            "source_model_version": self.source_model_version,
            "optimization_type": self.optimization_type,
            "optimization_config": self.optimization_config,
            "model_checksum": self.model_checksum,
            "dependencies": self.dependencies,
            "runtime_version": self.runtime_version,
            "input_specs": self.input_specs,
            "output_specs": self.output_specs,
            "benchmark_results": self.benchmark_results,
        }
        metadata_bytes = json.dumps(metadata).encode('utf-8')
        
        # 打包格式: [magic][version][metadata_len][metadata][model_bytes]
        magic = b'KMDL'  # Kiro Model
        version = struct.pack('>H', 1)  # Version 1
        metadata_len = struct.pack('>I', len(metadata_bytes))
        
        package = magic + version + metadata_len + metadata_bytes + self.model_bytes
        return zlib.compress(package)
    
    @classmethod
    def from_bytes(cls, data: bytes) -> "ModelPackage":
        """从字节反序列化 / Deserialize from bytes"""
        import struct
        import zlib
        
        decompressed = zlib.decompress(data)
        
        # 解析头部
        magic = decompressed[:4]
        if magic != b'KMDL':
            raise ValueError("Invalid model package format")
        
        version = struct.unpack('>H', decompressed[4:6])[0]
        metadata_len = struct.unpack('>I', decompressed[6:10])[0]
        
        # 解析元数据
        metadata_bytes = decompressed[10:10+metadata_len]
        metadata = json.loads(metadata_bytes.decode('utf-8'))
        
        # 解析模型字节
        model_bytes = decompressed[10+metadata_len:]
        
        return cls(
            model_id=metadata["model_id"],
            model_version=metadata["model_version"],
            export_format=metadata["export_format"],
            source_model_id=metadata["source_model_id"],
            source_model_version=metadata["source_model_version"],
            optimization_type=metadata["optimization_type"],
            optimization_config=metadata["optimization_config"],
            model_bytes=model_bytes,
            model_checksum=metadata["model_checksum"],
            dependencies=metadata["dependencies"],
            runtime_version=metadata["runtime_version"],
            input_specs=metadata["input_specs"],
            output_specs=metadata["output_specs"],
            benchmark_results=metadata["benchmark_results"],
        )
    
    def validate_checksum(self) -> bool:
        """验证校验和 / Validate checksum"""
        import hashlib
        computed = hashlib.sha256(self.model_bytes).hexdigest()
        return computed == self.model_checksum
```



## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, the following correctness properties have been identified for property-based testing:

### Property 1: Optimization Accuracy Preservation

*For any* model and optimization configuration (distillation, pruning, or quantization), after optimization completes, the accuracy difference between the optimized model and the source model SHALL be within the user-specified tolerance.

**Validates: Requirements 1.3, 1.4**

### Property 2: Optimization Registration Completeness

*For any* optimization operation that completes successfully, the resulting model SHALL be registered in MLflow with metadata that includes: source model ID, source model version, optimization type, and optimization parameters.

**Validates: Requirements 1.5**

### Property 3: Export Format Validity

*For any* optimized model and target export format (ONNX, TensorRT, or TorchScript), the export operation SHALL produce a valid file that can be loaded by the corresponding runtime.

**Validates: Requirements 2.1**

### Property 4: ONNX Export Round-Trip Consistency

*For any* model exported to ONNX format, running inference on the exported model with the same inputs as the source model SHALL produce outputs within floating-point tolerance (1e-5).

**Validates: Requirements 2.2**

### Property 5: Inference Latency Compliance

*For any* inference request to a deployed lightweight model with cache hit, the response latency SHALL be below 5ms. For cache miss scenarios, the P99 latency SHALL be below 50ms.

**Validates: Requirements 2.5, 3.5**

### Property 6: Cache TTL Enforcement

*For any* L1 cache entry with a configured TTL, the entry SHALL be automatically invalidated after the TTL expires. Subsequent requests for the same key SHALL result in cache miss.

**Validates: Requirements 3.1**

### Property 7: Cache Lookup Order

*For any* inference request with caching enabled, the system SHALL check caches in order (L1 → L2 → L3) before executing live inference. The response SHALL indicate which cache level was hit (if any).

**Validates: Requirements 3.4**

### Property 8: Drift Detection and Alerting

*For any* deployed lightweight model where the accuracy drift exceeds the configured threshold, the system SHALL: (1) generate an alert, (2) log the drift metrics, and (3) record the affected prediction samples.

**Validates: Requirements 4.2, 4.3**

### Property 9: Drift History Query Completeness

*For any* model and time range query, the drift history response SHALL contain all drift records within that time range, ordered by timestamp.

**Validates: Requirements 4.4**

### Property 10: Benchmark Metrics Completeness

*For any* benchmark comparison request, the result SHALL include all required metrics: model size, inference latency (P50/P95/P99), memory usage, throughput, and accuracy difference.

**Validates: Requirements 5.2**

### Property 11: Threshold-Based Alerting

*For any* monitored metric (latency P99, error rate, cache hit ratio) that crosses its configured threshold, the system SHALL trigger an alert through the configured channel within 60 seconds.

**Validates: Requirements 6.2, 6.3, 6.4**

### Property 12: Health Check Response Completeness

*For any* health check request, the response SHALL include: service status, model version, cache status (hit ratio, size), and resource utilization (CPU, memory).

**Validates: Requirements 6.5**

### Property 13: Audit Log Completeness

*For any* model operation (optimization or deployment), the audit log SHALL record: user ID, timestamp, operation type, model ID, operation parameters, and result (success/failure).

**Validates: Requirements 7.1, 7.2**

### Property 14: Audit Log Query Filtering

*For any* audit log query with filters (user, model, operation type, time range), the returned results SHALL only contain records matching all specified filters.

**Validates: Requirements 7.3**

### Property 15: Serialization Round-Trip Identity

*For any* optimized model, serializing then deserializing the model SHALL produce a model that generates identical outputs for the same inputs as the original model.

**Validates: Requirements 8.3**


## Error Handling

### Error Categories

```python
"""
错误处理设计 / Error Handling Design
"""
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any

class ErrorCategory(Enum):
    """错误类别 / Error Category"""
    VALIDATION = "validation"      # 输入验证错误
    OPTIMIZATION = "optimization"  # 优化过程错误
    EXPORT = "export"              # 导出错误
    INFERENCE = "inference"        # 推理错误
    CACHE = "cache"                # 缓存错误
    DRIFT = "drift"                # 漂移检测错误
    SYSTEM = "system"              # 系统错误


class ErrorCode(Enum):
    """错误代码 / Error Code"""
    # 验证错误 / Validation errors (1xxx)
    INVALID_MODEL_ID = 1001
    INVALID_CONFIG = 1002
    MODEL_NOT_FOUND = 1003
    VERSION_NOT_FOUND = 1004
    
    # 优化错误 / Optimization errors (2xxx)
    DISTILLATION_FAILED = 2001
    PRUNING_FAILED = 2002
    QUANTIZATION_FAILED = 2003
    ACCURACY_TOLERANCE_EXCEEDED = 2004
    
    # 导出错误 / Export errors (3xxx)
    ONNX_EXPORT_FAILED = 3001
    TENSORRT_EXPORT_FAILED = 3002
    TORCHSCRIPT_EXPORT_FAILED = 3003
    UNSUPPORTED_OPERATION = 3004
    
    # 推理错误 / Inference errors (4xxx)
    MODEL_LOAD_FAILED = 4001
    INFERENCE_TIMEOUT = 4002
    INVALID_INPUT_SHAPE = 4003
    
    # 缓存错误 / Cache errors (5xxx)
    CACHE_CONNECTION_FAILED = 5001
    CACHE_WRITE_FAILED = 5002
    CACHE_READ_FAILED = 5003
    
    # 系统错误 / System errors (9xxx)
    INTERNAL_ERROR = 9001
    RESOURCE_EXHAUSTED = 9002


@dataclass
class ToolchainError(Exception):
    """
    工具链错误基类 / Toolchain Error Base Class
    """
    code: ErrorCode
    message: str
    category: ErrorCategory
    details: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code.value,
            "message": self.message,
            "category": self.category.value,
            "details": self.details or {}
        }
```

### Error Recovery Strategies

| 错误类型 | 恢复策略 | 重试次数 |
|---------|---------|---------|
| 缓存连接失败 | 降级到直接推理 | 3次 |
| 推理超时 | 返回缓存结果（如有） | 2次 |
| 模型加载失败 | 使用备用模型版本 | 1次 |
| 优化失败 | 记录错误，通知用户 | 0次 |
| 导出失败 | 尝试其他格式 | 1次 |

### Circuit Breaker Configuration

```python
"""
熔断器配置 / Circuit Breaker Configuration
"""

CIRCUIT_BREAKER_CONFIG = {
    "inference_service": {
        "failure_threshold": 5,      # 触发熔断的失败次数
        "success_threshold": 3,      # 恢复所需的成功次数
        "timeout_seconds": 30,       # 熔断持续时间
        "fallback": "use_cached_result"
    },
    "cache_service": {
        "failure_threshold": 3,
        "success_threshold": 2,
        "timeout_seconds": 10,
        "fallback": "skip_cache"
    },
    "mlflow_registry": {
        "failure_threshold": 5,
        "success_threshold": 3,
        "timeout_seconds": 60,
        "fallback": "use_local_cache"
    }
}
```


## Testing Strategy

### Dual Testing Approach

本工具链采用单元测试和属性测试相结合的双重测试策略：

1. **单元测试**: 验证特定示例、边界情况和错误条件
2. **属性测试**: 验证应在所有输入上成立的通用属性

### Property-Based Testing Framework

**选用框架**: `hypothesis` (Python)

```python
"""
属性测试配置 / Property-Based Testing Configuration
"""
from hypothesis import settings, Verbosity

# 全局配置 / Global configuration
settings.register_profile(
    "default",
    max_examples=100,           # 每个属性测试运行100次
    verbosity=Verbosity.normal,
    deadline=None               # 禁用超时（模型推理可能较慢）
)

settings.register_profile(
    "ci",
    max_examples=50,            # CI环境减少迭代次数
    verbosity=Verbosity.quiet
)
```

### Test Categories

#### Unit Tests

| 测试类别 | 覆盖范围 | 示例 |
|---------|---------|------|
| 配置验证 | OptimizationConfig验证 | 无效精度格式、负数容差 |
| 缓存键构建 | CacheKeyBuilder | 特殊字符处理、空值处理 |
| 序列化边界 | ModelPackage | 空模型、超大模型 |
| 错误处理 | ToolchainError | 错误码映射、消息格式 |

#### Property-Based Tests

每个属性测试必须：
1. 使用 `hypothesis` 框架
2. 配置最少100次迭代
3. 标注对应的正确性属性编号
4. 标注验证的需求条款

```python
"""
属性测试示例 / Property-Based Test Example
"""
from hypothesis import given, strategies as st
import numpy as np

# **Feature: lightweight-model-toolchain, Property 15: Serialization Round-Trip Identity**
# **Validates: Requirements 8.3**
@given(
    model_id=st.text(min_size=1, max_size=50),
    model_version=st.text(min_size=1, max_size=20),
    model_bytes=st.binary(min_size=100, max_size=10000)
)
def test_serialization_round_trip(model_id, model_version, model_bytes):
    """
    测试序列化往返一致性
    Test serialization round-trip consistency
    """
    import hashlib
    
    # 创建原始包 / Create original package
    original = ModelPackage(
        model_id=model_id,
        model_version=model_version,
        export_format="onnx",
        source_model_id="source",
        source_model_version="1.0",
        optimization_type="quantization",
        optimization_config={"precision": "fp16"},
        model_bytes=model_bytes,
        model_checksum=hashlib.sha256(model_bytes).hexdigest(),
        dependencies={"onnxruntime": "1.15.0"},
        runtime_version="onnxruntime==1.15.0",
        input_specs={"input": {"shape": [1, 10], "dtype": "float32"}},
        output_specs={"output": {"shape": [1, 5], "dtype": "float32"}},
        benchmark_results={"latency_p99": 10.0}
    )
    
    # 序列化然后反序列化 / Serialize then deserialize
    serialized = original.to_bytes()
    restored = ModelPackage.from_bytes(serialized)
    
    # 验证一致性 / Verify consistency
    assert restored.model_id == original.model_id
    assert restored.model_version == original.model_version
    assert restored.model_bytes == original.model_bytes
    assert restored.validate_checksum()
```

### Test Data Generation Strategies

```python
"""
测试数据生成策略 / Test Data Generation Strategies
"""
from hypothesis import strategies as st

# 模型ID策略 / Model ID strategy
model_id_strategy = st.text(
    alphabet=st.characters(whitelist_categories=('L', 'N'), whitelist_characters='-_'),
    min_size=1,
    max_size=100
)

# 优化配置策略 / Optimization config strategy
optimization_config_strategy = st.fixed_dictionaries({
    "optimization_type": st.sampled_from(["distillation", "pruning", "quantization"]),
    "accuracy_tolerance": st.floats(min_value=0.001, max_value=0.1),
    "precision": st.sampled_from(["fp32", "fp16", "int8"])
})

# 推理输入策略 / Inference input strategy
inference_input_strategy = st.fixed_dictionaries({
    "input": st.builds(
        np.array,
        st.lists(
            st.floats(min_value=-1e6, max_value=1e6, allow_nan=False, allow_infinity=False),
            min_size=10,
            max_size=100
        )
    ).map(lambda x: x.reshape(-1, 10).astype(np.float32))
})

# 时间范围策略 / Time range strategy
time_range_strategy = st.tuples(
    st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2025, 12, 31)),
    st.datetimes(min_value=datetime(2020, 1, 1), max_value=datetime(2025, 12, 31))
).filter(lambda x: x[0] < x[1])
```

### Performance Testing

```python
"""
性能测试配置 / Performance Testing Configuration
"""

PERFORMANCE_TEST_CONFIG = {
    "inference_latency": {
        "warmup_iterations": 100,
        "test_iterations": 1000,
        "batch_sizes": [1, 8, 32],
        "target_p99_ms": 50
    },
    "cache_latency": {
        "test_iterations": 10000,
        "target_p99_ms": 5
    },
    "throughput": {
        "duration_seconds": 60,
        "concurrent_requests": 10,
        "target_qps": 1000
    }
}
```

