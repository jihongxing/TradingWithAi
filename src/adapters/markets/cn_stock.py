"""
A股市场适配器 / CN Stock Market Adapter

提供A股市场数据访问，支持Qlib和Tushare数据源
Provides CN A-Share market data access with Qlib and Tushare support

Requirements: 1.1, 1.2, 1.3, 1.4, 5.2
"""

import asyncio
import logging
from datetime import datetime, time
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


class CNStockAdapter(MarketAdapterInterface):
    """
    A股市场数据适配器 / CN Stock Market Data Adapter
    
    支持多数据源(Qlib/Tushare)，具备自动故障转移能力
    Supports multiple data sources (Qlib/Tushare) with automatic failover
    
    Attributes:
        _name: 适配器名称 / Adapter name
        _config: 配置信息 / Configuration
        _primary_source: 主数据源 / Primary data source
        _backup_sources: 备用数据源列表 / Backup data sources
        _connected: 连接状态 / Connection status
        
    Requirements: 1.1, 1.2, 1.3, 1.4
    """
    
    # A股交易时段 / CN Stock trading sessions
    TRADING_SESSIONS = [
        TradingSession(
            session_type=SessionType.REGULAR,
            start_time=time(9, 30),
            end_time=time(11, 30),
            timezone="Asia/Shanghai",
            market_type=MarketType.CN_STOCK,
        ),
        TradingSession(
            session_type=SessionType.REGULAR,
            start_time=time(13, 0),
            end_time=time(15, 0),
            timezone="Asia/Shanghai",
            market_type=MarketType.CN_STOCK,
        ),
    ]
    
    def __init__(
        self,
        name: str = "cn_stock_adapter",
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        初始化A股适配器 / Initialize CN Stock adapter
        
        Args:
            name: 适配器名称 / Adapter name
            config: 配置信息 / Configuration
                - primary_source: 主数据源 (qlib/tushare) / Primary source
                - tushare_token: Tushare API token
                - qlib_provider_uri: Qlib数据路径 / Qlib data path
                - backup_sources: 备用数据源列表 / Backup sources
        """
        self._name = name
        self._config = config or {}
        self._primary_source = self._config.get("primary_source", "tushare")
        self._backup_sources = self._config.get("backup_sources", [])
        self._connected = False
        self._current_source = self._primary_source
        
        # 数据源客户端 / Data source clients
        self._tushare_client = None
        self._qlib_initialized = False
    
    @property
    def market_type(self) -> MarketType:
        """获取市场类型 / Get market type"""
        return MarketType.CN_STOCK
    
    @property
    def name(self) -> str:
        """获取适配器名称 / Get adapter name"""
        return self._name
    
    async def connect(self) -> bool:
        """
        建立连接 / Establish connection
        
        尝试连接主数据源，失败则尝试备用数据源
        Try primary source first, fallback to backup sources on failure
        
        Returns:
            bool: 连接是否成功 / Whether connection succeeded
        """
        sources_to_try = [self._primary_source] + self._backup_sources
        
        for source in sources_to_try:
            try:
                if source == "tushare":
                    connected = await self._connect_tushare()
                elif source == "qlib":
                    connected = await self._connect_qlib()
                else:
                    logger.warning(f"Unknown source: {source}")
                    continue
                
                if connected:
                    self._current_source = source
                    self._connected = True
                    logger.info(f"Connected to {source} successfully")
                    return True
                    
            except Exception as e:
                logger.warning(f"Failed to connect to {source}: {e}")
                continue
        
        logger.error("Failed to connect to any data source")
        return False
    
    async def _connect_tushare(self) -> bool:
        """
        连接Tushare数据源 / Connect to Tushare
        
        Returns:
            bool: 是否成功 / Whether successful
        """
        try:
            import tushare as ts
            
            token = self._config.get("tushare_token")
            if not token:
                logger.error("Tushare token not configured")
                return False
            
            ts.set_token(token)
            self._tushare_client = ts.pro_api()
            
            # 测试连接 / Test connection
            await asyncio.get_event_loop().run_in_executor(
                None, lambda: self._tushare_client.trade_cal(limit=1)
            )
            return True
            
        except ImportError:
            logger.warning("Tushare not installed")
            return False
        except Exception as e:
            logger.error(f"Tushare connection error: {e}")
            return False
    
    async def _connect_qlib(self) -> bool:
        """
        连接Qlib数据源 / Connect to Qlib
        
        Returns:
            bool: 是否成功 / Whether successful
        """
        try:
            import qlib
            from qlib.config import REG_CN
            
            provider_uri = self._config.get("qlib_provider_uri", "~/.qlib/qlib_data/cn_data")
            
            await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: qlib.init(provider_uri=provider_uri, region=REG_CN)
            )
            self._qlib_initialized = True
            return True
            
        except ImportError:
            logger.warning("Qlib not installed")
            return False
        except Exception as e:
            logger.error(f"Qlib initialization error: {e}")
            return False
    
    async def disconnect(self) -> None:
        """断开连接 / Disconnect"""
        self._connected = False
        self._tushare_client = None
        self._qlib_initialized = False
        logger.info(f"Disconnected from {self._current_source}")
    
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
            symbol: 标的代码 (如 000001.SZ) / Symbol code
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            frequency: 数据频率 / Data frequency
            
        Returns:
            List[OHLCVBar]: OHLCV数据列表 / List of OHLCV bars
        """
        if not self._connected:
            raise ConnectionError("Adapter not connected")
        
        try:
            if self._current_source == "tushare":
                return await self._fetch_ohlcv_tushare(symbol, start_date, end_date, frequency)
            elif self._current_source == "qlib":
                return await self._fetch_ohlcv_qlib(symbol, start_date, end_date, frequency)
            else:
                raise ValueError(f"Unknown source: {self._current_source}")
                
        except Exception as e:
            logger.error(f"Failed to fetch OHLCV from {self._current_source}: {e}")
            
            # 尝试故障转移 / Try failover
            if await self._try_failover():
                return await self.fetch_ohlcv(symbol, start_date, end_date, frequency)
            raise
    
    async def _fetch_ohlcv_tushare(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: DataFrequency,
    ) -> List[OHLCVBar]:
        """
        从Tushare获取OHLCV / Fetch OHLCV from Tushare
        """
        # 转换日期格式 / Convert date format
        start_str = start_date.strftime("%Y%m%d")
        end_str = end_date.strftime("%Y%m%d")
        
        # 根据频率选择API / Select API based on frequency
        if frequency == DataFrequency.DAILY:
            df = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self._tushare_client.daily(
                    ts_code=symbol,
                    start_date=start_str,
                    end_date=end_str,
                )
            )
        else:
            # 分钟数据需要使用不同的API / Minute data requires different API
            df = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: self._tushare_client.stk_mins(
                    ts_code=symbol,
                    start_date=start_str,
                    end_date=end_str,
                    freq=self._frequency_to_tushare(frequency),
                )
            )
        
        if df is None or df.empty:
            return []
        
        # 转换为OHLCVBar / Convert to OHLCVBar
        bars = []
        for _, row in df.iterrows():
            bar = OHLCVBar(
                symbol=symbol,
                timestamp=self._parse_tushare_datetime(row.get("trade_date") or row.get("trade_time")),
                open=float(row["open"]),
                high=float(row["high"]),
                low=float(row["low"]),
                close=float(row["close"]),
                volume=float(row.get("vol", 0)) * 100,  # Tushare成交量单位是手 / Volume in lots
                turnover=float(row.get("amount", 0)) * 1000,  # 成交额单位是千元 / Amount in thousands
                market_type=MarketType.CN_STOCK,
                frequency=frequency,
                source="tushare",
            )
            bars.append(bar)
        
        # 按时间排序 / Sort by time
        bars.sort(key=lambda x: x.timestamp)
        return bars
    
    async def _fetch_ohlcv_qlib(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: DataFrequency,
    ) -> List[OHLCVBar]:
        """
        从Qlib获取OHLCV / Fetch OHLCV from Qlib
        """
        from qlib.data import D
        
        # Qlib使用不同的代码格式 / Qlib uses different symbol format
        qlib_symbol = self._to_qlib_symbol(symbol)
        
        # 获取数据 / Fetch data
        fields = ["$open", "$high", "$low", "$close", "$volume", "$money"]
        df = await asyncio.get_event_loop().run_in_executor(
            None,
            lambda: D.features(
                [qlib_symbol],
                fields,
                start_time=start_date.strftime("%Y-%m-%d"),
                end_time=end_date.strftime("%Y-%m-%d"),
                freq="day" if frequency == DataFrequency.DAILY else "1min",
            )
        )
        
        if df is None or df.empty:
            return []
        
        # 转换为OHLCVBar / Convert to OHLCVBar
        bars = []
        for idx, row in df.iterrows():
            timestamp = idx[1] if isinstance(idx, tuple) else idx
            bar = OHLCVBar(
                symbol=symbol,
                timestamp=pd.Timestamp(timestamp).to_pydatetime(),
                open=float(row["$open"]),
                high=float(row["$high"]),
                low=float(row["$low"]),
                close=float(row["$close"]),
                volume=float(row["$volume"]),
                turnover=float(row.get("$money", 0)),
                market_type=MarketType.CN_STOCK,
                frequency=frequency,
                source="qlib",
            )
            bars.append(bar)
        
        return bars
    
    async def fetch_depth(
        self,
        symbol: str,
        levels: int = 5,
    ) -> Optional[MarketDepth]:
        """
        获取市场深度数据 / Fetch market depth data
        
        注意: A股实时盘口数据需要特殊数据源
        Note: Real-time order book requires special data source
        
        Args:
            symbol: 标的代码 / Symbol code
            levels: 档位数量 / Number of levels
            
        Returns:
            Optional[MarketDepth]: 市场深度数据 / Market depth data
        """
        if not self._connected:
            raise ConnectionError("Adapter not connected")
        
        # Tushare提供有限的盘口数据 / Tushare provides limited depth data
        if self._current_source == "tushare" and self._tushare_client:
            try:
                df = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self._tushare_client.stk_limit(ts_code=symbol)
                )
                
                if df is not None and not df.empty:
                    row = df.iloc[0]
                    return MarketDepth(
                        symbol=symbol,
                        timestamp=datetime.utcnow(),
                        bids=[[float(row.get("down_limit", 0)), 0]],
                        asks=[[float(row.get("up_limit", 0)), 0]],
                        market_type=MarketType.CN_STOCK,
                        source="tushare",
                    )
            except Exception as e:
                logger.warning(f"Failed to fetch depth: {e}")
        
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
        
        if self._current_source == "tushare" and self._tushare_client:
            try:
                df = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self._tushare_client.stock_basic(ts_code=symbol)
                )
                
                if df is not None and not df.empty:
                    row = df.iloc[0]
                    return SymbolInfo(
                        symbol=symbol,
                        name=row.get("name", ""),
                        market_type=MarketType.CN_STOCK,
                        exchange=row.get("exchange", ""),
                        currency="CNY",
                        lot_size=100.0,  # A股最小交易单位100股 / Min trading unit
                        tick_size=0.01,
                        is_tradable=row.get("list_status") == "L",
                        sector=row.get("industry", ""),
                        list_date=self._parse_tushare_date(row.get("list_date")),
                        delist_date=self._parse_tushare_date(row.get("delist_date")),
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
        
        Args:
            exchange: 交易所过滤 (SSE/SZSE) / Exchange filter
            sector: 行业过滤 / Sector filter
            
        Returns:
            List[SymbolInfo]: 标的列表 / List of symbols
        """
        if not self._connected:
            raise ConnectionError("Adapter not connected")
        
        symbols = []
        
        if self._current_source == "tushare" and self._tushare_client:
            try:
                params = {"list_status": "L"}  # 只获取上市状态 / Only listed
                if exchange:
                    params["exchange"] = exchange
                
                df = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: self._tushare_client.stock_basic(**params)
                )
                
                if df is not None:
                    for _, row in df.iterrows():
                        if sector and row.get("industry") != sector:
                            continue
                        
                        symbols.append(SymbolInfo(
                            symbol=row["ts_code"],
                            name=row.get("name", ""),
                            market_type=MarketType.CN_STOCK,
                            exchange=row.get("exchange", ""),
                            currency="CNY",
                            lot_size=100.0,
                            tick_size=0.01,
                            is_tradable=True,
                            sector=row.get("industry", ""),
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
            "current_source": self._current_source,
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        if self._connected:
            try:
                # 尝试获取一条数据验证连接 / Try to fetch data to verify connection
                if self._current_source == "tushare" and self._tushare_client:
                    await asyncio.get_event_loop().run_in_executor(
                        None, lambda: self._tushare_client.trade_cal(limit=1)
                    )
                status["status"] = "healthy"
            except Exception as e:
                status["status"] = "degraded"
                status["error"] = str(e)
        else:
            status["status"] = "unhealthy"
        
        return status
    
    async def _try_failover(self) -> bool:
        """
        尝试故障转移 / Try failover to backup source
        
        Returns:
            bool: 是否成功切换 / Whether failover succeeded
        """
        for source in self._backup_sources:
            if source == self._current_source:
                continue
            
            logger.info(f"Attempting failover to {source}")
            
            try:
                if source == "tushare":
                    connected = await self._connect_tushare()
                elif source == "qlib":
                    connected = await self._connect_qlib()
                else:
                    continue
                
                if connected:
                    self._current_source = source
                    logger.info(f"Failover to {source} successful")
                    return True
                    
            except Exception as e:
                logger.warning(f"Failover to {source} failed: {e}")
        
        return False
    
    # ========================================================================
    # 辅助方法 / Helper Methods
    # ========================================================================
    
    def _frequency_to_tushare(self, frequency: DataFrequency) -> str:
        """
        转换频率为Tushare格式 / Convert frequency to Tushare format
        """
        mapping = {
            DataFrequency.MINUTE_1: "1min",
            DataFrequency.MINUTE_5: "5min",
            DataFrequency.MINUTE_15: "15min",
            DataFrequency.MINUTE_30: "30min",
            DataFrequency.HOUR_1: "60min",
            DataFrequency.DAILY: "D",
            DataFrequency.WEEKLY: "W",
            DataFrequency.MONTHLY: "M",
        }
        return mapping.get(frequency, "D")
    
    def _to_qlib_symbol(self, symbol: str) -> str:
        """
        转换为Qlib代码格式 / Convert to Qlib symbol format
        
        Tushare: 000001.SZ -> Qlib: SZ000001
        """
        if "." in symbol:
            code, exchange = symbol.split(".")
            return f"{exchange}{code}"
        return symbol
    
    def _parse_tushare_datetime(self, date_str: Optional[str]) -> datetime:
        """
        解析Tushare日期时间 / Parse Tushare datetime
        """
        if not date_str:
            return datetime.utcnow()
        
        try:
            if len(date_str) == 8:  # YYYYMMDD
                return datetime.strptime(date_str, "%Y%m%d")
            elif len(date_str) == 14:  # YYYYMMDDHHMMSS
                return datetime.strptime(date_str, "%Y%m%d%H%M%S")
            else:
                return datetime.fromisoformat(date_str)
        except ValueError:
            return datetime.utcnow()
    
    def _parse_tushare_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """
        解析Tushare日期 / Parse Tushare date
        """
        if not date_str:
            return None
        
        try:
            return datetime.strptime(str(date_str), "%Y%m%d")
        except ValueError:
            return None


class CNStockAdapterWithFailover(CNStockAdapter):
    """
    带故障转移的A股适配器 / CN Stock Adapter with Failover
    
    扩展基础适配器，增强故障转移能力
    Extends base adapter with enhanced failover capabilities
    
    Requirements: 1.4
    """
    
    def __init__(
        self,
        name: str = "cn_stock_failover_adapter",
        config: Optional[Dict[str, Any]] = None,
    ):
        """
        初始化 / Initialize
        
        Args:
            name: 适配器名称 / Adapter name
            config: 配置信息 / Configuration
        """
        # 默认配置多数据源 / Default multi-source config
        default_config = {
            "primary_source": "tushare",
            "backup_sources": ["qlib"],
        }
        if config:
            default_config.update(config)
        
        super().__init__(name, default_config)
        
        # 故障转移统计 / Failover statistics
        self._failover_count = 0
        self._last_failover_time: Optional[datetime] = None
    
    async def fetch_ohlcv(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: DataFrequency = DataFrequency.DAILY,
    ) -> List[OHLCVBar]:
        """
        获取OHLCV数据(带自动重试) / Fetch OHLCV with auto-retry
        """
        max_retries = 3
        last_error = None
        
        for attempt in range(max_retries):
            try:
                return await super().fetch_ohlcv(symbol, start_date, end_date, frequency)
            except Exception as e:
                last_error = e
                logger.warning(f"Attempt {attempt + 1} failed: {e}")
                
                if attempt < max_retries - 1:
                    # 尝试故障转移 / Try failover
                    if await self._try_failover():
                        self._failover_count += 1
                        self._last_failover_time = datetime.utcnow()
                    else:
                        await asyncio.sleep(1)  # 等待后重试 / Wait before retry
        
        raise last_error or Exception("Failed to fetch OHLCV after retries")
    
    async def health_check(self) -> Dict[str, Any]:
        """
        健康检查(包含故障转移统计) / Health check with failover stats
        """
        status = await super().health_check()
        status["failover_count"] = self._failover_count
        status["last_failover_time"] = (
            self._last_failover_time.isoformat() if self._last_failover_time else None
        )
        return status
