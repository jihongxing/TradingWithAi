# Design Document: Model Management & Serving

## Overview

模型管理模块是AI量化投资平台的核心组件，提供模型全生命周期管理能力。该模块基于MLflow实现实验跟踪和版本管理，通过Triton/ONNX Runtime提供高性能推理服务，确保研究环境与交易环境的模型一致性。

Model Management is a core component of the AI Quantitative Investment Platform, providing full model lifecycle management capabilities. This module implements experiment tracking and version management based on MLflow, provides high-performance inference services through Triton/ONNX Runtime, and ensures model consistency between research and trading environments.

### Key Design Goals

1. **版本化追溯** - 所有模型与训练数据、代码版本绑定，支持完全复现
2. **统一服务接口** - 研究环境与交易环境使用相同的推理API
3. **低延迟推理** - 交易环境P99延迟 < 50ms
4. **智能缓存** - 多级缓存策略减少重复计算
5. **可观测性** - 完整的监控指标和健康检查

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Model Management Module                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      API Layer (FastAPI)                             │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │   │
│  │  │ Experiment   │  │ Registry     │  │ Serving      │               │   │
│  │  │ API          │  │ API          │  │ API          │               │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘               │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────▼───────────────────────────────────┐   │
│  │                      Service Layer                                   │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │   │
│  │  │ Experiment   │  │ Model        │  │ Inference    │               │   │
│  │  │ Service      │  │ Registry     │  │ Service      │               │   │
│  │  │              │  │ Service      │  │              │               │   │
│  │  │ • 实验跟踪    │  │ • 版本管理    │  │ • 模型推理    │               │   │
│  │  │ • 指标记录    │  │ • 阶段转换    │  │ • 批量预测    │               │   │
│  │  │ • 产物存储    │  │ • 元数据管理  │  │ • 缓存管理    │               │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘               │   │
│  │                                                                      │   │
│  │  ┌──────────────┐  ┌──────────────┐                                 │   │
│  │  │ Optimization │  │ Serialization│                                 │   │
│  │  │ Service      │  │ Service      │                                 │   │
│  │  │              │  │              │                                 │   │
│  │  │ • ONNX导出   │  │ • 类型转换    │                                 │   │
│  │  │ • 量化压缩    │  │ • 格式验证    │                                 │   │
│  │  │ • 性能基准    │  │ • 错误处理    │                                 │   │
│  │  └──────────────┘  └──────────────┘                                 │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────▼───────────────────────────────────┐   │
│  │                      Infrastructure Layer                            │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │   │
│  │  │ MLflow       │  │ Redis        │  │ PostgreSQL   │               │   │
│  │  │ Tracking     │  │ Cache        │  │ Metadata     │               │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘               │   │
│  │  ┌──────────────┐  ┌──────────────┐                                 │   │
│  │  │ Triton/ONNX  │  │ S3/MinIO     │                                 │   │
│  │  │ Runtime      │  │ Artifacts    │                                 │   │
│  │  └──────────────┘  └──────────────┘                                 │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Deployment Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Research Environment                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                      │
│  │ MLflow       │  │ Triton       │  │ Model        │                      │
│  │ Server       │  │ Server       │  │ Service      │                      │
│  │ :5000        │  │ :8000        │  │ :8002        │                      │
│  └──────────────┘  └──────────────┘  └──────────────┘                      │
│         │                 │                 │                               │
│         └─────────────────┼─────────────────┘                               │
│                           │                                                 │
│                    ┌──────▼──────┐                                          │
│                    │ Redis Cache │                                          │
│                    │ TTL: 1hour  │                                          │
│                    └─────────────┘                                          │
└─────────────────────────────────────────────────────────────────────────────┘
                            │
                    [Version Release]
                            │
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Trading Environment                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                      │
│  │ ONNX Runtime │  │ Model        │  │ Redis Cache  │                      │
│  │ (Optimized)  │  │ Service      │  │ TTL: 1sec    │                      │
│  │ P99 < 50ms   │  │ :8002        │  │              │                      │
│  └──────────────┘  └──────────────┘  └──────────────┘                      │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Components and Interfaces

### 1. Experiment Service

负责模型训练实验的跟踪和管理。

