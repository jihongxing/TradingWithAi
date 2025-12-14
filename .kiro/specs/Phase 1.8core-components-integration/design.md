# Design Document - Core Components Integration

## Overview

本设计文档描述了AI量化投资决策平台Phase 1核心组件集成的技术架构和实现方案。该模块整合四个关键子系统：

1. **Kronos预测模型适配器** - 封装Kronos时序预测模型，提供统一的预测接口
2. **RD-Agent自动化训练框架** - 实现AutoML管道，支持超参数搜索和定期再训练
3. **HashiCorp Vault密钥管理** - 集中管理敏感信息，提供安全的密钥存储和访问
4. **代码安全沙箱** - 隔离执行用户策略代码，确保系统安全

This design document describes the technical architecture and implementation plan for Phase 1 core component integration of the AI Quantitative Investment Platform.

## Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                        Application Layer                             │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                 │
│  │  Streamlit  │  │  FastAPI    │  │  Airflow    │                 │
│  │  Research   │  │  REST API   │  │  Scheduler  │                 │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘                 │
└─────────┼────────────────┼────────────────┼─────────────────────────┘
          │                │                │
┌─────────┼────────────────┼────────────────┼─────────────────────────┐
│         │         Service Layer           │                          │
│  ┌──────▼──────┐  ┌──────▼──────┐  ┌──────▼──────┐                 │
│  │   Kronos    │  │  RD-Agent   │  │    Code     │                 │
│  │   Adapter   │  │   Service   │  │   Sandbox   │                 │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘                 │
│         │                │                │                          │
│  ┌──────▼────────────────▼────────────────▼──────┐                 │
│  │              Vault Client                      │                 │
│  │         (Secret Management)                    │                 │
│  └──────────────────┬────────────────────────────┘                 │
└─────────────────────┼───────────────────────────────────────────────┘
                      │
┌─────────────────────┼───────────────────────────────────────────────┐
│              Infrastructure Layer                                    │
│  ┌──────────────────▼────────────────────┐                          │
│  │         HashiCorp Vault               │                          │
│  │    (Central Secret Management)        │                          │
│  └───────────────────────────────────────┘                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                 │
│  │   MLflow    │  │   Docker    │  │ PostgreSQL  │                 │
│  │  Registry   │  │   Engine    │  │  Database   │                 │
│  └─────────────┘  └─────────────┘  └─────────────┘                 │
└─────────────────────────────────────────────────────────────────────┘
```

### Component Interaction Flow

```mermaid
sequenceDiagram
    participant User
    participant API as FastAPI
    participant Kronos as Kronos Adapter
    participant RDAgent as RD-Agent
    participant Sandbox as Code Sandbox
    participant Vault as Vault Client
    participant HV as HashiCorp Vault
    participant MLflow
    participant Docker

    User->>API: Request Prediction
    API->>Vault: Get Model Credentials
    Vault->>HV: Authenticate & Retrieve
    HV-->>Vault: Secret
    Vault-->>API: Credentials
    API->>Kronos: Predict(OHLCV)
    Kronos->>Kronos: Tokenize K-Line
    Kronos->>MLflow: Load Model
    Kronos-->>API: Signal
    
    User->>API: Submit Strategy Code
    API->>Sandbox: Analyze & Execute
    Sandbox->>Sandbox: Static Analysis
    Sandbox->>Docker: Create Container
    Docker-->>Sandbox: Isolated Execution
    Sandbox-->>API: Result
```

## Components and Interfaces

### 1. Kronos Adapter (Kronos适配器)

#### Interface Definition

```python
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional
import numpy as np

@dataclass
class OHLCVData:
    """
    OHLCV市场数据 / OHLCV Market Data
    """
    symbol: str
    timestamps: List[datetime]
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray

@dataclass
class PredictionSignal:
    """
    预测信号 / Prediction Signal
    """
    signal_id: str
    timestamp: datetime
    symbol: str
    direction: str  # 'long', 'short', 'hold'
    confidence: float  # 0.0 - 1.0
    predicted_return: float
    model_id: str
    model_version: str
    is_low_confidence: bool = False

