"""
数据源配置服务 / Data Source Configuration Service
"""
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from uuid import UUID
from src.services.data_service.models import DataSourceConfig, DataSourceType
from src.services.data_service.exceptions import DataSourceConnectionError, DataValidationError

logger = logging.getLogger(__name__)


class DataSourceConfigService:
    def __init__(self):
        self._sources: Dict[UUID, DataSourceConfig] = {}

    async def add_source(self, config: DataSourceConfig, test_connection: bool = True) -> DataSourceConfig:
        await self._validate_config(config)
        if test_connection:
            await self._test_source_connection(config)
        config.created_at = datetime.utcnow()
        config.updated_at = datetime.utcnow()
        self._sources[config.id] = config
        return config

    async def update_source(self, source_id: UUID, updates: Dict[str, Any]) -> Optional[DataSourceConfig]:
        if source_id not in self._sources:
            return None
        config = self._sources[source_id]
        for key, value in updates.items():
            if hasattr(config, key):
                setattr(config, key, value)
        config.updated_at = datetime.utcnow()
        return config

    async def enable_source(self, source_id: UUID) -> bool:
        if source_id not in self._sources:
            return False
        self._sources[source_id].enabled = True
        self._sources[source_id].updated_at = datetime.utcnow()
        return True

    async def disable_source(self, source_id: UUID) -> bool:
        if source_id not in self._sources:
            return False
        self._sources[source_id].enabled = False
        self._sources[source_id].updated_at = datetime.utcnow()
        return True

    async def delete_source(self, source_id: UUID) -> bool:
        if source_id not in self._sources:
            return False
        del self._sources[source_id]
        return True

    async def get_source(self, source_id: UUID) -> Optional[DataSourceConfig]:
        return self._sources.get(source_id)

    async def list_sources(self, enabled_only: bool = False) -> List[DataSourceConfig]:
        sources = list(self._sources.values())
        if enabled_only:
            sources = [s for s in sources if s.enabled]
        sources.sort(key=lambda s: s.priority)
        return sources

    async def get_source_by_type(self, source_type: DataSourceType) -> Optional[DataSourceConfig]:
        for source in self._sources.values():
            if source.source_type == source_type and source.enabled:
                return source
        return None

    async def _validate_config(self, config: DataSourceConfig) -> None:
        for existing in self._sources.values():
            if existing.name == config.name and existing.id != config.id:
                raise DataValidationError(f"Data source with name '{config.name}' already exists", field="name", value=config.name)
        from src.adapters.data import adapter_registry
        if not adapter_registry.has_adapter(config.source_type.value):
            raise DataValidationError(f"No adapter found for source type: {config.source_type}", field="source_type", value=config.source_type.value)

    async def _test_source_connection(self, config: DataSourceConfig) -> None:
        try:
            from src.adapters.data import adapter_registry
            adapter = adapter_registry.get_adapter(config.source_type.value, config=config.connection_params)
            await adapter.test_connection()
        except Exception as e:
            raise DataSourceConnectionError(f"Connection test failed for {config.name}: {str(e)}",
                                            source_type=config.source_type.value, source_name=config.name)
