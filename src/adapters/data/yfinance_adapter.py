"""
Yahoo Finance数据源适配器 / Yahoo Finance Data Source Adapter

直接通过Yahoo Finance API获取数据，不依赖yfinance库的curl_cffi
Fetches data directly from Yahoo Finance API without yfinance's curl_cffi dependency
"""

import asyncio
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx
import numpy as np
import pandas as pd
from pydantic import Field

from src.adapters.data.base import AdapterConfig, DataSourceAdapter
from src.adapters.data.registry import register_adapter


class YFinanceAdapterConfig(AdapterConfig):
    """
    Yahoo Finance适配器配置 / Yahoo Finance Adapter Configuration
    """
    # 基础URL / Base URL
    base_url: str = Field(
        default="https://query1.finance.yahoo.com",
        description="Yahoo Finance API基础URL / Yahoo Finance API base URL"
    )
    
    # 用户代理 / User Agent
    user_agent: str = Field(
        default="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        description="HTTP请求用户代理 / HTTP request user agent"
    )


@register_adapter("yfinance")
class YFinanceDataAdapter(DataSourceAdapter):
    """
    Yahoo Finance数据源适配器 / Yahoo Finance Data Source Adapter
    
    直接调用Yahoo Finance API获取美股数据
    Directly calls Yahoo Finance API to fetch US stock data
    
    使用示例 / Usage Example:
        config = YFinanceAdapterConfig()
        adapter = YFinanceDataAdapter(config=config)
        
        async with adapter:
            df = await adapter.fetch_market_data(
                symbol="AAPL",
                start_date=datetime(2023, 1, 1),
                end_date=datetime(2023, 12, 31)
            )
    """
    
    name = "yfinance"
    description = "Yahoo Finance数据源适配器，支持美股数据 / Yahoo Finance adapter for US stock data"
    
    # 时间间隔映射 / Interval mapping
    INTERVAL_MAP = {
        "1m": "1m",
        "5m": "5m",
        "15m": "15m",
        "30m": "30m",
        "1h": "1h",
        "1d": "1d",
        "1wk": "1wk",
        "1mo": "1mo",
    }
    
    def __init__(self, config: Optional[YFinanceAdapterConfig] = None):
        """
        初始化Yahoo Finance适配器 / Initialize Yahoo Finance adapter
        
        Args:
            config: 适配器配置 / Adapter configuration
        """
        super().__init__(config or YFinanceAdapterConfig())
        self._client: Optional[httpx.AsyncClient] = None
    
    async def initialize(self) -> None:
        """
        初始化HTTP客户端 / Initialize HTTP client
        """
        await super().initialize()
        
        if not self.config.mock_mode:
            self._client = httpx.AsyncClient(
                timeout=self.config.timeout,
                headers={"User-Agent": self.config.user_agent},
            )
    
    async def cleanup(self) -> None:
        """
        清理HTTP客户端 / Cleanup HTTP client
        """
        if self._client:
            await self._client.aclose()
            self._client = None
        await super().cleanup()
    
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
                return await self._fetch_from_yahoo(symbol, start_date, end_date, interval)
            except Exception as e:
                last_error = e
                if attempt < self.config.max_retries:
                    await asyncio.sleep(self.config.retry_delay)
        
        raise ConnectionError(
            f"获取数据失败，已重试{self.config.max_retries}次 / "
            f"Failed to fetch data after {self.config.max_retries} retries: {last_error}"
        )
    
    async def _fetch_from_yahoo(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = "1d"
    ) -> pd.DataFrame:
        """
        从Yahoo Finance API获取数据 / Fetch data from Yahoo Finance API
        """
        # 转换时间戳 / Convert timestamps
        period1 = int(start_date.timestamp())
        period2 = int(end_date.timestamp())
        
        # 映射间隔 / Map interval
        yf_interval = self.INTERVAL_MAP.get(interval, "1d")
        
        # 构建URL / Build URL
        url = (
            f"{self.config.base_url}/v8/finance/chart/{symbol}"
            f"?period1={period1}&period2={period2}&interval={yf_interval}"
        )
        
        # 发送请求 / Send request
        response = await self._client.get(url)
        response.raise_for_status()
        
        data = response.json()
        
        # 解析响应 / Parse response
        return self._parse_chart_response(data, symbol)
    
    def _parse_chart_response(self, data: Dict[str, Any], symbol: str) -> pd.DataFrame:
        """
        解析Yahoo Finance图表响应 / Parse Yahoo Finance chart response
        
        Args:
            data: API响应数据 / API response data
            symbol: 标的代码 / Symbol code
        
        Returns:
            pd.DataFrame: 解析后的OHLCV数据 / Parsed OHLCV data
        """
        chart = data.get("chart", {})
        result = chart.get("result", [])
        
        if not result:
            raise ValueError(f"无数据返回 / No data returned for {symbol}")
        
        result = result[0]
        timestamps = result.get("timestamp", [])
        indicators = result.get("indicators", {})
        quote = indicators.get("quote", [{}])[0]
        
        if not timestamps:
            raise ValueError(f"无时间戳数据 / No timestamp data for {symbol}")
        
        # 构建DataFrame / Build DataFrame
        df = pd.DataFrame({
            "timestamp": pd.to_datetime(timestamps, unit="s", utc=True),
            "open": quote.get("open", []),
            "high": quote.get("high", []),
            "low": quote.get("low", []),
            "close": quote.get("close", []),
            "volume": quote.get("volume", []),
        })
        
        # 移除空值行 / Remove null rows
        df = df.dropna(subset=["open", "high", "low", "close"])
        
        # 转换数据类型 / Convert data types
        df["volume"] = df["volume"].fillna(0).astype(float)
        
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
            "AAPL": 180.0,
            "MSFT": 380.0,
            "GOOGL": 140.0,
            "AMZN": 180.0,
            "TSLA": 250.0,
            "SPY": 480.0,
            "QQQ": 420.0,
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
            market: 市场代码 / Market code (e.g., "US")
            asset_type: 资产类型 / Asset type (e.g., "stock", "etf")
        
        Returns:
            List[Dict]: 标的信息列表 / List of symbol information
        """
        # Yahoo Finance没有直接的标的列表API，返回常用标的
        # Yahoo Finance doesn't have a direct symbols list API, return common symbols
        mock_symbols = [
            {"symbol": "AAPL", "name": "Apple Inc.", "market": "US", "asset_type": "stock"},
            {"symbol": "MSFT", "name": "Microsoft Corporation", "market": "US", "asset_type": "stock"},
            {"symbol": "GOOGL", "name": "Alphabet Inc.", "market": "US", "asset_type": "stock"},
            {"symbol": "AMZN", "name": "Amazon.com Inc.", "market": "US", "asset_type": "stock"},
            {"symbol": "TSLA", "name": "Tesla Inc.", "market": "US", "asset_type": "stock"},
            {"symbol": "META", "name": "Meta Platforms Inc.", "market": "US", "asset_type": "stock"},
            {"symbol": "NVDA", "name": "NVIDIA Corporation", "market": "US", "asset_type": "stock"},
            {"symbol": "SPY", "name": "SPDR S&P 500 ETF", "market": "US", "asset_type": "etf"},
            {"symbol": "QQQ", "name": "Invesco QQQ Trust", "market": "US", "asset_type": "etf"},
            {"symbol": "IWM", "name": "iShares Russell 2000 ETF", "market": "US", "asset_type": "etf"},
        ]
        
        result = mock_symbols
        
        if market:
            result = [s for s in result if s["market"] == market]
        
        if asset_type:
            result = [s for s in result if s["asset_type"] == asset_type]
        
        return result
    
    async def search_symbols(self, query: str) -> List[Dict[str, Any]]:
        """
        搜索标的 / Search symbols
        
        Args:
            query: 搜索关键词 / Search keyword
        
        Returns:
            List[Dict]: 搜索结果 / Search results
        """
        if self.config.mock_mode:
            symbols = await self.fetch_symbols()
            return [s for s in symbols if query.upper() in s["symbol"] or query.lower() in s["name"].lower()]
        
        try:
            url = f"{self.config.base_url}/v1/finance/search?q={query}&quotesCount=10"
            response = await self._client.get(url)
            response.raise_for_status()
            
            data = response.json()
            quotes = data.get("quotes", [])
            
            result = []
            for quote in quotes:
                result.append({
                    "symbol": quote.get("symbol", ""),
                    "name": quote.get("shortname", quote.get("longname", "")),
                    "market": quote.get("exchange", "US"),
                    "asset_type": quote.get("quoteType", "stock").lower(),
                })
            
            return result
            
        except Exception:
            return []
    
    async def test_connection(self) -> bool:
        """
        测试连接 / Test connection
        
        Returns:
            bool: 连接是否成功 / Whether connection is successful
        """
        if self.config.mock_mode:
            return True
        
        try:
            # 尝试获取AAPL的简单数据 / Try to fetch simple AAPL data
            url = f"{self.config.base_url}/v8/finance/chart/AAPL?interval=1d&range=1d"
            response = await self._client.get(url)
            return response.status_code == 200
        except Exception:
            return False
