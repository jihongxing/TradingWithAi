"""
模型服务接口定义 / Model Service Interface Definitions

定义模型管理相关的抽象接口
Defines abstract interfaces for model management
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
from uuid import UUID

import numpy as np
import pandas as pd

from .models import (
    ModelStage,
    QuantizationPrecision,
    ModelMetadata,
    ExperimentRun,
    RegisteredModel,
    ModelVersion,
    ModelPrediction,
    BatchPredictionResult,
    BenchmarkResult,
    QuantizationResult,
    ModelDeployment,
    AsyncJob,
    AsyncJobStatus,
)


class IExperimentService(ABC):
    """
    实验服务接口 / Experiment Service Interface
    
    定义实验跟踪相关的操作
    Defines operations for experiment tracking
    """
    
    @abstractmethod
    async def create_run(
        self,
        experiment_name: str,
        tags: Optional[Dict[str, str]] = None
    ) -> ExperimentRun:
        """
        创建实验运行 / Create experiment run
        
        Args:
            experiment_name: 实验名称 / Experiment name
            tags: 标签 / Tags
            
        Returns:
            ExperimentRun: 创建的运行记录 / Created run record
        """
        pass
    
    @abstractmethod
    async def log_metrics(
        self,
        run_id: UUID,
        metrics: Dict[str, float],
        step: Optional[int] = None
    ) -> None:
        """
        记录指标 / Log metrics
        
        Args:
            run_id: 运行ID / Run ID
            metrics: 指标字典 / Metrics dictionary
            step: 步骤号 / Step number
        """
        pass
    
    @abstractmethod
    async def log_params(
        self,
        run_id: UUID,
        params: Dict[str, Any]
    ) -> None:
        """
        记录参数 / Log parameters
        
        Args:
            run_id: 运行ID / Run ID
            params: 参数字典 / Parameters dictionary
        """
        pass
    
    @abstractmethod
    async def log_artifact(
        self,
        run_id: UUID,
        artifact_path: str,
        artifact_name: Optional[str] = None
    ) -> str:
        """
        记录产物 / Log artifact
        
        Args:
            run_id: 运行ID / Run ID
            artifact_path: 产物本地路径 / Local artifact path
            artifact_name: 产物名称 / Artifact name
            
        Returns:
            str: 产物存储URI / Artifact storage URI
        """
        pass
    
    @abstractmethod
    async def end_run(
        self,
        run_id: UUID,
        status: str = "completed"
    ) -> ExperimentRun:
        """
        结束运行 / End run
        
        Args:
            run_id: 运行ID / Run ID
            status: 结束状态 / End status
            
        Returns:
            ExperimentRun: 更新后的运行记录 / Updated run record
        """
        pass
    
    @abstractmethod
    async def list_runs(
        self,
        experiment_name: str,
        filter_string: Optional[str] = None,
        order_by: Optional[str] = None,
        max_results: int = 100
    ) -> List[ExperimentRun]:
        """
        列出运行记录 / List runs
        
        Args:
            experiment_name: 实验名称 / Experiment name
            filter_string: 过滤条件 / Filter string
            order_by: 排序字段 / Order by field
            max_results: 最大结果数 / Max results
            
        Returns:
            List[ExperimentRun]: 运行记录列表 / List of runs
        """
        pass
    
    @abstractmethod
    async def get_run(self, run_id: UUID) -> Optional[ExperimentRun]:
        """
        获取运行记录 / Get run
        
        Args:
            run_id: 运行ID / Run ID
            
        Returns:
            Optional[ExperimentRun]: 运行记录 / Run record
        """
        pass


class IModelRegistryService(ABC):
    """
    模型注册服务接口 / Model Registry Service Interface
    
    定义模型注册和版本管理相关的操作
    Defines operations for model registration and version management
    """
    
    @abstractmethod
    async def register_model(
        self,
        name: str,
        artifact_uri: str,
        metadata: ModelMetadata,
        run_id: Optional[UUID] = None,
        description: str = ""
    ) -> ModelVersion:
        """
        注册模型 / Register model
        
        Args:
            name: 模型名称 / Model name
            artifact_uri: 产物URI / Artifact URI
            metadata: 元数据(必须包含data_version和code_version) / Metadata
            run_id: 关联的运行ID / Associated run ID
            description: 描述 / Description
            
        Returns:
            ModelVersion: 创建的模型版本 / Created model version
            
        Raises:
            ModelValidationError: 元数据验证失败 / Metadata validation failed
        """
        pass
    
    @abstractmethod
    async def get_model(self, name: str) -> Optional[RegisteredModel]:
        """
        获取模型 / Get model
        
        Args:
            name: 模型名称 / Model name
            
        Returns:
            Optional[RegisteredModel]: 模型记录 / Model record
        """
        pass
    
    @abstractmethod
    async def get_model_version(
        self,
        name: str,
        version: int
    ) -> Optional[ModelVersion]:
        """
        获取模型版本 / Get model version
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            
        Returns:
            Optional[ModelVersion]: 模型版本 / Model version
        """
        pass
    
    @abstractmethod
    async def list_models(
        self,
        filter_string: Optional[str] = None,
        max_results: int = 100
    ) -> List[RegisteredModel]:
        """
        列出模型 / List models
        
        Args:
            filter_string: 过滤条件 / Filter string
            max_results: 最大结果数 / Max results
            
        Returns:
            List[RegisteredModel]: 模型列表 / List of models
        """
        pass
    
    @abstractmethod
    async def list_model_versions(
        self,
        name: str,
        stage: Optional[ModelStage] = None,
        max_results: int = 100
    ) -> List[ModelVersion]:
        """
        列出模型版本 / List model versions
        
        Args:
            name: 模型名称 / Model name
            stage: 阶段过滤 / Stage filter
            max_results: 最大结果数 / Max results
            
        Returns:
            List[ModelVersion]: 版本列表 / List of versions
        """
        pass
    
    @abstractmethod
    async def transition_stage(
        self,
        name: str,
        version: int,
        stage: ModelStage,
        archive_existing: bool = True
    ) -> ModelVersion:
        """
        转换模型阶段 / Transition model stage
        
        有效的转换路径: None → Staging → Production
        Valid transition paths: None → Staging → Production
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            stage: 目标阶段 / Target stage
            archive_existing: 是否归档现有版本 / Archive existing version
            
        Returns:
            ModelVersion: 更新后的版本 / Updated version
            
        Raises:
            ModelStageTransitionError: 无效的阶段转换 / Invalid stage transition
        """
        pass
    
    @abstractmethod
    async def archive_model(
        self,
        name: str,
        version: int
    ) -> ModelVersion:
        """
        归档模型 / Archive model
        
        保留所有产物和元数据
        Preserves all artifacts and metadata
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            
        Returns:
            ModelVersion: 归档后的版本 / Archived version
        """
        pass
    
    @abstractmethod
    async def delete_model_version(
        self,
        name: str,
        version: int
    ) -> bool:
        """
        删除模型版本 / Delete model version
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass


