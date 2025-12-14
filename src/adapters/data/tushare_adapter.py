"""
TuShare数据源适配器 / TuShare Data Source Adapter

封装TuShare库的数据获取功能，支持A股市场数据
Wraps TuShare library's data fetching functionality, supports A-share market data

使用方法 / Usage:
    adapter = TuShareDataAdapter()
    await adapter.initialize()
    df = await adapter.fetch_market_data("000001.SZ", start_date, end_date)

注意 / Note:
    需要设置 TUSHARE_TOKEN 环境变量或在配置中提供 token
    Requires TUSHARE_TOKEN environment variable or token in config
"""
import asyncio
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd
from pydantic import Field

from src.adapters.data.base import AdapterConfig, DataSourceAdapter
from src.adapters.data.registry import register_adapter


class TuShareAdapterConfig(AdapterConfig):
    """
    TuShare适配器配置 / TuShare Adapter Configuration
    """
    # TuShare API Token / TuShare API令牌
    token: str = Field(
        default_factory=lambda: os.getenv("TUSHARE_TOKEN", ""),
        description="TuShare API Token"
    )
    
    # 复权类型 / Adjust type
    adjust: str = Field(
        default="qfq",
        description="复权类型 / Adjust type (qfq前复权/hfq后复权/空不复权)"
    )


