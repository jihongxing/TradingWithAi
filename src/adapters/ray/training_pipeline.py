"""
Ray训练管道适配器 / Ray Training Pipeline Adapter

实现训练管道的创建、执行和管理
Implements training pipeline creation, execution and management
"""
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from src.services.training_service.interfaces import TrainingPipelineInterface
from src.services.training_service.models import (
    JobStatus,
    PipelineStage,
    TrainingPipeline,
)
from src.services.training_service.exceptions import (
    TrainingError,
    TrainingErrorCode,
    TrainingErrorCategory,
    ValidationError,
)
from src.services.training_service.repository import TrainingPipelineRepository

logger = logging.getLogger(__name__)

# 有效的阶段类型 / Valid stage types
VALID_STAGE_TYPES = {"data_load", "preprocess", "train", "evaluate", "export"}


class RayTrainingPipeline(TrainingPipelineInterface):
    """
    Ray训练管道 / Ray Training Pipeline
    
    通过适配器模式封装训练管道操作
    Encapsulates training pipeline operations through adapter pattern
    """
    
    def __init__(self, pipeline_repository: Optional[TrainingPipelineRepository] = None):
        """
        初始化训练管道 / Initialize training pipeline
        
        Args:
            pipeline_repository: 管道仓库 / Pipeline repository
        """
        self._pipeline_repo = pipeline_repository or TrainingPipelineRepository()
        self._stage_handlers: Dict[str, callable] = {
            "data_load": self._execute_data_load,
            "preprocess": self._execute_preprocess,
            "train": self._execute_train,
            "evaluate": self._execute_evaluate,
            "export": self._execute_export,
        }
    
    async def create_pipeline(
        self,
        name: str,
        stages: List[PipelineStage],
    ) -> str:
        """
        创建管道 / Create pipeline
        
        Args:
            name: 管道名称 / Pipeline name
            stages: 阶段列表 / List of stages
            
        Returns:
            str: 管道ID / Pipeline ID
            
        Raises:
            ValidationError: 配置验证失败 / Configuration validation failed
        """
        # 验证管道配置 / Validate pipeline configuration
        errors = self._validate_pipeline(name, stages)
        if errors:
            raise ValidationError(
                code=TrainingErrorCode.INVALID_PIPELINE,
                message=f"Invalid pipeline configuration: {'; '.join(errors)}",
                details={"validation_errors": errors},
            )
        
        pipeline = TrainingPipeline(
            pipeline_id=str(uuid.uuid4()),
            name=name,
            stages=stages,
            current_stage=0,
            status=JobStatus.PENDING,
            stage_results={},
            created_at=datetime.utcnow(),
        )
        
        await self._pipeline_repo.create(pipeline)
        
        logger.info(f"Created training pipeline {pipeline.pipeline_id} with {len(stages)} stages")
        return pipeline.pipeline_id
    
    def _validate_pipeline(self, name: str, stages: List[PipelineStage]) -> List[str]:
        """
        验证管道配置 / Validate pipeline configuration
        
        Args:
            name: 管道名称 / Pipeline name
            stages: 阶段列表 / List of stages
            
        Returns:
            List[str]: 验证错误列表 / List of validation errors
        """
        errors = []
        
        if not name:
            errors.append("Pipeline name is required")
        
        if not stages:
            errors.append("Pipeline must have at least one stage")
        
        stage_ids = set()
        for stage in stages:
            if stage.stage_id in stage_ids:
                errors.append(f"Duplicate stage ID: {stage.stage_id}")
            stage_ids.add(stage.stage_id)
            
            if stage.stage_type not in VALID_STAGE_TYPES:
                errors.append(
                    f"Invalid stage type '{stage.stage_type}' for stage '{stage.name}'. "
                    f"Valid types: {VALID_STAGE_TYPES}"
                )
        
        return errors
    
    async def execute_pipeline(self, pipeline_id: str) -> bool:
        """
        执行管道 / Execute pipeline
        
        按顺序执行各阶段，Si完成后才执行Si+1
        Execute stages in order, Si+1 starts only after Si completes
        
        Args:
            pipeline_id: 管道ID / Pipeline ID
            
        Returns:
            bool: 是否成功启动 / Whether started successfully
            
        Raises:
            TrainingError: 管道不存在或无法执行 / Pipeline not found or cannot execute
        """
        pipeline = await self._pipeline_repo.get(pipeline_id)
        if not pipeline:
            raise TrainingError(
                code=TrainingErrorCode.JOB_NOT_FOUND,
                message=f"Pipeline not found: {pipeline_id}",
                category=TrainingErrorCategory.TRAINING,
            )
        
        if pipeline.status == JobStatus.RUNNING:
            raise TrainingError(
                code=TrainingErrorCode.JOB_ALREADY_RUNNING,
                message=f"Pipeline {pipeline_id} is already running",
                category=TrainingErrorCategory.TRAINING,
            )
        
        # 更新状态为运行中 / Update status to running
        pipeline.status = JobStatus.RUNNING
        await self._pipeline_repo.update(pipeline)
        
        logger.info(f"Starting pipeline execution: {pipeline_id}")
        
        # 按顺序执行各阶段 / Execute stages in order
        try:
            for i, stage in enumerate(pipeline.stages):
                pipeline.current_stage = i
                await self._pipeline_repo.update(pipeline)
                
                logger.info(f"Executing stage {i + 1}/{len(pipeline.stages)}: {stage.name}")
                
                # 执行阶段 / Execute stage
                result = await self._execute_stage(stage)
                
                # 记录结果 / Record result
                pipeline.stage_results[stage.stage_id] = result
                
                if not result.get("success", False):
                    if stage.skip_on_failure:
                        logger.warning(f"Stage {stage.name} failed but skipped")
                        continue
                    else:
                        # 管道失败 / Pipeline failed
                        pipeline.status = JobStatus.FAILED
                        await self._pipeline_repo.update(pipeline)
                        logger.error(f"Pipeline {pipeline_id} failed at stage {stage.name}")
                        return False
            
            # 管道完成 / Pipeline completed
            pipeline.status = JobStatus.COMPLETED
            await self._pipeline_repo.update(pipeline)
            
            logger.info(f"Pipeline {pipeline_id} completed successfully")
            return True
            
        except Exception as e:
            pipeline.status = JobStatus.FAILED
            await self._pipeline_repo.update(pipeline)
            logger.error(f"Pipeline {pipeline_id} failed with error: {e}")
            raise
    
    async def _execute_stage(self, stage: PipelineStage) -> Dict[str, Any]:
        """
        执行单个阶段 / Execute single stage
        
        Args:
            stage: 阶段配置 / Stage configuration
            
        Returns:
            Dict[str, Any]: 执行结果 / Execution result
        """
        handler = self._stage_handlers.get(stage.stage_type)
        if not handler:
            return {
                "success": False,
                "error": f"Unknown stage type: {stage.stage_type}",
            }
        
        # 带重试的执行 / Execute with retry
        for attempt in range(stage.retry_count + 1):
            try:
                result = await handler(stage.config)
                result["success"] = True
                result["attempts"] = attempt + 1
                return result
            except Exception as e:
                logger.warning(f"Stage {stage.name} attempt {attempt + 1} failed: {e}")
                if attempt == stage.retry_count:
                    return {
                        "success": False,
                        "error": str(e),
                        "attempts": attempt + 1,
                    }
        
        return {"success": False, "error": "Unknown error"}
    
    async def _execute_data_load(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """执行数据加载阶段 / Execute data load stage"""
        # 模拟数据加载 / Simulate data loading
        return {"records_loaded": config.get("expected_records", 1000)}
    
    async def _execute_preprocess(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """执行预处理阶段 / Execute preprocess stage"""
        # 模拟预处理 / Simulate preprocessing
        return {"features_created": config.get("num_features", 50)}
    
    async def _execute_train(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """执行训练阶段 / Execute train stage"""
        # 模拟训练 / Simulate training
        return {
            "epochs_completed": config.get("epochs", 100),
            "final_loss": 0.05,
        }
    
    async def _execute_evaluate(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """执行评估阶段 / Execute evaluate stage"""
        # 模拟评估 / Simulate evaluation
        return {
            "accuracy": 0.95,
            "precision": 0.94,
            "recall": 0.93,
        }
    
    async def _execute_export(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """执行导出阶段 / Execute export stage"""
        # 模拟导出 / Simulate export
        return {"model_path": config.get("output_path", "/models/exported")}
    
    async def get_pipeline_status(self, pipeline_id: str) -> TrainingPipeline:
        """
        获取管道状态 / Get pipeline status
        
        Args:
            pipeline_id: 管道ID / Pipeline ID
            
        Returns:
            TrainingPipeline: 管道状态 / Pipeline status
            
        Raises:
            TrainingError: 管道不存在 / Pipeline not found
        """
        pipeline = await self._pipeline_repo.get(pipeline_id)
        if not pipeline:
            raise TrainingError(
                code=TrainingErrorCode.JOB_NOT_FOUND,
                message=f"Pipeline not found: {pipeline_id}",
                category=TrainingErrorCategory.TRAINING,
            )
        return pipeline
    
    async def serialize_pipeline(self, pipeline_id: str) -> str:
        """
        序列化管道 / Serialize pipeline
        
        Args:
            pipeline_id: 管道ID / Pipeline ID
            
        Returns:
            str: JSON字符串 / JSON string
        """
        pipeline = await self.get_pipeline_status(pipeline_id)
        return pipeline.to_json()
    
    async def deserialize_pipeline(self, config: str) -> str:
        """
        反序列化管道 / Deserialize pipeline
        
        Args:
            config: JSON配置字符串 / JSON configuration string
            
        Returns:
            str: 管道ID / Pipeline ID
            
        Raises:
            ValidationError: 配置验证失败 / Configuration validation failed
        """
        try:
            pipeline = TrainingPipeline.from_json(config)
        except Exception as e:
            raise ValidationError(
                code=TrainingErrorCode.INVALID_PIPELINE,
                message=f"Failed to deserialize pipeline: {str(e)}",
                details={"error": str(e)},
            )
        
        # 验证反序列化的管道 / Validate deserialized pipeline
        errors = self._validate_pipeline(pipeline.name, pipeline.stages)
        if errors:
            raise ValidationError(
                code=TrainingErrorCode.INVALID_PIPELINE,
                message=f"Invalid pipeline configuration: {'; '.join(errors)}",
                details={"validation_errors": errors},
            )
        
        # 生成新ID并保存 / Generate new ID and save
        pipeline.pipeline_id = str(uuid.uuid4())
        pipeline.status = JobStatus.PENDING
        pipeline.current_stage = 0
        pipeline.stage_results = {}
        pipeline.created_at = datetime.utcnow()
        
        await self._pipeline_repo.create(pipeline)
        
        logger.info(f"Deserialized and created pipeline: {pipeline.pipeline_id}")
        return pipeline.pipeline_id
    
    async def get_pipeline_report(self, pipeline_id: str) -> Dict[str, Any]:
        """
        获取管道报告 / Get pipeline report
        
        Args:
            pipeline_id: 管道ID / Pipeline ID
            
        Returns:
            Dict[str, Any]: 包含各阶段指标的报告 / Report with stage-level metrics
        """
        pipeline = await self.get_pipeline_status(pipeline_id)
        
        report = {
            "pipeline_id": pipeline.pipeline_id,
            "name": pipeline.name,
            "status": pipeline.status.value,
            "total_stages": len(pipeline.stages),
            "completed_stages": pipeline.current_stage if pipeline.status != JobStatus.COMPLETED else len(pipeline.stages),
            "created_at": pipeline.created_at.isoformat(),
            "stages": [],
        }
        
        for stage in pipeline.stages:
            stage_report = {
                "stage_id": stage.stage_id,
                "name": stage.name,
                "type": stage.stage_type,
                "result": pipeline.stage_results.get(stage.stage_id, {}),
            }
            report["stages"].append(stage_report)
        
        return report
