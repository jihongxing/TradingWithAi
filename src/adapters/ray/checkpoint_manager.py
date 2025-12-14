"""
Ray检查点管理器适配器 / Ray Checkpoint Manager Adapter

实现训练检查点的保存、恢复和管理
Implements training checkpoint save, restore and management
"""
import logging
import os
from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from src.services.training_service.interfaces import CheckpointManagerInterface
from src.services.training_service.models import Checkpoint
from src.services.training_service.exceptions import (
    CheckpointError,
    TrainingErrorCode,
    checkpoint_not_found,
)
from src.services.training_service.repository import (
    CheckpointRepository,
    TrainingAuditLogRepository,
)

logger = logging.getLogger(__name__)

# 最大重试次数 / Maximum retry count
MAX_RETRY_COUNT = 5


class RayCheckpointManager(CheckpointManagerInterface):
    """
    Ray检查点管理器 / Ray Checkpoint Manager
    
    通过适配器模式封装检查点操作
    Encapsulates checkpoint operations through adapter pattern
    """
    
    def __init__(
        self,
        checkpoint_repository: Optional[CheckpointRepository] = None,
        audit_repository: Optional[TrainingAuditLogRepository] = None,
        base_path: str = "/tmp/checkpoints",
    ):
        """
        初始化检查点管理器 / Initialize checkpoint manager
        
        Args:
            checkpoint_repository: 检查点仓库 / Checkpoint repository
            audit_repository: 审计日志仓库 / Audit log repository
            base_path: 检查点存储基础路径 / Base path for checkpoint storage
        """
        self._checkpoint_repo = checkpoint_repository or CheckpointRepository()
        self._audit_repo = audit_repository or TrainingAuditLogRepository()
        self._base_path = base_path
        self._checkpoint_data: Dict[str, Dict[str, bytes]] = {}  # checkpoint_id -> {model_state, optimizer_state}
    
    async def save(
        self,
        job_id: str,
        trial_id: str,
        epoch: int,
        model_state: bytes,
        optimizer_state: bytes,
        metrics: Dict[str, float],
    ) -> str:
        """
        保存检查点 / Save checkpoint
        
        Args:
            job_id: 作业ID / Job ID
            trial_id: 试验ID / Trial ID
            epoch: 当前轮数 / Current epoch
            model_state: 模型状态 / Model state
            optimizer_state: 优化器状态 / Optimizer state
            metrics: 当前指标 / Current metrics
            
        Returns:
            str: 检查点ID / Checkpoint ID
            
        Raises:
            CheckpointError: 保存失败 / Save failed
        """
        checkpoint_id = str(uuid.uuid4())
        path = self._get_checkpoint_path(job_id, trial_id, epoch)
        
        # 带重试的保存 / Save with retry
        for attempt in range(MAX_RETRY_COUNT):
            try:
                # 存储检查点数据 / Store checkpoint data
                self._checkpoint_data[checkpoint_id] = {
                    "model_state": model_state,
                    "optimizer_state": optimizer_state,
                }
                
                # 创建检查点记录 / Create checkpoint record
                checkpoint = Checkpoint(
                    checkpoint_id=checkpoint_id,
                    job_id=job_id,
                    trial_id=trial_id,
                    epoch=epoch,
                    path=path,
                    metrics=metrics,
                    model_state_size_bytes=len(model_state) + len(optimizer_state),
                    created_at=datetime.utcnow(),
                )
                
                await self._checkpoint_repo.create(checkpoint)
                
                # 记录审计日志 / Record audit log
                await self._audit_repo.create(
                    operation_type="checkpoint_save",
                    job_id=job_id,
                    trial_id=trial_id,
                    new_config={
                        "checkpoint_id": checkpoint_id,
                        "epoch": epoch,
                        "metrics": metrics,
                    },
                )
                
                logger.info(f"Saved checkpoint {checkpoint_id} for job {job_id}, epoch {epoch}")
                return checkpoint_id
                
            except Exception as e:
                logger.warning(f"Checkpoint save attempt {attempt + 1} failed: {e}")
                if attempt == MAX_RETRY_COUNT - 1:
                    raise CheckpointError(
                        code=TrainingErrorCode.CHECKPOINT_SAVE_FAILED,
                        message=f"Failed to save checkpoint after {MAX_RETRY_COUNT} attempts: {str(e)}",
                        job_id=job_id,
                        trial_id=trial_id,
                        details={"epoch": epoch, "error": str(e)},
                    )
                # 指数退避 / Exponential backoff
                import asyncio
                await asyncio.sleep(2 ** attempt)
        
        # 不应该到达这里 / Should not reach here
        raise CheckpointError(
            code=TrainingErrorCode.CHECKPOINT_SAVE_FAILED,
            message="Unexpected error during checkpoint save",
            job_id=job_id,
            trial_id=trial_id,
        )
    
    async def restore(self, checkpoint_id: str) -> Dict[str, Any]:
        """
        恢复检查点 / Restore checkpoint
        
        Args:
            checkpoint_id: 检查点ID / Checkpoint ID
            
        Returns:
            Dict[str, Any]: 包含model_state, optimizer_state, epoch的字典
                           Dictionary containing model_state, optimizer_state, epoch
            
        Raises:
            CheckpointError: 检查点不存在或损坏 / Checkpoint not found or corrupted
        """
        checkpoint = await self._checkpoint_repo.get(checkpoint_id)
        if not checkpoint:
            raise checkpoint_not_found(checkpoint_id)
        
        # 获取检查点数据 / Get checkpoint data
        data = self._checkpoint_data.get(checkpoint_id)
        if not data:
            raise CheckpointError(
                code=TrainingErrorCode.CHECKPOINT_CORRUPTED,
                message=f"Checkpoint data not found: {checkpoint_id}",
                job_id=checkpoint.job_id,
                trial_id=checkpoint.trial_id,
                details={"checkpoint_id": checkpoint_id},
            )
        
        # 记录审计日志 / Record audit log
        await self._audit_repo.create(
            operation_type="checkpoint_restore",
            job_id=checkpoint.job_id,
            trial_id=checkpoint.trial_id,
            new_config={
                "checkpoint_id": checkpoint_id,
                "epoch": checkpoint.epoch,
            },
        )
        
        logger.info(f"Restored checkpoint {checkpoint_id}, epoch {checkpoint.epoch}")
        
        return {
            "model_state": data["model_state"],
            "optimizer_state": data["optimizer_state"],
            "epoch": checkpoint.epoch,
            "metrics": checkpoint.metrics,
        }
    
    async def list_checkpoints(
        self,
        job_id: str,
        trial_id: Optional[str] = None,
    ) -> List[Checkpoint]:
        """
        列出检查点 / List checkpoints
        
        Args:
            job_id: 作业ID / Job ID
            trial_id: 试验ID(可选) / Trial ID (optional)
            
        Returns:
            List[Checkpoint]: 检查点列表 / List of checkpoints
        """
        return await self._checkpoint_repo.list_by_job(job_id, trial_id)
    
    async def delete_checkpoint(self, checkpoint_id: str) -> bool:
        """
        删除检查点 / Delete checkpoint
        
        Args:
            checkpoint_id: 检查点ID / Checkpoint ID
            
        Returns:
            bool: 是否成功删除 / Whether deletion succeeded
        """
        # 删除检查点数据 / Delete checkpoint data
        self._checkpoint_data.pop(checkpoint_id, None)
        
        # 删除检查点记录 / Delete checkpoint record
        result = await self._checkpoint_repo.delete(checkpoint_id)
        
        if result:
            logger.info(f"Deleted checkpoint: {checkpoint_id}")
        
        return result
    
    async def cleanup_old_checkpoints(
        self,
        job_id: str,
        keep_count: int,
    ) -> int:
        """
        清理旧检查点 / Cleanup old checkpoints
        
        保留最近的N个检查点，删除其余的
        Keep the N most recent checkpoints, delete the rest
        
        Args:
            job_id: 作业ID / Job ID
            keep_count: 保留数量 / Number to keep
            
        Returns:
            int: 删除的数量 / Number deleted
        """
        checkpoints = await self._checkpoint_repo.list_by_job(job_id)
        
        if len(checkpoints) <= keep_count:
            return 0
        
        # 删除旧的检查点 / Delete old checkpoints
        to_delete = checkpoints[keep_count:]
        deleted_count = 0
        
        for checkpoint in to_delete:
            # 删除检查点数据 / Delete checkpoint data
            self._checkpoint_data.pop(checkpoint.checkpoint_id, None)
            
            if await self._checkpoint_repo.delete(checkpoint.checkpoint_id):
                deleted_count += 1
        
        logger.info(f"Cleaned up {deleted_count} old checkpoints for job: {job_id}")
        return deleted_count
    
    def _get_checkpoint_path(self, job_id: str, trial_id: str, epoch: int) -> str:
        """
        获取检查点存储路径 / Get checkpoint storage path
        
        Args:
            job_id: 作业ID / Job ID
            trial_id: 试验ID / Trial ID
            epoch: 轮数 / Epoch
            
        Returns:
            str: 检查点路径 / Checkpoint path
        """
        return os.path.join(self._base_path, job_id, trial_id, f"epoch_{epoch}")
    
    async def should_save_checkpoint(self, epoch: int, checkpoint_interval: int) -> bool:
        """
        判断是否应该保存检查点 / Determine if should save checkpoint
        
        Args:
            epoch: 当前轮数 / Current epoch
            checkpoint_interval: 检查点间隔 / Checkpoint interval
            
        Returns:
            bool: 是否应该保存 / Whether should save
        """
        return epoch > 0 and epoch % checkpoint_interval == 0
    
    async def get_latest_checkpoint(
        self,
        job_id: str,
        trial_id: Optional[str] = None,
    ) -> Optional[Checkpoint]:
        """
        获取最新检查点 / Get latest checkpoint
        
        Args:
            job_id: 作业ID / Job ID
            trial_id: 试验ID(可选) / Trial ID (optional)
            
        Returns:
            Optional[Checkpoint]: 最新检查点 / Latest checkpoint
        """
        return await self._checkpoint_repo.get_latest(job_id, trial_id)
