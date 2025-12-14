"""
轻量化模型工具链接口定义 / Lightweight Model Toolchain Interface Definitions

定义模型优化、导出、推理、缓存、监控相关的抽象接口
Defines abstract interfaces for model optimization, export, inference, caching, monitoring
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple, Union
from uuid import UUID

import numpy as np
import pandas as pd

from .models import (
    OptimizationType,
    QuantizationPrecision,
    ExportFormat,
    CacheLevel,
    OptimizationConfig,
    OptimizedModel,
    InferenceRequest,
    InferenceResponse,
    DriftMetrics,
    BenchmarkResult,
    CacheStats,
    AuditLogEntry,
    HealthStatus,
)


class ModelOptimizerInterface(ABC):
    """
    模型优化器接口 / Model Optimizer Interface
    
    定义模型优化相关的操作
    Defines operations for model optimization
    """
    
    @abstractmethod
    async def load_source_model(
        self,
        model_id: UUID,
        version: int
    ) -> Any:
        """
        从MLflow加载源模型 / Load source model from MLflow
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            
        Returns:
            Any: 加载的模型对象 / Loaded model object
        """
        pass
    
    @abstractmethod
    async def distill(
        self,
        model_id: UUID,
        version: int,
        config: OptimizationConfig,
        training_data: np.ndarray
    ) -> OptimizedModel:
        """
        知识蒸馏 / Knowledge distillation
        
        Args:
            model_id: 源模型ID / Source model ID
            version: 源版本号 / Source version number
            config: 优化配置 / Optimization config
            training_data: 训练数据 / Training data
            
        Returns:
            OptimizedModel: 优化后的模型 / Optimized model
        """
        pass
    
    @abstractmethod
    async def prune(
        self,
        model_id: UUID,
        version: int,
        config: OptimizationConfig
    ) -> OptimizedModel:
        """
        模型剪枝 / Model pruning
        
        Args:
            model_id: 源模型ID / Source model ID
            version: 源版本号 / Source version number
            config: 优化配置 / Optimization config
            
        Returns:
            OptimizedModel: 优化后的模型 / Optimized model
        """
        pass
    
    @abstractmethod
    async def quantize(
        self,
        model_id: UUID,
        version: int,
        config: OptimizationConfig,
        calibration_data: Optional[np.ndarray] = None
    ) -> OptimizedModel:
        """
        模型量化 / Model quantization
        
        Args:
            model_id: 源模型ID / Source model ID
            version: 源版本号 / Source version number
            config: 优化配置 / Optimization config
            calibration_data: 校准数据 / Calibration data
            
        Returns:
            OptimizedModel: 优化后的模型 / Optimized model
        """
        pass

    
    @abstractmethod
    async def validate_accuracy(
        self,
        source_model: Any,
        optimized_model: Any,
        test_data: np.ndarray,
        tolerance: float
    ) -> Tuple[bool, float]:
        """
        验证优化后模型准确率 / Validate optimized model accuracy
        
        Args:
            source_model: 源模型 / Source model
            optimized_model: 优化后模型 / Optimized model
            test_data: 测试数据 / Test data
            tolerance: 容忍度 / Tolerance
            
        Returns:
            Tuple[bool, float]: (是否通过, 准确率下降) / (passed, accuracy degradation)
        """
        pass
    
    @abstractmethod
    async def register_optimized_model(
        self,
        optimized_model: OptimizedModel
    ) -> str:
        """
        注册优化后模型到MLflow / Register optimized model to MLflow
        
        Args:
            optimized_model: 优化后模型 / Optimized model
            
        Returns:
            str: MLflow运行ID / MLflow run ID
        """
        pass


class ModelExporterInterface(ABC):
    """
    模型导出器接口 / Model Exporter Interface
    
    定义模型导出相关的操作
    Defines operations for model export
    """
    
    @abstractmethod
    async def export_onnx(
        self,
        model: Any,
        input_shape: Tuple[int, ...],
        output_path: str,
        opset_version: int = 13
    ) -> str:
        """
        导出ONNX格式 / Export to ONNX format
        
        Args:
            model: PyTorch模型 / PyTorch model
            input_shape: 输入形状 / Input shape
            output_path: 输出路径 / Output path
            opset_version: ONNX opset版本 / ONNX opset version
            
        Returns:
            str: 导出文件路径 / Exported file path
        """
        pass

    
    @abstractmethod
    async def export_tensorrt(
        self,
        onnx_path: str,
        output_path: str,
        precision: QuantizationPrecision = QuantizationPrecision.FP16
    ) -> str:
        """
        导出TensorRT格式 / Export to TensorRT format
        
        Args:
            onnx_path: ONNX模型路径 / ONNX model path
            output_path: 输出路径 / Output path
            precision: 精度 / Precision
            
        Returns:
            str: 导出文件路径 / Exported file path
        """
        pass
    
    @abstractmethod
    async def export_torchscript(
        self,
        model: Any,
        output_path: str,
        use_trace: bool = True,
        example_input: Optional[Any] = None
    ) -> str:
        """
        导出TorchScript格式 / Export to TorchScript format
        
        Args:
            model: PyTorch模型 / PyTorch model
            output_path: 输出路径 / Output path
            use_trace: 使用trace还是script / Use trace or script
            example_input: 示例输入 / Example input
            
        Returns:
            str: 导出文件路径 / Exported file path
        """
        pass
    
    @abstractmethod
    async def validate_export(
        self,
        source_model: Any,
        exported_path: str,
        export_format: ExportFormat,
        test_input: np.ndarray
    ) -> bool:
        """
        验证导出模型输出一致性 / Validate exported model output consistency
        
        Args:
            source_model: 源模型 / Source model
            exported_path: 导出文件路径 / Exported file path
            export_format: 导出格式 / Export format
            test_input: 测试输入 / Test input
            
        Returns:
            bool: 是否一致 / Whether consistent
        """
        pass


class InferenceServiceInterface(ABC):
    """
    推理服务接口 / Inference Service Interface
    
    定义模型推理相关的操作
    Defines operations for model inference
    """

    
    @abstractmethod
    async def load_model(
        self,
        model_path: str,
        export_format: ExportFormat
    ) -> Any:
        """
        加载模型到内存 / Load model to memory
        
        Args:
            model_path: 模型路径 / Model path
            export_format: 导出格式 / Export format
            
        Returns:
            Any: 加载的运行时 / Loaded runtime
        """
        pass
    
    @abstractmethod
    async def predict(
        self,
        request: InferenceRequest
    ) -> InferenceResponse:
        """
        单次预测 / Single prediction
        
        Args:
            request: 推理请求 / Inference request
            
        Returns:
            InferenceResponse: 推理响应 / Inference response
        """
        pass
    
    @abstractmethod
    async def batch_predict(
        self,
        requests: List[InferenceRequest]
    ) -> List[InferenceResponse]:
        """
        批量预测 / Batch prediction
        
        Args:
            requests: 推理请求列表 / List of inference requests
            
        Returns:
            List[InferenceResponse]: 推理响应列表 / List of inference responses
        """
        pass
    
    @abstractmethod
    async def warmup(
        self,
        model_id: UUID,
        version: int,
        sample_input: np.ndarray
    ) -> float:
        """
        模型预热 / Model warmup
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            sample_input: 样本输入 / Sample input
            
        Returns:
            float: 预热耗时(毫秒) / Warmup time in ms
        """
        pass


class CacheManagerInterface(ABC):
    """
    缓存管理器接口 / Cache Manager Interface
    
    定义多级缓存管理相关的操作
    Defines operations for multi-level cache management
    """
    
    @abstractmethod
    async def get(
        self,
        model_id: UUID,
        version: int,
        input_hash: str
    ) -> Optional[Tuple[Dict[str, Any], CacheLevel]]:
        """
        获取缓存 / Get cache

        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            input_hash: 输入哈希 / Input hash
            
        Returns:
            Optional[Tuple[Dict[str, Any], CacheLevel]]: (缓存数据, 缓存级别) / (cached data, cache level)
        """
        pass
    
    @abstractmethod
    async def set(
        self,
        model_id: UUID,
        version: int,
        input_hash: str,
        prediction: Dict[str, Any],
        level: CacheLevel = CacheLevel.L1
    ) -> bool:
        """
        设置缓存 / Set cache
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            input_hash: 输入哈希 / Input hash
            prediction: 预测结果 / Prediction result
            level: 缓存级别 / Cache level
            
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
            version: 版本号(可选) / Version number (optional)
            
        Returns:
            int: 清除的缓存数量 / Number of invalidated entries
        """
        pass
    
    @abstractmethod
    async def get_stats(self) -> CacheStats:
        """
        获取缓存统计 / Get cache statistics
        
        Returns:
            CacheStats: 缓存统计 / Cache statistics
        """
        pass
    
    @abstractmethod
    def compute_input_hash(
        self,
        input_data: Union[Dict[str, Any], np.ndarray, pd.DataFrame]
    ) -> str:
        """
        计算输入数据哈希 / Compute input data hash
        
        Args:
            input_data: 输入数据 / Input data
            
        Returns:
            str: SHA256哈希 / SHA256 hash
        """
        pass



class DriftMonitorInterface(ABC):
    """
    漂移监控接口 / Drift Monitor Interface
    
    定义模型漂移检测相关的操作
    Defines operations for model drift detection
    """
    
    @abstractmethod
    async def compare_predictions(
        self,
        lightweight_model_id: UUID,
        lightweight_version: int,
        source_model_id: UUID,
        source_version: int,
        input_data: np.ndarray
    ) -> DriftMetrics:
        """
        比较轻量化模型与源模型预测 / Compare lightweight and source model predictions
        
        Args:
            lightweight_model_id: 轻量化模型ID / Lightweight model ID
            lightweight_version: 轻量化模型版本 / Lightweight model version
            source_model_id: 源模型ID / Source model ID
            source_version: 源模型版本 / Source model version
            input_data: 输入数据 / Input data
            
        Returns:
            DriftMetrics: 漂移指标 / Drift metrics
        """
        pass
    
    @abstractmethod
    async def check_drift(
        self,
        metrics: DriftMetrics,
        mae_threshold: float = 0.1,
        correlation_min: float = 0.9
    ) -> bool:
        """
        检查是否发生漂移 / Check if drift occurred
        
        Args:
            metrics: 漂移指标 / Drift metrics
            mae_threshold: MAE阈值 / MAE threshold
            correlation_min: 最低相关系数 / Minimum correlation
            
        Returns:
            bool: 是否发生漂移 / Whether drift occurred
        """
        pass
    
    @abstractmethod
    async def trigger_alert(
        self,
        metrics: DriftMetrics,
        channels: List[str]
    ) -> bool:
        """
        触发漂移告警 / Trigger drift alert
        
        Args:
            metrics: 漂移指标 / Drift metrics
            channels: 通知渠道 / Notification channels
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
    async def save_drift_record(
        self,
        metrics: DriftMetrics
    ) -> UUID:
        """
        保存漂移记录 / Save drift record
        
        Args:
            metrics: 漂移指标 / Drift metrics
            
        Returns:
            UUID: 记录ID / Record ID
        """
        pass
    
    @abstractmethod
    async def query_drift_history(
        self,
        model_id: UUID,
        start_time: datetime,
        end_time: datetime
    ) -> List[DriftMetrics]:
        """
        查询漂移历史 / Query drift history
        
        Args:
            model_id: 模型ID / Model ID
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            
        Returns:
            List[DriftMetrics]: 漂移记录列表 / List of drift records
        """
        pass



