"""
Qlib数据源适配器 / Qlib Data Source Adapter

封装Qlib库的数据获取功能
Wraps Qlib library's data fetching functionality
"""

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from pydantic import Field

from src.adapters.data.base import AdapterConfig, DataSourceAdapter
from src.adapters.data.registry import register_adapter


class QlibAdapterConfig(AdapterConfig):
    """
    Qlib适配器配置 / Qlib Adapter Configuration
    """
    # Qlib数据目录 / Qlib data directory
    data_dir: str = Field(
        default="~/.qlib/qlib_data/cn_data",
        description="Qlib数据目录 / Qlib data directory"
    )
    
    # 区域设置 / Region setting
    region: str = Field(
        default="cn",
        description="区域设置 / Region setting (cn/us)"
    )
    
    # 是否自动初始化Qlib / Whether to auto-initialize Qlib
    auto_init: bool = Field(
        default=True,
        description="是否自动初始化Qlib / Whether to auto-initialize Qlib"
    )


@register_adapter("qlib")
class QlibDataAdapter(DataSourceAdapter):
    """
    Qlib数据源适配器 / Qlib Data Source Adapter
    
    通过Qlib库获取A股市场数据
    Fetches A-share market data through Qlib library
    
    使用示例 / Usage Example:
        config = QlibAdapterConfig(mock_mode=True)
        adapter = QlibDataAdapter(config=config)
        
        async with adapter:
            df = await adapter.fetch_market_data(
                symbol="000001.SZ",
                start_date=datetime(2023, 1, 1),
                end_date=datetime(2023, 12, 31)
            )
    """
    
    name = "qlib"
    description = "Qlib数据源适配器，支持A股市场数据 / Qlib adapter for A-share market data"
    
    def __init__(self, config: Optional[QlibAdapterConfig] = None):
        """
        初始化Qlib适配器 / Initialize Qlib adapter
        
        Args:
            config: 适配器配置 / Adapter configuration
        """
        super().__init__(config or QlibAdapterConfig())
        self._qlib_initialized = False
    
    async def initialize(self) -> None:
        """
        初始化Qlib / Initialize Qlib
        
        如果不是模拟模式，则初始化Qlib库
        If not in mock mode, initialize Qlib library
        """
        await super().initialize()
        
        if not self.config.mock_mode and self.config.auto_init:
            await self._init_qlib()
    
    async def _init_qlib(self) -> None:
        """
        初始化Qlib库 / Initialize Qlib library
        """
        if self._qlib_initialized:
            return
        
        try:
            # 在线程池中运行Qlib初始化（阻塞操作）
            # Run Qlib initialization in thread pool (blocking operation)
            def _init():
                import qlib
                from qlib.config import REG_CN, REG_US
                
                region = REG_CN if self.config.region == "cn" else REG_US
                qlib.init(provider_uri=self.config.data_dir, region=region)
            
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, _init)
            self._qlib_initialized = True
            
        except ImportError:
            raise ImportError(
                "Qlib未安装，请运行: pip install qlib / "
                "Qlib is not installed, please run: pip install qlib"
            )
        except Exception as e:
            raise ConnectionError(
                f"Qlib初始化失败 / Qlib initialization failed: {e}"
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
            symbol: 标的代码 / Symbol code (e.g., "000001.SZ")
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            interval: 数据间隔 / Data interval (仅支持"1d" / only "1d" supported)
        
        Returns:
            pd.DataFrame: OHLCV数据 / OHLCV data
        """
        if self.config.mock_mode:
            return self._generate_mock_data(symbol, start_date, end_date)
        
        # 重试逻辑 / Retry logic
        last_error = None
        for attempt in range(self.config.max_retries + 1):
            try:
                return await self._fetch_from_qlib(symbol, start_date, end_date)
            except Exception as e:
                last_error = e
                if attempt < self.config.max_retries:
                    await asyncio.sleep(self.config.retry_delay)
        
        raise ConnectionError(
            f"获取数据失败，已重试{self.config.max_retries}次 / "
            f"Failed to fetch data after {self.config.max_retries} retries: {last_error}"
        )
    
    def _normalize_symbol(self, symbol: str) -> str:
        """
        标准化标的代码为 Qlib 格式 / Normalize symbol to Qlib format
        
        Qlib 中国市场使用格式: SH600000, SZ000001
        Qlib China market format: SH600000, SZ000001
        
        Args:
            symbol: 原始标的代码 / Original symbol code
            
        Returns:
            str: Qlib 格式的标的代码 / Qlib format symbol
        """
        # 如果已经是 Qlib 格式，直接返回 / If already Qlib format, return directly
        if symbol.startswith(("SH", "SZ", "sh", "sz")):
            return symbol.upper()
        
        # 移除可能的后缀 / Remove possible suffix
        clean_symbol = symbol.replace(".SH", "").replace(".SZ", "").replace(".sh", "").replace(".sz", "")
        
        # 根据代码判断市场 / Determine market by code
        # 6开头是上海，0/3开头是深圳 / 6 prefix is Shanghai, 0/3 prefix is Shenzhen
        if clean_symbol.startswith("6"):
            return f"SH{clean_symbol}"
        elif clean_symbol.startswith(("0", "3")):
            return f"SZ{clean_symbol}"
        else:
            # 默认返回原始代码 / Default return original code
            return symbol
    
    async def _fetch_from_qlib(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime
    ) -> pd.DataFrame:
        """
        从Qlib获取数据 / Fetch data from Qlib
        """
        # 标准化标的代码 / Normalize symbol
        qlib_symbol = self._normalize_symbol(symbol)
        
        def _fetch():
            from qlib.data import D
            
            # Qlib使用的字段 / Fields used by Qlib
            fields = ["$open", "$high", "$low", "$close", "$volume"]
            
            df = D.features(
                instruments=[qlib_symbol],
                fields=fields,
                start_time=start_date.strftime("%Y-%m-%d"),
                end_time=end_date.strftime("%Y-%m-%d"),
            )
            
            return df
        
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(None, _fetch)
        
        # 标准化列名 / Normalize column names
        df = df.reset_index()
        df.columns = ["symbol", "timestamp", "open", "high", "low", "close", "volume"]
        
        # 只保留指定标的 / Keep only specified symbol
        df = df[df["symbol"] == qlib_symbol].drop(columns=["symbol"])
        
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
        
        base_price = 100.0
        returns = np.random.randn(n) * 0.02  # 2%日波动 / 2% daily volatility
        prices = base_price * np.exp(np.cumsum(returns))
        
        # 生成OHLC / Generate OHLC
        daily_range = np.abs(np.random.randn(n)) * 0.01 + 0.005
        
        opens = prices * (1 + np.random.randn(n) * 0.005)
        closes = prices
        highs = np.maximum(opens, closes) * (1 + daily_range)
        lows = np.minimum(opens, closes) * (1 - daily_range)
        volumes = np.random.randint(1000000, 10000000, n)
        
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
            market: 市场代码 / Market code (e.g., "SZ", "SH")
            asset_type: 资产类型 / Asset type
        
        Returns:
            List[Dict]: 标的信息列表 / List of symbol information
        """
        if self.config.mock_mode:
            return self._get_mock_symbols(market, asset_type)
        
        def _fetch():
            from qlib.data import D
            
            instruments = D.instruments(market="all")
            return list(instruments)
        
        loop = asyncio.get_event_loop()
        symbols = await loop.run_in_executor(None, _fetch)
        
        result = []
        for symbol in symbols:
            # 解析市场 / Parse market
            sym_market = symbol.split(".")[-1] if "." in symbol else "unknown"
            
            if market and sym_market != market:
                continue
            
            result.append({
                "symbol": symbol,
                "name": symbol,  # Qlib不提供名称 / Qlib doesn't provide name
                "market": sym_market,
                "asset_type": asset_type or "stock",
            })
        
        return result
    
    def _get_mock_symbols(
        self,
        market: Optional[str] = None,
        asset_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取模拟标的列表 / Get mock symbols list
        """
        mock_symbols = [
            {"symbol": "000001.SZ", "name": "平安银行", "market": "SZ", "asset_type": "stock"},
            {"symbol": "000002.SZ", "name": "万科A", "market": "SZ", "asset_type": "stock"},
            {"symbol": "600000.SH", "name": "浦发银行", "market": "SH", "asset_type": "stock"},
            {"symbol": "600519.SH", "name": "贵州茅台", "market": "SH", "asset_type": "stock"},
            {"symbol": "510050.SH", "name": "50ETF", "market": "SH", "asset_type": "etf"},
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
            await self._init_qlib()
            return True
        except Exception:
            return False
