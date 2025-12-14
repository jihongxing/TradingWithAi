"""
模型量化优化器 / Model Quantization Optimizer

提供FP16和INT8量化功能
Provides FP16 and INT8 quantization functionality
"""
import logging
from typing import Any, Optional
from uuid import UUID

import numpy as np

from ..models import OptimizationConfig, OptimizedModel, OptimizationType, QuantizationPrecision
from ..exceptions import OptimizationError, ErrorCode
from .base import BaseModelOptimizer


logger = logging.getLogger(__name__)


class QuantizationOptimizer(BaseModelOptimizer):
    """
    模型量化优化器 / Model Quantization Optimizer
    
    支持FP16和INT8量化
    Supports FP16 and INT8 quantization
    """
    
    async def optimize(
        self,
        model_id: UUID,
        version: int,
        config: OptimizationConfig,
        calibration_data: Optional[np.ndarray] = None
    ) -> OptimizedModel:
        """
        执行模型量化 / Execute model quantization
        
        Args:
            model_id: 源模型ID / Source model ID
            version: 源版本号 / Source version number
            config: 优化配置 / Optimization config
            calibration_data: 校准数据(INT8需要) / Calibration data (required for INT8)
            
        Returns:
            OptimizedModel: 优化后的模型 / Optimized model
        """
        logger.info(f"Starting quantization: model={model_id}, v={version}, precision={config.precision}")
        
        try:
            import torch
            
            # 加载源模型 / Load source model
            source_model = await self.load_source_model(model_id, version)
            original_size = self._get_model_size(source_model)
            
            # 根据精度选择量化方法 / Select quantization method based on precision
            if config.precision == QuantizationPrecision.FP16:
                quantized_model = self._quantize_fp16(source_model)
            elif config.precision == QuantizationPrecision.INT8:
                if calibration_data is None:
                    raise OptimizationError(
                        message="Calibration data is required for INT8 quantization",
                        code=ErrorCode.OPT_QUANTIZATION_FAILED,
                        model_id=str(model_id)
                    )
                quantized_model = self._quantize_int8(source_model, calibration_data)
            else:
                raise OptimizationError(
                    message=f"Unsupported quantization precision: {config.precision}",
                    code=ErrorCode.OPT_QUANTIZATION_FAILED,
                    model_id=str(model_id)
                )

            
            # 验证准确率 / Validate accuracy
            test_data = calibration_data if calibration_data is not None else None
            if test_data is not None:
                # 对于FP16，需要将源模型也转为FP16进行比较 / For FP16, need to compare with FP16 source
                if config.precision == QuantizationPrecision.FP16:
                    source_for_compare = source_model.float()
                    quantized_for_compare = quantized_model.float()
                else:
                    source_for_compare = source_model
                    quantized_for_compare = quantized_model
                
                passed, degradation = await self.validate_accuracy(
                    source_for_compare,
                    quantized_for_compare,
                    test_data[:100],
                    config.accuracy_tolerance
                )
                
                if not passed:
                    raise OptimizationError(
                        message=f"Accuracy degradation {degradation:.4f} exceeds tolerance {config.accuracy_tolerance}",
                        code=ErrorCode.OPT_ACCURACY_EXCEEDED,
                        model_id=str(model_id),
                        accuracy_degradation=degradation
                    )
            else:
                degradation = 0.0
            
            # 获取量化后模型大小 / Get quantized model size
            optimized_size = self._get_model_size(quantized_model)
            
            # 创建优化模型记录 / Create optimized model record
            optimized_model = OptimizedModel(
                source_model_id=model_id,
                source_version=version,
                optimization_type=OptimizationType.QUANTIZATION,
                precision=config.precision,
                size_mb=optimized_size,
                original_size_mb=original_size,
                accuracy_score=1.0 - degradation,
                accuracy_degradation=degradation
            )
            
            # 注册到MLflow / Register to MLflow
            run_id = await self.register_optimized_model(optimized_model, quantized_model)
            optimized_model.mlflow_run_id = run_id
            
            logger.info(f"Quantization completed: size {original_size:.2f}MB -> {optimized_size:.2f}MB")
            return optimized_model
            
        except OptimizationError:
            raise
        except Exception as e:
            logger.error(f"Quantization failed: {e}")
            raise OptimizationError(
                message=f"Quantization failed: {str(e)}",
                code=ErrorCode.OPT_QUANTIZATION_FAILED,
                model_id=str(model_id)
            )
    
    def _quantize_fp16(self, model: Any) -> Any:
        """
        FP16量化 / FP16 quantization
        
        Args:
            model: 源模型 / Source model
            
        Returns:
            Any: FP16量化后的模型 / FP16 quantized model
        """
        import torch
        
        # 转换为半精度 / Convert to half precision
        quantized = model.half()
        logger.debug("Model converted to FP16")
        return quantized
    
    def _quantize_int8(self, model: Any, calibration_data: np.ndarray) -> Any:
        """
        INT8量化 / INT8 quantization
        
        使用动态量化或静态量化
        Uses dynamic or static quantization
        
        Args:
            model: 源模型 / Source model
            calibration_data: 校准数据 / Calibration data
            
        Returns:
            Any: INT8量化后的模型 / INT8 quantized model
        """
        import torch
        import torch.quantization as quant
        
        # 使用动态量化 / Use dynamic quantization
        model.eval()
        quantized = quant.quantize_dynamic(
            model,
            {torch.nn.Linear, torch.nn.LSTM, torch.nn.GRU},
            dtype=torch.qint8
        )
        
        logger.debug("Model quantized to INT8 using dynamic quantization")
        return quantized
    
    def _get_model_size(self, model: Any) -> float:
        """获取模型大小(MB) / Get model size in MB"""
        param_size = sum(p.numel() * p.element_size() for p in model.parameters())
        buffer_size = sum(b.numel() * b.element_size() for b in model.buffers())
        return (param_size + buffer_size) / (1024 * 1024)
