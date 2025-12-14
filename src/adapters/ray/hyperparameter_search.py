"""
Ray超参数搜索适配器 / Ray Hyperparameter Search Adapter

实现超参数搜索的各种算法和试验管理
Implements various hyperparameter search algorithms and trial management
"""
import itertools
import logging
import random
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.services.training_service.interfaces import HyperparameterSearchInterface
from src.services.training_service.models import (
    SearchAlgorithm,
    SearchSpace,
    TrialConfig,
    TrialResult,
    TrialStatus,
)
from src.services.training_service.exceptions import (
    TrainingError,
    TrainingErrorCode,
    TrainingErrorCategory,
    ValidationError,
    invalid_search_space,
)
from src.services.training_service.repository import TrialRepository

logger = logging.getLogger(__name__)


class RayHyperparameterSearch(HyperparameterSearchInterface):
    """
    Ray超参数搜索 / Ray Hyperparameter Search
    
    通过适配器模式封装Ray Tune超参数搜索操作
    Encapsulates Ray Tune hyperparameter search operations through adapter pattern
    """
    
    def __init__(self, trial_repository: Optional[TrialRepository] = None):
        """
        初始化超参数搜索 / Initialize hyperparameter search
        
        Args:
            trial_repository: 试验仓库 / Trial repository
        """
        self._trial_repo = trial_repository or TrialRepository()
        self._searches: Dict[str, Dict[str, Any]] = {}  # search_id -> search config
        self._early_stopping_config: Dict[str, Dict[str, Any]] = {}  # search_id -> early stopping config
    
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
        # 验证搜索空间 / Validate search space
        errors = search_space.validate()
        if errors:
            raise invalid_search_space(errors)
        
        search_id = str(uuid.uuid4())
        
        self._searches[search_id] = {
            "search_space": search_space,
            "algorithm": algorithm,
            "num_trials": num_trials,
            "optimization_metric": optimization_metric,
            "optimization_mode": optimization_mode,
            "created_at": datetime.utcnow(),
            "status": "created",
        }
        
        logger.info(
            f"Created hyperparameter search {search_id} with {algorithm.value} algorithm, "
            f"{num_trials} trials"
        )
        return search_id
    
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
        if search_id not in self._searches:
            raise TrainingError(
                code=TrainingErrorCode.JOB_NOT_FOUND,
                message=f"Search not found: {search_id}",
                category=TrainingErrorCategory.TRAINING,
            )
        
        search_config = self._searches[search_id]
        metric = search_config["optimization_metric"]
        ascending = search_config["optimization_mode"] == "min"
        
        best_trial = await self._trial_repo.get_best_trial(search_id, metric, ascending)
        
        if not best_trial:
            return {}
        
        return {
            "hyperparameters": best_trial.hyperparameters,
            "best_metric": best_trial.best_metric,
            "trial_id": best_trial.trial_id,
        }
    
    async def list_trials(self, search_id: str) -> List[TrialResult]:
        """
        列出所有试验 / List all trials
        
        Args:
            search_id: 搜索ID / Search ID
            
        Returns:
            List[TrialResult]: 试验结果列表 / List of trial results
        """
        return await self._trial_repo.list_by_search(search_id)
    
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
        return await self._trial_repo.compare_trials(search_id, metric, ascending)
    
    async def stop_trial(self, trial_id: str) -> bool:
        """
        停止试验 / Stop trial
        
        Args:
            trial_id: 试验ID / Trial ID
            
        Returns:
            bool: 是否成功停止 / Whether stop succeeded
        """
        trial = await self._trial_repo.get(trial_id)
        if not trial:
            return False
        
        if trial.status in [TrialStatus.COMPLETED, TrialStatus.FAILED, TrialStatus.EARLY_STOPPED]:
            return False
        
        # 更新状态为提前停止 / Update status to early stopped
        trial.status = TrialStatus.EARLY_STOPPED
        await self._trial_repo.update(trial)
        
        logger.info(f"Stopped trial: {trial_id}")
        return True
    
    def generate_grid_trials(self, search_space: SearchSpace) -> List[Dict[str, Any]]:
        """
        生成网格搜索试验 / Generate grid search trials
        
        穷举所有参数组合
        Exhaustively evaluate all parameter combinations
        
        Args:
            search_space: 搜索空间 / Search space
            
        Returns:
            List[Dict[str, Any]]: 所有参数组合 / All parameter combinations
        """
        param_values = {}
        
        for param_name, param_config in search_space.parameters.items():
            param_type = param_config.get("type")
            
            if param_type == "choice":
                param_values[param_name] = param_config["values"]
            elif param_type == "randint":
                min_val = param_config["min"]
                max_val = param_config["max"]
                param_values[param_name] = list(range(min_val, max_val + 1))
            elif param_type in ["uniform", "loguniform", "quniform"]:
                # 对于连续参数，使用网格点 / For continuous params, use grid points
                min_val = param_config["min"]
                max_val = param_config["max"]
                num_points = param_config.get("num_points", 5)
                
                if param_type == "loguniform":
                    import math
                    log_min = math.log(min_val)
                    log_max = math.log(max_val)
                    param_values[param_name] = [
                        math.exp(log_min + i * (log_max - log_min) / (num_points - 1))
                        for i in range(num_points)
                    ]
                else:
                    step = (max_val - min_val) / (num_points - 1) if num_points > 1 else 0
                    param_values[param_name] = [min_val + i * step for i in range(num_points)]
        
        # 生成所有组合 / Generate all combinations
        if not param_values:
            return [{}]
        
        param_names = list(param_values.keys())
        param_lists = [param_values[name] for name in param_names]
        
        combinations = []
        for values in itertools.product(*param_lists):
            combo = dict(zip(param_names, values))
            combinations.append(combo)
        
        logger.info(f"Generated {len(combinations)} grid search combinations")
        return combinations
    
    def sample_random_trial(self, search_space: SearchSpace) -> Dict[str, Any]:
        """
        随机采样试验参数 / Sample random trial parameters
        
        从搜索空间均匀采样参数
        Sample parameters uniformly from search space
        
        Args:
            search_space: 搜索空间 / Search space
            
        Returns:
            Dict[str, Any]: 采样的参数 / Sampled parameters
        """
        sampled = {}
        
        for param_name, param_config in search_space.parameters.items():
            param_type = param_config.get("type")
            
            if param_type == "choice":
                sampled[param_name] = random.choice(param_config["values"])
            
            elif param_type == "randint":
                min_val = param_config["min"]
                max_val = param_config["max"]
                sampled[param_name] = random.randint(min_val, max_val)
            
            elif param_type == "uniform":
                min_val = param_config["min"]
                max_val = param_config["max"]
                sampled[param_name] = random.uniform(min_val, max_val)
            
            elif param_type == "loguniform":
                import math
                min_val = param_config["min"]
                max_val = param_config["max"]
                log_min = math.log(min_val)
                log_max = math.log(max_val)
                sampled[param_name] = math.exp(random.uniform(log_min, log_max))
            
            elif param_type == "quniform":
                min_val = param_config["min"]
                max_val = param_config["max"]
                q = param_config.get("q", 1)
                value = random.uniform(min_val, max_val)
                sampled[param_name] = round(value / q) * q
        
        return sampled
    
    async def create_trial(
        self,
        search_id: str,
        job_id: str,
        hyperparameters: Dict[str, Any],
    ) -> TrialResult:
        """
        创建试验 / Create trial
        
        Args:
            search_id: 搜索ID / Search ID
            job_id: 作业ID / Job ID
            hyperparameters: 超参数 / Hyperparameters
            
        Returns:
            TrialResult: 创建的试验 / Created trial
        """
        trial = TrialResult(
            trial_id=str(uuid.uuid4()),
            status=TrialStatus.PENDING,
            hyperparameters=hyperparameters,
            metrics={},
            best_metric=0.0,
            epochs_completed=0,
            duration_seconds=0.0,
        )
        
        await self._trial_repo.create(trial, job_id, search_id)
        return trial
    
    async def update_trial_metrics(
        self,
        trial_id: str,
        metrics: Dict[str, float],
        epoch: int,
    ) -> bool:
        """
        更新试验指标 / Update trial metrics
        
        Args:
            trial_id: 试验ID / Trial ID
            metrics: 指标 / Metrics
            epoch: 当前轮数 / Current epoch
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        trial = await self._trial_repo.get(trial_id)
        if not trial:
            return False
        
        trial.metrics.update(metrics)
        trial.epochs_completed = epoch
        
        # 更新最佳指标 / Update best metric
        # 假设使用第一个指标作为主要指标 / Assume first metric is primary
        if metrics:
            first_metric = list(metrics.values())[0]
            if first_metric > trial.best_metric:
                trial.best_metric = first_metric
        
        await self._trial_repo.update(trial)
        return True
    
    async def complete_trial(
        self,
        trial_id: str,
        final_metrics: Dict[str, float],
        duration_seconds: float,
        checkpoint_path: Optional[str] = None,
    ) -> bool:
        """
        完成试验 / Complete trial
        
        Args:
            trial_id: 试验ID / Trial ID
            final_metrics: 最终指标 / Final metrics
            duration_seconds: 执行时长 / Execution duration
            checkpoint_path: 检查点路径 / Checkpoint path
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        trial = await self._trial_repo.get(trial_id)
        if not trial:
            return False
        
        trial.status = TrialStatus.COMPLETED
        trial.metrics.update(final_metrics)
        trial.duration_seconds = duration_seconds
        trial.checkpoint_path = checkpoint_path
        
        # 更新最佳指标 / Update best metric
        if final_metrics:
            first_metric = list(final_metrics.values())[0]
            trial.best_metric = max(trial.best_metric, first_metric)
        
        await self._trial_repo.update(trial)
        logger.info(f"Completed trial {trial_id} with best metric: {trial.best_metric}")
        return True
    
    async def configure_early_stopping(
        self,
        search_id: str,
        metric: str,
        patience: int,
        min_delta: float = 0.0,
        mode: str = "max",
    ) -> None:
        """
        配置提前停止 / Configure early stopping
        
        Args:
            search_id: 搜索ID / Search ID
            metric: 监控指标 / Metric to monitor
            patience: 耐心值(无改善的轮数) / Patience (epochs without improvement)
            min_delta: 最小改善量 / Minimum improvement
            mode: 模式(max/min) / Mode
        """
        self._early_stopping_config[search_id] = {
            "metric": metric,
            "patience": patience,
            "min_delta": min_delta,
            "mode": mode,
        }
        logger.info(f"Configured early stopping for search {search_id}: patience={patience}")
    
    async def check_early_stopping(
        self,
        trial_id: str,
        search_id: str,
        metric_history: List[float],
    ) -> bool:
        """
        检查是否应该提前停止 / Check if should early stop
        
        Args:
            trial_id: 试验ID / Trial ID
            search_id: 搜索ID / Search ID
            metric_history: 指标历史 / Metric history
            
        Returns:
            bool: 是否应该停止 / Whether should stop
        """
        config = self._early_stopping_config.get(search_id)
        if not config:
            return False
        
        patience = config["patience"]
        min_delta = config["min_delta"]
        mode = config["mode"]
        
        if len(metric_history) < patience + 1:
            return False
        
        # 检查最近patience轮是否有改善 / Check if improved in last patience epochs
        recent = metric_history[-patience:]
        best_before = metric_history[-patience - 1]
        
        if mode == "max":
            best_recent = max(recent)
            improved = best_recent > best_before + min_delta
        else:
            best_recent = min(recent)
            improved = best_recent < best_before - min_delta
        
        if not improved:
            # 触发提前停止 / Trigger early stopping
            await self.stop_trial(trial_id)
            logger.info(f"Early stopped trial {trial_id}: no improvement for {patience} epochs")
            return True
        
        return False