class KronosAdapterInterface(ABC):
    """
    Kronos模型适配器接口 / Kronos Model Adapter Interface
    """
    
    @abstractmethod
    async def predict(
        self,
        data: OHLCVData,
        model_version: Optional[str] = None
    ) -> PredictionSignal:
        """
        执行预测 / Execute prediction
        """
        pass
    
    @abstractmethod
    async def register_model(
        self,
        model_path: str,
        metadata: dict
    ) -> str:
        """
        注册模型 / Register model
        """
        pass
    
    @abstractmethod
    async def load_model(
        self,
        model_version: str
    ) -> None:
        """
        加载指定版本模型 / Load specific model version
        """
        pass
    
    @abstractmethod
    async def compare_models(
        self,
        model_versions: List[str],
        test_data: OHLCVData
    ) -> dict:
        """
        比较模型版本 / Compare model versions
        """
        pass
```

#### K-Line Tokenizer

```python
class KLineTokenizer:
    """
    K线分词器 / K-Line Tokenizer
    将OHLCV数据转换为离散token序列
    Converts OHLCV data to discrete token sequences
    """
    
    def __init__(self, vocab_size: int = 1024):
        self.vocab_size = vocab_size
        self.price_bins = None
        self.volume_bins = None
    
    def fit(self, historical_data: OHLCVData) -> None:
        """
        拟合分词器 / Fit tokenizer on historical data
        """
        pass
    
    def tokenize(self, data: OHLCVData) -> np.ndarray:
        """
        将OHLCV转换为token序列 / Convert OHLCV to token sequence
        Returns: shape (seq_len, 5) - tokens for O,H,L,C,V
        """
        pass
    
    def detokenize(self, tokens: np.ndarray) -> OHLCVData:
        """
        将token序列还原为OHLCV / Convert tokens back to OHLCV
        """
        pass
```

### 2. RD-Agent Service (RD-Agent服务)

#### Interface Definition

```python
from enum import Enum
from typing import Dict, Any, Optional

class PipelineStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class TrainingConfig:
    """
    训练配置 / Training Configuration
    """
    data_version: str
    model_type: str
    hyperparameter_space: Dict[str, Any]
    max_trials: int = 100
    optimization_metric: str = "sharpe_ratio"
    early_stopping_rounds: int = 10

@dataclass
class TrainingResult:
    """
    训练结果 / Training Result
    """
    run_id: str
    model_version: str
    best_params: Dict[str, Any]
    metrics: Dict[str, float]
    artifacts_path: str
    training_duration_seconds: float

class RDAgentInterface(ABC):
    """
    RD-Agent自动化训练接口 / RD-Agent AutoML Interface
    """
    
    @abstractmethod
    async def start_automl_pipeline(
        self,
        config: TrainingConfig
    ) -> str:
        """
        启动AutoML管道 / Start AutoML pipeline
        Returns: pipeline_id
        """
        pass
    
    @abstractmethod
    async def get_pipeline_status(
        self,
        pipeline_id: str
    ) -> PipelineStatus:
        """
        获取管道状态 / Get pipeline status
        """
        pass
    
    @abstractmethod
    async def get_training_result(
        self,
        pipeline_id: str
    ) -> TrainingResult:
        """
        获取训练结果 / Get training result
        """
        pass
    
    @abstractmethod
    async def schedule_retraining(
        self,
        config: TrainingConfig,
        cron_expression: str
    ) -> str:
        """
        配置定期再训练 / Schedule periodic retraining
        Returns: dag_id
        """
        pass
```

### 3. Vault Client (Vault客户端)

#### Interface Definition

```python
from typing import Optional, List

@dataclass
class SecretMetadata:
    """
    密钥元数据 / Secret Metadata
    """
    path: str
    version: int
    created_at: datetime
    updated_at: datetime
    created_by: str

class VaultClientInterface(ABC):
    """
    Vault客户端接口 / Vault Client Interface
    """
    
    @abstractmethod
    async def get_secret(
        self,
        path: str,
        version: Optional[int] = None
    ) -> dict:
        """
        获取密钥 / Get secret
        """
        pass
    
    @abstractmethod
    async def put_secret(
        self,
        path: str,
        data: dict
    ) -> SecretMetadata:
        """
        存储密钥 / Store secret
        """
        pass
    
    @abstractmethod
    async def rotate_secret(
        self,
        path: str,
        new_data: dict
    ) -> SecretMetadata:
        """
        轮换密钥 / Rotate secret
        """
        pass
    
    @abstractmethod
    async def list_secrets(
        self,
        path_prefix: str
    ) -> List[str]:
        """
        列出密钥 / List secrets
        """
        pass
    
    @abstractmethod
    async def revoke_access(
        self,
        user_id: str
    ) -> None:
        """
        撤销用户访问 / Revoke user access
        """
        pass