@register_adapter("tushare")
class TuShareDataAdapter(DataSourceAdapter):
    """
    TuShare数据源适配器 / TuShare Data Source Adapter
    
    通过TuShare Pro获取A股市场数据
    Fetches A-share market data through TuShare Pro
    
    使用示例 / Usage Example:
        config = TuShareAdapterConfig(token="your_token")
        adapter = TuShareDataAdapter(config=config)
        
        async with adapter:
            df = await adapter.fetch_market_data(
                symbol="000001.SZ",
                start_date=datetime(2024, 1, 1),
                end_date=datetime(2024, 1, 31)
            )
    """
    
    name = "tushare"
    description = "TuShare数据源适配器，支持A股市场数据 / TuShare adapter for A-share market data"
    
    def __init__(self, config: Optional[TuShareAdapterConfig] = None):
        """
        初始化TuShare适配器 / Initialize TuShare adapter
        """
        super().__init__(config or TuShareAdapterConfig())
        self._pro = None
    
    async def initialize(self) -> None:
        """
        初始化TuShare Pro / Initialize TuShare Pro
        """
        await super().initialize()
        
        if not self.config.mock_mode:
            try:
                import tushare as ts
                
                token = self.config.token
                if not token:
                    raise ValueError(
                        "TuShare Token未配置，请设置TUSHARE_TOKEN环境变量 / "
                        "TuShare Token not configured, please set TUSHARE_TOKEN env"
                    )
                
                ts.set_token(token)
                self._pro = ts.pro_api()
            except ImportError:
                raise ImportError(
                    "TuShare未安装，请运行: pip install tushare / "
                    "TuShare is not installed, please run: pip install tushare"
                )

    def _normalize_symbol(self, symbol: str) -> str:
        """
        标准化标的代码为 TuShare 格式 / Normalize symbol to TuShare format
        
        TuShare 使用格式: 000001.SZ, 600000.SH
        TuShare format: 000001.SZ, 600000.SH
        
        Args:
            symbol: 原始标的代码 / Original symbol code
            
        Returns:
            str: TuShare 格式的标的代码 / TuShare format symbol
        """
        # 如果已经有后缀，直接返回 / If already has suffix, return directly
        if "." in symbol:
            return symbol.upper()
        
        # 移除可能的前缀 / Remove possible prefix
        clean_symbol = symbol.replace("SH", "").replace("SZ", "").replace("sh", "").replace("sz", "")
        
        # 根据代码判断市场 / Determine market by code
        # 6开头是上海，0/3开头是深圳 / 6 prefix is Shanghai, 0/3 prefix is Shenzhen
        if clean_symbol.startswith("6"):
            return f"{clean_symbol}.SH"
        elif clean_symbol.startswith(("0", "3")):
            return f"{clean_symbol}.SZ"
        else:
            # 默认深圳 / Default Shenzhen
            return f"{clean_symbol}.SZ"
    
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
        if self.config.mock_mode:
            return self._generate_mock_data(symbol, start_date, end_date)
        
        # 标准化标的代码 / Normalize symbol
        ts_symbol = self._normalize_symbol(symbol)
        
        # 转换日期格式 / Convert date format
        start_str = start_date.strftime("%Y%m%d")
        end_str = end_date.strftime("%Y%m%d")
        
        # 在线程池中执行同步调用 / Execute sync call in thread pool
        loop = asyncio.get_event_loop()
        df = await loop.run_in_executor(
            None,
            lambda: self._fetch_data(ts_symbol, start_str, end_str)
        )
        
        return df
    
    def _fetch_data(
        self, symbol: str, start_str: str, end_str: str
    ) -> pd.DataFrame:
        """
        同步获取数据 / Fetch data synchronously
        """
        try:
            # 使用日线数据接口 / Use daily data API
            df = self._pro.daily(
                ts_code=symbol,
                start_date=start_str,
                end_date=end_str
            )
            
            if df is None or df.empty:
                return pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
            
            # 标准化列名 / Standardize column names
            df = df.rename(columns={
                "trade_date": "date",
                "open": "open",
                "high": "high",
                "low": "low",
                "close": "close",
                "vol": "volume",
                "amount": "amount",
                "pct_chg": "pct_change",
                "change": "change"
            })
            
            # 设置日期索引 / Set date index
            df["date"] = pd.to_datetime(df["date"])
            df = df.sort_values("date")
            df = df.set_index("date")
            df.index.name = "timestamp"
            
            # 只保留需要的列 / Keep only required columns
            columns_to_keep = ["open", "high", "low", "close", "volume"]
            df = df[[c for c in columns_to_keep if c in df.columns]]
            
            return df
            
        except Exception as e:
            print(f"TuShare获取数据失败 / TuShare failed to fetch data: {e}")
            return pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
    
    async def fetch_symbols(
        self,
        market: Optional[str] = None,
        asset_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取标的列表 / Get symbol list
        
        Args:
            market: 市场代码 / Market code (SH/SZ)
            asset_type: 资产类型 / Asset type
        
        Returns:
            List[Dict]: 标的信息列表 / Symbol info list
        """
        if self.config.mock_mode:
            return [
                {"symbol": "000001.SZ", "name": "平安银行", "market": "SZ", "asset_type": "stock"},
                {"symbol": "600000.SH", "name": "浦发银行", "market": "SH", "asset_type": "stock"},
                {"symbol": "000333.SZ", "name": "美的集团", "market": "SZ", "asset_type": "stock"},
            ]
        
        loop = asyncio.get_event_loop()
        
        def _fetch():
            df = self._pro.stock_basic(
                exchange="",
                list_status="L",
                fields="ts_code,symbol,name,area,industry,market"
            )
            return df
        
        df = await loop.run_in_executor(None, _fetch)
        
        symbols = []
        for _, row in df.iterrows():
            symbol_info = {
                "symbol": row["ts_code"],
                "name": row["name"],
                "market": "SH" if row["ts_code"].endswith(".SH") else "SZ",
                "asset_type": "stock",
            }
            
            # 按市场过滤 / Filter by market
            if market and symbol_info["market"] != market.upper():
                continue
            
            symbols.append(symbol_info)
        
        return symbols
    
    def _generate_mock_data(
        self, symbol: str, start_date: datetime, end_date: datetime
    ) -> pd.DataFrame:
        """
        生成模拟数据 / Generate mock data
        """
        import numpy as np
        
        dates = pd.date_range(start=start_date, end=end_date, freq="B")
        n = len(dates)
        
        if n == 0:
            return pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
        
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
        
        df.index.name = "timestamp"
        return df
    
    async def cleanup(self) -> None:
        """
        清理资源 / Cleanup resources
        """
        self._pro = None
        await super().cleanup()
