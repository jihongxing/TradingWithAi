"""
模型优化器基类 / Model Optimizer Base Class

提供MLflow模型加载、注册和准确率验证功能
Provides MLflow model loading, registration and accuracy validation
"""
import logging
from abc import ABC, abstractmethod
from typing import Any, Optional, Tuple
from uuid import UUID

import numpy as np

from ..models import OptimizationConfig, OptimizedModel, OptimizationType
from ..exceptions import OptimizationError, ErrorCode


logger = logging.getLogger(__name__)


class BaseModelOptimizer(ABC):
    """
    模型优化器基类 / Model Optimizer Base Class
    
    提供模型优化的通用功能
    Provides common functionality for model optimization
    
    Attributes:
        mlflow_client: MLflow客户端 / MLflow client
    """
    
    def __init__(self, mlflow_client: Optional[Any] = None):
        """
        初始化优化器 / Initialize optimizer
        
        Args:
            mlflow_client: MLflow客户端 / MLflow client
        """
        self._mlflow_client = mlflow_client
    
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
            
        Raises:
            OptimizationError: 加载失败 / Load failed
        """
        try:
            if self._mlflow_client is None:
                raise OptimizationError(
                    message="MLflow client not configured",
                    code=ErrorCode.OPT_MODEL_LOAD_FAILED,
                    model_id=str(model_id)
                )

            
            # 构建模型URI / Build model URI
            model_uri = f"models:/{model_id}/{version}"
            logger.info(f"Loading model from MLflow: {model_uri}")
            
            # 加载模型 / Load model
            import mlflow
            model = mlflow.pytorch.load_model(model_uri)
            
            logger.info(f"Model loaded successfully: {model_id} v{version}")
            return model
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise OptimizationError(
                message=f"Failed to load model from MLflow: {str(e)}",
                code=ErrorCode.OPT_MODEL_LOAD_FAILED,
                model_id=str(model_id)
            )
    
    async def validate_accuracy(
        self,
        source_model: Any,
        optimized_model: Any,
        test_data: np.ndarray,
        tolerance: float
    ) -> Tuple[bool, float]:
        """
        验证优化后模型准确率 / Validate optimized model accuracy
        
        比较源模型和优化后模型的预测结果
        Compares predictions between source and optimized models
        
        Args:
            source_model: 源模型 / Source model
            optimized_model: 优化后模型 / Optimized model
            test_data: 测试数据 / Test data
            tolerance: 容忍度 / Tolerance
            
        Returns:
            Tuple[bool, float]: (是否通过, 准确率下降) / (passed, accuracy degradation)
        """
        try:
            import torch
            
            # 设置评估模式 / Set evaluation mode
            source_model.eval()
            optimized_model.eval()
            
            with torch.no_grad():
                # 转换输入数据 / Convert input data
                if isinstance(test_data, np.ndarray):
                    input_tensor = torch.from_numpy(test_data).float()
                else:
                    input_tensor = test_data
                
                # 获取预测结果 / Get predictions
                source_output = source_model(input_tensor)
                optimized_output = optimized_model(input_tensor)
                
                # 计算差异 / Calculate difference
                if isinstance(source_output, torch.Tensor):
                    source_np = source_output.numpy()
                    optimized_np = optimized_output.numpy()
                else:
                    source_np = np.array(source_output)
                    optimized_np = np.array(optimized_output)
                
                # 计算MAE作为准确率下降指标 / Calculate MAE as accuracy degradation metric
                mae = np.mean(np.abs(source_np - optimized_np))
                
                # 判断是否通过 / Determine if passed
                passed = mae <= tolerance
                
                logger.info(f"Accuracy validation: MAE={mae:.6f}, tolerance={tolerance}, passed={passed}")
                return (passed, float(mae))
                
        except Exception as e:
            logger.error(f"Accuracy validation failed: {e}")
            raise OptimizationError(
                message=f"Failed to validate accuracy: {str(e)}",
                code=ErrorCode.OPT_ACCURACY_EXCEEDED
            )

    
    async def register_optimized_model(
        self,
        optimized_model: OptimizedModel,
        model_artifact: Any
    ) -> str:
        """
        注册优化后模型到MLflow / Register optimized model to MLflow
        
        Args:
            optimized_model: 优化后模型元数据 / Optimized model metadata
            model_artifact: 模型产物 / Model artifact
            
        Returns:
            str: MLflow运行ID / MLflow run ID
            
        Raises:
            OptimizationError: 注册失败 / Registration failed
        """
        try:
            import mlflow
            
            # 创建新的运行 / Create new run
            with mlflow.start_run() as run:
                run_id = run.info.run_id
                
                # 记录参数 / Log parameters
                mlflow.log_param("optimization_type", optimized_model.optimization_type.value)
                mlflow.log_param("precision", optimized_model.precision.value)
                mlflow.log_param("source_model_id", str(optimized_model.source_model_id))
                mlflow.log_param("source_version", optimized_model.source_version)
                
                # 记录指标 / Log metrics
                mlflow.log_metric("size_mb", optimized_model.size_mb)
                mlflow.log_metric("original_size_mb", optimized_model.original_size_mb)
                mlflow.log_metric("accuracy_score", optimized_model.accuracy_score)
                mlflow.log_metric("accuracy_degradation", optimized_model.accuracy_degradation)
                
                # 计算压缩比 / Calculate compression ratio
                if optimized_model.original_size_mb > 0:
                    compression_ratio = 1 - (optimized_model.size_mb / optimized_model.original_size_mb)
                    mlflow.log_metric("compression_ratio", compression_ratio)
                
                # 保存模型 / Save model
                mlflow.pytorch.log_model(model_artifact, "model")
                
                logger.info(f"Optimized model registered: run_id={run_id}")
                return run_id
                
        except Exception as e:
            logger.error(f"Failed to register optimized model: {e}")
            raise OptimizationError(
                message=f"Failed to register optimized model: {str(e)}",
                code=ErrorCode.OPT_REGISTRATION_FAILED,
                model_id=str(optimized_model.source_model_id)
            )
    
    @abstractmethod
    async def optimize(
        self,
        model_id: UUID,
        version: int,
        config: OptimizationConfig,
        **kwargs
    ) -> OptimizedModel:
        """
        执行优化 / Execute optimization
        
        Args:
            model_id: 源模型ID / Source model ID
            version: 源版本号 / Source version number
            config: 优化配置 / Optimization config
            **kwargs: 额外参数 / Additional parameters
            
        Returns:
            OptimizedModel: 优化后的模型 / Optimized model
        """
        pass