```

### 4. Code Sandbox (代码沙箱)

#### Interface Definition

```python
from enum import Enum

class AnalysisResult(Enum):
    PASSED = "passed"
    REJECTED = "rejected"
    FLAGGED = "flagged"

@dataclass
class SecurityFinding:
    """
    安全发现 / Security Finding
    """
    severity: str  # 'critical', 'high', 'medium', 'low'
    category: str  # 'dangerous_function', 'network_access', 'file_access'
    line_number: int
    code_snippet: str
    description: str

@dataclass
class SecurityReport:
    """
    安全报告 / Security Report
    """
    result: AnalysisResult
    findings: List[SecurityFinding]
    analyzed_at: datetime
    code_hash: str

@dataclass
class ExecutionResult:
    """
    执行结果 / Execution Result
    """
    execution_id: str
    status: str  # 'success', 'error', 'timeout'
    output: Any
    error_message: Optional[str]
    execution_time_seconds: float
    resource_usage: dict

class CodeSandboxInterface(ABC):
    """
    代码沙箱接口 / Code Sandbox Interface
    """
    
    @abstractmethod
    async def analyze_code(
        self,
        code: str
    ) -> SecurityReport:
        """
        静态分析代码 / Static analysis of code
        """
        pass
    
    @abstractmethod
    async def execute_code(
        self,
        code: str,
        inputs: dict,
        timeout_seconds: int = 300,
        memory_limit_mb: int = 4096
    ) -> ExecutionResult:
        """
        在沙箱中执行代码 / Execute code in sandbox
        """
        pass
    
    @abstractmethod
    async def get_sandbox_status(self) -> dict:
        """
        获取沙箱状态 / Get sandbox status
        """
        pass
```

## Data Models

### Database Schema

```sql
-- Kronos模型注册表 / Kronos Model Registry
CREATE TABLE kronos_models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_version VARCHAR(100) NOT NULL UNIQUE,
    mlflow_run_id VARCHAR(100) NOT NULL,
    training_data_version VARCHAR(100) NOT NULL,
    hyperparameters JSONB NOT NULL,
    metrics JSONB NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    deleted_at TIMESTAMPTZ,
    CONSTRAINT chk_kronos_status CHECK (status IN ('active', 'archived', 'deprecated'))
);

CREATE INDEX idx_kronos_models_version ON kronos_models(model_version);
CREATE INDEX idx_kronos_models_status ON kronos_models(status) WHERE deleted_at IS NULL;

-- RD-Agent训练管道 / RD-Agent Training Pipeline
CREATE TABLE training_pipelines (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pipeline_id VARCHAR(100) NOT NULL UNIQUE,
    config JSONB NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    result JSONB,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    CONSTRAINT chk_pipeline_status CHECK (status IN ('pending', 'running', 'completed', 'failed'))
);

CREATE INDEX idx_training_pipelines_status ON training_pipelines(status);
CREATE INDEX idx_training_pipelines_created ON training_pipelines(created_at DESC);

-- 定期再训练配置 / Scheduled Retraining Config
CREATE TABLE retraining_schedules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dag_id VARCHAR(100) NOT NULL UNIQUE,
    config JSONB NOT NULL,
    cron_expression VARCHAR(100) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,
    last_run_at TIMESTAMPTZ,
    next_run_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id)
);

-- 密钥访问审计日志 / Secret Access Audit Log
CREATE TABLE secret_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    secret_path VARCHAR(500) NOT NULL,
    operation VARCHAR(20) NOT NULL,
    accessor_id UUID NOT NULL,
    accessor_type VARCHAR(50) NOT NULL,
    success BOOLEAN NOT NULL,
    error_message TEXT,
    client_ip VARCHAR(45),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_secret_operation CHECK (operation IN ('read', 'write', 'delete', 'rotate', 'list'))
);

