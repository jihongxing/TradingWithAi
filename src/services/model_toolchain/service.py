"""
轻量化模型工具链统一服务 / Lightweight Model Toolchain Unified Service

提供模型优化、导出、推理、缓存、监控的统一入口
Provides unified entry point for model optimization, export, inference, caching, monitoring
"""
import logging
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

import numpy as np

from .models import (
    OptimizationType,
    OptimizationConfig,
    OptimizedModel,
    ExportFormat,
    InferenceRequest,
    InferenceResponse,
    DriftMetrics,
    BenchmarkResult,
    CacheConfig,
)
from .optimizer.distillation import DistillationOptimizer
from .optimizer.pruning import PruningOptimizer
from .optimizer.quantization import QuantizationOptimizer
from .exporter.service import ModelExportService
from .inference.service import InferenceService
from .cache.manager import CacheManager
from .monitoring.drift import DriftMonitor
from .benchmark.service import BenchmarkService
from .audit.repository import AuditLogRepository


logger = logging.getLogger(__name__)


class ModelToolchainService:
    """
    轻量化模型工具链统一服务 / Lightweight Model Toolchain Unified Service
    
    整合所有子服务，提供统一的API
    Integrates all sub-services and provides unified API
    """
    
    def __init__(
        self,
        mlflow_client: Optional[Any] = None,
        redis_client: Optional[Any] = None,
        db_session: Optional[Any] = None,
        cache_config: Optional[CacheConfig] = None
    ):
        """
        初始化工具链服务 / Initialize toolchain service
        
        Args:
            mlflow_client: MLflow客户端 / MLflow client
            redis_client: Redis客户端 / Redis client
            db_session: 数据库会话 / Database session
            cache_config: 缓存配置 / Cache configuration
        """
        # 初始化优化器 / Initialize optimizers
        self._distillation = DistillationOptimizer(mlflow_client)
        self._pruning = PruningOptimizer(mlflow_client)
        self._quantization = QuantizationOptimizer(mlflow_client)
        
        # 初始化导出服务 / Initialize export service
        self._exporter = ModelExportService()
        
        # 初始化缓存管理器 / Initialize cache manager
        self._cache = CacheManager(config=cache_config)
        
        # 初始化推理服务 / Initialize inference service
        self._inference = InferenceService(cache_manager=self._cache)
        
        # 初始化监控服务 / Initialize monitoring services
        self._drift_monitor = DriftMonitor(inference_service=self._inference)
        self._benchmark = BenchmarkService(inference_service=self._inference)
        
        # 初始化审计日志 / Initialize audit log
        self._audit = AuditLogRepository(db_session)
        
        logger.info("ModelToolchainService initialized")

    
    # ============ Optimization Methods ============
    
    async def optimize(
        self,
        model_id: UUID,
        version: int,
        config: OptimizationConfig,
        training_data: Optional[np.ndarray] = None,
        user_id: Optional[UUID] = None
    ) -> OptimizedModel:
        """
        执行模型优化 / Execute model optimization
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            config: 优化配置 / Optimization config
            training_data: 训练/校准数据 / Training/calibration data
            user_id: 用户ID(用于审计) / User ID (for audit)
            
        Returns:
            OptimizedModel: 优化后的模型 / Optimized model
        """
        # 选择优化器 / Select optimizer
        if config.optimization_type == OptimizationType.DISTILLATION:
            result = await self._distillation.optimize(
                model_id, version, config, training_data=training_data
            )
        elif config.optimization_type == OptimizationType.PRUNING:
            result = await self._pruning.optimize(
                model_id, version, config, test_data=training_data
            )
        elif config.optimization_type == OptimizationType.QUANTIZATION:
            result = await self._quantization.optimize(
                model_id, version, config, calibration_data=training_data
            )
        else:
            raise ValueError(f"Unsupported optimization type: {config.optimization_type}")
        
        # 记录审计日志 / Log audit
        if user_id:
            await self._audit.log_operation(
                user_id=user_id,
                model_id=model_id,
                operation="optimize",
                details={
                    "optimization_type": config.optimization_type.value,
                    "precision": config.precision.value,
                    "result_id": str(result.id)
                },
                model_version=version
            )
        
        return result
    
    # ============ Inference Methods ============
    
    async def predict(
        self,
        request: InferenceRequest,
        user_id: Optional[UUID] = None
    ) -> InferenceResponse:
        """
        执行预测 / Execute prediction
        
        Args:
            request: 推理请求 / Inference request
            user_id: 用户ID(用于审计) / User ID (for audit)
            
        Returns:
            InferenceResponse: 推理响应 / Inference response
        """
        response = await self._inference.predict(request)
        
        # 记录审计日志 / Log audit
        if user_id:
            await self._audit.log_operation(
                user_id=user_id,
                model_id=request.model_id,
                operation="predict",
                details={
                    "latency_ms": response.latency_ms,
                    "cached": response.cached
                },
                model_version=request.model_version
            )
        
        return response
    
    # ============ Monitoring Methods ============
    
    async def check_drift(
        self,
        lightweight_model_id: UUID,
        lightweight_version: int,
        source_model_id: UUID,
        source_version: int,
        input_data: np.ndarray
    ) -> DriftMetrics:
        """
        检查模型漂移 / Check model drift
        """
        metrics = await self._drift_monitor.compare_predictions(
            lightweight_model_id, lightweight_version,
            source_model_id, source_version,
            input_data
        )
        
        # 检查是否超过阈值 / Check if threshold exceeded
        drift_detected = await self._drift_monitor.check_drift(metrics)
        
        # 如果检测到漂移，触发告警 / If drift detected, trigger alert
        if drift_detected:
            await self._drift_monitor.trigger_alert(metrics, ["email", "webhook"])
        
        # 保存记录 / Save record
        await self._drift_monitor.save_drift_record(metrics)
        
        return metrics
    
    async def run_benchmark(
        self,
        model_id: UUID,
        version: int,
        sample_data: np.ndarray,
        num_iterations: int = 1000
    ) -> BenchmarkResult:
        """
        运行基准测试 / Run benchmark
        """
        return await self._benchmark.run_benchmark(
            model_id, version, sample_data, num_iterations
        )
    
    # ============ Cache Methods ============
    
    async def invalidate_cache(
        self,
        model_id: UUID,
        version: Optional[int] = None
    ) -> int:
        """
        使缓存失效 / Invalidate cache
        """
        return await self._cache.invalidate(model_id, version)
    
    async def get_cache_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计 / Get cache statistics
        """
        stats = await self._cache.get_stats()
        return stats.model_dump()