class IInferenceService(ABC):
    """
    推理服务接口 / Inference Service Interface
    
    定义模型推理相关的操作
    Defines operations for model inference
    """
    
    @abstractmethod
    async def load_model(
        self,
        name: str,
        version: int,
        runtime: str = "onnx"
    ) -> bool:
        """
        加载模型到内存 / Load model to memory
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            runtime: 运行时(onnx/triton) / Runtime
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
    async def unload_model(
        self,
        name: str,
        version: int
    ) -> bool:
        """
        卸载模型 / Unload model
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
    async def predict(
        self,
        name: str,
        version: int,
        input_data: Union[Dict[str, Any], np.ndarray, pd.DataFrame]
    ) -> ModelPrediction:
        """
        单次预测 / Single prediction
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            input_data: 输入数据 / Input data
            
        Returns:
            ModelPrediction: 预测结果 / Prediction result
            
        Raises:
            ModelInferenceError: 推理失败 / Inference failed
        """
        pass
    
    @abstractmethod
    async def batch_predict(
        self,
        name: str,
        version: int,
        inputs: List[Union[Dict[str, Any], np.ndarray]],
        batch_size: int = 32,
        max_batch_size: int = 1000
    ) -> BatchPredictionResult:
        """
        批量预测 / Batch prediction
        
        支持部分失败处理，返回成功的预测和错误详情
        Supports partial failure handling, returns successful predictions and error details
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            inputs: 输入数据列表 / List of input data
            batch_size: 批次大小 / Batch size
            max_batch_size: 最大批次大小 / Max batch size
            
        Returns:
            BatchPredictionResult: 批量预测结果 / Batch prediction result
        """
        pass
    
    @abstractmethod
    async def submit_async_batch(
        self,
        name: str,
        version: int,
        inputs: List[Union[Dict[str, Any], np.ndarray]]
    ) -> AsyncJob:
        """
        提交异步批量预测 / Submit async batch prediction
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            inputs: 输入数据列表 / List of input data
            
        Returns:
            AsyncJob: 异步任务 / Async job
        """
        pass
    
    @abstractmethod
    async def get_job_status(self, job_id: UUID) -> Optional[AsyncJob]:
        """
        获取任务状态 / Get job status
        
        Args:
            job_id: 任务ID / Job ID
            
        Returns:
            Optional[AsyncJob]: 任务状态 / Job status
        """
        pass
    
    @abstractmethod
    async def is_model_loaded(self, name: str, version: int) -> bool:
        """
        检查模型是否已加载 / Check if model is loaded
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            
        Returns:
            bool: 是否已加载 / Is loaded
        """
        pass


