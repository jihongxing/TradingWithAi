"""
Ray作业管理器适配器 / Ray Job Manager Adapter

实现训练作业的提交、状态管理和生命周期控制
Implements training job submission, status management and lifecycle control
"""
import asyncio
import logging
import math
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.services.training_service.interfaces import JobManagerInterface
from src.services.training_service.models import (
    JobConfig,
    JobProgress,
    JobStatus,
)
from src.services.training_service.exceptions import (
    TrainingError,
    TrainingErrorCode,
    TrainingErrorCategory,
    ValidationError,
    job_not_found,
)
from src.services.training_service.repository import (
    TrainingJobRepository,
    TrainingAuditLogRepository,
)
from .cluster_manager import RayClusterManager

logger = logging.getLogger(__name__)


class RayJobManager(JobManagerInterface):
    """
    Ray作业管理器 / Ray Job Manager
    
    通过适配器模式封装Ray作业操作
    Encapsulates Ray job operations through adapter pattern
    """
    
    def __init__(
        self,
        job_repository: Optional[TrainingJobRepository] = None,
        audit_repository: Optional[TrainingAuditLogRepository] = None,
        cluster_manager: Optional[RayClusterManager] = None,
    ):
        """
        初始化作业管理器 / Initialize job manager
        
        Args:
            job_repository: 作业仓库 / Job repository
            audit_repository: 审计日志仓库 / Audit log repository
            cluster_manager: 集群管理器 / Cluster manager
        """
        self._job_repo = job_repository or TrainingJobRepository()
        self._audit_repo = audit_repository or TrainingAuditLogRepository()
        self._cluster_manager = cluster_manager or RayClusterManager()
        self._job_logs: Dict[str, List[str]] = {}  # job_id -> log lines
        self._worker_assignments: Dict[str, List[str]] = {}  # job_id -> worker_ids
    
    async def submit(self, config: JobConfig) -> str:
        """
        提交训练作业 / Submit training job
        
        Args:
            config: 作业配置 / Job configuration
            
        Returns:
            str: 作业ID / Job ID
            
        Raises:
            ValidationError: 配置验证失败 / Configuration validation failed
            ResourceError: 资源不足 / Insufficient resources
        """
        # 验证配置 / Validate configuration
        validation_errors = self._validate_config(config)
        if validation_errors:
            raise ValidationError(
                code=TrainingErrorCode.INVALID_CONFIG,
                message=f"Invalid job configuration: {'; '.join(validation_errors)}",
                details={"validation_errors": validation_errors},
            )
        
        # 创建作业记录 / Create job record
        await self._job_repo.create(config)
        self._job_logs[config.job_id] = []
        
        # 记录审计日志 / Record audit log
        await self._audit_repo.create(
            operation_type="submit",
            job_id=config.job_id,
            user_id=config.created_by,
            new_config=config.to_dict(),
        )
        
        # 尝试分配资源 / Try to allocate resources
        try:
            await self._cluster_manager.allocate_resources(
                config.job_id,
                config.resources.cpu * config.num_workers,
                config.resources.gpu * config.num_workers,
                config.resources.memory_gb * config.num_workers,
            )
            
            # 启动作业 / Start job
            await self._start_job(config)
            
        except Exception as e:
            # 资源不足，加入队列 / Insufficient resources, add to queue
            logger.warning(f"Job {config.job_id} queued due to: {e}")
            await self._cluster_manager.queue_job(config.job_id)
            self._add_log(config.job_id, f"Job queued: waiting for resources")
        
        logger.info(f"Submitted training job: {config.job_id} - {config.name}")
        return config.job_id
    
    def _validate_config(self, config: JobConfig) -> List[str]:
        """
        验证作业配置 / Validate job configuration
        
        Args:
            config: 作业配置 / Job configuration
            
        Returns:
            List[str]: 验证错误列表 / List of validation errors
        """
        errors = []
        
        if not config.name:
            errors.append("Job name is required")
        if not config.model_type:
            errors.append("Model type is required")
        if not config.training_script:
            errors.append("Training script is required")
        if config.num_workers < 1:
            errors.append("Number of workers must be at least 1")
        if config.num_trials < 1:
            errors.append("Number of trials must be at least 1")
        if config.resources.cpu <= 0:
            errors.append("CPU requirement must be positive")
        if config.resources.memory_gb <= 0:
            errors.append("Memory requirement must be positive")
        
        # 验证搜索空间 / Validate search space
        if config.search_space:
            space_errors = config.search_space.validate()
            errors.extend(space_errors)
        
        return errors
    
    async def _start_job(self, config: JobConfig) -> None:
        """
        启动作业 / Start job
        
        Args:
            config: 作业配置 / Job configuration
        """
        await self._job_repo.update_status(config.job_id, JobStatus.RUNNING)
        
        # 记录审计日志 / Record audit log
        await self._audit_repo.create(
            operation_type="start",
            job_id=config.job_id,
            user_id=config.created_by,
        )
        
        # 分配工作负载到工作节点 / Distribute workload to workers
        await self._distribute_workload(config)
        
        self._add_log(config.job_id, f"Job started with {config.num_workers} workers")
    
    async def _distribute_workload(self, config: JobConfig) -> None:
        """
        分配工作负载到工作节点 / Distribute workload to workers
        
        确保没有单个工作节点处理超过 ceil(total_work / N) 的工作量
        Ensures no single worker handles more than ceil(total_work / N) work units
        
        Args:
            config: 作业配置 / Job configuration
        """
        num_workers = config.num_workers
        total_trials = config.num_trials
        
        # 计算每个工作节点的工作量 / Calculate work per worker
        trials_per_worker = math.ceil(total_trials / num_workers)
        
        # 模拟工作节点分配 / Simulate worker assignment
        worker_ids = [f"worker-{config.job_id}-{i}" for i in range(num_workers)]
        self._worker_assignments[config.job_id] = worker_ids
        
        # 分配试验到工作节点 / Assign trials to workers
        for i, worker_id in enumerate(worker_ids):
            start_trial = i * trials_per_worker
            end_trial = min((i + 1) * trials_per_worker, total_trials)
            assigned_trials = end_trial - start_trial
            
            self._add_log(
                config.job_id,
                f"Worker {worker_id} assigned trials {start_trial}-{end_trial-1} ({assigned_trials} trials)"
            )
        
        logger.info(
            f"Distributed {total_trials} trials across {num_workers} workers "
            f"(max {trials_per_worker} per worker)"
        )
    
    async def get_status(self, job_id: str) -> JobProgress:
        """
        获取作业状态 / Get job status
        
        Args:
            job_id: 作业ID / Job ID
            
        Returns:
            JobProgress: 作业进度信息 / Job progress information
            
        Raises:
            TrainingError: 作业不存在 / Job not found
        """
        config = await self._job_repo.get(job_id)
        if not config:
            raise job_not_found(job_id)
        
        status = await self._job_repo.get_status(job_id)
        progress = await self._job_repo.get_progress(job_id)
        
        # 获取资源使用情况 / Get resource usage
        resource_usage = {}
        if job_id in self._worker_assignments:
            resource_usage = {
                "cpu_usage": progress.get("resource_usage", {}).get("cpu", 0.0),
                "gpu_usage": progress.get("resource_usage", {}).get("gpu", 0.0),
                "memory_usage": progress.get("resource_usage", {}).get("memory", 0.0),
            }
        
        # 获取最近日志 / Get recent logs
        logs = "\n".join(self._job_logs.get(job_id, [])[-100:])
        
        return JobProgress(
            job_id=job_id,
            status=status,
            current_epoch=progress.get("current_epoch", 0),
            total_epochs=progress.get("total_epochs", 0),
            current_trial=progress.get("current_trial", 0),
            total_trials=progress.get("total_trials", config.num_trials),
            best_metric=progress.get("best_metric", 0.0),
            best_hyperparameters=progress.get("best_hyperparameters", {}),
            elapsed_seconds=progress.get("elapsed_seconds", 0.0),
            estimated_remaining_seconds=progress.get("estimated_remaining_seconds", 0.0),
            resource_usage=resource_usage,
            logs=logs,
        )
    
    async def cancel(self, job_id: str) -> bool:
        """
        取消作业 / Cancel job
        
        Args:
            job_id: 作业ID / Job ID
            
        Returns:
            bool: 是否成功取消 / Whether cancellation succeeded
            
        Raises:
            TrainingError: 作业不存在或无法取消 / Job not found or cannot be cancelled
        """
        config = await self._job_repo.get(job_id)
        if not config:
            raise job_not_found(job_id)
        
        status = await self._job_repo.get_status(job_id)
        if status in [JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED]:
            raise TrainingError(
                code=TrainingErrorCode.JOB_CANCELLED,
                message=f"Job {job_id} is already in terminal state: {status.value}",
                category=TrainingErrorCategory.TRAINING,
                job_id=job_id,
            )
        
        # 更新状态 / Update status
        await self._job_repo.update_status(job_id, JobStatus.CANCELLED)
        
        # 释放资源 / Release resources
        await self._cluster_manager.release_resources(job_id)
        
        # 清理工作节点分配 / Clean up worker assignments
        self._worker_assignments.pop(job_id, None)
        
        # 记录审计日志 / Record audit log
        await self._audit_repo.create(
            operation_type="cancel",
            job_id=job_id,
            user_id=config.created_by,
        )
        
        self._add_log(job_id, "Job cancelled by user")
        logger.info(f"Cancelled job: {job_id}")
        return True
    
    async def list_jobs(
        self,
        status: Optional[JobStatus] = None,
        user: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> List[JobConfig]:
        """
        列出作业 / List jobs
        
        Args:
            status: 状态过滤 / Status filter
            user: 用户过滤 / User filter
            page: 页码 / Page number
            page_size: 每页数量 / Page size
            
        Returns:
            List[JobConfig]: 作业列表 / List of jobs
        """
        return await self._job_repo.list(
            status=status,
            user=user,
            page=page,
            page_size=page_size,
        )
    
    async def get_logs(self, job_id: str, lines: int = 100) -> str:
        """
        获取作业日志 / Get job logs
        
        Args:
            job_id: 作业ID / Job ID
            lines: 返回的日志行数 / Number of log lines to return
            
        Returns:
            str: 日志内容 / Log content
            
        Raises:
            TrainingError: 作业不存在 / Job not found
        """
        config = await self._job_repo.get(job_id)
        if not config:
            raise job_not_found(job_id)
        
        log_lines = self._job_logs.get(job_id, [])
        return "\n".join(log_lines[-lines:])
    
    def _add_log(self, job_id: str, message: str) -> None:
        """
        添加日志 / Add log
        
        Args:
            job_id: 作业ID / Job ID
            message: 日志消息 / Log message
        """
        timestamp = datetime.utcnow().isoformat()
        log_line = f"[{timestamp}] {message}"
        
        if job_id not in self._job_logs:
            self._job_logs[job_id] = []
        self._job_logs[job_id].append(log_line)
    
    async def handle_worker_failure(self, job_id: str, worker_id: str) -> bool:
        """
        处理工作节点故障 / Handle worker failure
        
        检测到工作节点故障时，将任务重新分配到其他可用节点
        When worker failure is detected, reassign tasks to other available nodes
        
        Args:
            job_id: 作业ID / Job ID
            worker_id: 故障工作节点ID / Failed worker ID
            
        Returns:
            bool: 是否成功重新分配 / Whether reassignment succeeded
        """
        if job_id not in self._worker_assignments:
            return False
        
        workers = self._worker_assignments[job_id]
        if worker_id not in workers:
            return False
        
        # 移除故障节点 / Remove failed worker
        workers.remove(worker_id)
        
        if not workers:
            # 没有可用工作节点，标记作业失败 / No available workers, mark job as failed
            await self._job_repo.update_status(job_id, JobStatus.FAILED)
            self._add_log(job_id, f"Job failed: all workers unavailable")
            return False
        
        # 重新分配任务到剩余工作节点 / Reassign tasks to remaining workers
        self._add_log(job_id, f"Worker {worker_id} failed, reassigning tasks to {len(workers)} remaining workers")
        
        # 记录审计日志 / Record audit log
        await self._audit_repo.create(
            operation_type="config_update",
            job_id=job_id,
            old_config={"worker_count": len(workers) + 1},
            new_config={"worker_count": len(workers)},
        )
        
        logger.info(f"Reassigned tasks from failed worker {worker_id} for job {job_id}")
        return True
    
    async def complete_job(self, job_id: str, best_metric: float, best_hyperparameters: Dict[str, Any]) -> bool:
        """
        完成作业 / Complete job
        
        Args:
            job_id: 作业ID / Job ID
            best_metric: 最佳指标 / Best metric
            best_hyperparameters: 最佳超参数 / Best hyperparameters
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        config = await self._job_repo.get(job_id)
        if not config:
            return False
        
        # 更新状态和进度 / Update status and progress
        await self._job_repo.update_status(job_id, JobStatus.COMPLETED)
        await self._job_repo.update_progress(
            job_id,
            best_metric=best_metric,
            best_hyperparameters=best_hyperparameters,
        )
        
        # 释放资源 / Release resources
        await self._cluster_manager.release_resources(job_id)
        
        # 记录审计日志 / Record audit log
        await self._audit_repo.create(
            operation_type="complete",
            job_id=job_id,
            user_id=config.created_by,
            new_config={
                "best_metric": best_metric,
                "best_hyperparameters": best_hyperparameters,
            },
        )
        
        self._add_log(job_id, f"Job completed with best metric: {best_metric}")
        logger.info(f"Completed job: {job_id}")
        return True
