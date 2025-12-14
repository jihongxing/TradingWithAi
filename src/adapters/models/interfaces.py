"""
模型适配器接口定义 / Model Adapter Interface Definitions

定义Kronos适配器和RD-Agent服务的抽象接口
Defines abstract interfaces for Kronos adapter and RD-Agent service
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

import numpy as np


# ============================================================================
# Kronos Adapter Interfaces / Kronos适配器接口
# ============================================================================

@dataclass
class OHLCVData:
    """
    OHLCV市场数据 / OHLCV Market Data
    
    用于Kronos模型预测的输入数据格式
    Input data format for Kronos model prediction
    """
    symbol: str
    timestamps: List[datetime]
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray
    
    def __post_init__(self):
        """验证数据一致性 / Validate data consistency"""
        lengths = [
            len(self.timestamps),
            len(self.open),
            len(self.high),
            len(self.low),
            len(self.close),
            len(self.volume)
        ]
        if len(set(lengths)) != 1:
            raise ValueError(
                f"数据长度不一致 / Inconsistent data lengths: {lengths}"
            )


@dataclass
class PredictionSignal:
    """
    预测信号 / Prediction Signal
    
    Kronos模型预测输出的标准格式
    Standard format for Kronos model prediction output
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
    metadata: Dict[str, Any] = field(default_factory=dict)


class KronosAdapterInterface(ABC):
    """
    Kronos模型适配器接口 / Kronos Model Adapter Interface
    
    定义Kronos模型适配器必须实现的方法
    Defines methods that Kronos model adapter must implement
    """
    
    @abstractmethod
    async def predict(
        self,
        data: OHLCVData,
        model_version: Optional[str] = None
    ) -> PredictionSignal:
        """
        执行预测 / Execute prediction
        
        Args:
            data: OHLCV市场数据 / OHLCV market data
            model_version: 模型版本，None表示使用最新版本 / Model version, None for latest
        
        Returns:
            PredictionSignal: 预测信号 / Prediction signal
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
        
        Args:
            model_path: 模型文件路径 / Model file path
            metadata: 模型元数据 / Model metadata
        
        Returns:
            str: 模型版本ID / Model version ID
        """
        pass
    
    @abstractmethod
    async def load_model(
        self,
        model_version: str
    ) -> None:
        """
        加载指定版本模型 / Load specific model version
        
        Args:
            model_version: 模型版本 / Model version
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
        
        Args:
            model_versions: 要比较的模型版本列表 / Model versions to compare
            test_data: 测试数据 / Test data
        
        Returns:
            dict: 比较结果，包含各版本的性能指标 / Comparison results with metrics
        """
        pass
    
    @abstractmethod
    async def list_models(self) -> List[dict]:
        """
        列出所有注册的模型 / List all registered models
        
        Returns:
            List[dict]: 模型列表 / Model list
        """
        pass


# ============================================================================
# RD-Agent Service Interfaces / RD-Agent服务接口
# ============================================================================

