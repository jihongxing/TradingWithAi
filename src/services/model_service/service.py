"""
模型管理服务 / Model Management Service

提供模型实验跟踪、注册、推理和优化的核心服务实现
Provides core service implementation for model experiment tracking, registry, inference and optimization
"""
import hashlib
import json
import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union
from uuid import UUID, uuid4

import numpy as np
import pandas as pd

from .interfaces import (
    IExperimentService,
    IModelRegistryService,
    IInferenceService,
    IOptimizationService,
    ISerializationService,
    ICacheService,
)
from .models import (
    ModelStage,
    QuantizationPrecision,
    ModelMetadata,
    ExperimentRun,
    RegisteredModel,
    ModelVersion,
    ModelPrediction,
    BatchPredictionResult,
    BenchmarkResult,
    QuantizationResult,
    ModelDeployment,
    AsyncJob,
    AsyncJobStatus,
)
from .repository import (
    ModelRepository,
    ModelVersionRepository,
    DeploymentRepository,
    AsyncJobRepository,
)
from .exceptions import (
    ModelNotFoundError,
    ModelVersionError,
    ModelStageTransitionError,
    ModelValidationError,
    ModelInferenceError,
    ModelSerializationError,
)

logger = logging.getLogger(__name__)


# 有效的阶段转换路径 / Valid stage transition paths
VALID_STAGE_TRANSITIONS: Dict[ModelStage, List[ModelStage]] = {
    ModelStage.NONE: [ModelStage.STAGING, ModelStage.ARCHIVED],
    ModelStage.STAGING: [ModelStage.PRODUCTION, ModelStage.ARCHIVED, ModelStage.NONE],
    ModelStage.PRODUCTION: [ModelStage.ARCHIVED, ModelStage.STAGING],
    ModelStage.ARCHIVED: [ModelStage.NONE, ModelStage.STAGING],
}


