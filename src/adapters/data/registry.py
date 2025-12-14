"""
适配器注册表 / Adapter Registry

提供适配器的注册、发现和实例化功能
Provides adapter registration, discovery, and instantiation functionality
"""

from typing import Any, Callable, Dict, Optional, Type

from src.adapters.data.base import AdapterConfig, DataSourceAdapter


class AdapterRegistry:
    """
    适配器注册表单例 / Adapter Registry Singleton
    
    管理所有数据源适配器的注册和获取
    Manages registration and retrieval of all data source adapters
    
    使用示例 / Usage Example:
        # 注册适配器 / Register adapter
        @register_adapter("qlib")
        class QlibAdapter(DataSourceAdapter):
            pass
        
        # 获取适配器 / Get adapter
        registry = AdapterRegistry()
        adapter = registry.get("qlib")
    """
    
    _instance: Optional["AdapterRegistry"] = None
    _adapters: Dict[str, Type[DataSourceAdapter]] = {}
    
    def __new__(cls) -> "AdapterRegistry":
        """
        单例模式实现 / Singleton pattern implementation
        
        确保全局只有一个注册表实例
        Ensures there is only one registry instance globally
        """
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    @classmethod
    def register(
        cls,
        name: str,
        adapter_class: Type[DataSourceAdapter]
    ) -> None:
        """
        注册适配器类 / Register adapter class
        
        Args:
            name: 适配器名称 / Adapter name
            adapter_class: 适配器类 / Adapter class
        
        Raises:
            ValueError: 适配器名称已存在 / Adapter name already exists
        """
        if name in cls._adapters:
            # 允许重复注册同一个类（用于测试） / Allow re-registering same class (for testing)
            if cls._adapters[name] != adapter_class:
                raise ValueError(
                    f"适配器 '{name}' 已注册 / Adapter '{name}' is already registered"
                )
        cls._adapters[name] = adapter_class
    
    @classmethod
    def get(
        cls,
        name: str,
        config: Optional[AdapterConfig] = None
    ) -> DataSourceAdapter:
        """
        获取适配器实例 / Get adapter instance
        
        Args:
            name: 适配器名称 / Adapter name
            config: 适配器配置 / Adapter configuration
        
        Returns:
            DataSourceAdapter: 适配器实例 / Adapter instance
        
        Raises:
            KeyError: 适配器未注册 / Adapter not registered
        """
        if name not in cls._adapters:
            available = list(cls._adapters.keys())
            raise KeyError(
                f"适配器 '{name}' 未注册 / Adapter '{name}' is not registered. "
                f"可用适配器 / Available adapters: {available}"
            )
        
        adapter_class = cls._adapters[name]
        return adapter_class(config=config)
    
    @classmethod
    def list_adapters(cls) -> Dict[str, str]:
        """
        列出所有已注册的适配器 / List all registered adapters
        
        Returns:
            Dict[str, str]: 适配器名称到描述的映射 / Mapping of adapter name to description
        """
        return {
            name: adapter_class.description
            for name, adapter_class in cls._adapters.items()
        }
    
    @classmethod
    def is_registered(cls, name: str) -> bool:
        """
        检查适配器是否已注册 / Check if adapter is registered
        
        Args:
            name: 适配器名称 / Adapter name
        
        Returns:
            bool: 是否已注册 / Whether registered
        """
        return name in cls._adapters
    
    @classmethod
    def has_adapter(cls, name: str) -> bool:
        """
        检查适配器是否已注册 (is_registered的别名) / Check if adapter is registered (alias for is_registered)
        
        Args:
            name: 适配器名称 / Adapter name
        
        Returns:
            bool: 是否已注册 / Whether registered
        """
        return cls.is_registered(name)
    
    @classmethod
    def unregister(cls, name: str) -> bool:
        """
        注销适配器 / Unregister adapter
        
        Args:
            name: 适配器名称 / Adapter name
        
        Returns:
            bool: 是否成功注销 / Whether unregistration was successful
        """
        if name in cls._adapters:
            del cls._adapters[name]
            return True
        return False
    
    @classmethod
    def clear(cls) -> None:
        """
        清空所有注册的适配器 / Clear all registered adapters
        
        主要用于测试 / Mainly used for testing
        """
        cls._adapters.clear()


def register_adapter(name: str) -> Callable[[Type[DataSourceAdapter]], Type[DataSourceAdapter]]:
    """
    适配器注册装饰器 / Adapter registration decorator
    
    使用此装饰器可以方便地注册适配器类
    Use this decorator to conveniently register adapter classes
    
    Args:
        name: 适配器名称 / Adapter name
    
    Returns:
        装饰器函数 / Decorator function
    
    使用示例 / Usage Example:
        @register_adapter("my_adapter")
        class MyAdapter(DataSourceAdapter):
            name = "my_adapter"
            description = "My custom adapter"
            
            async def fetch_market_data(self, ...):
                pass
    """
    def decorator(cls: Type[DataSourceAdapter]) -> Type[DataSourceAdapter]:
        AdapterRegistry.register(name, cls)
        return cls
    return decorator