class IOptimizationService(ABC):
    """
    优化服务接口 / Optimization Service Interface
    
    定义模型优化相关的操作
    Defines operations for model optimization
    """
    
    @abstractmethod
    async def export_onnx(
        self,
        name: str,
        version: int,
        optimization_level: int = 1,
        output_path: Optional[str] = None
    ) -> str:
        """
        导出ONNX模型 / Export ONNX model
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            optimization_level: 优化级别(0-2) / Optimization level
            output_path: 输出路径 / Output path
            
        Returns:
            str: ONNX模型路径 / ONNX model path
            
        Raises:
            ModelOptimizationError: 导出失败 / Export failed
        """
        pass
    
    @abstractmethod
    async def quantize(
        self,
        name: str,
        version: int,
        precision: QuantizationPrecision,
        accuracy_threshold: float = 0.01,
        calibration_data: Optional[np.ndarray] = None
    ) -> QuantizationResult:
        """
        量化模型 / Quantize model
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            precision: 目标精度 / Target precision
            accuracy_threshold: 准确率下降阈值 / Accuracy degradation threshold
            calibration_data: 校准数据 / Calibration data
            
        Returns:
            QuantizationResult: 量化结果 / Quantization result
        """
        pass
    
    @abstractmethod
    async def benchmark(
        self,
        name: str,
        version: int,
        sample_data: Union[np.ndarray, pd.DataFrame],
        num_iterations: int = 1000,
        warmup_iterations: int = 100
    ) -> BenchmarkResult:
        """
        基准测试 / Benchmark
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            sample_data: 样本数据 / Sample data
            num_iterations: 迭代次数 / Number of iterations
            warmup_iterations: 预热迭代次数 / Warmup iterations
            
        Returns:
            BenchmarkResult: 基准测试结果 / Benchmark result
        """
        pass
    
    @abstractmethod
    async def register_optimized_model(
        self,
        source_name: str,
        source_version: int,
        optimized_artifact_uri: str,
        optimization_metadata: Dict[str, Any]
    ) -> ModelVersion:
        """
        注册优化后的模型 / Register optimized model
        
        创建新版本并链接到原始版本
        Creates new version linked to original
        
        Args:
            source_name: 源模型名称 / Source model name
            source_version: 源版本号 / Source version number
            optimized_artifact_uri: 优化后产物URI / Optimized artifact URI
            optimization_metadata: 优化元数据 / Optimization metadata
            
        Returns:
            ModelVersion: 新模型版本 / New model version
        """
        pass