class PipelineStatus(Enum):
    """
    管道状态枚举 / Pipeline Status Enum
    """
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
    
    定义RD-Agent服务必须实现的方法
    Defines methods that RD-Agent service must implement
    """
    
    @abstractmethod
    async def start_automl_pipeline(
        self,
        config: TrainingConfig
    ) -> str:
        """
        启动AutoML管道 / Start AutoML pipeline
        
        Args:
            config: 训练配置 / Training configuration
        
        Returns:
            str: 管道ID / Pipeline ID
        """
        pass
    
    @abstractmethod
    async def get_pipeline_status(
        self,
        pipeline_id: str
    ) -> PipelineStatus:
        """
        获取管道状态 / Get pipeline status
        
        Args:
            pipeline_id: 管道ID / Pipeline ID
        
        Returns:
            PipelineStatus: 管道状态 / Pipeline status
        """
        pass
    
    @abstractmethod
    async def get_training_result(
        self,
        pipeline_id: str
    ) -> TrainingResult:
        """
        获取训练结果 / Get training result
        
        Args:
            pipeline_id: 管道ID / Pipeline ID
        
        Returns:
            TrainingResult: 训练结果 / Training result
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
        
        Args:
            config: 训练配置 / Training configuration
            cron_expression: Cron表达式 / Cron expression
        
        Returns:
            str: DAG ID / DAG ID
        """
        pass


# ============================================================================
# Vault Client Interfaces / Vault客户端接口
# ============================================================================

@dataclass
class VaultSecretMetadata:
    """
    Vault密钥元数据 / Vault Secret Metadata
    """
    path: str
    version: int
    created_at: datetime
    updated_at: datetime
    created_by: str


class VaultClientInterface(ABC):
    """
    Vault客户端接口 / Vault Client Interface
    
    定义HashiCorp Vault客户端必须实现的方法
    Defines methods that Vault client must implement
    """
    
    @abstractmethod
    async def get_secret(
        self,
        path: str,
        version: Optional[int] = None
    ) -> dict:
        """
        获取密钥 / Get secret
        
        Args:
            path: 密钥路径 / Secret path
            version: 版本号，None表示最新版本 / Version, None for latest
        
        Returns:
            dict: 密钥数据 / Secret data
        """
        pass
    
    @abstractmethod
    async def put_secret(
        self,
        path: str,
        data: dict
    ) -> VaultSecretMetadata:
        """
        存储密钥 / Store secret
        
        Args:
            path: 密钥路径 / Secret path
            data: 密钥数据 / Secret data
        
        Returns:
            VaultSecretMetadata: 密钥元数据 / Secret metadata
        """
        pass
    
    @abstractmethod
    async def rotate_secret(
        self,
        path: str,
        new_data: dict
    ) -> VaultSecretMetadata:
        """
        轮换密钥 / Rotate secret
        
        Args:
            path: 密钥路径 / Secret path
            new_data: 新密钥数据 / New secret data
        
        Returns:
            VaultSecretMetadata: 密钥元数据 / Secret metadata
        """
        pass
    
    @abstractmethod
    async def list_secrets(
        self,
        path_prefix: str
    ) -> List[str]:
        """
        列出密钥 / List secrets
        
        Args:
            path_prefix: 路径前缀 / Path prefix
        
        Returns:
            List[str]: 密钥路径列表 / Secret path list
        """
        pass
    
    @abstractmethod
    async def revoke_access(
        self,
        user_id: str
    ) -> None:
        """
        撤销用户访问 / Revoke user access
        
        Args:
            user_id: 用户ID / User ID
        """
        pass


# ============================================================================
# Code Sandbox Interfaces / 代码沙箱接口
# ============================================================================

class AnalysisResultEnum(Enum):
    """
    分析结果枚举 / Analysis Result Enum
    """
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
    result: AnalysisResultEnum
    findings: List[SecurityFinding]
    analyzed_at: datetime
    code_hash: str


@dataclass
class SandboxExecutionResult:
    """
    沙箱执行结果 / Sandbox Execution Result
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
    
    定义代码沙箱必须实现的方法
    Defines methods that code sandbox must implement
    """
    
    @abstractmethod
    async def analyze_code(
        self,
        code: str
    ) -> SecurityReport:
        """
        静态分析代码 / Static analysis of code
        
        Args:
            code: 源代码 / Source code
        
        Returns:
            SecurityReport: 安全报告 / Security report
        """
        pass
    
    @abstractmethod
    async def execute_code(
        self,
        code: str,
        inputs: dict,
        timeout_seconds: int = 300,
        memory_limit_mb: int = 4096
    ) -> SandboxExecutionResult:
        """
        在沙箱中执行代码 / Execute code in sandbox
        
        Args:
            code: 源代码 / Source code
            inputs: 输入参数 / Input parameters
            timeout_seconds: 超时时间(秒) / Timeout in seconds
            memory_limit_mb: 内存限制(MB) / Memory limit in MB
        
        Returns:
            SandboxExecutionResult: 执行结果 / Execution result
        """
        pass
    
    @abstractmethod
    async def get_sandbox_status(self) -> dict:
        """
        获取沙箱状态 / Get sandbox status
        
        Returns:
            dict: 沙箱状态信息 / Sandbox status information
        """
        pass