class BenchmarkServiceInterface(ABC):
    """
    基准测试服务接口 / Benchmark Service Interface
    
    定义模型性能基准测试相关的操作
    Defines operations for model performance benchmarking
    """
    
    @abstractmethod
    async def run_benchmark(
        self,
        model_id: UUID,
        version: int,
        sample_data: np.ndarray,
        num_iterations: int = 1000,
        warmup_iterations: int = 100
    ) -> BenchmarkResult:
        """
        运行基准测试 / Run benchmark
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            sample_data: 样本数据 / Sample data
            num_iterations: 迭代次数 / Number of iterations
            warmup_iterations: 预热迭代次数 / Warmup iterations
            
        Returns:
            BenchmarkResult: 基准测试结果 / Benchmark result
        """
        pass
    
    @abstractmethod
    async def compare_models(
        self,
        model_configs: List[Tuple[UUID, int]],
        sample_data: np.ndarray,
        num_iterations: int = 1000
    ) -> List[BenchmarkResult]:
        """
        比较多个模型性能 / Compare multiple models performance
        
        Args:
            model_configs: 模型配置列表 [(model_id, version), ...] / Model configs
            sample_data: 样本数据 / Sample data
            num_iterations: 迭代次数 / Number of iterations
            
        Returns:
            List[BenchmarkResult]: 基准测试结果列表 / List of benchmark results
        """
        pass
    
    @abstractmethod
    async def generate_report(
        self,
        results: List[BenchmarkResult]
    ) -> Dict[str, Any]:
        """
        生成比较报告 / Generate comparison report
        
        Args:
            results: 基准测试结果列表 / List of benchmark results
            
        Returns:
            Dict[str, Any]: 比较报告 / Comparison report
        """
        pass