```python
class IExperimentService(ABC):
    """
    实验服务接口 / Experiment Service Interface
    """
    
    @abstractmethod
    async def create_run(
        self,
        experiment_name: str,
        run_name: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> ExperimentRun:
        """创建训练运行 / Create training run"""
        pass
    
    @abstractmethod
    async def log_metrics(
        self,
        run_id: str,
        metrics: Dict[str, float],
        step: Optional[int] = None
    ) -> None:
        """记录训练指标 / Log training metrics"""
        pass
    
    @abstractmethod
    async def log_params(
        self,
        run_id: str,
        params: Dict[str, Any]
    ) -> None:
        """记录超参数 / Log hyperparameters"""
        pass
    
    @abstractmethod
    async def log_artifact(
        self,
        run_id: str,
        artifact_path: str,
        artifact_type: str
    ) -> str:
        """保存模型产物 / Save model artifact"""
        pass
    
    @abstractmethod
    async def list_runs(
        self,
        experiment_name: str,
        filter_string: Optional[str] = None,
        order_by: str = "start_time DESC"
    ) -> List[ExperimentRun]:
        """查询实验运行历史 / Query experiment run history"""
        pass
```

### 2. Model Registry Service

负责模型版本管理和阶段转换。

```python
class IModelRegistryService(ABC):
    """
    模型注册服务接口 / Model Registry Service Interface
    """
    
    @abstractmethod
    async def register_model(
        self,
        name: str,
        run_id: str,
        artifact_path: str,
        metadata: ModelMetadata
    ) -> RegisteredModel:
        """注册模型 / Register model"""
        pass
    
    @abstractmethod
    async def transition_stage(
        self,
        name: str,
        version: int,
        stage: ModelStage,
        archive_existing: bool = True
    ) -> RegisteredModel:
        """转换模型阶段 / Transition model stage"""
        pass
    
    @abstractmethod
    async def get_model_version(
        self,
        name: str,
        version: Optional[int] = None,
        stage: Optional[ModelStage] = None
    ) -> ModelVersion:
        """获取模型版本 / Get model version"""
        pass
    
    @abstractmethod
    async def archive_model(
        self,
        name: str,
        version: int
    ) -> RegisteredModel:
        """归档模型 / Archive model"""
        pass
```

### 3. Inference Service

负责模型推理和缓存管理。

```python
class IInferenceService(ABC):
    """
    推理服务接口 / Inference Service Interface
    """
    
    @abstractmethod
    async def predict(
        self,
        model_id: str,
        model_version: str,
        features: FeatureVector,
        use_cache: bool = True
    ) -> ModelPrediction:
        """单次预测 / Single prediction"""
        pass
    
    @abstractmethod
    async def batch_predict(
        self,
        model_id: str,
        model_version: str,
        features_list: List[FeatureVector],
        batch_size: int = 100
    ) -> BatchPredictionResult:
        """批量预测 / Batch prediction"""
        pass
    
    @abstractmethod
    async def submit_async_batch(
        self,
        model_id: str,
        model_version: str,
        features_list: List[FeatureVector]
    ) -> str:
        """提交异步批量任务 / Submit async batch job"""
        pass
    
    @abstractmethod
    async def get_job_status(
        self,
        job_id: str
    ) -> JobStatus:
        """获取任务状态 / Get job status"""
        pass
```

### 4. Optimization Service

负责模型优化和轻量化。

```python
class IOptimizationService(ABC):
    """
    优化服务接口 / Optimization Service Interface
    """
    
    @abstractmethod
    async def export_onnx(
        self,
        model_id: str,
        model_version: str,
        optimization_level: int = 1
    ) -> OptimizedModel:
        """导出ONNX格式 / Export to ONNX format"""
        pass
    
    @abstractmethod
    async def quantize(
        self,
        model_id: str,
        model_version: str,
        precision: QuantizationPrecision
    ) -> QuantizationResult:
        """量化模型 / Quantize model"""
        pass
    
    @abstractmethod
    async def benchmark(
        self,
        model_id: str,
        model_version: str,
        sample_inputs: List[FeatureVector]
    ) -> BenchmarkResult:
        """性能基准测试 / Performance benchmark"""
        pass
```

