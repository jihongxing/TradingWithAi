"""
AKShare数据源适配器 / AKShare Data Source Adapter

封装AKShare库的数据获取功能，支持A股、港股、美股等市场
Wraps AKShare library's data fetching functionality, supports A-share, HK, US markets

使用方法 / Usage:
    adapter = AKShareDataAdapter()
    await adapter.initialize()
    df = await adapter.fetch_market_data("000001", start_date, end_date)
"""
import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd
from pydantic import Field

from src.adapters.data.base import AdapterConfig, DataSourceAdapter
from src.adapters.data.registry import register_adapter


class AKShareAdapterConfig(AdapterConfig):
    """
    AKShare适配器配置 / AKShare Adapter Configuration
    """
    # 市场类型 / Market type
    market: str = Field(
        default="cn",
        description="市场类型 / Market type (cn/hk/us)"
    )
    
    # 复权类型 / Adjust type
    adjust: str = Field(
        default="qfq",
        description="复权类型 / Adjust type (qfq前复权/hfq后复权/空不复权)"
    )


@register_adapter("akshare")
class AKShareDataAdapter(DataSourceAdapter):
    """
    AKShare数据源适配器 / AKShare Data Source Adapter
    
    通过AKShare库获取A股市场数据（免费、国内可用）
    Fetches A-share market data through AKShare library (free, available in China)
    
    使用示例 / Usage Example:
        config = AKShareAdapterConfig()
        adapter = AKShareDataAdapter(config=config)
        
        async with adapter:
            df = await adapter.fetch_market_data(
                symbol="000001",  # 平安银行
                start_date=datetime(2024, 1, 1),
                end_date=datetime(2024, 1, 31)
            )
    """
    
    name = "akshare"
    description = "AKShare数据源适配器，支持A股市场数据 / AKShare adapter for A-share market data"
    
    def __init__(self, config: Optional[AKShareAdapterConfig] = None):
        """
        初始化AKShare适配器 / Initialize AKShare adapter
        """
        super().__init__(config or AKShareAdapterConfig())
        self._ak = None
    
    async def initialize(self) -> None:
        """
        初始化AKShare / Initialize AKShare
        """
        await super().initialize()
        
        if not self.config.mock_mode:
            import akshare as ak
            self._ak = ak
    
    def _normalize_symbol(self, symbol: str) -> str:
        """
        标准化标的代码为 AKShare 格式 / Normalize symbol to AKShare format
        
        AKShare 使用纯数字格式: 000001, 600000
        AKShare format: 000001, 600000 (no suffix)
        
        Args:
            symbol: 原始标的代码 / Original symbol code
            
        Returns:
            str: AKShare 格式的标的代码 / AKShare format symbol
        """
        # 移除后缀 / Remove suffix
        if "." in symbol:
            symbol = symbol.split(".")[0]
        
        # 移除可能的前缀 / Remove possible prefix
        symbol = symbol.replace("SH", "").replace("SZ", "").replace("sh", "").replace("sz", "")
        
        return symbol
    
    async def fetch_market_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = "1d"
    ) -> pd.DataFrame:
        """
        获取行情数据 / Fetch market data
        
        Args:
            symbol: 股票代码 / Stock code (e.g., "000001" or "000001.SZ")
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            interval: 时间间隔 / Time interval (1d/1w/1m)
        
        Returns:
            pd.DataFrame: OHLCV数据 / OHLCV data
        """
        # 标准化标的代码 / Normalize symbol
        clean_symbol = self._normalize_symbol(symbol)
        
        if self.config.mock_mode:
            return self._generate_mock_data(clean_symbol, start_date, end_date)
        
        # 转换日期格式 / Convert date format
        start_str = start_date.strftime("%Y%m%d")
        end_str = end_date.strftime("%Y%m%d")
        
        # 转换周期 / Convert period
        period_map = {"1d": "daily", "1w": "weekly", "1m": "monthly"}
        period = period_map.get(interval, "daily")
        
        # 在线程池中执行同步调用 / Execute sync call in thread pool
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None,
            lambda: self._fetch_data(clean_symbol, start_str, end_str, period)
        )
        
        return df
    
    def _fetch_data(
        self, symbol: str, start_str: str, end_str: str, period: str
    ) -> pd.DataFrame:
        """
        同步获取数据 / Fetch data synchronously
        """
        try:
            df = self._ak.stock_zh_a_hist(
                symbol=symbol,
                period=period,
                start_date=start_str,
                end_date=end_str,
                adjust=self.config.adjust
            )
            
            # 标准化列名 / Standardize column names
            df = df.rename(columns={
                "日期": "date",
                "开盘": "open",
                "收盘": "close",
                "最高": "high",
                "最低": "low",
                "成交量": "volume",
                "成交额": "amount",
                "振幅": "amplitude",
                "涨跌幅": "pct_change",
                "涨跌额": "change",
                "换手率": "turnover"
            })
            
            # 设置日期索引 / Set date index
            df["date"] = pd.to_datetime(df["date"])
            df = df.set_index("date")
            
            return df
            
        except Exception as e:
            print(f"获取数据失败 / Failed to fetch data: {e}")
            return pd.DataFrame()
    
    async def get_symbols(self) -> List[str]:
        """
        获取A股股票列表 / Get A-share stock list
        """
        if self.config.mock_mode:
            return ["000001", "000002", "600000", "600519"]
        
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None,
            lambda: self._ak.stock_zh_a_spot_em()
        )
        
        return df["代码"].tolist()
    
    def _generate_mock_data(
        self, symbol: str, start_date: datetime, end_date: datetime
    ) -> pd.DataFrame:
        """
        生成模拟数据 / Generate mock data
        """
        import numpy as np
        
        dates = pd.date_range(start=start_date, end=end_date, freq="B")
        n = len(dates)
        
        base_price = 10.0
        returns = np.random.randn(n) * 0.02
        prices = base_price * np.cumprod(1 + returns)
        
        df = pd.DataFrame({
            "open": prices * (1 + np.random.randn(n) * 0.005),
            "high": prices * (1 + np.abs(np.random.randn(n)) * 0.01),
            "low": prices * (1 - np.abs(np.random.randn(n)) * 0.01),
            "close": prices,
            "volume": np.random.randint(100000, 1000000, n)
        }, index=dates)
        
        df.index.name = "date"
        return df
    
    async def cleanup(self) -> None:
        """
        清理资源 / Cleanup resources
        """
        self._ak = None
        await super().cleanup()
