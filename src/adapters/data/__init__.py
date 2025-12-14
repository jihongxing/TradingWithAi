"""
数据源适配器 / Data Source Adapters

提供统一的数据源访问接口
Provides unified data source access interface

注意：部分适配器需要额外依赖，使用延迟导入
Note: Some adapters require additional dependencies, using lazy imports
"""

from src.adapters.data.base import AdapterConfig, DataSourceAdapter
from src.adapters.data.registry import AdapterRegistry, register_adapter
from src.adapters.data.openbb_adapter import OpenBBAdapterConfig, OpenBBDataAdapter
from src.adapters.data.qlib_adapter import QlibAdapterConfig, QlibDataAdapter
from src.adapters.data.yfinance_adapter import YFinanceAdapterConfig, YFinanceDataAdapter
from src.adapters.data.akshare_adapter import AKShareAdapterConfig, AKShareDataAdapter
from src.adapters.data.tushare_adapter import TuShareAdapterConfig, TuShareDataAdapter
from src.adapters.data.csv_adapter import CSVAdapterConfig, CSVDataAdapter


def __getattr__(name: str):
    """
    延迟导入适配器 / Lazy import adapters
    """
    # DuckDB适配器 / DuckDB adapter
    if name in ("DuckDBDataAdapter", "DuckDBAdapterConfig", "DuckDBQueryBuilder"):
        from src.adapters.data.duckdb_adapter import DuckDBDataAdapter, DuckDBAdapterConfig, DuckDBQueryBuilder
        return {
            "DuckDBDataAdapter": DuckDBDataAdapter,
            "DuckDBAdapterConfig": DuckDBAdapterConfig,
            "DuckDBQueryBuilder": DuckDBQueryBuilder,
        }[name]
    
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


class _AdapterRegistryProxy:
    """
    适配器注册表代理 / Adapter Registry Proxy
    
    提供简化的适配器访问接口
    Provides simplified adapter access interface
    """
    
    def get_adapter(self, name: str, config: dict = None) -> DataSourceAdapter:
        """
        获取适配器实例 / Get adapter instance
        
        Args:
            name: 适配器名称 / Adapter name
            config: 配置字典 / Configuration dictionary
        
        Returns:
            DataSourceAdapter: 适配器实例 / Adapter instance
        """
        adapter_config = None
        if config:
            adapter_config = AdapterConfig(**config)
        return AdapterRegistry.get(name, config=adapter_config)
    
    def has_adapter(self, name: str) -> bool:
        """
        检查适配器是否存在 / Check if adapter exists
        
        Args:
            name: 适配器名称 / Adapter name
        
        Returns:
            bool: 是否存在 / Whether exists
        """
        return AdapterRegistry.has_adapter(name)
    
    def list_adapters(self) -> dict:
        """
        列出所有适配器 / List all adapters
        
        Returns:
            dict: 适配器名称到描述的映射 / Mapping of adapter name to description
        """
        return AdapterRegistry.list_adapters()


# 全局适配器注册表代理实例 / Global adapter registry proxy instance
adapter_registry = _AdapterRegistryProxy()


__all__ = [
    # 基类 / Base classes
    "DataSourceAdapter",
    "AdapterConfig",
    
    # 注册表 / Registry
    "AdapterRegistry",
    "register_adapter",
    "adapter_registry",
    
    # OpenBB适配器 / OpenBB adapter
    "OpenBBDataAdapter",
    "OpenBBAdapterConfig",
    
    # Qlib适配器 / Qlib adapter
    "QlibDataAdapter",
    "QlibAdapterConfig",
    
    # Yahoo Finance适配器 / Yahoo Finance adapter
    "YFinanceDataAdapter",
    "YFinanceAdapterConfig",
    
    # AKShare适配器 / AKShare adapter
    "AKShareDataAdapter",
    "AKShareAdapterConfig",
    
    # TuShare适配器 / TuShare adapter
    "TuShareDataAdapter",
    "TuShareAdapterConfig",
    
    # CSV适配器 / CSV adapter
    "CSVDataAdapter",
    "CSVAdapterConfig",
    
    # DuckDB适配器 / DuckDB adapter
    "DuckDBDataAdapter",
    "DuckDBAdapterConfig",
    "DuckDBQueryBuilder",
]
