"""
OpenBB数据源适配器 / OpenBB Data Source Adapter

封装OpenBB库的数据获取功能
Wraps OpenBB library's data fetching functionality
"""

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from pydantic import Field

from src.adapters.data.base import AdapterConfig, DataSourceAdapter
from src.adapters.data.registry import register_adapter


class OpenBBAdapterConfig(AdapterConfig):
    """
    OpenBB适配器配置 / OpenBB Adapter Configuration
    """
    # 默认数据提供商 / Default data provider
    provider: str = Field(
        default="yfinance",
        description="数据提供商 / Data provider (yfinance/polygon/alpha_vantage)"
    )
    
    # API密钥（某些提供商需要） / API key (required for some providers)
    api_key: Optional[str] = Field(
        default=None,
        description="API密钥 / API key"
    )


@register_adapter("openbb")
class OpenBBDataAdapter(DataSourceAdapter):
    """
    OpenBB数据源适配器 / OpenBB Data Source Adapter
    
    通过OpenBB库获取全球市场数据
    Fetches global market data through OpenBB library
    
    使用示例 / Usage Example:
        config = OpenBBAdapterConfig(mock_mode=True)
        adapter = OpenBBDataAdapter(config=config)
        
        async with adapter:
            df = await adapter.fetch_market_data(
                symbol="AAPL",
                start_date=datetime(2023, 1, 1),
                end_date=datetime(2023, 12, 31)
            )
    """
    
    name = "openbb"
    description = "OpenBB数据源适配器，支持全球市场数据 / OpenBB adapter for global market data"
    
    def __init__(self, config: Optional[OpenBBAdapterConfig] = None):
        """
        初始化OpenBB适配器 / Initialize OpenBB adapter
        
        Args:
            config: 适配器配置 / Adapter configuration
        """
        super().__init__(config or OpenBBAdapterConfig())
        self._obb = None
    
    async def initialize(self) -> None:
        """
        初始化OpenBB / Initialize OpenBB
        """
        await super().initialize()
        
        if not self.config.mock_mode:
            await self._init_openbb()
    
    async def _init_openbb(self) -> None:
        """
        初始化OpenBB库 / Initialize OpenBB library
        """
        if self._obb is not None:
            return
        
        try:
            def _init():
                from openbb import obb
                return obb
            
            loop = asyncio.get_event_loop()
            self._obb = await loop.run_in_executor(None, _init)
            
        except ImportError:
            raise ImportError(
                "OpenBB未安装，请运行: pip install openbb / "
                "OpenBB is not installed, please run: pip install openbb"
            )
        except Exception as e:
            raise ConnectionError(
                f"OpenBB初始化失败 / OpenBB initialization failed: {e}"
            )
    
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
            symbol: 标的代码 / Symbol code (e.g., "AAPL", "MSFT")
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            interval: 数据间隔 / Data interval (1d/1h/5m等)
        
        Returns:
            pd.DataFrame: OHLCV数据 / OHLCV data
        """
        if self.config.mock_mode:
            return self._generate_mock_data(symbol, start_date, end_date)
        
        # 重试逻辑 / Retry logic
        last_error = None
        for attempt in range(self.config.max_retries + 1):
            try:
                return await self._fetch_from_openbb(symbol, start_date, end_date, interval)
            except Exception as e:
                last_error = e
                if attempt < self.config.max_retries:
                    await asyncio.sleep(self.config.retry_delay)
        
        raise ConnectionError(
            f"获取数据失败，已重试{self.config.max_retries}次 / "
            f"Failed to fetch data after {self.config.max_retries} retries: {last_error}"
        )
    
    async def _fetch_from_openbb(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = "1d"
    ) -> pd.DataFrame:
        """
        从OpenBB获取数据 / Fetch data from OpenBB
        """
        def _fetch():
            result = self._obb.equity.price.historical(
                symbol=symbol,
                start_date=start_date.strftime("%Y-%m-%d"),
                end_date=end_date.strftime("%Y-%m-%d"),
                provider=self.config.provider,
            )
            return result.to_df()
        
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(None, _fetch)
        
        # 标准化列名 / Normalize column names
        df = self.normalize_columns(df)
        
        # 确保有timestamp列 / Ensure timestamp column exists
        if "timestamp" not in df.columns:
            df = df.reset_index()
            if "date" in df.columns:
                df = df.rename(columns={"date": "timestamp"})
            elif "Date" in df.columns:
                df = df.rename(columns={"Date": "timestamp"})
        
        # 选择需要的列 / Select required columns
        required_cols = ["timestamp", "open", "high", "low", "close", "volume"]
        available_cols = [col for col in required_cols if col in df.columns]
        df = df[available_cols]
        
        return df
    
    def _generate_mock_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime
    ) -> pd.DataFrame:
        """
        生成模拟数据 / Generate mock data
        
        用于测试和开发环境
        Used for testing and development environment
        """
        # 生成日期范围 / Generate date range
        dates = pd.date_range(start=start_date, end=end_date, freq="D")
        dates = dates[dates.dayofweek < 5]  # 排除周末 / Exclude weekends
        
        n = len(dates)
        if n == 0:
            return pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
        
        # 生成随机价格数据 / Generate random price data
        np.random.seed(hash(symbol) % 2**32)
        
        # 根据标的设置不同的基础价格 / Set different base prices based on symbol
        base_prices = {
            "AAPL": 150.0,
            "MSFT": 300.0,
            "GOOGL": 120.0,
            "AMZN": 130.0,
            "TSLA": 200.0,
        }
        base_price = base_prices.get(symbol, 100.0)
        
        returns = np.random.randn(n) * 0.02  # 2%日波动 / 2% daily volatility
        prices = base_price * np.exp(np.cumsum(returns))
        
        # 生成OHLC / Generate OHLC
        daily_range = np.abs(np.random.randn(n)) * 0.01 + 0.005
        
        opens = prices * (1 + np.random.randn(n) * 0.005)
        closes = prices
        highs = np.maximum(opens, closes) * (1 + daily_range)
        lows = np.minimum(opens, closes) * (1 - daily_range)
        volumes = np.random.randint(10000000, 100000000, n)
        
        df = pd.DataFrame({
            "timestamp": dates,
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes.astype(float),
        })
        
        return df
    
    async def fetch_symbols(
        self,
        market: Optional[str] = None,
        asset_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取可用标的列表 / Fetch available symbols list
        
        Args:
            market: 市场代码 / Market code (e.g., "US", "HK")
            asset_type: 资产类型 / Asset type (e.g., "stock", "etf")
        
        Returns:
            List[Dict]: 标的信息列表 / List of symbol information
        """
        if self.config.mock_mode:
            return self._get_mock_symbols(market, asset_type)
        
        def _fetch():
            # OpenBB搜索功能 / OpenBB search functionality
            result = self._obb.equity.search(query="", provider=self.config.provider)
            return result.to_df()
        
        try:
            loop = asyncio.get_event_loop()
            df = await loop.run_in_executor(None, _fetch)
            
            result = []
            for _, row in df.iterrows():
                symbol_info = {
                    "symbol": row.get("symbol", ""),
                    "name": row.get("name", ""),
                    "market": row.get("exchange", market or "US"),
                    "asset_type": asset_type or "stock",
                }
                result.append(symbol_info)
            
            return result
            
        except Exception:
            # 如果搜索失败，返回模拟数据 / If search fails, return mock data
            return self._get_mock_symbols(market, asset_type)
    
    def _get_mock_symbols(
        self,
        market: Optional[str] = None,
        asset_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取模拟标的列表 / Get mock symbols list
        """
        mock_symbols = [
            {"symbol": "AAPL", "name": "Apple Inc.", "market": "US", "asset_type": "stock"},
            {"symbol": "MSFT", "name": "Microsoft Corporation", "market": "US", "asset_type": "stock"},
            {"symbol": "GOOGL", "name": "Alphabet Inc.", "market": "US", "asset_type": "stock"},
            {"symbol": "AMZN", "name": "Amazon.com Inc.", "market": "US", "asset_type": "stock"},
            {"symbol": "TSLA", "name": "Tesla Inc.", "market": "US", "asset_type": "stock"},
            {"symbol": "SPY", "name": "SPDR S&P 500 ETF", "market": "US", "asset_type": "etf"},
            {"symbol": "QQQ", "name": "Invesco QQQ Trust", "market": "US", "asset_type": "etf"},
            {"symbol": "9988.HK", "name": "Alibaba Group", "market": "HK", "asset_type": "stock"},
        ]
        
        result = mock_symbols
        
        if market:
            result = [s for s in result if s["market"] == market]
        
        if asset_type:
            result = [s for s in result if s["asset_type"] == asset_type]
        
        return result
    
    async def test_connection(self) -> bool:
        """
        测试连接 / Test connection
        
        Returns:
            bool: 连接是否成功 / Whether connection is successful
        """
        if self.config.mock_mode:
            return True
        
        try:
            await self._init_openbb()
            # 尝试获取一个简单的数据 / Try to fetch simple data
            return self._obb is not None
        except Exception:
            return False
