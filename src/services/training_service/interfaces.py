"""
Ray分布式训练接口定义 / Ray Distributed Training Interface Definitions

定义训练服务相关的抽象接口
Defines abstract interfaces for training service
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from .models import (
    JobConfig,
    JobProgress,
    JobStatus,
    SearchAlgorithm,
    SearchSpace,
    TrialResult,
    Checkpoint,
    ClusterNode,
    PipelineStage,
    TrainingPipeline,
)


class JobManagerInterface(ABC):
    """
    作业管理器接口 / Job Manager Interface
    
    定义训练作业管理相关的操作
    Defines operations for training job management
    """
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass


class HyperparameterSearchInterface(ABC):
    """
    超参数搜索接口 / Hyperparameter Search Interface
    
    定义超参数搜索相关的操作
    Defines operations for hyperparameter search
    """
    
    @abstractmethod
    async def create_search(
        self,
        search_space: SearchSpace,
        algorithm: SearchAlgorithm,
        num_trials: int,
        optimization_metric: str,
        optimization_mode: str = "max",
    ) -> str:
        """
        创建搜索任务 / Create search task
        
        Args:
            search_space: 搜索空间 / Search space
            algorithm: 搜索算法 / Search algorithm
            num_trials: 试验次数 / Number of trials
            optimization_metric: 优化指标 / Optimization metric
            optimization_mode: 优化模式(max/min) / Optimization mode
            
        Returns:
            str: 搜索ID / Search ID
            
        Raises:
            ValidationError: 搜索空间验证失败 / Search space validation failed
        """
        pass
    
    @abstractmethod
    async def get_best_config(self, search_id: str) -> Dict[str, Any]:
        """
        获取最优配置 / Get best configuration
        
        Args:
            search_id: 搜索ID / Search ID
            
        Returns:
            Dict[str, Any]: 最优超参数配置 / Best hyperparameter configuration
            
        Raises:
            TrainingError: 搜索不存在或未完成 / Search not found or not completed
        """
        pass
    
    @abstractmethod
    async def list_trials(self, search_id: str) -> List[TrialResult]:
        """
        列出所有试验 / List all trials
        
        Args:
            search_id: 搜索ID / Search ID
            
        Returns:
            List[TrialResult]: 试验结果列表 / List of trial results
        """
        pass
    
    @abstractmethod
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
            ascending: 是否升序 / Whether ascending order
            
        Returns:
            List[TrialResult]: 按指标排序的结果 / Results sorted by metric
        """
        pass
    
    @abstractmethod
    async def stop_trial(self, trial_id: str) -> bool:
        """
        停止试验 / Stop trial
        
        Args:
            trial_id: 试验ID / Trial ID
            
        Returns:
            bool: 是否成功停止 / Whether stop succeeded
        """
        pass
    
    @abstractmethod
    def generate_grid_trials(self, search_space: SearchSpace) -> List[Dict[str, Any]]:
        """
        生成网格搜索试验 / Generate grid search trials
        
        Args:
            search_space: 搜索空间 / Search space
            
        Returns:
            List[Dict[str, Any]]: 所有参数组合 / All parameter combinations
        """
        pass
    
    @abstractmethod
    def sample_random_trial(self, search_space: SearchSpace) -> Dict[str, Any]:
        """
        随机采样试验参数 / Sample random trial parameters
        
        Args:
            search_space: 搜索空间 / Search space
            
        Returns:
            Dict[str, Any]: 采样的参数 / Sampled parameters
        """
        pass


class CheckpointManagerInterface(ABC):
    """
    检查点管理器接口 / Checkpoint Manager Interface
    
    定义检查点管理相关的操作
    Defines operations for checkpoint management
    """
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def delete_checkpoint(self, checkpoint_id: str) -> bool:
        """
        删除检查点 / Delete checkpoint
        
        Args:
            checkpoint_id: 检查点ID / Checkpoint ID
            
        Returns:
            bool: 是否成功删除 / Whether deletion succeeded
        """
        pass
    
    @abstractmethod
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
        pass


