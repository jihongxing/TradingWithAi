"""
加密货币市场适配器 / Crypto Market Adapter

提供加密货币市场数据访问，基于CCXT库支持多交易所
Provides crypto market data access with multi-exchange support via CCXT

Requirements: 1.1, 1.3, 1.5
"""

import asyncio
import logging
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


class CryptoAdapter(MarketAdapterInterface):
    """
    加密货币市场数据适配器 / Crypto Market Data Adapter
    
    基于CCXT库，支持多个交易所(Binance, OKX, Coinbase等)
    Based on CCXT library, supports multiple exchanges
    
    Attributes:
        _name: 适配器名称 / Adapter name
        _config: 配置信息 / Configuration
        _exchange_id: 交易所ID / Exchange ID
        _exchange: CCXT交易所实例 / CCXT exchange instance
        _connected: 连接状态 / Connection status
        
    Requirements: 1.1, 1.3, 1.5
    """
    
    # 加密货币24小时交易 / Crypto trades 24/7
    TRADING_SESSIONS = [
        TradingSession(
            session_type=SessionType.CONTINUOUS,
            start_time=dt_time(0, 0),
            end_time=dt_time(23, 59, 59),
            timezone="UTC",
            market_type=MarketType.CRYPTO,
        ),
    ]
    
    # 支持的交易所 / Supported exchanges
    SUPPORTED_EXCHANGES = [
        "binance", "okx", "coinbase", "kraken", "huobi", "bybit", "kucoin"
    ]
    
    def __init__(
        self,
        name: str = "crypto_adapter",
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        初始化加密货币适配器 / Initialize Crypto adapter
        
        Args:
            name: 适配器名称 / Adapter name
            config: 配置信息 / Configuration
                - exchange: 交易所ID (binance/okx/coinbase等) / Exchange ID
                - api_key: API密钥 / API key
                - secret: API密钥 / API secret
                - sandbox: 是否使用沙箱环境 / Whether to use sandbox
        """
        self._name = name
        self._config = config or {}
        self._exchange_id = self._config.get("exchange", "binance")
        self._exchange = None
        self._connected = False
    
    @property
    def market_type(self) -> MarketType:
        """获取市场类型 / Get market type"""
        return MarketType.CRYPTO
    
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
            import ccxt.async_support as ccxt
            
            if self._exchange_id not in self.SUPPORTED_EXCHANGES:
                logger.error(f"Unsupported exchange: {self._exchange_id}")
                return False
            
            # 创建交易所实例 / Create exchange instance
            exchange_class = getattr(ccxt, self._exchange_id)
            
            exchange_config = {
                "enableRateLimit": True,
            }
            
            # 添加API凭证(如果提供) / Add API credentials if provided
            if self._config.get("api_key"):
                exchange_config["apiKey"] = self._config["api_key"]
                exchange_config["secret"] = self._config.get("secret", "")
            
            # 沙箱模式 / Sandbox mode
            if self._config.get("sandbox"):
                exchange_config["sandbox"] = True
            
            self._exchange = exchange_class(exchange_config)
            
            # 加载市场信息 / Load market info
            await self._exchange.load_markets()
            
            self._connected = True
            logger.info(f"Connected to {self._exchange_id}")
            return True
            
        except ImportError:
            logger.error("CCXT library not installed")
        except Exception as e:
            logger.error(f"Connection failed: {e}")
        
        return False
    
    async def disconnect(self) -> None:
        """断开连接 / Disconnect"""
        if self._exchange:
            await self._exchange.close()
            self._exchange = None
        self._connected = False
        logger.info(f"Disconnected from {self._exchange_id}")
    
    async def is_connected(self) -> bool:
        """检查连接状态 / Check connection status"""
        return self._connected and self._exchange is not None
    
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
            symbol: 交易对 (如 BTC/USDT) / Trading pair
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            frequency: 数据频率 / Data frequency
            
        Returns:
            List[OHLCVBar]: OHLCV数据列表 / List of OHLCV bars
        """
        if not self._connected or not self._exchange:
            raise ConnectionError("Adapter not connected")
        
        # 转换频率为CCXT格式 / Convert frequency to CCXT format
        timeframe = self._frequency_to_ccxt(frequency)
        
        # 转换时间戳 / Convert timestamps
        since = int(start_date.timestamp() * 1000)
        
        bars = []
        
        try:
            # CCXT返回的数据格式: [timestamp, open, high, low, close, volume]
            ohlcv_data = await self._exchange.fetch_ohlcv(
                symbol,
                timeframe=timeframe,
                since=since,
                limit=1000,  # 大多数交易所限制1000条 / Most exchanges limit to 1000
            )
            
            for candle in ohlcv_data:
                timestamp = datetime.fromtimestamp(candle[0] / 1000)
                
                # 过滤结束日期 / Filter by end date
                if timestamp > end_date:
                    break
                
                bar = OHLCVBar(
                    symbol=symbol,
                    timestamp=timestamp,
                    open=float(candle[1]),
                    high=float(candle[2]),
                    low=float(candle[3]),
                    close=float(candle[4]),
                    volume=float(candle[5]) if candle[5] else 0.0,
                    market_type=MarketType.CRYPTO,
                    frequency=frequency,
                    source=self._exchange_id,
                )
                bars.append(bar)
                
        except Exception as e:
            logger.error(f"Failed to fetch OHLCV: {e}")
            raise
        
        return bars
    
    async def fetch_depth(
        self,
        symbol: str,
        levels: int = 5,
    ) -> Optional[MarketDepth]:
        """
        获取市场深度数据 / Fetch market depth data
        
        Args:
            symbol: 交易对 / Trading pair
            levels: 档位数量 / Number of levels
            
        Returns:
            Optional[MarketDepth]: 市场深度数据 / Market depth data
        """
        if not self._connected or not self._exchange:
            raise ConnectionError("Adapter not connected")
        
        try:
            order_book = await self._exchange.fetch_order_book(symbol, limit=levels)
            
            return MarketDepth(
                symbol=symbol,
                timestamp=datetime.utcnow(),
                bids=[[float(b[0]), float(b[1])] for b in order_book["bids"][:levels]],
                asks=[[float(a[0]), float(a[1])] for a in order_book["asks"][:levels]],
                market_type=MarketType.CRYPTO,
                source=self._exchange_id,
            )
            
        except Exception as e:
            logger.error(f"Failed to fetch order book: {e}")
            return None

    
    async def get_symbol_info(self, symbol: str) -> Optional[SymbolInfo]:
        """
        获取标的信息 / Get symbol information
        
        Args:
            symbol: 交易对 / Trading pair
            
        Returns:
            Optional[SymbolInfo]: 标的信息 / Symbol information
        """
        if not self._connected or not self._exchange:
            raise ConnectionError("Adapter not connected")
        
        try:
            if symbol in self._exchange.markets:
                market = self._exchange.markets[symbol]
                
                return SymbolInfo(
                    symbol=symbol,
                    name=symbol,
                    market_type=MarketType.CRYPTO,
                    exchange=self._exchange_id,
                    currency=market.get("quote", "USDT"),
                    lot_size=float(market.get("limits", {}).get("amount", {}).get("min", 0.001)),
                    tick_size=float(market.get("precision", {}).get("price", 0.01)),
                    is_tradable=market.get("active", True),
                    extra={
                        "base": market.get("base"),
                        "quote": market.get("quote"),
                        "type": market.get("type"),
                    }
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
        列出所有交易对 / List all trading pairs
        
        Args:
            exchange: 交易所过滤(忽略，使用当前交易所) / Exchange filter (ignored)
            sector: 类型过滤 (spot/futures/swap) / Type filter
            
        Returns:
            List[SymbolInfo]: 交易对列表 / List of trading pairs
        """
        if not self._connected or not self._exchange:
            raise ConnectionError("Adapter not connected")
        
        symbols = []
        
        try:
            for symbol, market in self._exchange.markets.items():
                # 过滤类型 / Filter by type
                if sector and market.get("type") != sector:
                    continue
                
                # 只返回活跃的交易对 / Only return active pairs
                if not market.get("active", True):
                    continue
                
                symbols.append(SymbolInfo(
                    symbol=symbol,
                    name=symbol,
                    market_type=MarketType.CRYPTO,
                    exchange=self._exchange_id,
                    currency=market.get("quote", "USDT"),
                    lot_size=float(market.get("limits", {}).get("amount", {}).get("min", 0.001)),
                    tick_size=float(market.get("precision", {}).get("price", 0.01)),
                    is_tradable=True,
                    extra={
                        "base": market.get("base"),
                        "quote": market.get("quote"),
                        "type": market.get("type"),
                    }
                ))
                
        except Exception as e:
            logger.error(f"Failed to list symbols: {e}")
        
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
            "exchange": self._exchange_id,
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        if self._connected and self._exchange:
            try:
                # 测试获取服务器时间 / Test fetch server time
                await self._exchange.fetch_time()
                status["status"] = "healthy"
                status["markets_loaded"] = len(self._exchange.markets)
            except Exception as e:
                status["status"] = "degraded"
                status["error"] = str(e)
        else:
            status["status"] = "unhealthy"
        
        return status
    
    # ========================================================================
    # 辅助方法 / Helper Methods
    # ========================================================================
    
    def _frequency_to_ccxt(self, frequency: DataFrequency) -> str:
        """
        转换频率为CCXT格式 / Convert frequency to CCXT format
        """
        mapping = {
            DataFrequency.MINUTE_1: "1m",
            DataFrequency.MINUTE_5: "5m",
            DataFrequency.MINUTE_15: "15m",
            DataFrequency.MINUTE_30: "30m",
            DataFrequency.HOUR_1: "1h",
            DataFrequency.HOUR_4: "4h",
            DataFrequency.DAILY: "1d",
            DataFrequency.WEEKLY: "1w",
            DataFrequency.MONTHLY: "1M",
        }
        return mapping.get(frequency, "1d")


class MultiExchangeCryptoAdapter:
    """
    多交易所加密货币适配器 / Multi-Exchange Crypto Adapter
    
    管理多个交易所的连接，提供统一的数据访问接口
    Manages connections to multiple exchanges with unified data access
    
    Requirements: 1.5
    """
    
    def __init__(
        self,
        exchanges: Optional[List[str]] = None,
        configs: Optional[Dict[str, Dict[str, Any]]] = None,
    ):
        """
        初始化多交易所适配器 / Initialize multi-exchange adapter
        
        Args:
            exchanges: 交易所列表 / List of exchanges
            configs: 各交易所配置 / Configurations for each exchange
        """
        self._exchanges = exchanges or ["binance"]
        self._configs = configs or {}
        self._adapters: Dict[str, CryptoAdapter] = {}
    
    async def connect_all(self) -> Dict[str, bool]:
        """
        连接所有交易所 / Connect to all exchanges
        
        Returns:
            Dict[str, bool]: 各交易所连接状态 / Connection status for each exchange
        """
        results = {}
        
        for exchange_id in self._exchanges:
            config = self._configs.get(exchange_id, {})
            config["exchange"] = exchange_id
            
            adapter = CryptoAdapter(
                name=f"crypto_{exchange_id}",
                config=config,
            )
            
            results[exchange_id] = await adapter.connect()
            
            if results[exchange_id]:
                self._adapters[exchange_id] = adapter
        
        return results
    
    async def disconnect_all(self) -> None:
        """断开所有连接 / Disconnect from all exchanges"""
        for adapter in self._adapters.values():
            await adapter.disconnect()
        self._adapters.clear()
    
    def get_adapter(self, exchange_id: str) -> Optional[CryptoAdapter]:
        """
        获取指定交易所的适配器 / Get adapter for specific exchange
        
        Args:
            exchange_id: 交易所ID / Exchange ID
            
        Returns:
            Optional[CryptoAdapter]: 适配器实例 / Adapter instance
        """
        return self._adapters.get(exchange_id)
    
    async def fetch_ohlcv_from_all(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: DataFrequency = DataFrequency.DAILY,
    ) -> Dict[str, List[OHLCVBar]]:
        """
        从所有交易所获取OHLCV / Fetch OHLCV from all exchanges
        
        Args:
            symbol: 交易对 / Trading pair
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            frequency: 数据频率 / Data frequency
            
        Returns:
            Dict[str, List[OHLCVBar]]: 各交易所的数据 / Data from each exchange
        """
        results = {}
        
        tasks = []
        exchange_ids = []
        
        for exchange_id, adapter in self._adapters.items():
            tasks.append(adapter.fetch_ohlcv(symbol, start_date, end_date, frequency))
            exchange_ids.append(exchange_id)
        
        if tasks:
            responses = await asyncio.gather(*tasks, return_exceptions=True)
            
            for exchange_id, response in zip(exchange_ids, responses):
                if isinstance(response, Exception):
                    logger.warning(f"Failed to fetch from {exchange_id}: {response}")
                    results[exchange_id] = []
                else:
                    results[exchange_id] = response
        
        return results
    
    async def health_check_all(self) -> Dict[str, Dict[str, Any]]:
        """
        检查所有交易所健康状态 / Check health of all exchanges
        
        Returns:
            Dict[str, Dict[str, Any]]: 各交易所健康状态 / Health status for each exchange
        """
        results = {}
        
        for exchange_id, adapter in self._adapters.items():
            results[exchange_id] = await adapter.health_check()
        
        return results
