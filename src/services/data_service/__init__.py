"""
数据服务模块 / Data Service Module

提供数据获取、清洗、版本管理等功能
Provides data fetching, cleaning, versioning capabilities
"""
from .models import MarketDataRecord, DataSourceConfig, DataVersion, PipelineStatus
from .exceptions import (
    DataPipelineError,
    DataSourceConnectionError,
    DataValidationError,
    DataQualityError,
)


def __getattr__(name):
    """延迟导入服务类以避免循环导入 / Lazy import to avoid circular imports"""
    if name == "DataCleaningService":
        from .cleaning import DataCleaningService
        return DataCleaningService
    elif name == "DataVersionService":
        from .versioning import DataVersionService
        return DataVersionService
    elif name == "DataPipelineService":
        from .service import DataPipelineService
        return DataPipelineService
    elif name == "DataSourceConfigService":
        from .config_service import DataSourceConfigService
        return DataSourceConfigService
    elif name == "SymbolRegistryService":
        from .symbol_registry import SymbolRegistryService
        return SymbolRegistryService
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    "MarketDataRecord",
    "DataSourceConfig",
    "DataVersion",
    "PipelineStatus",
    "DataPipelineError",
    "DataSourceConnectionError",
    "DataValidationError",
    "DataQualityError",
    "DataCleaningService",
    "DataVersionService",
    "DataPipelineService",
    "DataSourceConfigService",
    "SymbolRegistryService",
]