class SerializationService(ISerializationService):
    """
    序列化服务实现 / Serialization Service Implementation
    
    提供数据序列化和反序列化功能
    Provides data serialization and deserialization functionality
    """
    
    def serialize(
        self,
        data: Union[pd.DataFrame, np.ndarray, Dict[str, Any]],
        schema: Optional[Dict[str, Any]] = None
    ) -> bytes:
        """
        序列化数据 / Serialize data
        
        Args:
            data: 要序列化的数据 / Data to serialize
            schema: 数据模式 / Data schema
            
        Returns:
            bytes: 序列化后的字节 / Serialized bytes
        """
        try:
            if schema:
                errors = self.validate_schema(
                    data if isinstance(data, dict) else {"data": "non-dict"},
                    schema
                )
                if errors:
                    raise ModelSerializationError(
                        f"Schema validation failed: {'; '.join(errors)}",
                        schema_errors=errors
                    )
            
            result: Dict[str, Any] = {"_type": "", "_data": None}
            
            if isinstance(data, pd.DataFrame):
                result["_type"] = "dataframe"
                result["_data"] = {
                    "columns": data.columns.tolist(),
                    "index": data.index.tolist(),
                    "values": data.values.tolist(),
                    "dtypes": {col: str(dtype) for col, dtype in data.dtypes.items()}
                }
            elif isinstance(data, np.ndarray):
                result["_type"] = "ndarray"
                result["_data"] = {
                    "values": data.tolist(),
                    "dtype": str(data.dtype),
                    "shape": list(data.shape)
                }
            elif isinstance(data, dict):
                result["_type"] = "dict"
                result["_data"] = self._serialize_dict(data)
            else:
                raise ModelSerializationError(
                    f"Unsupported data type: {type(data).__name__}",
                    data_type=type(data).__name__
                )
            
            return json.dumps(result, default=str).encode("utf-8")
            
        except ModelSerializationError:
            raise
        except Exception as e:
            raise ModelSerializationError(
                f"Serialization failed: {str(e)}",
                data_type=type(data).__name__
            )
    
    def _serialize_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        递归序列化字典 / Recursively serialize dictionary
        
        Args:
            data: 字典数据 / Dictionary data
            
        Returns:
            Dict[str, Any]: 序列化后的字典 / Serialized dictionary
        """
        result = {}
        for key, value in data.items():
            if isinstance(value, datetime):
                result[key] = {"_type": "datetime", "_value": self.serialize_timestamp(value)}
            elif isinstance(value, np.ndarray):
                result[key] = {"_type": "ndarray", "_value": value.tolist(), "_dtype": str(value.dtype)}
            elif isinstance(value, pd.DataFrame):
                result[key] = {"_type": "dataframe", "_value": value.to_dict(orient="records")}
            elif isinstance(value, dict):
                result[key] = self._serialize_dict(value)
            elif isinstance(value, (list, tuple)):
                result[key] = [self._serialize_value(v) for v in value]
            else:
                result[key] = value
        return result
    
    def _serialize_value(self, value: Any) -> Any:
        """序列化单个值 / Serialize single value"""
        if isinstance(value, datetime):
            return {"_type": "datetime", "_value": self.serialize_timestamp(value)}
        elif isinstance(value, np.ndarray):
            return {"_type": "ndarray", "_value": value.tolist()}
        elif isinstance(value, dict):
            return self._serialize_dict(value)
        return value

    
    def deserialize(
        self,
        data: bytes,
        target_type: str = "dict",
        schema: Optional[Dict[str, Any]] = None
    ) -> Union[pd.DataFrame, np.ndarray, Dict[str, Any]]:
        """
        反序列化数据 / Deserialize data
        
        Args:
            data: 序列化的字节 / Serialized bytes
            target_type: 目标类型 / Target type
            schema: 数据模式 / Data schema
            
        Returns:
            Union[pd.DataFrame, np.ndarray, Dict[str, Any]]: 反序列化的数据 / Deserialized data
        """
        try:
            parsed = json.loads(data.decode("utf-8"))
            data_type = parsed.get("_type", "dict")
            data_content = parsed.get("_data", parsed)
            
            if data_type == "dataframe":
                df = pd.DataFrame(
                    data_content["values"],
                    columns=data_content["columns"],
                    index=data_content.get("index")
                )
                return df
            elif data_type == "ndarray":
                arr = np.array(data_content["values"])
                if "dtype" in data_content:
                    arr = arr.astype(data_content["dtype"])
                return arr
            elif data_type == "dict":
                result = self._deserialize_dict(data_content)
                if schema:
                    errors = self.validate_schema(result, schema)
                    if errors:
                        raise ModelSerializationError(
                            f"Schema validation failed: {'; '.join(errors)}",
                            schema_errors=errors
                        )
                return result
            else:
                return data_content
                
        except ModelSerializationError:
            raise
        except Exception as e:
            raise ModelSerializationError(
                f"Deserialization failed: {str(e)}",
                data_type=target_type
            )
    
    def _deserialize_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        递归反序列化字典 / Recursively deserialize dictionary
        
        Args:
            data: 字典数据 / Dictionary data
            
        Returns:
            Dict[str, Any]: 反序列化后的字典 / Deserialized dictionary
        """
        result = {}
        for key, value in data.items():
            if isinstance(value, dict):
                if value.get("_type") == "datetime":
                    result[key] = self.deserialize_timestamp(value["_value"])
                elif value.get("_type") == "ndarray":
                    result[key] = np.array(value["_value"])
                elif value.get("_type") == "dataframe":
                    result[key] = pd.DataFrame(value["_value"])
                else:
                    result[key] = self._deserialize_dict(value)
            elif isinstance(value, list):
                result[key] = [self._deserialize_value(v) for v in value]
            else:
                result[key] = value
        return result
    
    def _deserialize_value(self, value: Any) -> Any:
        """反序列化单个值 / Deserialize single value"""
        if isinstance(value, dict):
            if value.get("_type") == "datetime":
                return self.deserialize_timestamp(value["_value"])
            elif value.get("_type") == "ndarray":
                return np.array(value["_value"])
            return self._deserialize_dict(value)
        return value
    
    def serialize_timestamp(self, dt: datetime) -> str:
        """
        序列化时间戳为ISO 8601格式 / Serialize timestamp to ISO 8601 format
        
        Args:
            dt: 日期时间 / Datetime
            
        Returns:
            str: ISO 8601格式字符串(带时区) / ISO 8601 format string with timezone
        """
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.isoformat()
    
    def deserialize_timestamp(self, timestamp_str: str) -> datetime:
        """
        反序列化ISO 8601时间戳 / Deserialize ISO 8601 timestamp
        
        Args:
            timestamp_str: ISO 8601格式字符串 / ISO 8601 format string
            
        Returns:
            datetime: 日期时间 / Datetime
        """
        dt = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
        return dt
    
    def validate_schema(
        self,
        data: Dict[str, Any],
        schema: Dict[str, Any]
    ) -> List[str]:
        """
        验证数据模式 / Validate data schema
        
        Args:
            data: 要验证的数据 / Data to validate
            schema: 数据模式 / Data schema
            
        Returns:
            List[str]: 验证错误列表 / Validation errors
        """
        errors = []
        
        required_fields = schema.get("required", [])
        for field in required_fields:
            if field not in data:
                errors.append(f"Missing required field: '{field}'")
        
        properties = schema.get("properties", {})
        for field, field_schema in properties.items():
            if field in data:
                value = data[field]
                expected_type = field_schema.get("type")
                
                if expected_type == "string" and not isinstance(value, str):
                    errors.append(f"Field '{field}' should be string, got {type(value).__name__}")
                elif expected_type == "number" and not isinstance(value, (int, float)):
                    errors.append(f"Field '{field}' should be number, got {type(value).__name__}")
                elif expected_type == "integer" and not isinstance(value, int):
                    errors.append(f"Field '{field}' should be integer, got {type(value).__name__}")
                elif expected_type == "array" and not isinstance(value, (list, tuple)):
                    errors.append(f"Field '{field}' should be array, got {type(value).__name__}")
                elif expected_type == "object" and not isinstance(value, dict):
                    errors.append(f"Field '{field}' should be object, got {type(value).__name__}")
        
        return errors