### 5. Serialization Service

负责模型输入输出的序列化和反序列化。

```python
class ISerializationService(ABC):
    """
    序列化服务接口 / Serialization Service Interface
    """
    
    @abstractmethod
    def serialize(
        self,
        data: Union[pd.DataFrame, np.ndarray, Dict[str, Any]]
    ) -> str:
        """序列化数据 / Serialize data"""
        pass
    
    @abstractmethod
    def deserialize(
        self,
        json_str: str,
        target_type: Type[T]
    ) -> T:
        """反序列化数据 / Deserialize data"""
        pass
    
    @abstractmethod
    def validate_schema(
        self,
        data: Dict[str, Any],
        schema: Dict[str, Any]
    ) -> ValidationResult:
        """验证数据模式 / Validate data schema"""
        pass
```

## Data Models

### Core Data Structures

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum

class ModelStage(str, Enum):
    """模型阶段枚举 / Model Stage Enum"""
    NONE = "None"
    STAGING = "Staging"
    PRODUCTION = "Production"
    ARCHIVED = "Archived"

class QuantizationPrecision(str, Enum):
    """量化精度枚举 / Quantization Precision Enum"""
    FP32 = "fp32"
    FP16 = "fp16"
    INT8 = "int8"

@dataclass
class ModelMetadata:
    """
    模型元数据 / Model Metadata
    必须包含数据版本和代码版本以支持复现
    """
    data_version: str          # DVC数据版本
    code_version: str          # Git commit hash
    training_run_id: str       # MLflow run ID
    input_schema: Dict[str, str]
    output_schema: Dict[str, str]
    framework: str             # pytorch, tensorflow, etc.
    extra: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ExperimentRun:
    """实验运行记录 / Experiment Run Record"""
    run_id: str
    experiment_name: str
    run_name: Optional[str]
    status: str
    start_time: datetime
    end_time: Optional[datetime]
    metrics: Dict[str, float]
    params: Dict[str, Any]
    tags: Dict[str, str]
    artifact_uri: str

@dataclass
class RegisteredModel:
    """注册模型 / Registered Model"""
    name: str
    version: int
    stage: ModelStage
    metadata: ModelMetadata
    created_at: datetime
    updated_at: datetime
    description: Optional[str]

@dataclass
class ModelPrediction:
    """模型预测结果 / Model Prediction Result"""
    prediction_id: str
    model_id: str
    model_version: str
    symbol: str
    timestamp: datetime
    value: float
    confidence: float
    latency_ms: float
    cached: bool

@dataclass
class BatchPredictionResult:
    """批量预测结果 / Batch Prediction Result"""
    predictions: List[ModelPrediction]
    failed_indices: List[int]
    errors: List[str]
    total_latency_ms: float
    throughput: float  # predictions per second

@dataclass
class BenchmarkResult:
    """性能基准结果 / Benchmark Result"""
    model_id: str
    model_version: str
    latency_p50_ms: float
    latency_p95_ms: float
    latency_p99_ms: float
    throughput: float
    memory_mb: float

@dataclass
class QuantizationResult:
    """量化结果 / Quantization Result"""
    original_model_id: str
    optimized_model_id: str
    optimized_version: int
    precision: QuantizationPrecision
    size_reduction_percent: float
    accuracy_impact_percent: float
    latency_improvement_percent: float
```

### Database Schema

```sql
-- 模型注册表 / Model Registry Table
CREATE TABLE models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    deleted_at TIMESTAMPTZ
);

-- 模型版本表 / Model Version Table
CREATE TABLE model_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_id UUID NOT NULL REFERENCES models(id),
    version INTEGER NOT NULL,
    stage VARCHAR(20) NOT NULL DEFAULT 'None',
    run_id VARCHAR(255) NOT NULL,
    artifact_uri TEXT NOT NULL,
    data_version VARCHAR(100) NOT NULL,
    code_version VARCHAR(100) NOT NULL,
    input_schema JSONB NOT NULL,
    output_schema JSONB NOT NULL,
    framework VARCHAR(50) NOT NULL,
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(model_id, version),
    CONSTRAINT chk_model_stage CHECK (
        stage IN ('None', 'Staging', 'Production', 'Archived')
    )
);

