"""
知识蒸馏优化器 / Knowledge Distillation Optimizer

提供模型知识蒸馏功能，将大模型知识迁移到小模型
Provides model knowledge distillation to transfer knowledge from large to small models
"""
import logging
from typing import Any, Optional
from uuid import UUID

import numpy as np

from ..models import OptimizationConfig, OptimizedModel, OptimizationType, QuantizationPrecision
from ..exceptions import OptimizationError, ErrorCode
from .base import BaseModelOptimizer


logger = logging.getLogger(__name__)


class DistillationOptimizer(BaseModelOptimizer):
    """
    知识蒸馏优化器 / Knowledge Distillation Optimizer
    
    使用知识蒸馏技术将教师模型的知识迁移到学生模型
    Uses knowledge distillation to transfer teacher model knowledge to student model
    """
    
    async def optimize(
        self,
        model_id: UUID,
        version: int,
        config: OptimizationConfig,
        training_data: Optional[np.ndarray] = None,
        student_model: Optional[Any] = None
    ) -> OptimizedModel:
        """
        执行知识蒸馏 / Execute knowledge distillation
        
        Args:
            model_id: 源模型ID / Source model ID
            version: 源版本号 / Source version number
            config: 优化配置 / Optimization config
            training_data: 训练数据 / Training data
            student_model: 学生模型(可选) / Student model (optional)
            
        Returns:
            OptimizedModel: 优化后的模型 / Optimized model
        """
        logger.info(f"Starting distillation: model={model_id}, v={version}")
        
        try:
            import torch
            import torch.nn as nn
            import torch.nn.functional as F

            
            # 加载教师模型 / Load teacher model
            teacher_model = await self.load_source_model(model_id, version)
            teacher_model.eval()
            
            # 获取教师模型大小 / Get teacher model size
            original_size = self._get_model_size(teacher_model)
            
            # 创建或使用学生模型 / Create or use student model
            if student_model is None:
                student_model = self._create_student_model(teacher_model)
            
            # 准备训练数据 / Prepare training data
            if training_data is None:
                raise OptimizationError(
                    message="Training data is required for distillation",
                    code=ErrorCode.OPT_DISTILLATION_FAILED,
                    model_id=str(model_id)
                )
            
            # 执行蒸馏训练 / Execute distillation training
            temperature = config.temperature
            student_model = await self._distill(
                teacher_model,
                student_model,
                training_data,
                temperature
            )
            
            # 验证准确率 / Validate accuracy
            passed, degradation = await self.validate_accuracy(
                teacher_model,
                student_model,
                training_data[:100],  # 使用部分数据验证 / Use partial data for validation
                config.accuracy_tolerance
            )
            
            if not passed:
                raise OptimizationError(
                    message=f"Accuracy degradation {degradation:.4f} exceeds tolerance {config.accuracy_tolerance}",
                    code=ErrorCode.OPT_ACCURACY_EXCEEDED,
                    model_id=str(model_id),
                    accuracy_degradation=degradation
                )
            
            # 获取学生模型大小 / Get student model size
            optimized_size = self._get_model_size(student_model)
            
            # 创建优化模型记录 / Create optimized model record
            optimized_model = OptimizedModel(
                source_model_id=model_id,
                source_version=version,
                optimization_type=OptimizationType.DISTILLATION,
                precision=QuantizationPrecision.FP32,
                size_mb=optimized_size,
                original_size_mb=original_size,
                accuracy_score=1.0 - degradation,
                accuracy_degradation=degradation
            )
            
            # 注册到MLflow / Register to MLflow
            run_id = await self.register_optimized_model(optimized_model, student_model)
            optimized_model.mlflow_run_id = run_id
            
            logger.info(f"Distillation completed: size {original_size:.2f}MB -> {optimized_size:.2f}MB")
            return optimized_model
            
        except OptimizationError:
            raise
        except Exception as e:
            logger.error(f"Distillation failed: {e}")
            raise OptimizationError(
                message=f"Distillation failed: {str(e)}",
                code=ErrorCode.OPT_DISTILLATION_FAILED,
                model_id=str(model_id)
            )

    
    async def _distill(
        self,
        teacher: Any,
        student: Any,
        training_data: np.ndarray,
        temperature: float,
        epochs: int = 10,
        learning_rate: float = 0.001
    ) -> Any:
        """
        执行蒸馏训练 / Execute distillation training
        
        Args:
            teacher: 教师模型 / Teacher model
            student: 学生模型 / Student model
            training_data: 训练数据 / Training data
            temperature: 蒸馏温度 / Distillation temperature
            epochs: 训练轮数 / Training epochs
            learning_rate: 学习率 / Learning rate
            
        Returns:
            Any: 训练后的学生模型 / Trained student model
        """
        import torch
        import torch.nn.functional as F
        
        # 设置优化器 / Setup optimizer
        optimizer = torch.optim.Adam(student.parameters(), lr=learning_rate)
        
        # 转换数据 / Convert data
        data_tensor = torch.from_numpy(training_data).float()
        
        teacher.eval()
        student.train()
        
        for epoch in range(epochs):
            optimizer.zero_grad()
            
            # 获取教师输出 / Get teacher output
            with torch.no_grad():
                teacher_logits = teacher(data_tensor)
            
            # 获取学生输出 / Get student output
            student_logits = student(data_tensor)
            
            # 计算蒸馏损失 / Calculate distillation loss
            soft_targets = F.softmax(teacher_logits / temperature, dim=-1)
            soft_predictions = F.log_softmax(student_logits / temperature, dim=-1)
            distillation_loss = F.kl_div(soft_predictions, soft_targets, reduction='batchmean')
            
            # 反向传播 / Backpropagation
            loss = distillation_loss * (temperature ** 2)
            loss.backward()
            optimizer.step()
            
            if (epoch + 1) % 5 == 0:
                logger.debug(f"Distillation epoch {epoch + 1}/{epochs}, loss: {loss.item():.4f}")
        
        student.eval()
        return student
    
    def _create_student_model(self, teacher: Any) -> Any:
        """
        创建学生模型 / Create student model
        
        基于教师模型结构创建更小的学生模型
        Creates a smaller student model based on teacher model structure
        
        Args:
            teacher: 教师模型 / Teacher model
            
        Returns:
            Any: 学生模型 / Student model
        """
        import torch.nn as nn
        
        # 简化实现：创建一个更小的模型 / Simplified: create a smaller model
        # 实际应用中应根据教师模型结构动态创建 / In practice, should dynamically create based on teacher structure
        class StudentModel(nn.Module):
            def __init__(self, input_size: int, hidden_size: int, output_size: int):
                super().__init__()
                self.fc1 = nn.Linear(input_size, hidden_size)
                self.fc2 = nn.Linear(hidden_size, output_size)
                self.relu = nn.ReLU()
            
            def forward(self, x):
                x = self.relu(self.fc1(x))
                return self.fc2(x)
        
        # 尝试推断输入输出大小 / Try to infer input/output sizes
        input_size = 64  # 默认值 / Default value
        output_size = 1
        hidden_size = 32
        
        return StudentModel(input_size, hidden_size, output_size)
    
    def _get_model_size(self, model: Any) -> float:
        """
        获取模型大小(MB) / Get model size in MB
        
        Args:
            model: 模型 / Model
            
        Returns:
            float: 模型大小(MB) / Model size in MB
        """
        import torch
        
        param_size = sum(p.numel() * p.element_size() for p in model.parameters())
        buffer_size = sum(b.numel() * b.element_size() for b in model.buffers())
        total_size = param_size + buffer_size
        return total_size / (1024 * 1024)