CREATE INDEX idx_secret_audit_accessor ON secret_audit_logs(accessor_id);
CREATE INDEX idx_secret_audit_path ON secret_audit_logs(secret_path);
CREATE INDEX idx_secret_audit_created ON secret_audit_logs(created_at DESC);

-- 代码执行审计日志 / Code Execution Audit Log
CREATE TABLE code_execution_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id VARCHAR(100) NOT NULL UNIQUE,
    user_id UUID NOT NULL REFERENCES users(id),
    code_hash VARCHAR(64) NOT NULL,
    analysis_result VARCHAR(20) NOT NULL,
    security_findings JSONB,
    execution_status VARCHAR(20),
    execution_time_seconds FLOAT,
    resource_usage JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_analysis_result CHECK (analysis_result IN ('passed', 'rejected', 'flagged')),
    CONSTRAINT chk_execution_status CHECK (execution_status IN ('success', 'error', 'timeout', 'not_executed'))
);

CREATE INDEX idx_code_execution_user ON code_execution_logs(user_id);
CREATE INDEX idx_code_execution_created ON code_execution_logs(created_at DESC);
CREATE INDEX idx_code_execution_hash ON code_execution_logs(code_hash);
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, the following correctness properties have been identified:

### Property 1: Kronos Prediction Pipeline Consistency

*For any* valid OHLCV data input, the Kronos adapter should:
1. Successfully tokenize the data using K-Line tokenizer
2. Return a valid PredictionSignal with all required fields
3. Complete the prediction within 100ms

**Validates: Requirements 1.1, 1.2, 1.3**

### Property 2: Low Confidence Signal Flagging

*For any* prediction where confidence score is below the configured threshold, the resulting signal should have `is_low_confidence` set to True.

**Validates: Requirements 1.4**

### Property 3: Model Registration and Retrieval Round-Trip

*For any* registered Kronos model, loading that model by version should return a model that produces identical predictions for the same input data.

**Validates: Requirements 2.1, 2.2**

### Property 4: Model Comparison Consistency

*For any* set of model versions compared on the same test dataset, the comparison metrics should be deterministic and reproducible.

**Validates: Requirements 2.3**

### Property 5: AutoML Pipeline Completeness

*For any* successfully completed AutoML pipeline, all steps (preprocessing, feature selection, training, evaluation) should have been executed and logged to MLflow.

**Validates: Requirements 3.1, 3.2, 3.3, 3.4**

### Property 6: Scheduled Retraining DAG Creation

*For any* valid retraining configuration with cron expression, an Airflow DAG should be created that triggers at the specified schedule.

**Validates: Requirements 4.1, 4.2, 4.3, 4.4**

### Property 7: Secret Storage and Retrieval Round-Trip

*For any* secret stored in Vault, retrieving that secret should return the exact same data that was stored.

**Validates: Requirements 5.1, 5.2**

### Property 8: Secret Access Audit Completeness

*For any* secret access operation (read, write, rotate), an audit log entry should be created with accessor identity, path, operation type, and timestamp.

**Validates: Requirements 5.3, 10.1**

### Property 9: RBAC Policy Enforcement

*For any* user attempting to access a secret, the access should be granted only if the user's role has permission for that secret path.

**Validates: Requirements 6.2, 6.3, 6.4**

### Property 10: Static Analysis Dangerous Pattern Detection

*For any* code containing dangerous patterns (os.system, eval, exec, subprocess, network access, unauthorized file access), static analysis should detect and report all violations.

**Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5**

### Property 11: Runtime Isolation Enforcement

*For any* code executed in the sandbox:
1. It should run in an isolated Docker container
2. Resource limits (CPU, memory, time) should be enforced
3. Network access should be blocked
4. Container should be destroyed after execution

**Validates: Requirements 8.1, 8.2, 8.3, 8.4, 8.5**

### Property 12: Sandbox Metrics Availability

*For any* running sandbox, metrics (active containers, resource utilization, queue depth) should be available via the status endpoint.

**Validates: Requirements 9.1, 9.4**

### Property 13: Code Execution Audit Completeness

*For any* code execution in the sandbox, an audit log should be created with user ID, code hash, execution result, and resource usage.

**Validates: Requirements 10.2**

### Property 14: Audit Log Filtering and Export

*For any* audit log query with filters (user, time range, operation type), the results should contain only matching records, and export should produce valid CSV/JSON.