class ExperimentService(IExperimentService):
    """
    实验服务实现 / Experiment Service Implementation
    
    提供实验跟踪功能，当前使用内存存储
    Provides experiment tracking functionality, currently using in-memory storage
    """
    
    def __init__(self):
        """初始化实验服务 / Initialize experiment service"""
        self._runs: Dict[UUID, ExperimentRun] = {}
        self._experiments: Dict[str, List[UUID]] = {}
    
    async def create_run(
        self,
        experiment_name: str,
        tags: Optional[Dict[str, str]] = None
    ) -> ExperimentRun:
        """
        创建实验运行 / Create experiment run
        
        Args:
            experiment_name: 实验名称 / Experiment name
            tags: 标签 / Tags
            
        Returns:
            ExperimentRun: 创建的运行记录 / Created run record
        """
        run = ExperimentRun(
            run_id=uuid4(),
            experiment_name=experiment_name,
            status="running",
            start_time=datetime.utcnow(),
            tags=tags or {}
        )
        
        self._runs[run.run_id] = run
        
        if experiment_name not in self._experiments:
            self._experiments[experiment_name] = []
        self._experiments[experiment_name].append(run.run_id)
        
        logger.info(f"Created run {run.run_id} for experiment: {experiment_name}")
        return run
    
    async def log_metrics(
        self,
        run_id: UUID,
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
        run = self._runs.get(run_id)
        if not run:
            raise ModelNotFoundError(f"Run {run_id} not found")
        
        run.metrics.update(metrics)
        logger.debug(f"Logged metrics for run {run_id}: {metrics}")
    
    async def log_params(
        self,
        run_id: UUID,
        params: Dict[str, Any]
    ) -> None:
        """
        记录参数 / Log parameters
        
        Args:
            run_id: 运行ID / Run ID
            params: 参数字典 / Parameters dictionary
        """
        run = self._runs.get(run_id)
        if not run:
            raise ModelNotFoundError(f"Run {run_id} not found")
        
        run.params.update(params)
        logger.debug(f"Logged params for run {run_id}: {params}")
    
    async def log_artifact(
        self,
        run_id: UUID,
        artifact_path: str,
        artifact_name: Optional[str] = None
    ) -> str:
        """
        记录产物 / Log artifact
        
        Args:
            run_id: 运行ID / Run ID
            artifact_path: 产物本地路径 / Local artifact path
            artifact_name: 产物名称 / Artifact name
            
        Returns:
            str: 产物存储URI / Artifact storage URI
        """
        run = self._runs.get(run_id)
        if not run:
            raise ModelNotFoundError(f"Run {run_id} not found")
        
        artifact_uri = f"artifacts/{run_id}/{artifact_name or artifact_path}"
        run.artifacts.append(artifact_uri)
        
        logger.info(f"Logged artifact for run {run_id}: {artifact_uri}")
        return artifact_uri
    
    async def end_run(
        self,
        run_id: UUID,
        status: str = "completed"
    ) -> ExperimentRun:
        """
        结束运行 / End run
        
        Args:
            run_id: 运行ID / Run ID
            status: 结束状态 / End status
            
        Returns:
            ExperimentRun: 更新后的运行记录 / Updated run record
        """
        run = self._runs.get(run_id)
        if not run:
            raise ModelNotFoundError(f"Run {run_id} not found")
        
        run.status = status
        run.end_time = datetime.utcnow()
        
        logger.info(f"Ended run {run_id} with status: {status}")
        return run
    
    async def list_runs(
        self,
        experiment_name: str,
        filter_string: Optional[str] = None,
        order_by: Optional[str] = None,
        max_results: int = 100
    ) -> List[ExperimentRun]:
        """
        列出运行记录 / List runs
        
        Args:
            experiment_name: 实验名称 / Experiment name
            filter_string: 过滤条件 / Filter string
            order_by: 排序字段 / Order by field
            max_results: 最大结果数 / Max results
            
        Returns:
            List[ExperimentRun]: 运行记录列表(按时间戳降序) / List of runs (sorted by timestamp desc)
        """
        run_ids = self._experiments.get(experiment_name, [])
        runs = [self._runs[rid] for rid in run_ids if rid in self._runs]
        
        # 默认按开始时间降序排序 / Default sort by start_time descending
        runs.sort(key=lambda r: r.start_time, reverse=True)
        
        return runs[:max_results]
    
    async def get_run(self, run_id: UUID) -> Optional[ExperimentRun]:
        """
        获取运行记录 / Get run
        
        Args:
            run_id: 运行ID / Run ID
            
        Returns:
            Optional[ExperimentRun]: 运行记录 / Run record
        """
        return self._runs.get(run_id)


class ModelRegistryService(IModelRegistryService):
    """
    模型注册服务实现 / Model Registry Service Implementation
    
    提供模型注册和版本管理功能
    Provides model registration and version management functionality
    """
    
    def __init__(
        self,
        model_repo: Optional[ModelRepository] = None,
        version_repo: Optional[ModelVersionRepository] = None
    ):
        """
        初始化模型注册服务 / Initialize model registry service
        
        Args:
            model_repo: 模型仓库 / Model repository
            version_repo: 版本仓库 / Version repository
        """
        self._model_repo = model_repo or ModelRepository()
        self._version_repo = version_repo or ModelVersionRepository(self._model_repo)
    
    async def register_model(
        self,
        name: str,
        artifact_uri: str,
        metadata: ModelMetadata,
        run_id: Optional[UUID] = None,
        description: str = ""
    ) -> ModelVersion:
        """
        注册模型 / Register model
        
        Args:
            name: 模型名称 / Model name
            artifact_uri: 产物URI / Artifact URI
            metadata: 元数据(必须包含data_version和code_version) / Metadata
            run_id: 关联的运行ID / Associated run ID
            description: 描述 / Description
            
        Returns:
            ModelVersion: 创建的模型版本 / Created model version
            
        Raises:
            ModelValidationError: 元数据验证失败 / Metadata validation failed
        """
        # 验证必需的元数据 / Validate required metadata
        if not metadata.data_version:
            raise ModelValidationError(
                "Missing required metadata: data_version",
                field="data_version",
                expected="non-empty string"
            )
        if not metadata.code_version:
            raise ModelValidationError(
                "Missing required metadata: code_version",
                field="code_version",
                expected="non-empty string"
            )
        
        # 确保模型存在 / Ensure model exists
        model = await self._model_repo.get_model(name)
        if not model:
            model = await self._model_repo.create_model(name, description)
        
        # 创建版本 / Create version
        version = await self._version_repo.create_version(
            model_name=name,
            artifact_uri=artifact_uri,
            metadata=metadata,
            run_id=run_id
        )
        
        logger.info(f"Registered model {name} version {version.version}")
        return version
    
    async def get_model(self, name: str) -> Optional[RegisteredModel]:
        """获取模型 / Get model"""
        return await self._model_repo.get_model(name)
    
    async def get_model_version(
        self,
        name: str,
        version: int
    ) -> Optional[ModelVersion]:
        """获取模型版本 / Get model version"""
        return await self._version_repo.get_version(name, version)
    
    async def list_models(
        self,
        filter_string: Optional[str] = None,
        max_results: int = 100
    ) -> List[RegisteredModel]:
        """列出模型 / List models"""
        return await self._model_repo.list_models(filter_string, max_results)
    
    async def list_model_versions(
        self,
        name: str,
        stage: Optional[ModelStage] = None,
        max_results: int = 100
    ) -> List[ModelVersion]:
        """列出模型版本 / List model versions"""
        return await self._version_repo.list_versions(name, stage, max_results)
    
    async def transition_stage(
        self,
        name: str,
        version: int,
        stage: ModelStage,
        archive_existing: bool = True
    ) -> ModelVersion:
        """
        转换模型阶段 / Transition model stage
        
        有效的转换路径: None → Staging → Production
        Valid transition paths: None → Staging → Production
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            stage: 目标阶段 / Target stage
            archive_existing: 是否归档现有版本 / Archive existing version
            
        Returns:
            ModelVersion: 更新后的版本 / Updated version
            
        Raises:
            ModelStageTransitionError: 无效的阶段转换 / Invalid stage transition
        """
        model_version = await self._version_repo.get_version(name, version)
        if not model_version:
            raise ModelNotFoundError(
                f"Model version {name} v{version} not found",
                model_name=name,
                version=str(version)
            )
        
        current_stage = model_version.stage
        allowed_transitions = VALID_STAGE_TRANSITIONS.get(current_stage, [])
        
        if stage not in allowed_transitions:
            raise ModelStageTransitionError(
                f"Invalid stage transition from {current_stage} to {stage}",
                current_stage=current_stage.value,
                target_stage=stage.value,
                allowed_transitions=[s.value for s in allowed_transitions]
            )
        
        # 如果目标是Production，归档现有Production版本 / Archive existing Production version
        if stage == ModelStage.PRODUCTION and archive_existing:
            existing_prod = await self._version_repo.get_versions_by_stage(
                name, ModelStage.PRODUCTION
            )
            for existing in existing_prod:
                if existing.version != version:
                    await self._version_repo.update_stage(
                        name, existing.version, ModelStage.ARCHIVED
                    )
        
        updated = await self._version_repo.update_stage(name, version, stage)
        logger.info(f"Transitioned {name} v{version} from {current_stage} to {stage}")
        return updated
    
    async def archive_model(
        self,
        name: str,
        version: int
    ) -> ModelVersion:
        """
        归档模型 / Archive model
        
        保留所有产物和元数据
        Preserves all artifacts and metadata
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            
        Returns:
            ModelVersion: 归档后的版本 / Archived version
        """
        model_version = await self._version_repo.get_version(name, version)
        if not model_version:
            raise ModelNotFoundError(
                f"Model version {name} v{version} not found",
                model_name=name,
                version=str(version)
            )
        
        updated = await self._version_repo.update_stage(name, version, ModelStage.ARCHIVED)
        logger.info(f"Archived model {name} v{version}")
        return updated
    
    async def delete_model_version(
        self,
        name: str,
        version: int
    ) -> bool:
        """删除模型版本 / Delete model version"""
        return await self._version_repo.delete_version(name, version)


class InferenceService(IInferenceService):
    """
    推理服务实现 / Inference Service Implementation
    
    提供模型推理功能
    Provides model inference functionality
    """
    
    def __init__(
        self,
        registry_service: Optional[ModelRegistryService] = None,
        cache_service: Optional[ICacheService] = None
    ):
        """
        初始化推理服务 / Initialize inference service
        
        Args:
            registry_service: 模型注册服务 / Model registry service
            cache_service: 缓存服务 / Cache service
        """
        self._registry = registry_service or ModelRegistryService()
        self._cache = cache_service
        self._loaded_models: Dict[str, Any] = {}  # model_key -> model instance
        self._jobs = AsyncJobRepository()
        self._serializer = SerializationService()
    
    def _get_model_key(self, name: str, version: int) -> str:
        """生成模型键 / Generate model key"""
        return f"{name}:{version}"
    
    async def load_model(
        self,
        name: str,
        version: int,
        runtime: str = "onnx"
    ) -> bool:
        """
        加载模型到内存 / Load model to memory
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            runtime: 运行时 / Runtime
            
        Returns:
            bool: 是否成功 / Success status
        """
        model_version = await self._registry.get_model_version(name, version)
        if not model_version:
            raise ModelNotFoundError(
                f"Model version {name} v{version} not found",
                model_name=name,
                version=str(version)
            )
        
        model_key = self._get_model_key(name, version)
        
        # 模拟模型加载 / Simulate model loading
        self._loaded_models[model_key] = {
            "name": name,
            "version": version,
            "runtime": runtime,
            "artifact_uri": model_version.artifact_uri,
            "loaded_at": datetime.utcnow()
        }
        
        logger.info(f"Loaded model {name} v{version} with runtime {runtime}")
        return True
    
    async def unload_model(
        self,
        name: str,
        version: int
    ) -> bool:
        """卸载模型 / Unload model"""
        model_key = self._get_model_key(name, version)
        if model_key in self._loaded_models:
            del self._loaded_models[model_key]
            logger.info(f"Unloaded model {name} v{version}")
            return True
        return False
    
    async def is_model_loaded(self, name: str, version: int) -> bool:
        """检查模型是否已加载 / Check if model is loaded"""
        return self._get_model_key(name, version) in self._loaded_models
    
    def _compute_input_hash(
        self,
        input_data: Union[Dict[str, Any], np.ndarray, pd.DataFrame]
    ) -> str:
        """
        计算输入数据哈希 / Compute input data hash
        
        Args:
            input_data: 输入数据 / Input data
            
        Returns:
            str: 哈希值 / Hash value
        """
        serialized = self._serializer.serialize(input_data)
        return hashlib.md5(serialized).hexdigest()
    
    async def predict(
        self,
        name: str,
        version: int,
        input_data: Union[Dict[str, Any], np.ndarray, pd.DataFrame]
    ) -> ModelPrediction:
        """
        单次预测 / Single prediction
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            input_data: 输入数据 / Input data
            
        Returns:
            ModelPrediction: 预测结果 / Prediction result
        """
        start_time = time.perf_counter()
        
        # 验证模型已加载 / Verify model is loaded
        if not await self.is_model_loaded(name, version):
            await self.load_model(name, version)
        
        model_version = await self._registry.get_model_version(name, version)
        if not model_version:
            raise ModelNotFoundError(
                f"Model version {name} v{version} not found",
                model_name=name,
                version=str(version)
            )
        
        input_hash = self._compute_input_hash(input_data)
        
        # 检查缓存 / Check cache
        if self._cache:
            cached = await self._cache.get(model_version.model_id, version, input_hash)
            if cached:
                latency_ms = (time.perf_counter() - start_time) * 1000
                return ModelPrediction(
                    model_id=model_version.model_id,
                    model_version=version,
                    input_hash=input_hash,
                    output=cached,
                    latency_ms=latency_ms,
                    cached=True
                )
        
        # 验证输入 / Validate input
        input_schema = model_version.metadata.input_schema
        if input_schema and isinstance(input_data, dict):
            errors = self._serializer.validate_schema(input_data, input_schema)
            if errors:
                raise ModelInferenceError(
                    f"Input validation failed: {'; '.join(errors)}",
                    model_id=str(model_version.model_id)
                )
        
        # 模拟预测 / Simulate prediction
        output = {"prediction": 0.5, "confidence": 0.8}
        
        latency_ms = (time.perf_counter() - start_time) * 1000
        
        # 缓存结果 / Cache result
        if self._cache:
            await self._cache.set(model_version.model_id, version, input_hash, output)
        
        return ModelPrediction(
            model_id=model_version.model_id,
            model_version=version,
            input_hash=input_hash,
            output=output,
            latency_ms=latency_ms,
            cached=False
        )

    
    async def batch_predict(
        self,
        name: str,
        version: int,
        inputs: List[Union[Dict[str, Any], np.ndarray]],
        batch_size: int = 32,
        max_batch_size: int = 1000
    ) -> BatchPredictionResult:
        """
        批量预测 / Batch prediction
        
        支持部分失败处理
        Supports partial failure handling
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            inputs: 输入数据列表 / List of input data
            batch_size: 批次大小 / Batch size
            max_batch_size: 最大批次大小 / Max batch size
            
        Returns:
            BatchPredictionResult: 批量预测结果 / Batch prediction result
        """
        start_time = time.perf_counter()
        
        # 验证批次大小 / Validate batch size
        if len(inputs) > max_batch_size:
            raise ModelInferenceError(
                f"Batch size {len(inputs)} exceeds maximum {max_batch_size}",
                model_id=name
            )
        
        model_version = await self._registry.get_model_version(name, version)
        if not model_version:
            raise ModelNotFoundError(
                f"Model version {name} v{version} not found",
                model_name=name,
                version=str(version)
            )
        
        predictions: List[ModelPrediction] = []
        errors: List[Dict[str, Any]] = []
        
        for idx, input_data in enumerate(inputs):
            try:
                prediction = await self.predict(name, version, input_data)
                predictions.append(prediction)
            except Exception as e:
                errors.append({
                    "index": idx,
                    "error": str(e),
                    "error_type": type(e).__name__
                })
        
        total_latency_ms = (time.perf_counter() - start_time) * 1000
        avg_latency_ms = total_latency_ms / len(inputs) if inputs else 0
        
        return BatchPredictionResult(
            model_id=model_version.model_id,
            model_version=version,
            total_count=len(inputs),
            success_count=len(predictions),
            failed_count=len(errors),
            predictions=predictions,
            errors=errors,
            total_latency_ms=total_latency_ms,
            avg_latency_ms=avg_latency_ms
        )
    
    async def submit_async_batch(
        self,
        name: str,
        version: int,
        inputs: List[Union[Dict[str, Any], np.ndarray]]
    ) -> AsyncJob:
        """
        提交异步批量预测 / Submit async batch prediction
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            inputs: 输入数据列表 / List of input data
            
        Returns:
            AsyncJob: 异步任务 / Async job
        """
        model_version = await self._registry.get_model_version(name, version)
        if not model_version:
            raise ModelNotFoundError(
                f"Model version {name} v{version} not found",
                model_name=name,
                version=str(version)
            )
        
        job = await self._jobs.create_job(
            model_id=model_version.model_id,
            model_version=version,
            total_items=len(inputs)
        )
        
        # 在实际实现中，这里会启动后台任务
        # In actual implementation, this would start a background task
        logger.info(f"Submitted async batch job {job.job_id} for {name} v{version}")
        
        return job
    
    async def get_job_status(self, job_id: UUID) -> Optional[AsyncJob]:
        """获取任务状态 / Get job status"""
        return await self._jobs.get_job(job_id)


class OptimizationService(IOptimizationService):
    """
    优化服务实现 / Optimization Service Implementation
    
    提供模型优化功能
    Provides model optimization functionality
    """
    
    def __init__(
        self,
        registry_service: Optional[ModelRegistryService] = None
    ):
        """
        初始化优化服务 / Initialize optimization service
        
        Args:
            registry_service: 模型注册服务 / Model registry service
        """
        self._registry = registry_service or ModelRegistryService()
    
    async def export_onnx(
        self,
        name: str,
        version: int,
        optimization_level: int = 1,
        output_path: Optional[str] = None
    ) -> str:
        """
        导出ONNX模型 / Export ONNX model
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            optimization_level: 优化级别(0-2) / Optimization level
            output_path: 输出路径 / Output path
            
        Returns:
            str: ONNX模型路径 / ONNX model path
        """
        model_version = await self._registry.get_model_version(name, version)
        if not model_version:
            raise ModelNotFoundError(
                f"Model version {name} v{version} not found",
                model_name=name,
                version=str(version)
            )
        
        # 模拟ONNX导出 / Simulate ONNX export
        onnx_path = output_path or f"models/{name}/v{version}/model.onnx"
        
        logger.info(f"Exported ONNX model for {name} v{version} to {onnx_path}")
        return onnx_path
    
    async def quantize(
        self,
        name: str,
        version: int,
        precision: QuantizationPrecision,
        accuracy_threshold: float = 0.01,
        calibration_data: Optional[np.ndarray] = None
    ) -> QuantizationResult:
        """
        量化模型 / Quantize model
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            precision: 目标精度 / Target precision
            accuracy_threshold: 准确率下降阈值 / Accuracy degradation threshold
            calibration_data: 校准数据 / Calibration data
            
        Returns:
            QuantizationResult: 量化结果 / Quantization result
        """
        model_version = await self._registry.get_model_version(name, version)
        if not model_version:
            raise ModelNotFoundError(
                f"Model version {name} v{version} not found",
                model_name=name,
                version=str(version)
            )
        
        # 模拟量化结果 / Simulate quantization result
        original_size = 100.0  # MB
        size_reduction = {
            QuantizationPrecision.FP16: 0.5,
            QuantizationPrecision.INT8: 0.25,
            QuantizationPrecision.INT4: 0.125
        }
        
        quantized_size = original_size * size_reduction.get(precision, 1.0)
        accuracy_degradation = 0.005 if precision == QuantizationPrecision.FP16 else 0.015
        
        warning = None
        if accuracy_degradation > accuracy_threshold:
            warning = f"Accuracy degradation ({accuracy_degradation:.2%}) exceeds threshold ({accuracy_threshold:.2%})"
        
        result = QuantizationResult(
            source_model_id=model_version.model_id,
            source_version=version,
            precision=precision,
            original_size_mb=original_size,
            quantized_size_mb=quantized_size,
            size_reduction_pct=((original_size - quantized_size) / original_size) * 100,
            accuracy_before=0.95,
            accuracy_after=0.95 - accuracy_degradation,
            accuracy_degradation_pct=accuracy_degradation * 100,
            latency_improvement_pct=30.0 if precision in (QuantizationPrecision.INT8, QuantizationPrecision.INT4) else 15.0,
            warning=warning
        )
        
        logger.info(f"Quantized {name} v{version} to {precision}")
        return result
    
    async def benchmark(
        self,
        name: str,
        version: int,
        sample_data: Union[np.ndarray, pd.DataFrame],
        num_iterations: int = 1000,
        warmup_iterations: int = 100
    ) -> BenchmarkResult:
        """
        基准测试 / Benchmark
        
        Args:
            name: 模型名称 / Model name
            version: 版本号 / Version number
            sample_data: 样本数据 / Sample data
            num_iterations: 迭代次数 / Number of iterations
            warmup_iterations: 预热迭代次数 / Warmup iterations
            
        Returns:
            BenchmarkResult: 基准测试结果 / Benchmark result
        """
        model_version = await self._registry.get_model_version(name, version)
        if not model_version:
            raise ModelNotFoundError(
                f"Model version {name} v{version} not found",
                model_name=name,
                version=str(version)
            )
        
        # 模拟基准测试结果 / Simulate benchmark result
        result = BenchmarkResult(
            model_id=model_version.model_id,
            model_version=version,
            latency_p50_ms=10.5,
            latency_p95_ms=25.0,
            latency_p99_ms=45.0,
            throughput_qps=1000.0,
            memory_mb=256.0,
            sample_count=num_iterations,
            config={
                "num_iterations": num_iterations,
                "warmup_iterations": warmup_iterations
            }
        )
        
        logger.info(f"Benchmarked {name} v{version}: P50={result.latency_p50_ms}ms, P99={result.latency_p99_ms}ms")
        return result
    
    async def register_optimized_model(
        self,
        source_name: str,
        source_version: int,
        optimized_artifact_uri: str,
        optimization_metadata: Dict[str, Any]
    ) -> ModelVersion:
        """
        注册优化后的模型 / Register optimized model
        
        创建新版本并链接到原始版本
        Creates new version linked to original
        
        Args:
            source_name: 源模型名称 / Source model name
            source_version: 源版本号 / Source version number
            optimized_artifact_uri: 优化后产物URI / Optimized artifact URI
            optimization_metadata: 优化元数据 / Optimization metadata
            
        Returns:
            ModelVersion: 新模型版本 / New model version
        """
        source = await self._registry.get_model_version(source_name, source_version)
        if not source:
            raise ModelNotFoundError(
                f"Source model version {source_name} v{source_version} not found",
                model_name=source_name,
                version=str(source_version)
            )
        
        # 创建新的元数据，包含优化信息 / Create new metadata with optimization info
        new_metadata = ModelMetadata(
            data_version=source.metadata.data_version,
            code_version=source.metadata.code_version,
            framework=source.metadata.framework,
            input_schema=source.metadata.input_schema,
            output_schema=source.metadata.output_schema,
            hyperparameters=source.metadata.hyperparameters,
            metrics=source.metadata.metrics,
            tags={**source.metadata.tags, "optimized": "true"},
            description=f"Optimized version of v{source_version}",
            extra={
                "source_version": source_version,
                "optimization": optimization_metadata
            }
        )
        
        # 注册新版本 / Register new version
        new_version = await self._registry.register_model(
            name=source_name,
            artifact_uri=optimized_artifact_uri,
            metadata=new_metadata,
            description=f"Optimized from v{source_version}"
        )
        
        # 设置源版本ID / Set source version ID
        new_version.source_version_id = source.id
        
        logger.info(f"Registered optimized model {source_name} v{new_version.version} from v{source_version}")
        return new_version