class ClusterManagerInterface(ABC):
    """
    集群管理器接口 / Cluster Manager Interface
    
    定义Ray集群管理相关的操作
    Defines operations for Ray cluster management
    """
    
    @abstractmethod
    async def initialize(self, address: Optional[str] = None) -> bool:
        """
        初始化集群连接 / Initialize cluster connection
        
        Args:
            address: Ray集群地址 / Ray cluster address
            
        Returns:
            bool: 是否成功连接 / Whether connection succeeded
            
        Raises:
            ClusterError: 连接失败 / Connection failed
        """
        pass
    
    @abstractmethod
    async def get_nodes(self) -> List[ClusterNode]:
        """
        获取所有节点 / Get all nodes
        
        Returns:
            List[ClusterNode]: 节点列表 / List of nodes
        """
        pass
    
    @abstractmethod
    async def get_available_resources(self) -> Dict[str, float]:
        """
        获取可用资源 / Get available resources
        
        Returns:
            Dict[str, float]: 可用资源字典 / Available resources dictionary
                             包含cpu, gpu, memory_gb等
        """
        pass
    
    @abstractmethod
    async def allocate_resources(
        self,
        job_id: str,
        cpu: float,
        gpu: float,
        memory_gb: float,
    ) -> bool:
        """
        分配资源 / Allocate resources
        
        Args:
            job_id: 作业ID / Job ID
            cpu: CPU核心数 / CPU cores
            gpu: GPU数量 / GPU count
            memory_gb: 内存(GB) / Memory in GB
            
        Returns:
            bool: 是否成功分配 / Whether allocation succeeded
            
        Raises:
            ResourceError: 资源不足 / Insufficient resources
        """
        pass
    
    @abstractmethod
    async def release_resources(self, job_id: str) -> bool:
        """
        释放资源 / Release resources
        
        Args:
            job_id: 作业ID / Job ID
            
        Returns:
            bool: 是否成功释放 / Whether release succeeded
        """
        pass
    
    @abstractmethod
    async def scale_cluster(self, num_workers: int) -> bool:
        """
        扩缩集群 / Scale cluster
        
        Args:
            num_workers: 目标工作节点数 / Target worker count
            
        Returns:
            bool: 是否成功扩缩 / Whether scaling succeeded
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """
        健康检查 / Health check
        
        Returns:
            Dict[str, Any]: 健康状态信息 / Health status information
                           包含is_healthy, node_count, active_jobs等
        """
        pass
    
    @abstractmethod
    async def get_metrics(self) -> Dict[str, Any]:
        """
        获取Prometheus指标 / Get Prometheus metrics
        
        Returns:
            Dict[str, Any]: 指标数据 / Metrics data
        """
        pass



class MLflowIntegrationInterface(ABC):
    """
    MLflow集成接口 / MLflow Integration Interface
    
    定义MLflow集成相关的操作
    Defines operations for MLflow integration
    """
    
    @abstractmethod
    async def create_run(
        self,
        experiment_name: str,
        run_name: str,
        tags: Dict[str, str],
    ) -> str:
        """
        创建MLflow运行 / Create MLflow run
        
        Args:
            experiment_name: 实验名称 / Experiment name
            run_name: 运行名称 / Run name
            tags: 标签 / Tags
            
        Returns:
            str: 运行ID / Run ID
            
        Raises:
            MLflowIntegrationError: 创建失败 / Creation failed
        """
        pass
    
    @abstractmethod
    async def end_run(self, run_id: str, status: str = "FINISHED") -> bool:
        """
        结束MLflow运行 / End MLflow run
        
        Args:
            run_id: 运行ID / Run ID
            status: 结束状态 / End status
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        pass
    
    @abstractmethod
    async def log_metrics(
        self,
        run_id: str,
        metrics: Dict[str, float],
        step: int,
    ) -> bool:
        """
        记录指标 / Log metrics
        
        Args:
            run_id: 运行ID / Run ID
            metrics: 指标字典 / Metrics dictionary
            step: 步骤号 / Step number
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        pass
    
    @abstractmethod
    async def log_params(
        self,
        run_id: str,
        params: Dict[str, Any],
    ) -> bool:
        """
        记录参数 / Log parameters
        
        Args:
            run_id: 运行ID / Run ID
            params: 参数字典 / Parameters dictionary
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        pass
    
    @abstractmethod
    async def register_model(
        self,
        run_id: str,
        model_path: str,
        model_name: str,
    ) -> str:
        """
        注册模型 / Register model
        
        Args:
            run_id: 运行ID / Run ID
            model_path: 模型路径 / Model path
            model_name: 模型名称 / Model name
            
        Returns:
            str: 模型版本 / Model version
            
        Raises:
            MLflowIntegrationError: 注册失败 / Registration failed
        """
        pass
    
    @abstractmethod
    async def get_experiment_runs(
        self,
        experiment_name: str,
    ) -> List[Dict[str, Any]]:
        """
        获取实验运行 / Get experiment runs
        
        Args:
            experiment_name: 实验名称 / Experiment name
            
        Returns:
            List[Dict[str, Any]]: 运行列表 / List of runs
        """
        pass


class TrainingPipelineInterface(ABC):
    """
    训练管道接口 / Training Pipeline Interface
    
    定义训练管道相关的操作
    Defines operations for training pipeline
    """
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def execute_pipeline(self, pipeline_id: str) -> bool:
        """
        执行管道 / Execute pipeline
        
        Args:
            pipeline_id: 管道ID / Pipeline ID
            
        Returns:
            bool: 是否成功启动 / Whether started successfully
            
        Raises:
            TrainingError: 管道不存在或无法执行 / Pipeline not found or cannot execute
        """
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def serialize_pipeline(self, pipeline_id: str) -> str:
        """
        序列化管道 / Serialize pipeline
        
        Args:
            pipeline_id: 管道ID / Pipeline ID
            
        Returns:
            str: JSON字符串 / JSON string
        """
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def get_pipeline_report(self, pipeline_id: str) -> Dict[str, Any]:
        """
        获取管道报告 / Get pipeline report
        
        Args:
            pipeline_id: 管道ID / Pipeline ID
            
        Returns:
            Dict[str, Any]: 包含各阶段指标的报告 / Report with stage-level metrics
        """
        pass
