"""
MLflow适配器 / MLflow Adapter

封装MLflow的实验跟踪和模型注册功能
Encapsulates MLflow experiment tracking and model registry functionality
"""
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from src.services.model_service.models import ExperimentRun, ModelMetadata
from src.services.model_service.exceptions import ModelServiceError

logger = logging.getLogger(__name__)


class MLflowConfig:
    """
    MLflow配置 / MLflow Configuration
    
    Attributes:
        tracking_uri: MLflow跟踪服务器URI / MLflow tracking server URI
        registry_uri: 模型注册表URI / Model registry URI
        artifact_location: 产物存储位置 / Artifact storage location
    """
    
    def __init__(
        self,
        tracking_uri: str = "http://localhost:5000",
        registry_uri: Optional[str] = None,
        artifact_location: str = "./mlruns"
    ):
        """
        初始化配置 / Initialize configuration
        
        Args:
            tracking_uri: MLflow跟踪服务器URI / Tracking server URI
            registry_uri: 模型注册表URI / Registry URI
            artifact_location: 产物存储位置 / Artifact location
        """
        self.tracking_uri = tracking_uri
        self.registry_uri = registry_uri or tracking_uri
        self.artifact_location = artifact_location


class MLflowAdapter:
    """
    MLflow适配器 / MLflow Adapter
    
    提供MLflow功能的抽象层，隔离外部依赖
    Provides abstraction layer for MLflow functionality, isolating external dependencies
    
    Note: 当前实现为模拟模式，实际部署时需要连接真实MLflow服务
    Current implementation is mock mode, actual deployment requires real MLflow service
    """
    
    def __init__(self, config: Optional[MLflowConfig] = None):
        """
        初始化适配器 / Initialize adapter
        
        Args:
            config: MLflow配置 / MLflow configuration
        """
        self._config = config or MLflowConfig()
        self._connected = False
        self._experiments: Dict[str, str] = {}  # name -> experiment_id
        self._runs: Dict[str, Dict[str, Any]] = {}  # run_id -> run_data
        
        logger.info(f"MLflow adapter initialized with tracking URI: {self._config.tracking_uri}")
    
    async def connect(self) -> bool:
        """
        连接到MLflow服务 / Connect to MLflow service
        
        Returns:
            bool: 连接是否成功 / Connection success status
        """
        try:
            # 模拟连接 / Simulate connection
            self._connected = True
            logger.info("Connected to MLflow service")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to MLflow: {e}")
            return False
    
    async def disconnect(self) -> None:
        """断开连接 / Disconnect"""
        self._connected = False
        logger.info("Disconnected from MLflow service")
    
    @property
    def is_connected(self) -> bool:
        """检查连接状态 / Check connection status"""
        return self._connected
    
    async def create_experiment(
        self,
        name: str,
        artifact_location: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> str:
        """
        创建实验 / Create experiment
        
        Args:
            name: 实验名称 / Experiment name
            artifact_location: 产物存储位置 / Artifact location
            tags: 标签 / Tags
            
        Returns:
            str: 实验ID / Experiment ID
        """
        if name in self._experiments:
            return self._experiments[name]
        
        experiment_id = str(uuid4())
        self._experiments[name] = experiment_id
        
        logger.info(f"Created experiment '{name}' with ID: {experiment_id}")
        return experiment_id
    
    async def get_experiment_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """
        通过名称获取实验 / Get experiment by name
        
        Args:
            name: 实验名称 / Experiment name
            
        Returns:
            Optional[Dict[str, Any]]: 实验信息 / Experiment info
        """
        if name not in self._experiments:
            return None
        
        return {
            "experiment_id": self._experiments[name],
            "name": name,
            "artifact_location": self._config.artifact_location
        }
    
    async def start_run(
        self,
        experiment_name: str,
        run_name: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        开始运行 / Start run
        
        Args:
            experiment_name: 实验名称 / Experiment name
            run_name: 运行名称 / Run name
            tags: 标签 / Tags
            
        Returns:
            Dict[str, Any]: 运行信息 / Run info
        """
        # 确保实验存在 / Ensure experiment exists
        experiment_id = await self.create_experiment(experiment_name)
        
        run_id = str(uuid4())
        run_data = {
            "run_id": run_id,
            "experiment_id": experiment_id,
            "experiment_name": experiment_name,
            "run_name": run_name,
            "status": "RUNNING",
            "start_time": datetime.utcnow(),
            "end_time": None,
            "params": {},
            "metrics": {},
            "tags": tags or {},
            "artifacts": []
        }
        
        self._runs[run_id] = run_data
        logger.info(f"Started run {run_id} for experiment '{experiment_name}'")
        
        return run_data
    
    async def end_run(
        self,
        run_id: str,
        status: str = "FINISHED"
    ) -> Dict[str, Any]:
        """
        结束运行 / End run
        
        Args:
            run_id: 运行ID / Run ID
            status: 结束状态 / End status
            
        Returns:
            Dict[str, Any]: 运行信息 / Run info
        """
        if run_id not in self._runs:
            raise ModelServiceError(f"Run {run_id} not found")
        
        run_data = self._runs[run_id]
        run_data["status"] = status
        run_data["end_time"] = datetime.utcnow()
        
        logger.info(f"Ended run {run_id} with status: {status}")
        return run_data
    
    async def log_params(
        self,
        run_id: str,
        params: Dict[str, Any]
    ) -> None:
        """
        记录参数 / Log parameters
        
        Args:
            run_id: 运行ID / Run ID
            params: 参数字典 / Parameters dictionary
        """
        if run_id not in self._runs:
            raise ModelServiceError(f"Run {run_id} not found")
        
        self._runs[run_id]["params"].update(params)
        logger.debug(f"Logged params for run {run_id}")
    
    async def log_metrics(
        self,
        run_id: str,
        metrics: Dict[str, float],
        step: Optional[int] = None
    ) -> None:
        """
        记录指标 / Log metrics
        
        Args:
            run_id: 运行ID / Run ID
            metrics: 指标字典 / Metrics dictionary
            step: 步骤号 / Step number
        """
        if run_id not in self._runs:
            raise ModelServiceError(f"Run {run_id} not found")
        
        self._runs[run_id]["metrics"].update(metrics)
        logger.debug(f"Logged metrics for run {run_id}")
    
    async def log_artifact(
        self,
        run_id: str,
        local_path: str,
        artifact_path: Optional[str] = None
    ) -> str:
        """
        记录产物 / Log artifact
        
        Args:
            run_id: 运行ID / Run ID
            local_path: 本地路径 / Local path
            artifact_path: 产物路径 / Artifact path
            
        Returns:
            str: 产物URI / Artifact URI
        """
        if run_id not in self._runs:
            raise ModelServiceError(f"Run {run_id} not found")
        
        artifact_uri = f"mlflow-artifacts:/{run_id}/{artifact_path or local_path}"
        self._runs[run_id]["artifacts"].append(artifact_uri)
        
        logger.info(f"Logged artifact for run {run_id}: {artifact_uri}")
        return artifact_uri
    
    async def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        """
        获取运行信息 / Get run info
        
        Args:
            run_id: 运行ID / Run ID
            
        Returns:
            Optional[Dict[str, Any]]: 运行信息 / Run info
        """
        return self._runs.get(run_id)
    
    async def search_runs(
        self,
        experiment_name: str,
        filter_string: Optional[str] = None,
        order_by: Optional[List[str]] = None,
        max_results: int = 100
    ) -> List[Dict[str, Any]]:
        """
        搜索运行 / Search runs
        
        Args:
            experiment_name: 实验名称 / Experiment name
            filter_string: 过滤条件 / Filter string
            order_by: 排序字段 / Order by fields
            max_results: 最大结果数 / Max results
            
        Returns:
            List[Dict[str, Any]]: 运行列表 / List of runs
        """
        runs = [
            run for run in self._runs.values()
            if run["experiment_name"] == experiment_name
        ]
        
        # 默认按开始时间降序 / Default sort by start_time descending
        runs.sort(key=lambda r: r["start_time"], reverse=True)
        
        return runs[:max_results]
    
    async def log_model(
        self,
        run_id: str,
        model_path: str,
        registered_model_name: Optional[str] = None
    ) -> str:
        """
        记录模型 / Log model
        
        Args:
            run_id: 运行ID / Run ID
            model_path: 模型路径 / Model path
            registered_model_name: 注册模型名称 / Registered model name
            
        Returns:
            str: 模型URI / Model URI
        """
        model_uri = await self.log_artifact(run_id, model_path, "model")
        
        if registered_model_name:
            logger.info(f"Registered model '{registered_model_name}' from run {run_id}")
        
        return model_uri
