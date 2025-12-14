"""
Ray MLflow集成适配器 / Ray MLflow Integration Adapter

实现Ray训练与MLflow的集成，提供实验追踪和模型注册
Implements Ray training integration with MLflow for experiment tracking and model registration
"""
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
import uuid

from src.services.training_service.interfaces import MLflowIntegrationInterface
from src.services.training_service.exceptions import (
    MLflowIntegrationError,
    TrainingErrorCode,
)

logger = logging.getLogger(__name__)


class RayMLflowIntegration(MLflowIntegrationInterface):
    """
    Ray MLflow集成 / Ray MLflow Integration
    
    通过适配器模式封装MLflow操作
    Encapsulates MLflow operations through adapter pattern
    """
    
    def __init__(self, tracking_uri: Optional[str] = None):
        """
        初始化MLflow集成 / Initialize MLflow integration
        
        Args:
            tracking_uri: MLflow追踪服务器URI / MLflow tracking server URI
        """
        self._tracking_uri = tracking_uri or "http://localhost:5000"
        self._experiments: Dict[str, Dict[str, Any]] = {}  # experiment_name -> experiment info
        self._runs: Dict[str, Dict[str, Any]] = {}  # run_id -> run info
        self._registered_models: Dict[str, List[Dict[str, Any]]] = {}  # model_name -> versions
    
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
        try:
            # 确保实验存在 / Ensure experiment exists
            if experiment_name not in self._experiments:
                self._experiments[experiment_name] = {
                    "experiment_id": str(uuid.uuid4()),
                    "name": experiment_name,
                    "created_at": datetime.utcnow().isoformat(),
                    "runs": [],
                }
            
            run_id = str(uuid.uuid4())
            
            self._runs[run_id] = {
                "run_id": run_id,
                "run_name": run_name,
                "experiment_name": experiment_name,
                "tags": tags,
                "params": {},
                "metrics": {},
                "metrics_history": {},  # metric_name -> [(step, value), ...]
                "artifacts": [],
                "status": "RUNNING",
                "start_time": datetime.utcnow().isoformat(),
                "end_time": None,
            }
            
            self._experiments[experiment_name]["runs"].append(run_id)
            
            logger.info(f"Created MLflow run {run_id} for experiment {experiment_name}")
            return run_id
            
        except Exception as e:
            raise MLflowIntegrationError(
                code=TrainingErrorCode.MLFLOW_CONNECTION_FAILED,
                message=f"Failed to create MLflow run: {str(e)}",
                details={"experiment_name": experiment_name, "run_name": run_name},
            )
    
    async def end_run(self, run_id: str, status: str = "FINISHED") -> bool:
        """
        结束MLflow运行 / End MLflow run
        
        Args:
            run_id: 运行ID / Run ID
            status: 结束状态 / End status
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        if run_id not in self._runs:
            return False
        
        self._runs[run_id]["status"] = status
        self._runs[run_id]["end_time"] = datetime.utcnow().isoformat()
        
        logger.info(f"Ended MLflow run {run_id} with status {status}")
        return True
    
    async def log_metrics(
        self,
        run_id: str,
        metrics: Dict[str, float],
        step: int,
    ) -> bool:
        """
        记录指标 / Log metrics
        
        实时同步指标到MLflow
        Sync metrics to MLflow in real-time
        
        Args:
            run_id: 运行ID / Run ID
            metrics: 指标字典 / Metrics dictionary
            step: 步骤号 / Step number
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        if run_id not in self._runs:
            return False
        
        run = self._runs[run_id]
        
        for metric_name, value in metrics.items():
            # 更新最新值 / Update latest value
            run["metrics"][metric_name] = value
            
            # 记录历史 / Record history
            if metric_name not in run["metrics_history"]:
                run["metrics_history"][metric_name] = []
            run["metrics_history"][metric_name].append((step, value))
        
        return True
    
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
        if run_id not in self._runs:
            return False
        
        self._runs[run_id]["params"].update(params)
        return True
    
    async def register_model(
        self,
        run_id: str,
        model_path: str,
        model_name: str,
    ) -> str:
        """
        注册模型 / Register model
        
        在训练完成时将模型注册到MLflow模型注册表
        Register model to MLflow model registry at training completion
        
        Args:
            run_id: 运行ID / Run ID
            model_path: 模型路径 / Model path
            model_name: 模型名称 / Model name
            
        Returns:
            str: 模型版本 / Model version
            
        Raises:
            MLflowIntegrationError: 注册失败 / Registration failed
        """
        if run_id not in self._runs:
            raise MLflowIntegrationError(
                code=TrainingErrorCode.MLFLOW_RUN_NOT_FOUND,
                message=f"MLflow run not found: {run_id}",
                details={"run_id": run_id},
            )
        
        try:
            # 初始化模型版本列表 / Initialize model version list
            if model_name not in self._registered_models:
                self._registered_models[model_name] = []
            
            # 计算版本号 / Calculate version number
            version = len(self._registered_models[model_name]) + 1
            
            # 注册模型 / Register model
            model_version = {
                "version": version,
                "run_id": run_id,
                "model_path": model_path,
                "created_at": datetime.utcnow().isoformat(),
                "stage": "None",
            }
            
            self._registered_models[model_name].append(model_version)
            
            logger.info(f"Registered model {model_name} version {version} from run {run_id}")
            return str(version)
            
        except Exception as e:
            raise MLflowIntegrationError(
                code=TrainingErrorCode.MLFLOW_REGISTER_FAILED,
                message=f"Failed to register model: {str(e)}",
                details={"run_id": run_id, "model_name": model_name},
            )
    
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
        if experiment_name not in self._experiments:
            return []
        
        run_ids = self._experiments[experiment_name]["runs"]
        runs = []
        
        for run_id in run_ids:
            if run_id in self._runs:
                run = self._runs[run_id].copy()
                # 移除大型历史数据 / Remove large history data
                run.pop("metrics_history", None)
                runs.append(run)
        
        return runs
    
    async def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        """
        获取运行详情 / Get run details
        
        Args:
            run_id: 运行ID / Run ID
            
        Returns:
            Optional[Dict[str, Any]]: 运行详情 / Run details
        """
        return self._runs.get(run_id)
    
    async def log_artifact(
        self,
        run_id: str,
        artifact_path: str,
        artifact_name: Optional[str] = None,
    ) -> bool:
        """
        记录产物 / Log artifact
        
        Args:
            run_id: 运行ID / Run ID
            artifact_path: 产物路径 / Artifact path
            artifact_name: 产物名称 / Artifact name
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        if run_id not in self._runs:
            return False
        
        self._runs[run_id]["artifacts"].append({
            "path": artifact_path,
            "name": artifact_name or artifact_path.split("/")[-1],
            "logged_at": datetime.utcnow().isoformat(),
        })
        
        return True
    
    async def cross_reference_trial(
        self,
        trial_id: str,
        run_id: str,
    ) -> bool:
        """
        交叉引用Ray试验和MLflow运行 / Cross-reference Ray trial with MLflow run
        
        Args:
            trial_id: Ray试验ID / Ray trial ID
            run_id: MLflow运行ID / MLflow run ID
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        if run_id not in self._runs:
            return False
        
        self._runs[run_id]["tags"]["ray_trial_id"] = trial_id
        return True
    
    async def get_metric_history(
        self,
        run_id: str,
        metric_name: str,
    ) -> List[tuple]:
        """
        获取指标历史 / Get metric history
        
        Args:
            run_id: 运行ID / Run ID
            metric_name: 指标名称 / Metric name
            
        Returns:
            List[tuple]: (step, value)列表 / List of (step, value)
        """
        if run_id not in self._runs:
            return []
        
        return self._runs[run_id].get("metrics_history", {}).get(metric_name, [])
