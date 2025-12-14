"""
模型剪枝优化器 / Model Pruning Optimizer

提供基于幅度的模型剪枝功能
Provides magnitude-based model pruning functionality
"""
import logging
from typing import Any, Optional
from uuid import UUID

import numpy as np

from ..models import OptimizationConfig, OptimizedModel, OptimizationType, QuantizationPrecision
from ..exceptions import OptimizationError, ErrorCode
from .base import BaseModelOptimizer


logger = logging.getLogger(__name__)


class PruningOptimizer(BaseModelOptimizer):
    """
    模型剪枝优化器 / Model Pruning Optimizer
    
    使用幅度剪枝技术移除不重要的权重
    Uses magnitude pruning to remove unimportant weights
    """
    
    async def optimize(
        self,
        model_id: UUID,
        version: int,
        config: OptimizationConfig,
        test_data: Optional[np.ndarray] = None
    ) -> OptimizedModel:
        """
        执行模型剪枝 / Execute model pruning
        
        Args:
            model_id: 源模型ID / Source model ID
            version: 源版本号 / Source version number
            config: 优化配置 / Optimization config
            test_data: 测试数据 / Test data
            
        Returns:
            OptimizedModel: 优化后的模型 / Optimized model
        """
        logger.info(f"Starting pruning: model={model_id}, v={version}, ratio={config.pruning_ratio}")
        
        try:
            import torch
            import torch.nn.utils.prune as prune
            
            # 加载源模型 / Load source model
            source_model = await self.load_source_model(model_id, version)
            original_size = self._get_model_size(source_model)
            
            # 复制模型用于剪枝 / Copy model for pruning
            pruned_model = self._copy_model(source_model)

            
            # 应用幅度剪枝 / Apply magnitude pruning
            pruned_model = self._apply_pruning(pruned_model, config.pruning_ratio)
            
            # 验证准确率 / Validate accuracy
            if test_data is not None:
                passed, degradation = await self.validate_accuracy(
                    source_model,
                    pruned_model,
                    test_data,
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
            
            # 移除剪枝钩子使剪枝永久化 / Remove pruning hooks to make pruning permanent
            self._make_pruning_permanent(pruned_model)
            
            # 获取剪枝后模型大小 / Get pruned model size
            optimized_size = self._get_model_size(pruned_model)
            
            # 创建优化模型记录 / Create optimized model record
            optimized_model = OptimizedModel(
                source_model_id=model_id,
                source_version=version,
                optimization_type=OptimizationType.PRUNING,
                precision=QuantizationPrecision.FP32,
                size_mb=optimized_size,
                original_size_mb=original_size,
                accuracy_score=1.0 - degradation,
                accuracy_degradation=degradation
            )
            
            # 注册到MLflow / Register to MLflow
            run_id = await self.register_optimized_model(optimized_model, pruned_model)
            optimized_model.mlflow_run_id = run_id
            
            logger.info(f"Pruning completed: size {original_size:.2f}MB -> {optimized_size:.2f}MB")
            return optimized_model
            
        except OptimizationError:
            raise
        except Exception as e:
            logger.error(f"Pruning failed: {e}")
            raise OptimizationError(
                message=f"Pruning failed: {str(e)}",
                code=ErrorCode.OPT_PRUNING_FAILED,
                model_id=str(model_id)
            )
    
    def _apply_pruning(self, model: Any, pruning_ratio: float) -> Any:
        """
        应用幅度剪枝 / Apply magnitude pruning
        
        Args:
            model: 模型 / Model
            pruning_ratio: 剪枝比例 / Pruning ratio
            
        Returns:
            Any: 剪枝后的模型 / Pruned model
        """
        import torch.nn as nn
        import torch.nn.utils.prune as prune
        
        # 对所有线性层和卷积层应用剪枝 / Apply pruning to all linear and conv layers
        for name, module in model.named_modules():
            if isinstance(module, (nn.Linear, nn.Conv2d)):
                prune.l1_unstructured(module, name='weight', amount=pruning_ratio)
                logger.debug(f"Pruned layer: {name}, ratio={pruning_ratio}")
        
        return model
    
    def _make_pruning_permanent(self, model: Any) -> None:
        """
        使剪枝永久化 / Make pruning permanent
        
        移除剪枝钩子，将掩码应用到权重
        Removes pruning hooks and applies mask to weights
        
        Args:
            model: 剪枝后的模型 / Pruned model
        """
        import torch.nn as nn
        import torch.nn.utils.prune as prune
        
        for name, module in model.named_modules():
            if isinstance(module, (nn.Linear, nn.Conv2d)):
                try:
                    prune.remove(module, 'weight')
                except ValueError:
                    pass  # 没有剪枝钩子 / No pruning hook
    
    def _copy_model(self, model: Any) -> Any:
        """
        复制模型 / Copy model
        """
        import copy
        return copy.deepcopy(model)
    
    def _get_model_size(self, model: Any) -> float:
        """获取模型大小(MB) / Get model size in MB"""
        param_size = sum(p.numel() * p.element_size() for p in model.parameters())
        buffer_size = sum(b.numel() * b.element_size() for b in model.buffers())
        return (param_size + buffer_size) / (1024 * 1024)
