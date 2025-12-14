"""
美股市场适配器 / US Stock Market Adapter

提供美股市场数据访问，支持Yahoo Finance和Alpha Vantage数据源
Provides US stock market data access with Yahoo Finance and Alpha Vantage support

Requirements: 1.1, 1.3, 5.2, 5.3
"""

import asyncio
import logging
import time
from datetime import datetime, time as dt_time
from typing import Any, Dict, List, Optional

import pandas as pd

from src.adapters.markets.interfaces import MarketAdapterInterface
from src.adapters.markets.models import (
    MarketType,
    DataFrequency,
    OHLCVBar,
    MarketDepth,
    SymbolInfo,
    SessionType,
    TradingSession,
)

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    速率限制器 / Rate Limiter
    
    控制API请求频率，防止超出限制
    Controls API request rate to prevent exceeding limits
    
    Requirements: 5.3
    """
    
    def __init__(self, requests_per_minute: int = 5):
        """
        初始化速率限制器 / Initialize rate limiter
        
        Args:
            requests_per_minute: 每分钟请求数 / Requests per minute
        """
        self._requests_per_minute = requests_per_minute
        self._request_times: List[float] = []
        self._lock = asyncio.Lock()
    
    async def acquire(self) -> None:
        """
        获取请求许可 / Acquire request permit
        
        如果超出限制，会等待直到可以发送请求
        Waits if rate limit exceeded until request can be made
        """
        async with self._lock:
            now = time.time()
            
            # 清理过期的请求记录 / Clean expired request records
            self._request_times = [
                t for t in self._request_times 
                if now - t < 60
            ]
            
            # 检查是否超出限制 / Check if limit exceeded
            if len(self._request_times) >= self._requests_per_minute:
                # 计算需要等待的时间 / Calculate wait time
                oldest = self._request_times[0]
                wait_time = 60 - (now - oldest) + 0.1
                if wait_time > 0:
                    logger.debug(f"Rate limit reached, waiting {wait_time:.1f}s")
                    await asyncio.sleep(wait_time)
            
            # 记录本次请求 / Record this request
            self._request_times.append(time.time())


class USStockAdapter(MarketAdapterInterface):
    """
    美股市场数据适配器 / US Stock Market Data Adapter
    
    支持Yahoo Finance和Alpha Vantage数据源
    Supports Yahoo Finance and Alpha Vantage data sources
    
    Attributes:
        _name: 适配器名称 / Adapter name
        _config: 配置信息 / Configuration
        _connected: 连接状态 / Connection status
        _rate_limiter: 速率限制器 / Rate limiter
        
    Requirements: 1.1, 1.3, 5.2, 5.3
    """
    
    # 美股交易时段 / US Stock trading sessions
    TRADING_SESSIONS = [
        TradingSession(
            session_type=SessionType.PRE_MARKET,
            start_time=dt_time(4, 0),
            end_time=dt_time(9, 30),
            timezone="America/New_York",
            market_type=MarketType.US_STOCK,
        ),
        TradingSession(
            session_type=SessionType.REGULAR,
            start_time=dt_time(9, 30),
            end_time=dt_time(16, 0),
            timezone="America/New_York",
            market_type=MarketType.US_STOCK,
        ),
        TradingSession(
            session_type=SessionType.AFTER_HOURS,
            start_time=dt_time(16, 0),
            end_time=dt_time(20, 0),
            timezone="America/New_York",
            market_type=MarketType.US_STOCK,
        ),
    ]
    
    def __init__(
        self,
        name: str = "us_stock_adapter",
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        初始化美股适配器 / Initialize US Stock adapter
        
        Args:
            name: 适配器名称 / Adapter name
            config: 配置信息 / Configuration
                - primary_source: 主数据源 (yahoo/alpha_vantage) / Primary source
                - alpha_vantage_key: Alpha Vantage API key
                - rate_limit: 速率限制(请求/分钟) / Rate limit
        """
        self._name = name
        self._config = config or {}
        self._primary_source = self._config.get("primary_source", "yahoo")
        self._connected = False
        
        # 速率限制 / Rate limiting
        rate_limit = self._config.get("rate_limit", 5)
        self._rate_limiter = RateLimiter(rate_limit)
        
        # Alpha Vantage客户端 / Alpha Vantage client
        self._av_key = self._config.get("alpha_vantage_key")
    
    @property
    def market_type(self) -> MarketType:
        """获取市场类型 / Get market type"""
        return MarketType.US_STOCK
    
    @property
    def name(self) -> str:
        """获取适配器名称 / Get adapter name"""
        return self._name
    
    async def connect(self) -> bool:
        """
        建立连接 / Establish connection
        
        Returns:
            bool: 连接是否成功 / Whether connection succeeded
        """
        try:
            if self._primary_source == "yahoo":
                # 测试yfinance连接 / Test yfinance connection
                import yfinance as yf
                ticker = yf.Ticker("AAPL")
                await asyncio.get_event_loop().run_in_executor(
                    None, lambda: ticker.info
                )
                self._connected = True
                logger.info("Connected to Yahoo Finance")
                return True
                
            elif self._primary_source == "alpha_vantage":
                if not self._av_key:
                    logger.error("Alpha Vantage API key not configured")
                    return False
                # Alpha Vantage不需要显式连接 / No explicit connection needed
                self._connected = True
                logger.info("Connected to Alpha Vantage")
                return True
                
        except ImportError as e:
            logger.error(f"Required library not installed: {e}")
        except Exception as e:
            logger.error(f"Connection failed: {e}")
        
        return False
    
    async def disconnect(self) -> None:
        """断开连接 / Disconnect"""
        self._connected = False
        logger.info("Disconnected from US Stock adapter")
    
    async def is_connected(self) -> bool:
        """检查连接状态 / Check connection status"""
        return self._connected

    
    async def fetch_ohlcv(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: DataFrequency = DataFrequency.DAILY,
    ) -> List[OHLCVBar]:
        """
        获取OHLCV数据 / Fetch OHLCV data
        
        Args:
            symbol: 标的代码 (如 AAPL) / Symbol code
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            frequency: 数据频率 / Data frequency
            
        Returns:
            List[OHLCVBar]: OHLCV数据列表 / List of OHLCV bars
        """
        if not self._connected:
            raise ConnectionError("Adapter not connected")
        
        # 应用速率限制 / Apply rate limiting
        await self._rate_limiter.acquire()
        
        if self._primary_source == "yahoo":
            return await self._fetch_ohlcv_yahoo(symbol, start_date, end_date, frequency)
        elif self._primary_source == "alpha_vantage":
            return await self._fetch_ohlcv_alpha_vantage(symbol, start_date, end_date, frequency)
        else:
            raise ValueError(f"Unknown source: {self._primary_source}")
    
    async def _fetch_ohlcv_yahoo(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: DataFrequency,
    ) -> List[OHLCVBar]:
        """
        从Yahoo Finance获取OHLCV / Fetch OHLCV from Yahoo Finance
        """
        import yfinance as yf
        
        # 转换频率 / Convert frequency
        interval = self._frequency_to_yahoo(frequency)
        
        ticker = yf.Ticker(symbol)
        df = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: ticker.history(
                start=start_date.strftime("%Y-%m-%d"),
                end=end_date.strftime("%Y-%m-%d"),
                interval=interval,
            )
        )
        
        if df is None or df.empty:
            return []
        
        # 转换为OHLCVBar / Convert to OHLCVBar
        bars = []
        for idx, row in df.iterrows():
            bar = OHLCVBar(
                symbol=symbol,
                timestamp=pd.Timestamp(idx).to_pydatetime(),
                open=float(row["Open"]),
                high=float(row["High"]),
                low=float(row["Low"]),
                close=float(row["Close"]),
                volume=float(row["Volume"]),
                market_type=MarketType.US_STOCK,
                frequency=frequency,
                source="yahoo",
            )
            bars.append(bar)
        
        return bars
    
    async def _fetch_ohlcv_alpha_vantage(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: DataFrequency,
    ) -> List[OHLCVBar]:
        """
        从Alpha Vantage获取OHLCV / Fetch OHLCV from Alpha Vantage
        """
        import httpx
        
        # 构建API URL / Build API URL
        if frequency == DataFrequency.DAILY:
            function = "TIME_SERIES_DAILY"
            time_key = "Time Series (Daily)"
        else:
            function = "TIME_SERIES_INTRADAY"
            time_key = f"Time Series ({self._frequency_to_av(frequency)})"
        
        url = "https://www.alphavantage.co/query"
        params = {
            "function": function,
            "symbol": symbol,
            "apikey": self._av_key,
            "outputsize": "full",
        }
        
        if frequency != DataFrequency.DAILY:
            params["interval"] = self._frequency_to_av(frequency)
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params)
            data = response.json()
        
        if time_key not in data:
            logger.warning(f"No data returned for {symbol}")
            return []
        
        # 转换为OHLCVBar / Convert to OHLCVBar
        bars = []
        for date_str, values in data[time_key].items():
            timestamp = datetime.fromisoformat(date_str)
            
            # 过滤日期范围 / Filter date range
            if timestamp < start_date or timestamp > end_date:
                continue
            
            bar = OHLCVBar(
                symbol=symbol,
                timestamp=timestamp,
                open=float(values["1. open"]),
                high=float(values["2. high"]),
                low=float(values["3. low"]),
                close=float(values["4. close"]),
                volume=float(values["5. volume"]),
                market_type=MarketType.US_STOCK,
                frequency=frequency,
                source="alpha_vantage",
            )
            bars.append(bar)
        
        # 按时间排序 / Sort by time
        bars.sort(key=lambda x: x.timestamp)
        return bars
    
    async def fetch_depth(
        self,
        symbol: str,
        levels: int = 5,
    ) -> Optional[MarketDepth]:
        """
        获取市场深度数据 / Fetch market depth data
        
        注意: 免费数据源通常不提供实时盘口
        Note: Free data sources usually don't provide real-time order book
        
        Args:
            symbol: 标的代码 / Symbol code
            levels: 档位数量 / Number of levels
            
        Returns:
            Optional[MarketDepth]: 市场深度数据 / Market depth data
        """
        # Yahoo Finance不提供盘口数据 / Yahoo doesn't provide order book
        logger.warning("Market depth not available for US stocks via free sources")
        return None
    
    async def get_symbol_info(self, symbol: str) -> Optional[SymbolInfo]:
        """
        获取标的信息 / Get symbol information
        
        Args:
            symbol: 标的代码 / Symbol code
            
        Returns:
            Optional[SymbolInfo]: 标的信息 / Symbol information
        """
        if not self._connected:
            raise ConnectionError("Adapter not connected")
        
        await self._rate_limiter.acquire()
        
        if self._primary_source == "yahoo":
            try:
                import yfinance as yf
                
                ticker = yf.Ticker(symbol)
                info = await asyncio.get_event_loop().run_in_executor(
                    None, lambda: ticker.info
                )
                
                if info:
                    return SymbolInfo(
                        symbol=symbol,
                        name=info.get("longName", info.get("shortName", symbol)),
                        market_type=MarketType.US_STOCK,
                        exchange=info.get("exchange", ""),
                        currency=info.get("currency", "USD"),
                        lot_size=1.0,  # 美股无最小交易单位限制 / No min lot size
                        tick_size=0.01,
                        is_tradable=info.get("tradeable", True),
                        sector=info.get("sector", ""),
                        industry=info.get("industry", ""),
                    )
            except Exception as e:
                logger.error(f"Failed to get symbol info: {e}")
        
        return None
    
    async def list_symbols(
        self,
        exchange: Optional[str] = None,
        sector: Optional[str] = None,
    ) -> List[SymbolInfo]:
        """
        列出所有标的 / List all symbols
        
        注意: 免费数据源不支持完整的标的列表
        Note: Free sources don't support full symbol listing
        
        Args:
            exchange: 交易所过滤 / Exchange filter
            sector: 行业过滤 / Sector filter
            
        Returns:
            List[SymbolInfo]: 标的列表 / List of symbols
        """
        # 返回常用美股列表 / Return common US stocks
        common_symbols = [
            "AAPL", "MSFT", "GOOGL", "AMZN", "META", "TSLA", "NVDA",
            "JPM", "V", "JNJ", "WMT", "PG", "MA", "UNH", "HD",
        ]
        
        symbols = []
        for sym in common_symbols:
            info = await self.get_symbol_info(sym)
            if info:
                if sector and info.sector != sector:
                    continue
                if exchange and info.exchange != exchange:
                    continue
                symbols.append(info)
        
        return symbols
    
    async def health_check(self) -> Dict[str, Any]:
        """
        健康检查 / Health check
        
        Returns:
            Dict[str, Any]: 健康状态信息 / Health status information
        """
        status = {
            "adapter": self._name,
            "market_type": self.market_type.value,
            "connected": self._connected,
            "source": self._primary_source,
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        if self._connected:
            try:
                await self._rate_limiter.acquire()
                # 测试获取数据 / Test data fetch
                if self._primary_source == "yahoo":
                    import yfinance as yf
                    ticker = yf.Ticker("AAPL")
                    await asyncio.get_event_loop().run_in_executor(
                        None, lambda: ticker.info
                    )
                status["status"] = "healthy"
            except Exception as e:
                status["status"] = "degraded"
                status["error"] = str(e)
        else:
            status["status"] = "unhealthy"
        
        return status
    
    # ========================================================================
    # 辅助方法 / Helper Methods
    # ========================================================================
    
    def _frequency_to_yahoo(self, frequency: DataFrequency) -> str:
        """
        转换频率为Yahoo格式 / Convert frequency to Yahoo format
        """
        mapping = {
            DataFrequency.MINUTE_1: "1m",
            DataFrequency.MINUTE_5: "5m",
            DataFrequency.MINUTE_15: "15m",
            DataFrequency.MINUTE_30: "30m",
            DataFrequency.HOUR_1: "1h",
            DataFrequency.DAILY: "1d",
            DataFrequency.WEEKLY: "1wk",
            DataFrequency.MONTHLY: "1mo",
        }
        return mapping.get(frequency, "1d")
    
    def _frequency_to_av(self, frequency: DataFrequency) -> str:
        """
        转换频率为Alpha Vantage格式 / Convert frequency to Alpha Vantage format
        """
        mapping = {
            DataFrequency.MINUTE_1: "1min",
            DataFrequency.MINUTE_5: "5min",
            DataFrequency.MINUTE_15: "15min",
            DataFrequency.MINUTE_30: "30min",
            DataFrequency.HOUR_1: "60min",
        }
        return mapping.get(frequency, "1min")