**Validates: Requirements 10.3, 10.4**

## Error Handling

### Error Categories

```python
from src.core.exceptions import QuantPlatformError

class KronosError(QuantPlatformError):
    """Kronos模型相关错误 / Kronos model related errors"""
    pass

class KronosModelNotFoundError(KronosError):
    """模型未找到 / Model not found"""
    error_code = "KRONOS_MODEL_NOT_FOUND"

class KronosPredictionTimeoutError(KronosError):
    """预测超时 / Prediction timeout"""
    error_code = "KRONOS_PREDICTION_TIMEOUT"

class RDAgentError(QuantPlatformError):
    """RD-Agent相关错误 / RD-Agent related errors"""
    pass

class TrainingPipelineFailedError(RDAgentError):
    """训练管道失败 / Training pipeline failed"""
    error_code = "TRAINING_PIPELINE_FAILED"

class VaultError(QuantPlatformError):
    """Vault相关错误 / Vault related errors"""
    pass

class VaultConnectionError(VaultError):
    """Vault连接失败 / Vault connection failed"""
    error_code = "VAULT_CONNECTION_ERROR"

class VaultAccessDeniedError(VaultError):
    """Vault访问被拒绝 / Vault access denied"""
    error_code = "VAULT_ACCESS_DENIED"

class SandboxError(QuantPlatformError):
    """沙箱相关错误 / Sandbox related errors"""
    pass

class CodeRejectedError(SandboxError):
    """代码被拒绝 / Code rejected"""
    error_code = "CODE_REJECTED"

class ExecutionTimeoutError(SandboxError):
    """执行超时 / Execution timeout"""
    error_code = "EXECUTION_TIMEOUT"

class ResourceLimitExceededError(SandboxError):
    """资源限制超出 / Resource limit exceeded"""
    error_code = "RESOURCE_LIMIT_EXCEEDED"
```

### Error Handling Strategy

1. **Kronos Adapter**: 模型不可用时返回错误并建议重试，记录失败日志
2. **RD-Agent**: 训练失败时保留当前生产模型，发送告警通知
3. **Vault Client**: 连接失败时使用缓存凭证（有限TTL），告警运维团队
4. **Code Sandbox**: 静态分析失败时拒绝执行，运行时错误时终止容器并清理

## Testing Strategy

### Dual Testing Approach

本模块采用单元测试和属性测试相结合的测试策略：

- **单元测试**: 验证具体示例、边界情况和错误条件
- **属性测试**: 验证应在所有输入上成立的通用属性

### Property-Based Testing Framework

使用 **Hypothesis** 作为属性测试库，配置每个属性测试运行至少100次迭代。

### Test Structure

```
tests/
├── unit/
│   ├── adapters/
│   │   └── models/
│   │       ├── test_kronos_adapter.py
│   │       └── test_rd_agent_adapter.py
│   ├── services/
│   │   ├── test_vault_client.py
│   │   └── test_code_sandbox.py
│   └── core/
│       └── test_kline_tokenizer.py
├── integration/
│   ├── test_kronos_mlflow_integration.py
│   ├── test_rdagent_airflow_integration.py
│   ├── test_vault_integration.py
│   └── test_sandbox_docker_integration.py
└── property/
    ├── test_kronos_properties.py
    ├── test_vault_properties.py
    └── test_sandbox_properties.py
```

### Property Test Annotations

每个属性测试必须使用以下格式标注：

```python
# **Feature: core-components-integration, Property 1: Kronos Prediction Pipeline Consistency**
@given(ohlcv_data=ohlcv_strategy())
@settings(max_examples=100)
def test_kronos_prediction_consistency(ohlcv_data):
    """
    Validates: Requirements 1.1, 1.2, 1.3
    """
    pass
```

### Key Test Scenarios

1. **Kronos Adapter**
   - 正常预测流程
   - 低置信度信号标记
   - 模型版本切换
   - 超时处理

2. **RD-Agent**
   - AutoML管道完整执行
   - 超参数搜索收敛
   - 定期再训练触发
   - 模型性能比较

3. **Vault Client**
   - 密钥存储和检索
   - RBAC权限验证
   - 密钥轮换
   - 审计日志记录

4. **Code Sandbox**
   - 危险模式检测
   - 资源限制执行
   - 网络隔离验证
   - 容器清理验证

