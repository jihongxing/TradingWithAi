"""
模型服务数据访问层 / Model Service Repository Layer

提供模型数据的持久化操作
Provides persistence operations for model data
"""
from datetime import datetime
from typing import Dict, List, Optional, Any
from uuid import UUID, uuid4
import logging

from .models import (
    ModelStage,
    RegisteredModel,
    ModelVersion,
    ModelMetadata,
    ModelDeployment,
    DeploymentStatus,
    AsyncJob,
    AsyncJobStatus,
)
from .exceptions import ModelNotFoundError, ModelVersionError

logger = logging.getLogger(__name__)


class ModelRepository:
    """
    模型仓库 / Model Repository
    
    管理模型的CRUD操作
    Manages CRUD operations for models
    
    Note: 当前使用内存存储，后续将迁移到PostgreSQL
    Currently uses in-memory storage, will migrate to PostgreSQL later
    """
    
    def __init__(self):
        """初始化仓库 / Initialize repository"""
        self._models: Dict[str, RegisteredModel] = {}
        self._versions: Dict[str, Dict[int, ModelVersion]] = {}
    
    async def create_model(
        self,
        name: str,
        description: str = "",
        created_by: Optional[UUID] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> RegisteredModel:
        """
        创建模型 / Create model
        
        Args:
            name: 模型名称 / Model name
            description: 描述 / Description
            created_by: 创建者ID / Created by ID
            tags: 标签 / Tags
            
        Returns:
            RegisteredModel: 创建的模型 / Created model
        """
        if name in self._models:
            return self._models[name]
        
        model = RegisteredModel(
            id=uuid4(),
            name=name,
            description=description,
            created_by=created_by,
            tags=tags or {},
            latest_version=0,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        self._models[name] = model
        self._versions[name] = {}
        
        logger.info(f"Created model: {name} with id: {model.id}")
        return model
    
    async def get_model(self, name: str) -> Optional[RegisteredModel]:
        """
        获取模型 / Get model
        
        Args:
            name: 模型名称 / Model name
            
        Returns:
            Optional[RegisteredModel]: 模型记录 / Model record
        """
        return self._models.get(name)
    
    async def list_models(
        self,
        filter_string: Optional[str] = None,
        max_results: int = 100
    ) -> List[RegisteredModel]:
        """
        列出模型 / List models
        
        Args:
            filter_string: 过滤条件 / Filter string
            max_results: 最大结果数 / Max results
            
        Returns:
            List[RegisteredModel]: 模型列表 / List of models
        """
        models = list(self._models.values())
        
        if filter_string:
            models = [m for m in models if filter_string.lower() in m.name.lower()]
        
        return models[:max_results]
    
    async def update_model(
        self,
        name: str,
        description: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None
    ) -> Optional[RegisteredModel]:
        """
        更新模型 / Update model
        
        Args:
            name: 模型名称 / Model name
            description: 描述 / Description
            tags: 标签 / Tags
            
        Returns:
            Optional[RegisteredModel]: 更新后的模型 / Updated model
        """
        model = self._models.get(name)
        if not model:
            return None
        
        if description is not None:
            model.description = description
        if tags is not None:
            model.tags = tags
        model.updated_at = datetime.utcnow()
        
        return model
    
    async def delete_model(self, name: str) -> bool:
        """
        删除模型 / Delete model
        
        Args:
            name: 模型名称 / Model name
            
        Returns:
            bool: 是否成功 / Success status
        """
        if name not in self._models:
            return False
        
        del self._models[name]
        if name in self._versions:
            del self._versions[name]
        
        logger.info(f"Deleted model: {name}")
        return True


class ModelVersionRepository:
    """
    模型版本仓库 / Model Version Repository
    
    管理模型版本的CRUD操作
    Manages CRUD operations for model versions
    """
    
    def __init__(self, model_repo: ModelRepository):
        """
        初始化版本仓库 / Initialize version repository
        
        Args:
            model_repo: 模型仓库实例 / Model repository instance
        """
        self._model_repo = model_repo
    
    async def create_version(
        self,
        model_name: str,
        artifact_uri: str,
        metadata: ModelMetadata,
        run_id: Optional[UUID] = None,
        created_by: Optional[UUID] = None,
        source_version_id: Optional[UUID] = None
    ) -> ModelVersion:
        """
        创建模型版本 / Create model version
        
        Args:
            model_name: 模型名称 / Model name
            artifact_uri: 产物URI / Artifact URI
            metadata: 元数据 / Metadata
            run_id: 关联的运行ID / Associated run ID
            created_by: 创建者ID / Created by ID
            source_version_id: 源版本ID(优化后模型) / Source version ID
            
        Returns:
            ModelVersion: 创建的版本 / Created version
            
        Raises:
            ModelNotFoundError: 模型不存在 / Model not found
        """
        model = await self._model_repo.get_model(model_name)
        if not model:
            raise ModelNotFoundError(
                f"Model '{model_name}' not found",
                model_name=model_name
            )
        
        # 递增版本号 / Increment version number
        new_version_num = model.latest_version + 1
        model.latest_version = new_version_num
        model.updated_at = datetime.utcnow()
        
        version = ModelVersion(
            id=uuid4(),
            model_id=model.id,
            model_name=model_name,
            version=new_version_num,
            stage=ModelStage.NONE,
            artifact_uri=artifact_uri,
            run_id=run_id,
            metadata=metadata,
            source_version_id=source_version_id,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            created_by=created_by
        )
        
        self._model_repo._versions[model_name][new_version_num] = version
        
        logger.info(f"Created version {new_version_num} for model: {model_name}")
        return version
    
    async def get_version(
        self,
        model_name: str,
        version: int
    ) -> Optional[ModelVersion]:
        """
        获取模型版本 / Get model version
        
        Args:
            model_name: 模型名称 / Model name
            version: 版本号 / Version number
            
        Returns:
            Optional[ModelVersion]: 模型版本 / Model version
        """
        versions = self._model_repo._versions.get(model_name, {})
        return versions.get(version)
    
    async def list_versions(
        self,
        model_name: str,
        stage: Optional[ModelStage] = None,
        max_results: int = 100
    ) -> List[ModelVersion]:
        """
        列出模型版本 / List model versions
        
        Args:
            model_name: 模型名称 / Model name
            stage: 阶段过滤 / Stage filter
            max_results: 最大结果数 / Max results
            
        Returns:
            List[ModelVersion]: 版本列表 / List of versions
        """
        versions = self._model_repo._versions.get(model_name, {})
        result = list(versions.values())
        
        if stage:
            result = [v for v in result if v.stage == stage]
        
        # 按版本号降序排序 / Sort by version descending
        result.sort(key=lambda v: v.version, reverse=True)
        
        return result[:max_results]
    
    async def update_stage(
        self,
        model_name: str,
        version: int,
        stage: ModelStage
    ) -> Optional[ModelVersion]:
        """
        更新版本阶段 / Update version stage
        
        Args:
            model_name: 模型名称 / Model name
            version: 版本号 / Version number
            stage: 目标阶段 / Target stage
            
        Returns:
            Optional[ModelVersion]: 更新后的版本 / Updated version
        """
        model_version = await self.get_version(model_name, version)
        if not model_version:
            return None
        
        model_version.stage = stage
        model_version.updated_at = datetime.utcnow()
        
        logger.info(f"Updated stage for {model_name} v{version} to {stage}")
        return model_version
    
    async def get_versions_by_stage(
        self,
        model_name: str,
        stage: ModelStage
    ) -> List[ModelVersion]:
        """
        获取指定阶段的版本 / Get versions by stage
        
        Args:
            model_name: 模型名称 / Model name
            stage: 阶段 / Stage
            
        Returns:
            List[ModelVersion]: 版本列表 / List of versions
        """
        return await self.list_versions(model_name, stage=stage)
    
    async def delete_version(
        self,
        model_name: str,
        version: int
    ) -> bool:
        """
        删除模型版本 / Delete model version
        
        Args:
            model_name: 模型名称 / Model name
            version: 版本号 / Version number
            
        Returns:
            bool: 是否成功 / Success status
        """
        versions = self._model_repo._versions.get(model_name, {})
        if version not in versions:
            return False
        
        del versions[version]
        logger.info(f"Deleted version {version} for model: {model_name}")
        return True


class DeploymentRepository:
    """
    部署仓库 / Deployment Repository
    
    管理模型部署的CRUD操作
    Manages CRUD operations for model deployments
    """
    
    def __init__(self):
        """初始化部署仓库 / Initialize deployment repository"""
        self._deployments: Dict[UUID, ModelDeployment] = {}
        self._endpoint_urls: Dict[str, UUID] = {}  # URL -> deployment_id mapping
    
    async def create_deployment(
        self,
        model_id: UUID,
        model_name: str,
        model_version: int,
        endpoint_url: str,
        environment: str = "research",
        replicas: int = 1,
        resources: Optional[Dict[str, Any]] = None
    ) -> ModelDeployment:
        """
        创建部署 / Create deployment
        
        Args:
            model_id: 模型ID / Model ID
            model_name: 模型名称 / Model name
            model_version: 模型版本 / Model version
            endpoint_url: 端点URL / Endpoint URL
            environment: 环境 / Environment
            replicas: 副本数 / Replicas
            resources: 资源配置 / Resources
            
        Returns:
            ModelDeployment: 创建的部署 / Created deployment
            
        Raises:
            ValueError: URL已存在 / URL already exists
        """
        if endpoint_url in self._endpoint_urls:
            raise ValueError(f"Endpoint URL '{endpoint_url}' already exists")
        
        deployment = ModelDeployment(
            id=uuid4(),
            model_id=model_id,
            model_name=model_name,
            model_version=model_version,
            endpoint_url=endpoint_url,
            status=DeploymentStatus.PENDING,
            environment=environment,
            replicas=replicas,
            resources=resources or {},
            created_at=datetime.utcnow()
        )
        
        self._deployments[deployment.id] = deployment
        self._endpoint_urls[endpoint_url] = deployment.id
        
        logger.info(f"Created deployment: {deployment.id} for {model_name} v{model_version}")
        return deployment
    
    async def get_deployment(self, deployment_id: UUID) -> Optional[ModelDeployment]:
        """
        获取部署 / Get deployment
        
        Args:
            deployment_id: 部署ID / Deployment ID
            
        Returns:
            Optional[ModelDeployment]: 部署记录 / Deployment record
        """
        return self._deployments.get(deployment_id)
    
    async def get_deployment_by_url(self, endpoint_url: str) -> Optional[ModelDeployment]:
        """
        通过URL获取部署 / Get deployment by URL
        
        Args:
            endpoint_url: 端点URL / Endpoint URL
            
        Returns:
            Optional[ModelDeployment]: 部署记录 / Deployment record
        """
        deployment_id = self._endpoint_urls.get(endpoint_url)
        if deployment_id:
            return self._deployments.get(deployment_id)
        return None
    
    async def update_status(
        self,
        deployment_id: UUID,
        status: DeploymentStatus,
        started_at: Optional[datetime] = None,
        startup_time_ms: Optional[float] = None,
        model_load_time_ms: Optional[float] = None
    ) -> Optional[ModelDeployment]:
        """
        更新部署状态 / Update deployment status
        
        Args:
            deployment_id: 部署ID / Deployment ID
            status: 状态 / Status
            started_at: 启动时间 / Started at
            startup_time_ms: 启动耗时 / Startup time
            model_load_time_ms: 模型加载耗时 / Model load time
            
        Returns:
            Optional[ModelDeployment]: 更新后的部署 / Updated deployment
        """
        deployment = self._deployments.get(deployment_id)
        if not deployment:
            return None
        
        deployment.status = status
        if started_at:
            deployment.started_at = started_at
        if startup_time_ms is not None:
            deployment.startup_time_ms = startup_time_ms
        if model_load_time_ms is not None:
            deployment.model_load_time_ms = model_load_time_ms
        
        return deployment
    
    async def list_deployments(
        self,
        model_name: Optional[str] = None,
        status: Optional[DeploymentStatus] = None,
        max_results: int = 100
    ) -> List[ModelDeployment]:
        """
        列出部署 / List deployments
        
        Args:
            model_name: 模型名称过滤 / Model name filter
            status: 状态过滤 / Status filter
            max_results: 最大结果数 / Max results
            
        Returns:
            List[ModelDeployment]: 部署列表 / List of deployments
        """
        deployments = list(self._deployments.values())
        
        if model_name:
            deployments = [d for d in deployments if d.model_name == model_name]
        if status:
            deployments = [d for d in deployments if d.status == status]
        
        deployments.sort(key=lambda d: d.created_at, reverse=True)
        return deployments[:max_results]
    
    async def delete_deployment(self, deployment_id: UUID) -> bool:
        """
        删除部署 / Delete deployment
        
        Args:
            deployment_id: 部署ID / Deployment ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        deployment = self._deployments.get(deployment_id)
        if not deployment:
            return False
        
        if deployment.endpoint_url in self._endpoint_urls:
            del self._endpoint_urls[deployment.endpoint_url]
        del self._deployments[deployment_id]
        
        logger.info(f"Deleted deployment: {deployment_id}")
        return True


class AsyncJobRepository:
    """
    异步任务仓库 / Async Job Repository
    
    管理异步批量预测任务
    Manages async batch prediction jobs
    """
    
    def __init__(self):
        """初始化任务仓库 / Initialize job repository"""
        self._jobs: Dict[UUID, AsyncJob] = {}
    
    async def create_job(
        self,
        model_id: UUID,
        model_version: int,
        total_items: int
    ) -> AsyncJob:
        """
        创建任务 / Create job
        
        Args:
            model_id: 模型ID / Model ID
            model_version: 模型版本 / Model version
            total_items: 总项目数 / Total items
            
        Returns:
            AsyncJob: 创建的任务 / Created job
        """
        job = AsyncJob(
            job_id=uuid4(),
            model_id=model_id,
            model_version=model_version,
            status=AsyncJobStatus.PENDING,
            total_items=total_items,
            created_at=datetime.utcnow()
        )
        
        self._jobs[job.job_id] = job
        logger.info(f"Created async job: {job.job_id}")
        return job
    
    async def get_job(self, job_id: UUID) -> Optional[AsyncJob]:
        """
        获取任务 / Get job
        
        Args:
            job_id: 任务ID / Job ID
            
        Returns:
            Optional[AsyncJob]: 任务记录 / Job record
        """
        return self._jobs.get(job_id)
    
    async def update_job(
        self,
        job_id: UUID,
        status: Optional[AsyncJobStatus] = None,
        processed_items: Optional[int] = None,
        result: Optional[Any] = None,
        error: Optional[str] = None
    ) -> Optional[AsyncJob]:
        """
        更新任务 / Update job
        
        Args:
            job_id: 任务ID / Job ID
            status: 状态 / Status
            processed_items: 已处理项目数 / Processed items
            result: 结果 / Result
            error: 错误信息 / Error message
            
        Returns:
            Optional[AsyncJob]: 更新后的任务 / Updated job
        """
        job = self._jobs.get(job_id)
        if not job:
            return None
        
        if status:
            job.status = status
            if status == AsyncJobStatus.RUNNING and not job.started_at:
                job.started_at = datetime.utcnow()
            elif status in (AsyncJobStatus.COMPLETED, AsyncJobStatus.FAILED):
                job.completed_at = datetime.utcnow()
        
        if processed_items is not None:
            job.processed_items = processed_items
            if job.total_items > 0:
                job.progress_pct = (processed_items / job.total_items) * 100
        
        if result is not None:
            job.result = result
        if error is not None:
            job.error = error
        
        return job
    
    async def list_jobs(
        self,
        model_id: Optional[UUID] = None,
        status: Optional[AsyncJobStatus] = None,
        max_results: int = 100
    ) -> List[AsyncJob]:
        """
        列出任务 / List jobs
        
        Args:
            model_id: 模型ID过滤 / Model ID filter
            status: 状态过滤 / Status filter
            max_results: 最大结果数 / Max results
            
        Returns:
            List[AsyncJob]: 任务列表 / List of jobs
        """
        jobs = list(self._jobs.values())
        
        if model_id:
            jobs = [j for j in jobs if j.model_id == model_id]
        if status:
            jobs = [j for j in jobs if j.status == status]
        
        jobs.sort(key=lambda j: j.created_at, reverse=True)
        return jobs[:max_results]