CREATE INDEX idx_model_versions_model_stage ON model_versions(model_id, stage);
CREATE INDEX idx_model_versions_run_id ON model_versions(run_id);

-- 模型部署表 / Model Deployment Table
CREATE TABLE model_deployments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_version_id UUID NOT NULL REFERENCES model_versions(id),
    environment VARCHAR(20) NOT NULL,
    endpoint_url TEXT NOT NULL,
    runtime VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    config JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_deployment_env CHECK (
        environment IN ('research', 'trading')
    ),
    CONSTRAINT chk_deployment_status CHECK (
        status IN ('pending', 'deploying', 'running', 'stopped', 'failed')
    )
);

-- 预测缓存表 (用于持久化缓存) / Prediction Cache Table
CREATE TABLE prediction_cache (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cache_key VARCHAR(255) NOT NULL UNIQUE,
    model_id UUID NOT NULL,
    model_version INTEGER NOT NULL,
    input_hash VARCHAR(64) NOT NULL,
    prediction JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX idx_prediction_cache_key ON prediction_cache(cache_key);
CREATE INDEX idx_prediction_cache_expires ON prediction_cache(expires_at);
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Unique Run ID Generation
*For any* training run creation request, the system SHALL generate a unique run ID that does not collide with any existing run IDs in the experiment.
**Validates: Requirements 1.1**

### Property 2: Hyperparameter Storage Round-Trip
*For any* hyperparameter dictionary logged to a run, querying that run SHALL return the exact same hyperparameter values.
**Validates: Requirements 1.3**

### Property 3: Experiment History Ordering
*For any* set of experiment runs, querying the history SHALL return runs sorted by timestamp in the specified order.
**Validates: Requirements 1.5**

### Property 4: Model Version Uniqueness
*For any* model registration, the assigned version number SHALL be unique and strictly greater than all existing versions for that model.
**Validates: Requirements 2.1**

### Property 5: Stage Transition Validity
*For any* model stage transition, the transition SHALL only succeed if it follows the valid sequence (None → Staging → Production) or is an archival operation.
**Validates: Requirements 2.2**

### Property 6: Required Metadata Validation
*For any* model registration attempt, the system SHALL reject registration if required metadata (data_version, code_version) is missing.
**Validates: Requirements 2.4**

### Property 7: Archive Preservation
*For any* archived model, all artifacts and metadata SHALL remain accessible and unchanged after archival.
**Validates: Requirements 2.5**

### Property 8: Endpoint URL Uniqueness
*For any* model deployment, the created endpoint URL SHALL be unique across all deployments.
**Validates: Requirements 3.1**

### Property 9: Input Validation Error Messages
*For any* invalid prediction request, the system SHALL return an error message that identifies the specific validation failure.
**Validates: Requirements 3.2**

### Property 10: ONNX Export Validity
*For any* model export operation, the resulting ONNX file SHALL be a valid ONNX model that can be loaded by ONNX Runtime.
**Validates: Requirements 4.1**

### Property 11: Optimization Version Linking
*For any* optimized model, the new version SHALL contain a reference to the original model version it was derived from.
**Validates: Requirements 4.4**

### Property 12: Accuracy Degradation Warning
*For any* optimization that degrades accuracy beyond the configured threshold, the system SHALL produce a warning before proceeding.
**Validates: Requirements 4.5**

### Property 13: Latency Metrics Recording
*For any* prediction request, the system SHALL record latency metrics that can be queried from Prometheus.
**Validates: Requirements 5.2**

### Property 14: Cache Hit Performance
*For any* prediction request that matches a cached result, the response time SHALL be less than the response time for a cache miss with the same input.
**Validates: Requirements 6.1**

### Property 15: Cache TTL Expiration
*For any* cached prediction, the entry SHALL not be returned after the configured TTL has elapsed.
**Validates: Requirements 6.2**

### Property 16: Cache Invalidation on Version Change
*For any* model version change, all cached predictions for that model SHALL be invalidated.
**Validates: Requirements 6.4**

### Property 17: Batch Size Limit Enforcement
*For any* batch prediction request exceeding the configured limit, the system SHALL reject the request with an appropriate error message.
**Validates: Requirements 7.3**

### Property 18: Partial Batch Failure Handling
*For any* batch prediction where some inputs fail, the system SHALL return successful predictions for valid inputs along with error details for failed inputs.
**Validates: Requirements 7.2**

### Property 19: Serialization Round-Trip Consistency
*For any* valid model input data, serializing and then deserializing SHALL produce a value equivalent to the original (within floating-point tolerance for numeric types).
**Validates: Requirements 8.1, 8.2, 8.3**

### Property 20: Timestamp Serialization Format
*For any* timestamp value, serialization SHALL produce an ISO 8601 formatted string with timezone information.
**Validates: Requirements 8.4**

## Error Handling

### Error Categories

| Category | Code Range | Description |
|----------|------------|-------------|
| Validation | 40001-40099 | 输入验证错误 |
| Registry | 40101-40199 | 模型注册错误 |
| Inference | 40201-40299 | 推理服务错误 |
| Optimization | 40301-40399 | 优化服务错误 |
| System | 50001-50099 | 系统内部错误 |

### Error Codes

```python
class ModelErrorCode(str, Enum):
    # Validation Errors
    INVALID_INPUT_SCHEMA = "40001"
    MISSING_REQUIRED_FIELD = "40002"
    INVALID_DATA_TYPE = "40003"
    
    # Registry Errors
    MODEL_NOT_FOUND = "40101"
    VERSION_NOT_FOUND = "40102"
    INVALID_STAGE_TRANSITION = "40103"
    MISSING_METADATA = "40104"
    DUPLICATE_MODEL_NAME = "40105"
    
    # Inference Errors
    MODEL_NOT_LOADED = "40201"
    PREDICTION_FAILED = "40202"
    BATCH_SIZE_EXCEEDED = "40203"
    CACHE_ERROR = "40204"
    TIMEOUT = "40205"
    
    # Optimization Errors
    EXPORT_FAILED = "40301"
    QUANTIZATION_FAILED = "40302"
    ACCURACY_DEGRADATION = "40303"
    
    # System Errors
    INTERNAL_ERROR = "50001"
    SERVICE_UNAVAILABLE = "50002"
    STORAGE_ERROR = "50003"
```

### Retry Strategy

```python
RETRY_CONFIG = {
    "inference": {
        "max_retries": 3,
        "base_delay_ms": 100,
        "max_delay_ms": 1000,
        "exponential_base": 2
    },
    "registry": {
        "max_retries": 2,
        "base_delay_ms": 500,
        "max_delay_ms": 2000,
        "exponential_base": 2
    }
}
```

## Testing Strategy

### Dual Testing Approach

本模块采用单元测试和属性测试相结合的测试策略：

1. **单元测试** - 验证具体示例和边界情况
2. **属性测试** - 验证跨所有输入的通用属性

### Property-Based Testing Framework

使用 **Hypothesis** 作为Python属性测试库。

```python
# pytest.ini 配置
[tool.pytest.ini_options]
addopts = "-v --hypothesis-show-statistics"

[tool.hypothesis]
max_examples = 100
deadline = 5000
```

### Test Categories

| Category | Type | Coverage Target |
|----------|------|-----------------|
| Experiment Service | Unit + Property | 80% |
| Model Registry | Unit + Property | 85% |
| Inference Service | Unit + Property | 80% |
| Serialization | Property | 90% |
| Cache Logic | Property | 85% |

### Property Test Annotations

每个属性测试必须使用以下格式标注：

```python
# **Feature: model-management, Property 19: Serialization Round-Trip Consistency**
@given(st.dictionaries(st.text(), st.floats(allow_nan=False)))
def test_serialization_round_trip(data):
    """
    Validates: Requirements 8.1, 8.2, 8.3
    """
    serialized = serialization_service.serialize(data)
    deserialized = serialization_service.deserialize(serialized, dict)
    assert data == deserialized
```

### Performance Testing

```python
PERFORMANCE_TARGETS = {
    "inference_p99_research_ms": 100,
    "inference_p99_trading_ms": 50,
    "cache_hit_ms": 5,
    "batch_throughput_per_sec": 1000
}
```