class AuditLogServiceInterface(ABC):
    """
    审计日志服务接口 / Audit Log Service Interface
    
    定义操作审计日志相关的操作
    Defines operations for operation audit logging
    """
    
    @abstractmethod
    async def log_operation(
        self,
        user_id: UUID,
        model_id: UUID,
        operation: str,
        details: Dict[str, Any],
        model_version: Optional[int] = None,
        ip_address: Optional[str] = None
    ) -> UUID:
        """
        记录操作日志 / Log operation
        
        Args:
            user_id: 用户ID / User ID
            model_id: 模型ID / Model ID
            operation: 操作类型 / Operation type
            details: 操作详情 / Operation details
            model_version: 模型版本 / Model version
            ip_address: IP地址 / IP address
            
        Returns:
            UUID: 日志ID / Log ID
        """
        pass
    
    @abstractmethod
    async def query_logs(
        self,
        user_id: Optional[UUID] = None,
        model_id: Optional[UUID] = None,
        operation: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[AuditLogEntry], int]:
        """
        查询审计日志 / Query audit logs
        
        Args:
            user_id: 用户ID过滤 / User ID filter
            model_id: 模型ID过滤 / Model ID filter
            operation: 操作类型过滤 / Operation type filter
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            page: 页码 / Page number
            page_size: 每页大小 / Page size
            
        Returns:
            Tuple[List[AuditLogEntry], int]: (日志列表, 总数) / (logs, total)
        """
        pass
    
    @abstractmethod
    async def export_logs(
        self,
        logs: List[AuditLogEntry],
        format: str = "csv"
    ) -> bytes:
        """
        导出审计日志 / Export audit logs
        
        Args:
            logs: 日志列表 / Log list
            format: 导出格式(csv/pdf) / Export format
            
        Returns:
            bytes: 导出数据 / Exported data
        """
        pass
