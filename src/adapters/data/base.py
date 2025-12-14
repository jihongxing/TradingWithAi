"""
数据源适配器基类 / Data Source Adapter Base Class

定义所有数据源适配器必须实现的接口
Defines the interface that all data source adapters must implement
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field


class AdapterConfig(BaseModel):
    """
    适配器配置基类 / Adapter Configuration Base Class
    
    所有适配器配置都应继承此类
    All adapter configurations should inherit from this class
    """
    model_config = ConfigDict(extra="allow")
    
    # 是否启用模拟模式 / Whether to enable mock mode
    mock_mode: bool = Field(default=False, description="启用模拟模式 / Enable mock mode")
    
    # 重试次数 / Number of retries
    max_retries: int = Field(default=3, ge=0, description="最大重试次数 / Maximum retry count")
    
    # 重试延迟(秒) / Retry delay in seconds
    retry_delay: float = Field(default=1.0, ge=0, description="重试延迟秒数 / Retry delay in seconds")
    
    # 请求超时(秒) / Request timeout in seconds
    timeout: float = Field(default=30.0, gt=0, description="请求超时秒数 / Request timeout in seconds")


class DataSourceAdapter(ABC):
    """
    数据源适配器抽象基类 / Data Source Adapter Abstract Base Class
    
    所有数据源适配器必须继承此类并实现所有抽象方法
    All data source adapters must inherit from this class and implement all abstract methods
    
    使用示例 / Usage Example:
        class MyAdapter(DataSourceAdapter):
            async def fetch_market_data(self, symbol, start_date, end_date, interval):
                # 实现数据获取逻辑 / Implement data fetching logic
                pass
    """
    
    # 适配器名称 / Adapter name
    name: str = "base"
    
    # 适配器描述 / Adapter description
    description: str = "Base data source adapter"
    
    def __init__(self, config: Optional[AdapterConfig] = None):
        """
        初始化适配器 / Initialize adapter
        
        Args:
            config: 适配器配置 / Adapter configuration
        """
        self.config = config or AdapterConfig()
        self._initialized = False
    
    async def initialize(self) -> None:
        """
        初始化适配器资源 / Initialize adapter resources
        
        子类可以重写此方法来初始化连接池等资源
        Subclasses can override this method to initialize connection pools, etc.
        """
        self._initialized = True
    
    async def cleanup(self) -> None:
        """
        清理适配器资源 / Cleanup adapter resources
        
        子类可以重写此方法来清理连接池等资源
        Subclasses can override this method to cleanup connection pools, etc.
        """
        self._initialized = False
    
    @abstractmethod
    async def fetch_market_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = "1d"
    ) -> pd.DataFrame:
        """
        获取市场数据 / Fetch market data
        
        Args:
            symbol: 标的代码 / Symbol code (e.g., "AAPL", "000001.SZ")
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            interval: 数据间隔 / Data interval (e.g., "1d", "1h", "5m")
        
        Returns:
            pd.DataFrame: 包含OHLCV数据的DataFrame / DataFrame containing OHLCV data
                必须包含列 / Must contain columns:
                - timestamp: 时间戳 / Timestamp
                - open: 开盘价 / Open price
                - high: 最高价 / High price
                - low: 最低价 / Low price
                - close: 收盘价 / Close price
                - volume: 成交量 / Volume
        
        Raises:
            DataFetchError: 数据获取失败 / Data fetch failed
            ConnectionError: 连接失败 / Connection failed
        """
        pass
    
    @abstractmethod
    async def fetch_symbols(
        self,
        market: Optional[str] = None,
        asset_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取可用标的列表 / Fetch available symbols list
        
        Args:
            market: 市场代码 / Market code (e.g., "US", "CN")
            asset_type: 资产类型 / Asset type (e.g., "stock", "etf", "future")
        
        Returns:
            List[Dict]: 标的信息列表 / List of symbol information
                每个字典包含 / Each dict contains:
                - symbol: 标的代码 / Symbol code
                - name: 标的名称 / Symbol name
                - market: 市场 / Market
                - asset_type: 资产类型 / Asset type
        
        Raises:
            DataFetchError: 数据获取失败 / Data fetch failed
        """
        pass
    
    @abstractmethod
    async def test_connection(self) -> bool:
        """
        测试数据源连接 / Test data source connection
        
        Returns:
            bool: 连接是否成功 / Whether connection is successful
        """
        pass
    
    def normalize_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        标准化DataFrame列名 / Normalize DataFrame column names
        
        将各数据源的列名统一为标准格式
        Unify column names from various data sources to standard format
        
        Args:
            df: 原始DataFrame / Original DataFrame
        
        Returns:
            pd.DataFrame: 标准化后的DataFrame / Normalized DataFrame
        """
        # 标准列名映射 / Standard column name mapping
        column_mapping = {
            # 时间相关 / Time related
            "date": "timestamp",
            "datetime": "timestamp",
            "time": "timestamp",
            "Date": "timestamp",
            "Datetime": "timestamp",
            
            # 价格相关 / Price related
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Adj Close": "adj_close",
            "adj_close": "adj_close",
            
            # 成交量相关 / Volume related
            "Volume": "volume",
            "vol": "volume",
            "Vol": "volume",
            
            # 其他 / Others
            "Symbol": "symbol",
            "Ticker": "symbol",
            "ticker": "symbol",
        }
        
        # 重命名列 / Rename columns
        df = df.rename(columns=column_mapping)
        
        return df
    
    def validate_data(self, df: pd.DataFrame) -> bool:
        """
        验证数据完整性 / Validate data integrity
        
        检查DataFrame是否包含所有必需的列和有效数据
        Check if DataFrame contains all required columns and valid data
        
        Args:
            df: 待验证的DataFrame / DataFrame to validate
        
        Returns:
            bool: 数据是否有效 / Whether data is valid
        
        Raises:
            ValueError: 数据验证失败 / Data validation failed
        """
        # 必需的列 / Required columns
        required_columns = ["timestamp", "open", "high", "low", "close", "volume"]
        
        # 检查必需列是否存在 / Check if required columns exist
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(
                f"缺少必需列 / Missing required columns: {missing_columns}"
            )
        
        # 检查是否有数据 / Check if there is data
        if df.empty:
            raise ValueError("DataFrame为空 / DataFrame is empty")
        
        # 检查价格数据是否为正数 / Check if price data is positive
        price_columns = ["open", "high", "low", "close"]
        for col in price_columns:
            if (df[col] < 0).any():
                raise ValueError(
                    f"列 {col} 包含负值 / Column {col} contains negative values"
                )
        
        # 检查成交量是否为非负数 / Check if volume is non-negative
        if (df["volume"] < 0).any():
            raise ValueError("成交量包含负值 / Volume contains negative values")
        
        # 检查OHLC关系 / Check OHLC relationship
        # high >= low
        if (df["high"] < df["low"]).any():
            raise ValueError(
                "最高价小于最低价 / High price is less than low price"
            )
        
        # high >= open and high >= close
        if (df["high"] < df["open"]).any() or (df["high"] < df["close"]).any():
            raise ValueError(
                "最高价小于开盘价或收盘价 / High price is less than open or close"
            )
        
        # low <= open and low <= close
        if (df["low"] > df["open"]).any() or (df["low"] > df["close"]).any():
            raise ValueError(
                "最低价大于开盘价或收盘价 / Low price is greater than open or close"
            )
        
        return True
    
    async def __aenter__(self):
        """异步上下文管理器入口 / Async context manager entry"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口 / Async context manager exit"""
        await self.cleanup()
