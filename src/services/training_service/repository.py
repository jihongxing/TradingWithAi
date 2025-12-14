"""
Ray分布式训练数据访问层 / Ray Distributed Training Repository Layer

提供训练数据的持久化操作
Provides persistence operations for training data
"""
from datetime import datetime
from typing import Dict, List, Optional, Any
from uuid import UUID
import logging

from .models import (
    JobStatus,
    TrialStatus,
    JobConfig,
    TrialResult,
    Checkpoint,
    ClusterNode,
    TrainingPipeline,
)
from .exceptions import (
    TrainingErrorCode,
    job_not_found,
    checkpoint_not_found,
)

logger = logging.getLogger(__name__)


class TrainingJobRepository:
    """
    训练作业仓库 / Training Job Repository
    
    管理训练作业的CRUD操作
    Manages CRUD operations for training jobs
    
    Note: 当前使用内存存储，后续将迁移到PostgreSQL
    Currently uses in-memory storage, will migrate to PostgreSQL later
    """
    
    def __init__(self):
        """初始化仓库 / Initialize repository"""
        self._jobs: Dict[str, JobConfig] = {}
        self._job_status: Dict[str, JobStatus] = {}
        self._job_progress: Dict[str, Dict[str, Any]] = {}
    
    async def create(self, config: JobConfig) -> JobConfig:
        """
        创建训练作业 / Create training job
        
        Args:
            config: 作业配置 / Job configuration
            
        Returns:
            JobConfig: 创建的作业 / Created job
        """
        self._jobs[config.job_id] = config
        self._job_status[config.job_id] = JobStatus.PENDING
        self._job_progress[config.job_id] = {
            "current_epoch": 0,
            "total_epochs": 0,
            "current_trial": 0,
            "total_trials": config.num_trials,
            "best_metric": 0.0,
            "best_hyperparameters": {},
            "elapsed_seconds": 0.0,
            "resource_usage": {},
        }
        
        logger.info(f"Created training job: {config.job_id} - {config.name}")
        return config
    
    async def get(self, job_id: str) -> Optional[JobConfig]:
        """
        获取训练作业 / Get training job
        
        Args:
            job_id: 作业ID / Job ID
            
        Returns:
            Optional[JobConfig]: 作业配置 / Job configuration
        """
        return self._jobs.get(job_id)
    
    async def get_status(self, job_id: str) -> Optional[JobStatus]:
        """
        获取作业状态 / Get job status
        
        Args:
            job_id: 作业ID / Job ID
            
        Returns:
            Optional[JobStatus]: 作业状态 / Job status
        """
        return self._job_status.get(job_id)
    
    async def get_progress(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        获取作业进度 / Get job progress
        
        Args:
            job_id: 作业ID / Job ID
            
        Returns:
            Optional[Dict[str, Any]]: 进度信息 / Progress information
        """
        return self._job_progress.get(job_id)
    
    async def update_status(self, job_id: str, status: JobStatus) -> bool:
        """
        更新作业状态 / Update job status
        
        Args:
            job_id: 作业ID / Job ID
            status: 新状态 / New status
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        if job_id not in self._jobs:
            return False
        
        self._job_status[job_id] = status
        logger.info(f"Updated job {job_id} status to {status.value}")
        return True
    
    async def update_progress(
        self,
        job_id: str,
        **kwargs,
    ) -> bool:
        """
        更新作业进度 / Update job progress
        
        Args:
            job_id: 作业ID / Job ID
            **kwargs: 进度字段 / Progress fields
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        if job_id not in self._job_progress:
            return False
        
        self._job_progress[job_id].update(kwargs)
        return True
    
    async def list(
        self,
        status: Optional[JobStatus] = None,
        user: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> List[JobConfig]:
        """
        列出训练作业 / List training jobs
        
        Args:
            status: 状态过滤 / Status filter
            user: 用户过滤 / User filter
            page: 页码 / Page number
            page_size: 每页数量 / Page size
            
        Returns:
            List[JobConfig]: 作业列表 / List of jobs
        """
        jobs = list(self._jobs.values())
        
        # 应用过滤 / Apply filters
        if status:
            jobs = [j for j in jobs if self._job_status.get(j.job_id) == status]
        if user:
            jobs = [j for j in jobs if j.created_by == user]
        
        # 按创建时间降序排序 / Sort by creation time descending
        jobs.sort(key=lambda j: j.created_at, reverse=True)
        
        # 分页 / Pagination
        start = (page - 1) * page_size
        end = start + page_size
        
        return jobs[start:end]
    
    async def delete(self, job_id: str) -> bool:
        """
        删除训练作业 / Delete training job
        
        Args:
            job_id: 作业ID / Job ID
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        if job_id not in self._jobs:
            return False
        
        del self._jobs[job_id]
        self._job_status.pop(job_id, None)
        self._job_progress.pop(job_id, None)
        
        logger.info(f"Deleted training job: {job_id}")
        return True
    
    async def count(
        self,
        status: Optional[JobStatus] = None,
        user: Optional[str] = None,
    ) -> int:
        """
        统计作业数量 / Count jobs
        
        Args:
            status: 状态过滤 / Status filter
            user: 用户过滤 / User filter
            
        Returns:
            int: 作业数量 / Job count
        """
        jobs = list(self._jobs.values())
        
        if status:
            jobs = [j for j in jobs if self._job_status.get(j.job_id) == status]
        if user:
            jobs = [j for j in jobs if j.created_by == user]
        
        return len(jobs)


class TrialRepository:
    """
    试验仓库 / Trial Repository
    
    管理超参数搜索试验的CRUD操作
    Manages CRUD operations for hyperparameter search trials
    """
    
    def __init__(self):
        """初始化仓库 / Initialize repository"""
        self._trials: Dict[str, TrialResult] = {}
        self._job_trials: Dict[str, List[str]] = {}  # job_id -> trial_ids
        self._search_trials: Dict[str, List[str]] = {}  # search_id -> trial_ids
    
    async def create(
        self,
        trial: TrialResult,
        job_id: str,
        search_id: Optional[str] = None,
    ) -> TrialResult:
        """
        创建试验记录 / Create trial record
        
        Args:
            trial: 试验结果 / Trial result
            job_id: 所属作业ID / Parent job ID
            search_id: 所属搜索ID / Parent search ID
            
        Returns:
            TrialResult: 创建的试验 / Created trial
        """
        self._trials[trial.trial_id] = trial
        
        # 关联到作业 / Associate with job
        if job_id not in self._job_trials:
            self._job_trials[job_id] = []
        self._job_trials[job_id].append(trial.trial_id)
        
        # 关联到搜索 / Associate with search
        if search_id:
            if search_id not in self._search_trials:
                self._search_trials[search_id] = []
            self._search_trials[search_id].append(trial.trial_id)
        
        logger.info(f"Created trial: {trial.trial_id} for job: {job_id}")
        return trial
    
    async def get(self, trial_id: str) -> Optional[TrialResult]:
        """
        获取试验记录 / Get trial record
        
        Args:
            trial_id: 试验ID / Trial ID
            
        Returns:
            Optional[TrialResult]: 试验结果 / Trial result
        """
        return self._trials.get(trial_id)
    
    async def update(self, trial: TrialResult) -> bool:
        """
        更新试验记录 / Update trial record
        
        Args:
            trial: 试验结果 / Trial result
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        if trial.trial_id not in self._trials:
            return False
        
        self._trials[trial.trial_id] = trial
        return True
    
    async def list_by_job(self, job_id: str) -> List[TrialResult]:
        """
        列出作业的所有试验 / List all trials for a job
        
        Args:
            job_id: 作业ID / Job ID
            
        Returns:
            List[TrialResult]: 试验列表 / List of trials
        """
        trial_ids = self._job_trials.get(job_id, [])
        return [self._trials[tid] for tid in trial_ids if tid in self._trials]
    
    async def list_by_search(self, search_id: str) -> List[TrialResult]:
        """
        列出搜索的所有试验 / List all trials for a search
        
        Args:
            search_id: 搜索ID / Search ID
            
        Returns:
            List[TrialResult]: 试验列表 / List of trials
        """
        trial_ids = self._search_trials.get(search_id, [])
        return [self._trials[tid] for tid in trial_ids if tid in self._trials]
    
    async def get_best_trial(
        self,
        search_id: str,
        metric: str,
        ascending: bool = False,
    ) -> Optional[TrialResult]:
        """
        获取最佳试验 / Get best trial
        
        Args:
            search_id: 搜索ID / Search ID
            metric: 比较指标 / Comparison metric
            ascending: 是否升序(True表示越小越好) / Whether ascending
            
        Returns:
            Optional[TrialResult]: 最佳试验 / Best trial
        """
        trials = await self.list_by_search(search_id)
        completed_trials = [t for t in trials if t.status == TrialStatus.COMPLETED]
        
        if not completed_trials:
            return None
        
        # 按指标排序 / Sort by metric
        sorted_trials = sorted(
            completed_trials,
            key=lambda t: t.metrics.get(metric, float('inf') if ascending else float('-inf')),
            reverse=not ascending,
        )
        
        return sorted_trials[0] if sorted_trials else None
    
    async def compare_trials(
        self,
        search_id: str,
        metric: str,
        ascending: bool = False,
    ) -> List[TrialResult]:
        """
        比较试验结果 / Compare trial results
        
        Args:
            search_id: 搜索ID / Search ID
            metric: 比较指标 / Comparison metric
            ascending: 是否升序 / Whether ascending
            
        Returns:
            List[TrialResult]: 排序后的试验列表 / Sorted list of trials
        """
        trials = await self.list_by_search(search_id)
        
        return sorted(
            trials,
            key=lambda t: t.metrics.get(metric, float('inf') if ascending else float('-inf')),
            reverse=not ascending,
        )



class CheckpointRepository:
    """
    检查点仓库 / Checkpoint Repository
    
    管理检查点的CRUD操作
    Manages CRUD operations for checkpoints
    """
    
    def __init__(self):
        """初始化仓库 / Initialize repository"""
        self._checkpoints: Dict[str, Checkpoint] = {}
        self._job_checkpoints: Dict[str, List[str]] = {}  # job_id -> checkpoint_ids
        self._trial_checkpoints: Dict[str, List[str]] = {}  # trial_id -> checkpoint_ids
    
    async def create(self, checkpoint: Checkpoint) -> Checkpoint:
        """
        创建检查点记录 / Create checkpoint record
        
        Args:
            checkpoint: 检查点 / Checkpoint
            
        Returns:
            Checkpoint: 创建的检查点 / Created checkpoint
        """
        self._checkpoints[checkpoint.checkpoint_id] = checkpoint
        
        # 关联到作业 / Associate with job
        if checkpoint.job_id:
            if checkpoint.job_id not in self._job_checkpoints:
                self._job_checkpoints[checkpoint.job_id] = []
            self._job_checkpoints[checkpoint.job_id].append(checkpoint.checkpoint_id)
        
        # 关联到试验 / Associate with trial
        if checkpoint.trial_id:
            if checkpoint.trial_id not in self._trial_checkpoints:
                self._trial_checkpoints[checkpoint.trial_id] = []
            self._trial_checkpoints[checkpoint.trial_id].append(checkpoint.checkpoint_id)
        
        logger.info(
            f"Created checkpoint: {checkpoint.checkpoint_id} "
            f"for job: {checkpoint.job_id}, epoch: {checkpoint.epoch}"
        )
        return checkpoint
    
    async def get(self, checkpoint_id: str) -> Optional[Checkpoint]:
        """
        获取检查点 / Get checkpoint
        
        Args:
            checkpoint_id: 检查点ID / Checkpoint ID
            
        Returns:
            Optional[Checkpoint]: 检查点 / Checkpoint
        """
        return self._checkpoints.get(checkpoint_id)
    
    async def list_by_job(
        self,
        job_id: str,
        trial_id: Optional[str] = None,
    ) -> List[Checkpoint]:
        """
        列出作业的检查点 / List checkpoints for a job
        
        Args:
            job_id: 作业ID / Job ID
            trial_id: 试验ID(可选) / Trial ID (optional)
            
        Returns:
            List[Checkpoint]: 检查点列表 / List of checkpoints
        """
        checkpoint_ids = self._job_checkpoints.get(job_id, [])
        checkpoints = [self._checkpoints[cid] for cid in checkpoint_ids if cid in self._checkpoints]
        
        if trial_id:
            checkpoints = [c for c in checkpoints if c.trial_id == trial_id]
        
        # 按创建时间降序排序 / Sort by creation time descending
        checkpoints.sort(key=lambda c: c.created_at, reverse=True)
        
        return checkpoints
    
    async def delete(self, checkpoint_id: str) -> bool:
        """
        删除检查点 / Delete checkpoint
        
        Args:
            checkpoint_id: 检查点ID / Checkpoint ID
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        checkpoint = self._checkpoints.get(checkpoint_id)
        if not checkpoint:
            return False
        
        # 从关联列表中移除 / Remove from association lists
        if checkpoint.job_id and checkpoint.job_id in self._job_checkpoints:
            self._job_checkpoints[checkpoint.job_id] = [
                cid for cid in self._job_checkpoints[checkpoint.job_id]
                if cid != checkpoint_id
            ]
        
        if checkpoint.trial_id and checkpoint.trial_id in self._trial_checkpoints:
            self._trial_checkpoints[checkpoint.trial_id] = [
                cid for cid in self._trial_checkpoints[checkpoint.trial_id]
                if cid != checkpoint_id
            ]
        
        del self._checkpoints[checkpoint_id]
        logger.info(f"Deleted checkpoint: {checkpoint_id}")
        return True
    
    async def cleanup_old(self, job_id: str, keep_count: int) -> int:
        """
        清理旧检查点 / Cleanup old checkpoints
        
        保留最近的N个检查点
        Keep the N most recent checkpoints
        
        Args:
            job_id: 作业ID / Job ID
            keep_count: 保留数量 / Number to keep
            
        Returns:
            int: 删除的数量 / Number deleted
        """
        checkpoints = await self.list_by_job(job_id)
        
        if len(checkpoints) <= keep_count:
            return 0
        
        # 删除旧的检查点 / Delete old checkpoints
        to_delete = checkpoints[keep_count:]
        deleted_count = 0
        
        for checkpoint in to_delete:
            if await self.delete(checkpoint.checkpoint_id):
                deleted_count += 1
        
        logger.info(f"Cleaned up {deleted_count} old checkpoints for job: {job_id}")
        return deleted_count
    
    async def get_latest(self, job_id: str, trial_id: Optional[str] = None) -> Optional[Checkpoint]:
        """
        获取最新检查点 / Get latest checkpoint
        
        Args:
            job_id: 作业ID / Job ID
            trial_id: 试验ID(可选) / Trial ID (optional)
            
        Returns:
            Optional[Checkpoint]: 最新检查点 / Latest checkpoint
        """
        checkpoints = await self.list_by_job(job_id, trial_id)
        return checkpoints[0] if checkpoints else None


class ClusterNodeRepository:
    """
    集群节点仓库 / Cluster Node Repository
    
    管理集群节点的CRUD操作
    Manages CRUD operations for cluster nodes
    """
    
    def __init__(self):
        """初始化仓库 / Initialize repository"""
        self._nodes: Dict[str, ClusterNode] = {}
    
    async def create_or_update(self, node: ClusterNode) -> ClusterNode:
        """
        创建或更新节点 / Create or update node
        
        Args:
            node: 节点信息 / Node information
            
        Returns:
            ClusterNode: 节点 / Node
        """
        self._nodes[node.node_id] = node
        logger.info(f"Updated cluster node: {node.node_id} ({node.hostname})")
        return node
    
    async def get(self, node_id: str) -> Optional[ClusterNode]:
        """
        获取节点 / Get node
        
        Args:
            node_id: 节点ID / Node ID
            
        Returns:
            Optional[ClusterNode]: 节点 / Node
        """
        return self._nodes.get(node_id)
    
    async def list(self, healthy_only: bool = False) -> List[ClusterNode]:
        """
        列出所有节点 / List all nodes
        
        Args:
            healthy_only: 是否只返回健康节点 / Whether to return only healthy nodes
            
        Returns:
            List[ClusterNode]: 节点列表 / List of nodes
        """
        nodes = list(self._nodes.values())
        
        if healthy_only:
            nodes = [n for n in nodes if n.is_healthy]
        
        return nodes
    
    async def update_heartbeat(self, node_id: str) -> bool:
        """
        更新节点心跳 / Update node heartbeat
        
        Args:
            node_id: 节点ID / Node ID
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        node = self._nodes.get(node_id)
        if not node:
            return False
        
        node.last_heartbeat = datetime.utcnow()
        return True
    
    async def update_health(self, node_id: str, is_healthy: bool) -> bool:
        """
        更新节点健康状态 / Update node health status
        
        Args:
            node_id: 节点ID / Node ID
            is_healthy: 是否健康 / Whether healthy
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        node = self._nodes.get(node_id)
        if not node:
            return False
        
        node.is_healthy = is_healthy
        return True
    
    async def update_resources(
        self,
        node_id: str,
        available_cpu: float,
        available_gpu: float,
        available_memory_gb: float,
    ) -> bool:
        """
        更新节点可用资源 / Update node available resources
        
        Args:
            node_id: 节点ID / Node ID
            available_cpu: 可用CPU / Available CPU
            available_gpu: 可用GPU / Available GPU
            available_memory_gb: 可用内存 / Available memory
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        node = self._nodes.get(node_id)
        if not node:
            return False
        
        node.available_cpu = available_cpu
        node.available_gpu = available_gpu
        node.available_memory_gb = available_memory_gb
        return True
    
    async def delete(self, node_id: str) -> bool:
        """
        删除节点 / Delete node
        
        Args:
            node_id: 节点ID / Node ID
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        if node_id not in self._nodes:
            return False
        
        del self._nodes[node_id]
        logger.info(f"Deleted cluster node: {node_id}")
        return True
    
    async def get_total_resources(self) -> Dict[str, float]:
        """
        获取集群总资源 / Get total cluster resources
        
        Returns:
            Dict[str, float]: 总资源 / Total resources
        """
        nodes = await self.list(healthy_only=True)
        
        return {
            "total_cpu": sum(n.total_cpu for n in nodes),
            "total_gpu": sum(n.total_gpu for n in nodes),
            "total_memory_gb": sum(n.total_memory_gb for n in nodes),
            "available_cpu": sum(n.available_cpu for n in nodes),
            "available_gpu": sum(n.available_gpu for n in nodes),
            "available_memory_gb": sum(n.available_memory_gb for n in nodes),
        }


class TrainingPipelineRepository:
    """
    训练管道仓库 / Training Pipeline Repository
    
    管理训练管道的CRUD操作
    Manages CRUD operations for training pipelines
    """
    
    def __init__(self):
        """初始化仓库 / Initialize repository"""
        self._pipelines: Dict[str, TrainingPipeline] = {}
    
    async def create(self, pipeline: TrainingPipeline) -> TrainingPipeline:
        """
        创建管道 / Create pipeline
        
        Args:
            pipeline: 管道配置 / Pipeline configuration
            
        Returns:
            TrainingPipeline: 创建的管道 / Created pipeline
        """
        self._pipelines[pipeline.pipeline_id] = pipeline
        logger.info(f"Created training pipeline: {pipeline.pipeline_id} - {pipeline.name}")
        return pipeline
    
    async def get(self, pipeline_id: str) -> Optional[TrainingPipeline]:
        """
        获取管道 / Get pipeline
        
        Args:
            pipeline_id: 管道ID / Pipeline ID
            
        Returns:
            Optional[TrainingPipeline]: 管道 / Pipeline
        """
        return self._pipelines.get(pipeline_id)
    
    async def update(self, pipeline: TrainingPipeline) -> bool:
        """
        更新管道 / Update pipeline
        
        Args:
            pipeline: 管道配置 / Pipeline configuration
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        if pipeline.pipeline_id not in self._pipelines:
            return False
        
        self._pipelines[pipeline.pipeline_id] = pipeline
        return True
    
    async def list(
        self,
        status: Optional[JobStatus] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> List[TrainingPipeline]:
        """
        列出管道 / List pipelines
        
        Args:
            status: 状态过滤 / Status filter
            page: 页码 / Page number
            page_size: 每页数量 / Page size
            
        Returns:
            List[TrainingPipeline]: 管道列表 / List of pipelines
        """
        pipelines = list(self._pipelines.values())
        
        if status:
            pipelines = [p for p in pipelines if p.status == status]
        
        # 按创建时间降序排序 / Sort by creation time descending
        pipelines.sort(key=lambda p: p.created_at, reverse=True)
        
        # 分页 / Pagination
        start = (page - 1) * page_size
        end = start + page_size
        
        return pipelines[start:end]
    
    async def delete(self, pipeline_id: str) -> bool:
        """
        删除管道 / Delete pipeline
        
        Args:
            pipeline_id: 管道ID / Pipeline ID
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        if pipeline_id not in self._pipelines:
            return False
        
        del self._pipelines[pipeline_id]
        logger.info(f"Deleted training pipeline: {pipeline_id}")
        return True


class TrainingAuditLogRepository:
    """
    训练审计日志仓库 / Training Audit Log Repository
    
    管理训练审计日志的CRUD操作
    Manages CRUD operations for training audit logs
    """
    
    def __init__(self):
        """初始化仓库 / Initialize repository"""
        self._logs: List[Dict[str, Any]] = []
    
    async def create(
        self,
        operation_type: str,
        job_id: Optional[str] = None,
        trial_id: Optional[str] = None,
        user_id: Optional[str] = None,
        old_config: Optional[Dict[str, Any]] = None,
        new_config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        创建审计日志 / Create audit log
        
        Args:
            operation_type: 操作类型 / Operation type
            job_id: 作业ID / Job ID
            trial_id: 试验ID / Trial ID
            user_id: 用户ID / User ID
            old_config: 旧配置 / Old configuration
            new_config: 新配置 / New configuration
            
        Returns:
            Dict[str, Any]: 创建的日志 / Created log
        """
        log_entry = {
            "id": str(len(self._logs) + 1),
            "operation_type": operation_type,
            "job_id": job_id,
            "trial_id": trial_id,
            "user_id": user_id,
            "old_config": old_config,
            "new_config": new_config,
            "created_at": datetime.utcnow().isoformat(),
        }
        
        self._logs.append(log_entry)
        logger.info(f"Created audit log: {operation_type} for job: {job_id}")
        return log_entry
    
    async def list(
        self,
        job_id: Optional[str] = None,
        user_id: Optional[str] = None,
        operation_type: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 50,
    ) -> List[Dict[str, Any]]:
        """
        列出审计日志 / List audit logs
        
        Args:
            job_id: 作业ID过滤 / Job ID filter
            user_id: 用户ID过滤 / User ID filter
            operation_type: 操作类型过滤 / Operation type filter
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            page: 页码 / Page number
            page_size: 每页数量 / Page size
            
        Returns:
            List[Dict[str, Any]]: 日志列表 / List of logs
        """
        logs = self._logs.copy()
        
        # 应用过滤 / Apply filters
        if job_id:
            logs = [l for l in logs if l.get("job_id") == job_id]
        if user_id:
            logs = [l for l in logs if l.get("user_id") == user_id]
        if operation_type:
            logs = [l for l in logs if l.get("operation_type") == operation_type]
        if start_time:
            logs = [l for l in logs if l.get("created_at", "") >= start_time.isoformat()]
        if end_time:
            logs = [l for l in logs if l.get("created_at", "") <= end_time.isoformat()]
        
        # 按时间降序排序 / Sort by time descending
        logs.sort(key=lambda l: l.get("created_at", ""), reverse=True)
        
        # 分页 / Pagination
        start = (page - 1) * page_size
        end = start + page_size
        
        return logs[start:end]
    
    async def export_csv(
        self,
        job_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> str:
        """
        导出为CSV格式 / Export to CSV format
        
        Args:
            job_id: 作业ID过滤 / Job ID filter
            user_id: 用户ID过滤 / User ID filter
            
        Returns:
            str: CSV内容 / CSV content
        """
        logs = await self.list(job_id=job_id, user_id=user_id, page_size=10000)
        
        if not logs:
            return "operation_type,job_id,trial_id,user_id,created_at\n"
        
        lines = ["operation_type,job_id,trial_id,user_id,created_at"]
        for log in logs:
            line = ",".join([
                str(log.get("operation_type", "")),
                str(log.get("job_id", "")),
                str(log.get("trial_id", "")),
                str(log.get("user_id", "")),
                str(log.get("created_at", "")),
            ])
            lines.append(line)
        
        return "\n".join(lines)
    
    async def export_json(
        self,
        job_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> str:
        """
        导出为JSON格式 / Export to JSON format
        
        Args:
            job_id: 作业ID过滤 / Job ID filter
            user_id: 用户ID过滤 / User ID filter
            
        Returns:
            str: JSON内容 / JSON content
        """
        import json
        logs = await self.list(job_id=job_id, user_id=user_id, page_size=10000)
        return json.dumps(logs, ensure_ascii=False, indent=2)