class ISerializationService(ABC):
    """
    序列化服务接口 / Serialization Service Interface
    
    定义数据序列化相关的操作
    Defines operations for data serialization
    """
    
    @abstractmethod
    def serialize(
        self,
        data: Union[pd.DataFrame, np.ndarray, Dict[str, Any]],
        schema: Optional[Dict[str, Any]] = None
    ) -> bytes:
        """
        序列化数据 / Serialize data
        
        支持DataFrame、ndarray和Dict类型
        Supports DataFrame, ndarray and Dict types
        
        Args:
            data: 要序列化的数据 / Data to serialize
            schema: 数据模式 / Data schema
            
        Returns:
            bytes: 序列化后的字节 / Serialized bytes
            
        Raises:
            ModelSerializationError: 序列化失败 / Serialization failed
        """
        pass
    
    @abstractmethod
    def deserialize(
        self,
        data: bytes,
        target_type: str = "dict",
        schema: Optional[Dict[str, Any]] = None
    ) -> Union[pd.DataFrame, np.ndarray, Dict[str, Any]]:
        """
        反序列化数据 / Deserialize data
        
        Args:
            data: 序列化的字节 / Serialized bytes
            target_type: 目标类型(dict/dataframe/ndarray) / Target type
            schema: 数据模式 / Data schema
            
        Returns:
            Union[pd.DataFrame, np.ndarray, Dict[str, Any]]: 反序列化的数据 / Deserialized data
            
        Raises:
            ModelSerializationError: 反序列化失败 / Deserialization failed
        """
        pass
    
    @abstractmethod
    def serialize_timestamp(self, dt: datetime) -> str:
        """
        序列化时间戳为ISO 8601格式 / Serialize timestamp to ISO 8601 format
        
        Args:
            dt: 日期时间 / Datetime
            
        Returns:
            str: ISO 8601格式字符串 / ISO 8601 format string
        """
        pass
    
    @abstractmethod
    def deserialize_timestamp(self, timestamp_str: str) -> datetime:
        """
        反序列化ISO 8601时间戳 / Deserialize ISO 8601 timestamp
        
        Args:
            timestamp_str: ISO 8601格式字符串 / ISO 8601 format string
            
        Returns:
            datetime: 日期时间 / Datetime
        """
        pass
    
    @abstractmethod
    def validate_schema(
        self,
        data: Dict[str, Any],
        schema: Dict[str, Any]
    ) -> List[str]:
        """
        验证数据模式 / Validate data schema
        
        Args:
            data: 要验证的数据 / Data to validate
            schema: 数据模式 / Data schema
            
        Returns:
            List[str]: 验证错误列表(空列表表示验证通过) / Validation errors
        """
        pass


class ICacheService(ABC):
    """
    缓存服务接口 / Cache Service Interface
    
    定义预测缓存相关的操作
    Defines operations for prediction caching
    """
    
    @abstractmethod
    async def get(
        self,
        model_id: UUID,
        version: int,
        input_hash: str
    ) -> Optional[Dict[str, Any]]:
        """
        获取缓存 / Get cache
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            input_hash: 输入哈希 / Input hash
            
        Returns:
            Optional[Dict[str, Any]]: 缓存的预测结果 / Cached prediction
        """
        pass
    
    @abstractmethod
    async def set(
        self,
        model_id: UUID,
        version: int,
        input_hash: str,
        prediction: Dict[str, Any],
        ttl_seconds: Optional[int] = None
    ) -> bool:
        """
        设置缓存 / Set cache
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            input_hash: 输入哈希 / Input hash
            prediction: 预测结果 / Prediction result
            ttl_seconds: 过期时间(秒) / TTL in seconds
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
    async def invalidate(
        self,
        model_id: UUID,
        version: Optional[int] = None
    ) -> int:
        """
        使缓存失效 / Invalidate cache
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号(可选，不指定则清除所有版本) / Version number
            
        Returns:
            int: 清除的缓存数量 / Number of invalidated entries
        """
        pass
    
    @abstractmethod
    async def get_hit_rate(self) -> float:
        """
        获取缓存命中率 / Get cache hit rate
        
        Returns:
            float: 命中率(0-1) / Hit rate
        """
        pass
    
    @abstractmethod
    def generate_cache_key(
        self,
        model_id: UUID,
        version: int,
        input_data: Union[Dict[str, Any], np.ndarray, pd.DataFrame]
    ) -> str:
        """
        生成缓存键 / Generate cache key
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            input_data: 输入数据 / Input data
            
        Returns:
            str: 缓存键 / Cache key
        """
        pass
