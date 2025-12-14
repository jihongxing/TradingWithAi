"""
数据服务数据访问层 / Data Service Repository

提供数据源、任务、版本、特征的CRUD操作
Provides CRUD operations for data sources, tasks, versions, features
"""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from sqlalchemy import select, func

from src.services.data_service.db_models import (
    DataSourceModel,
    DataTaskModel,
    DataVersionModel,
    FeatureModel,
)
from src.core.database import get_db_session


class DataSourceRepository:
    """
    数据源仓库 / Data Source Repository
    
    处理数据源的数据库操作
    Handles database operations for data sources
    """
    
    async def create(
        self,
        name: str,
        source_type: str,
        config: Optional[Dict[str, Any]] = None,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        创建数据源 / Create data source
        
        Args:
            name: 数据源名称 / Data source name
            source_type: 数据源类型 / Data source type
            config: 配置信息 / Configuration
            description: 描述 / Description
            
        Returns:
            Dict: 创建的数据源信息 / Created data source info
        """
        async with get_db_session() as session:
            source = DataSourceModel(
                id=uuid4(),
                name=name,
                type=source_type,
                status="active",
                config=config or {},
                description=description,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
            session.add(source)
            await session.commit()
            await session.refresh(source)
            return self._to_dict(source)
    
    async def get_by_id(self, source_id: str) -> Optional[Dict[str, Any]]:
        """
        根据ID获取数据源 / Get data source by ID
        
        Args:
            source_id: 数据源ID / Data source ID
            
        Returns:
            Optional[Dict]: 数据源信息或None / Data source info or None
        """
        # 转换字符串为 UUID / Convert string to UUID
        try:
            uuid_id = UUID(source_id) if isinstance(source_id, str) else source_id
        except ValueError:
            return None
            
        async with get_db_session() as session:
            result = await session.execute(
                select(DataSourceModel).where(
                    DataSourceModel.id == uuid_id,
                    DataSourceModel.deleted_at.is_(None)
                )
            )
            source = result.scalar_one_or_none()
            return self._to_dict(source) if source else None
    
    async def get_all(self) -> List[Dict[str, Any]]:
        """
        获取所有数据源 / Get all data sources
        
        Returns:
            List[Dict]: 数据源列表 / Data source list
        """
        async with get_db_session() as session:
            result = await session.execute(
                select(DataSourceModel).where(
                    DataSourceModel.deleted_at.is_(None)
                ).order_by(DataSourceModel.created_at.desc())
            )
            sources = result.scalars().all()
            return [self._to_dict(s) for s in sources]
    
    async def update(
        self,
        source_id: str,
        **kwargs
    ) -> Optional[Dict[str, Any]]:
        """
        更新数据源 / Update data source
        
        Args:
            source_id: 数据源ID / Data source ID
            **kwargs: 更新字段 / Fields to update
            
        Returns:
            Optional[Dict]: 更新后的数据源信息 / Updated data source info
        """
        async with get_db_session() as session:
            result = await session.execute(
                select(DataSourceModel).where(
                    DataSourceModel.id == source_id,
                    DataSourceModel.deleted_at.is_(None)
                )
            )
            source = result.scalar_one_or_none()
            if not source:
                return None
            
            for key, value in kwargs.items():
                if hasattr(source, key):
                    setattr(source, key, value)
            source.updated_at = datetime.now(timezone.utc)
            
            await session.commit()
            await session.refresh(source)
            return self._to_dict(source)
    
    async def delete(self, source_id: str) -> bool:
        """
        软删除数据源 / Soft delete data source
        
        Args:
            source_id: 数据源ID / Data source ID
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        async with get_db_session() as session:
            result = await session.execute(
                select(DataSourceModel).where(
                    DataSourceModel.id == source_id,
                    DataSourceModel.deleted_at.is_(None)
                )
            )
            source = result.scalar_one_or_none()
            if not source:
                return False
            
            source.deleted_at = datetime.now(timezone.utc)
            await session.commit()
            return True
    
    async def update_last_sync(self, source_id: str) -> bool:
        """
        更新最后同步时间 / Update last sync time
        
        Args:
            source_id: 数据源ID / Data source ID
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        return await self.update(source_id, last_sync=datetime.now(timezone.utc)) is not None
    
    def _to_dict(self, source: DataSourceModel) -> Dict[str, Any]:
        """转换为字典 / Convert to dict"""
        return {
            "id": str(source.id),
            "name": source.name,
            "type": source.type,
            "status": source.status,
            "config": source.config,
            "description": source.description,
            "last_sync": source.last_sync.isoformat() if source.last_sync else None,
            "created_at": source.created_at.isoformat(),
            "updated_at": source.updated_at.isoformat(),
        }


class DataTaskRepository:
    """
    数据任务仓库 / Data Task Repository
    
    处理数据任务的数据库操作
    Handles database operations for data tasks
    """
    
    async def create(
        self,
        name: str,
        source_id: str,
        cron_expression: str,
        symbols: Optional[List[str]] = None,
        config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        创建数据任务 / Create data task
        """
        async with get_db_session() as session:
            task = DataTaskModel(
                id=uuid4(),
                name=name,
                source_id=source_id,
                cron_expression=cron_expression,
                status="active",
                symbols=symbols or [],
                config=config or {},
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
            session.add(task)
            await session.commit()
            await session.refresh(task)
            return self._to_dict(task)
    
    async def get_by_id(self, task_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取任务 / Get task by ID"""
        async with get_db_session() as session:
            result = await session.execute(
                select(DataTaskModel).where(
                    DataTaskModel.id == task_id,
                    DataTaskModel.deleted_at.is_(None)
                )
            )
            task = result.scalar_one_or_none()
            return self._to_dict(task) if task else None
    
    async def get_all(
        self,
        page: int = 1,
        page_size: int = 20,
        source_id: Optional[str] = None,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取任务列表 / Get task list
        """
        async with get_db_session() as session:
            query = select(DataTaskModel).where(DataTaskModel.deleted_at.is_(None))
            
            if source_id:
                query = query.where(DataTaskModel.source_id == source_id)
            if status:
                query = query.where(DataTaskModel.status == status)
            
            # Count total / 计算总数
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await session.execute(count_query)
            total = total_result.scalar() or 0
            
            # Paginate / 分页
            query = query.order_by(DataTaskModel.created_at.desc())
            query = query.offset((page - 1) * page_size).limit(page_size)
            
            result = await session.execute(query)
            tasks = result.scalars().all()
            
            return {
                "items": [self._to_dict(t) for t in tasks],
                "total": total,
                "page": page,
                "page_size": page_size,
                "has_next": (page * page_size) < total,
                "has_prev": page > 1,
            }
    
    async def update(self, task_id: str, **kwargs) -> Optional[Dict[str, Any]]:
        """更新任务 / Update task"""
        async with get_db_session() as session:
            result = await session.execute(
                select(DataTaskModel).where(
                    DataTaskModel.id == task_id,
                    DataTaskModel.deleted_at.is_(None)
                )
            )
            task = result.scalar_one_or_none()
            if not task:
                return None
            
            for key, value in kwargs.items():
                if hasattr(task, key):
                    setattr(task, key, value)
            task.updated_at = datetime.now(timezone.utc)
            
            await session.commit()
            await session.refresh(task)
            return self._to_dict(task)
    
    async def delete(self, task_id: str) -> bool:
        """软删除任务 / Soft delete task"""
        async with get_db_session() as session:
            result = await session.execute(
                select(DataTaskModel).where(
                    DataTaskModel.id == task_id,
                    DataTaskModel.deleted_at.is_(None)
                )
            )
            task = result.scalar_one_or_none()
            if not task:
                return False
            
            task.deleted_at = datetime.now(timezone.utc)
            await session.commit()
            return True
    
    async def update_run_status(
        self,
        task_id: str,
        status: str,
        message: Optional[str] = None
    ) -> bool:
        """更新运行状态 / Update run status"""
        updates = {
            "last_run": datetime.now(timezone.utc),
            "last_run_status": status,
            "last_run_message": message,
        }
        if status == "success":
            async with get_db_session() as session:
                result = await session.execute(
                    select(DataTaskModel).where(DataTaskModel.id == task_id)
                )
                task = result.scalar_one_or_none()
                if task:
                    updates["run_count"] = task.run_count + 1
        elif status == "error":
            async with get_db_session() as session:
                result = await session.execute(
                    select(DataTaskModel).where(DataTaskModel.id == task_id)
                )
                task = result.scalar_one_or_none()
                if task:
                    updates["error_count"] = task.error_count + 1
        
        return await self.update(task_id, **updates) is not None
    
    def _to_dict(self, task: DataTaskModel) -> Dict[str, Any]:
        """转换为字典 / Convert to dict"""
        return {
            "id": str(task.id),
            "name": task.name,
            "source_id": str(task.source_id),
            "cron_expression": task.cron_expression,
            "status": task.status,
            "symbols": task.symbols,
            "config": task.config,
            "last_run": task.last_run.isoformat() if task.last_run else None,
            "next_run": task.next_run.isoformat() if task.next_run else None,
            "last_run_status": task.last_run_status,
            "run_count": task.run_count,
            "error_count": task.error_count,
            "created_at": task.created_at.isoformat(),
            "updated_at": task.updated_at.isoformat(),
        }



class DataVersionRepository:
    """
    数据版本仓库 / Data Version Repository
    
    处理数据版本的数据库操作
    Handles database operations for data versions
    """
    
    async def create(
        self,
        version: str,
        description: Optional[str] = None,
        data_hash: Optional[str] = None,
        row_count: Optional[int] = None,
        source: Optional[str] = None,
        created_by: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """创建数据版本 / Create data version"""
        async with get_db_session() as session:
            ver = DataVersionModel(
                id=uuid4(),
                version=version,
                description=description,
                data_hash=data_hash,
                row_count=row_count,
                source=source,
                created_by=created_by,
                meta_info=metadata or {},  # 数据库字段名为 meta_info / DB field is meta_info
                created_at=datetime.now(timezone.utc),
            )
            session.add(ver)
            await session.commit()
            await session.refresh(ver)
            return self._to_dict(ver)
    
    async def get_all(self) -> List[Dict[str, Any]]:
        """获取所有版本 / Get all versions"""
        async with get_db_session() as session:
            result = await session.execute(
                select(DataVersionModel).order_by(DataVersionModel.created_at.desc())
            )
            versions = result.scalars().all()
            return [self._to_dict(v) for v in versions]
    
    async def get_by_version(self, version: str) -> Optional[Dict[str, Any]]:
        """根据版本号获取 / Get by version string"""
        async with get_db_session() as session:
            result = await session.execute(
                select(DataVersionModel).where(DataVersionModel.version == version)
            )
            ver = result.scalar_one_or_none()
            return self._to_dict(ver) if ver else None
    
    def _to_dict(self, ver: DataVersionModel) -> Dict[str, Any]:
        """转换为字典 / Convert to dict"""
        return {
            "id": str(ver.id),
            "version": ver.version,
            "description": ver.description,
            "data_hash": ver.data_hash,
            "row_count": ver.row_count,
            "file_size_bytes": ver.file_size_bytes,
            "symbols_count": ver.symbols_count,
            "start_date": ver.start_date.isoformat() if ver.start_date else None,
            "end_date": ver.end_date.isoformat() if ver.end_date else None,
            "source": ver.source,
            "file_path": ver.file_path,
            "metadata": ver.meta_info,  # 数据库字段名为 meta_info / DB field is meta_info
            "created_at": ver.created_at.isoformat(),
        }


class FeatureRepository:
    """
    特征仓库 / Feature Repository
    
    处理特征的数据库操作
    Handles database operations for features
    """
    
    async def create(
        self,
        name: str,
        display_name: Optional[str] = None,
        description: Optional[str] = None,
        category: str = "custom",
        formula: Optional[str] = None,
        data_type: str = "float",
        is_builtin: bool = False,
        config: Optional[Dict[str, Any]] = None,
        created_by: Optional[str] = None
    ) -> Dict[str, Any]:
        """创建特征 / Create feature"""
        async with get_db_session() as session:
            feature = FeatureModel(
                id=uuid4(),
                name=name,
                display_name=display_name or name,
                description=description,
                category=category,
                formula=formula,
                data_type=data_type,
                is_builtin=is_builtin,
                is_enabled=True,
                config=config or {},
                created_by=created_by,
                created_at=datetime.now(timezone.utc),
                updated_at=datetime.now(timezone.utc),
            )
            session.add(feature)
            await session.commit()
            await session.refresh(feature)
            return self._to_dict(feature)
    
    async def get_all(
        self,
        category: Optional[str] = None,
        is_enabled: Optional[bool] = None
    ) -> List[Dict[str, Any]]:
        """获取所有特征 / Get all features"""
        async with get_db_session() as session:
            query = select(FeatureModel).where(FeatureModel.deleted_at.is_(None))
            
            if category:
                query = query.where(FeatureModel.category == category)
            if is_enabled is not None:
                query = query.where(FeatureModel.is_enabled == is_enabled)
            
            query = query.order_by(FeatureModel.category, FeatureModel.name)
            result = await session.execute(query)
            features = result.scalars().all()
            return [self._to_dict(f) for f in features]
    
    async def get_by_id(self, feature_id: str) -> Optional[Dict[str, Any]]:
        """根据ID获取特征 / Get feature by ID"""
        async with get_db_session() as session:
            result = await session.execute(
                select(FeatureModel).where(
                    FeatureModel.id == feature_id,
                    FeatureModel.deleted_at.is_(None)
                )
            )
            feature = result.scalar_one_or_none()
            return self._to_dict(feature) if feature else None
    
    async def update(self, feature_id: str, **kwargs) -> Optional[Dict[str, Any]]:
        """更新特征 / Update feature"""
        async with get_db_session() as session:
            result = await session.execute(
                select(FeatureModel).where(
                    FeatureModel.id == feature_id,
                    FeatureModel.deleted_at.is_(None)
                )
            )
            feature = result.scalar_one_or_none()
            if not feature:
                return None
            
            for key, value in kwargs.items():
                if hasattr(feature, key):
                    setattr(feature, key, value)
            feature.updated_at = datetime.now(timezone.utc)
            
            await session.commit()
            await session.refresh(feature)
            return self._to_dict(feature)
    
    async def delete(self, feature_id: str) -> bool:
        """软删除特征 / Soft delete feature"""
        async with get_db_session() as session:
            result = await session.execute(
                select(FeatureModel).where(
                    FeatureModel.id == feature_id,
                    FeatureModel.deleted_at.is_(None)
                )
            )
            feature = result.scalar_one_or_none()
            if not feature:
                return False
            
            feature.deleted_at = datetime.now(timezone.utc)
            await session.commit()
            return True
    
    def _to_dict(self, feature: FeatureModel) -> Dict[str, Any]:
        """转换为字典 / Convert to dict"""
        return {
            "id": str(feature.id),
            "name": feature.name,
            "display_name": feature.display_name,
            "description": feature.description,
            "category": feature.category,
            "formula": feature.formula,
            "data_type": feature.data_type,
            "is_builtin": feature.is_builtin,
            "is_enabled": feature.is_enabled,
            "config": feature.config,
            "created_at": feature.created_at.isoformat(),
            "updated_at": feature.updated_at.isoformat(),
        }


# 初始化内置特征 / Initialize builtin features
async def init_builtin_features():
    """
    初始化内置特征 / Initialize builtin features
    
    在系统启动时创建默认的技术指标特征
    Creates default technical indicator features on system startup
    """
    repo = FeatureRepository()
    
    builtin_features = [
        {
            "name": "ma_5",
            "display_name": "5-Day Moving Average",
            "description": "5日移动平均线 / 5-day moving average",
            "category": "technical",
            "formula": "SMA(close, 5)",
        },
        {
            "name": "ma_20",
            "display_name": "20-Day Moving Average",
            "description": "20日移动平均线 / 20-day moving average",
            "category": "technical",
            "formula": "SMA(close, 20)",
        },
        {
            "name": "rsi_14",
            "display_name": "14-Day RSI",
            "description": "14日相对强弱指标 / 14-day relative strength index",
            "category": "technical",
            "formula": "RSI(close, 14)",
        },
        {
            "name": "volume_ratio",
            "display_name": "Volume Ratio",
            "description": "成交量比率 / Volume ratio",
            "category": "volume",
            "formula": "volume / SMA(volume, 20)",
        },
        {
            "name": "price_momentum",
            "display_name": "Price Momentum",
            "description": "价格动量 / Price momentum",
            "category": "momentum",
            "formula": "close / close[-20] - 1",
        },
    ]
    
    for feat in builtin_features:
        existing = await repo.get_all()
        if not any(f["name"] == feat["name"] for f in existing):
            await repo.create(**feat, is_builtin=True)
