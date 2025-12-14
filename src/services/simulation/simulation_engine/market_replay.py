"""
市场回放服务 / Market Replay Service

提供历史数据回放功能
Provides historical data replay functionality
"""
import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import AsyncIterator, Callable, Dict, Any, List, Optional
from uuid import UUID

logger = logging.getLogger(__name__)


class MarketReplayService:
    """
    市场回放服务 / Market Replay Service
    
    从历史数据源加载数据并按时间顺序回放
    Loads data from historical sources and replays in time order
    
    Features:
        - 从Parquet/DuckDB加载数据 / Load from Parquet/DuckDB
        - 时间顺序迭代 / Time-ordered iteration
        - 未来数据隔离 / Future data isolation
        - 回放速度控制(1x-100x) / Replay speed control (1x-100x)
        - 数据版本追踪 / Data version tracking
        
    Example:
        >>> replay = MarketReplayService()
        >>> await replay.load_data(
        ...     symbols=["000001.SZ"],
        ...     start_date=datetime(2023, 1, 1),
        ...     end_date=datetime(2023, 12, 31)
        ... )
        >>> async for bar in replay.iterate():
        ...     print(f"{bar['timestamp']}: {bar['symbol']} close={bar['close']}")
    """
    
    def __init__(
        self,
        data_source: Optional[Any] = None,
        speed_multiplier: float = 1.0
    ):
        """
        初始化市场回放服务 / Initialize market replay service
        
        Args:
            data_source: 数据源适配器 / Data source adapter
            speed_multiplier: 回放速度倍数 / Replay speed multiplier
        """
        self._data_source = data_source
        self._speed_multiplier = max(1.0, min(100.0, speed_multiplier))
        
        # 数据存储 / Data storage
        self._data: List[Dict[str, Any]] = []
        self._current_index: int = 0
        self._current_time: Optional[datetime] = None
        
        # 版本信息 / Version info
        self._data_version: Optional[str] = None
        self._symbols: List[str] = []
        self._start_date: Optional[datetime] = None
        self._end_date: Optional[datetime] = None
        
        # 状态 / State
        self._is_loaded: bool = False
        self._is_running: bool = False
        self._is_paused: bool = False
    
    async def load_data(
        self,
        symbols: List[str],
        start_date: datetime,
        end_date: datetime,
        data_version: Optional[str] = None,
        data: Optional[List[Dict[str, Any]]] = None
    ) -> int:
        """
        加载历史数据 / Load historical data
        
        Args:
            symbols: 标的列表 / Symbol list
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            data_version: 数据版本(DVC) / Data version (DVC)
            data: 预加载数据(可选，用于测试) / Preloaded data (optional)
            
        Returns:
            int: 加载的数据条数 / Number of records loaded
        """
        self._symbols = symbols
        self._start_date = start_date
        self._end_date = end_date
        self._data_version = data_version
        
        if data:
            # 使用预加载数据 / Use preloaded data
            self._data = data
        elif self._data_source:
            # 从数据源加载 / Load from data source
            self._data = await self._load_from_source(symbols, start_date, end_date)
        else:
            # 生成模拟数据 / Generate mock data
            self._data = self._generate_mock_data(symbols, start_date, end_date)
        
        # 按时间排序 / Sort by timestamp
        self._data.sort(key=lambda x: x.get("timestamp", datetime.min))
        
        self._current_index = 0
        self._is_loaded = True
        
        logger.info(
            f"Loaded {len(self._data)} bars for {len(symbols)} symbols "
            f"from {start_date} to {end_date}"
        )
        
        return len(self._data)
    
    async def _load_from_source(
        self,
        symbols: List[str],
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """
        从数据源加载数据 / Load data from source
        
        Args:
            symbols: 标的列表 / Symbol list
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            List[Dict[str, Any]]: 数据列表 / Data list
        """
        all_data = []
        
        for symbol in symbols:
            try:
                # 调用数据源适配器 / Call data source adapter
                data = await self._data_source.get_ohlcv(
                    symbol=symbol,
                    start_date=start_date,
                    end_date=end_date
                )
                all_data.extend(data)
            except Exception as e:
                logger.error(f"Failed to load data for {symbol}: {e}")
        
        return all_data
    
    def _generate_mock_data(
        self,
        symbols: List[str],
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """
        生成模拟数据(用于测试) / Generate mock data (for testing)
        
        Args:
            symbols: 标的列表 / Symbol list
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            List[Dict[str, Any]]: 模拟数据列表 / Mock data list
        """
        import random
        
        data = []
        
        for symbol in symbols:
            current_date = start_date
            price = 100.0 + random.uniform(-20, 20)
            
            while current_date <= end_date:
                # 跳过周末 / Skip weekends
                if current_date.weekday() < 5:
                    change = random.uniform(-0.03, 0.03)
                    open_price = price
                    close_price = price * (1 + change)
                    high_price = max(open_price, close_price) * (1 + random.uniform(0, 0.01))
                    low_price = min(open_price, close_price) * (1 - random.uniform(0, 0.01))
                    volume = random.uniform(1000000, 5000000)
                    
                    data.append({
                        "timestamp": current_date,
                        "symbol": symbol,
                        "open": round(open_price, 2),
                        "high": round(high_price, 2),
                        "low": round(low_price, 2),
                        "close": round(close_price, 2),
                        "volume": round(volume, 0),
                    })
                    
                    price = close_price
                
                current_date += timedelta(days=1)
        
        return data
    
    async def iterate(
        self,
        progress_callback: Optional[Callable[[int, int, datetime], None]] = None
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        按时间顺序迭代数据 / Iterate data in time order
        
        Args:
            progress_callback: 进度回调函数 / Progress callback
            
        Yields:
            Dict[str, Any]: 当前K线数据 / Current bar data
        """
        if not self._is_loaded:
            raise RuntimeError("Data not loaded. Call load_data() first.")
        
        self._is_running = True
        self._current_index = 0
        total_bars = len(self._data)
        last_timestamp: Optional[datetime] = None
        
        while self._current_index < total_bars and self._is_running:
            # 检查暂停 / Check pause
            while self._is_paused:
                await asyncio.sleep(0.1)
            
            bar = self._data[self._current_index]
            current_timestamp = bar.get("timestamp")
            self._current_time = current_timestamp
            
            # 模拟时间流逝(根据速度倍数) / Simulate time passing
            if last_timestamp and self._speed_multiplier < 100:
                time_diff = (current_timestamp - last_timestamp).total_seconds()
                sleep_time = time_diff / self._speed_multiplier
                if sleep_time > 0 and sleep_time < 1:
                    await asyncio.sleep(sleep_time)
            
            # 进度回调 / Progress callback
            if progress_callback:
                try:
                    progress_callback(self._current_index + 1, total_bars, current_timestamp)
                except Exception as e:
                    logger.warning(f"Progress callback error: {e}")
            
            yield bar
            
            last_timestamp = current_timestamp
            self._current_index += 1
        
        self._is_running = False
    
    def get_data_up_to(self, timestamp: datetime) -> List[Dict[str, Any]]:
        """
        获取指定时间之前的数据(未来数据隔离) / Get data up to timestamp (future isolation)
        
        Args:
            timestamp: 截止时间 / Cutoff timestamp
            
        Returns:
            List[Dict[str, Any]]: 历史数据列表 / Historical data list
        """
        return [
            bar for bar in self._data
            if bar.get("timestamp", datetime.max) <= timestamp
        ]
    
    def get_current_bar(self) -> Optional[Dict[str, Any]]:
        """
        获取当前K线 / Get current bar
        
        Returns:
            Optional[Dict[str, Any]]: 当前K线或None / Current bar or None
        """
        if 0 <= self._current_index < len(self._data):
            return self._data[self._current_index]
        return None
    
    def get_bars_for_symbol(
        self,
        symbol: str,
        up_to: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        获取指定标的的K线数据 / Get bars for specific symbol
        
        Args:
            symbol: 标的代码 / Symbol code
            up_to: 截止时间(可选) / Cutoff time (optional)
            
        Returns:
            List[Dict[str, Any]]: K线数据列表 / Bar data list
        """
        cutoff = up_to or self._current_time or datetime.max
        return [
            bar for bar in self._data
            if bar.get("symbol") == symbol and bar.get("timestamp", datetime.max) <= cutoff
        ]
    
    def set_speed(self, multiplier: float) -> None:
        """
        设置回放速度 / Set replay speed
        
        Args:
            multiplier: 速度倍数(1-100) / Speed multiplier (1-100)
        """
        self._speed_multiplier = max(1.0, min(100.0, multiplier))
        logger.info(f"Replay speed set to {self._speed_multiplier}x")
    
    def get_speed(self) -> float:
        """
        获取回放速度 / Get replay speed
        
        Returns:
            float: 速度倍数 / Speed multiplier
        """
        return self._speed_multiplier
    
    def pause(self) -> None:
        """暂停回放 / Pause replay"""
        self._is_paused = True
        logger.info("Replay paused")
    
    def resume(self) -> None:
        """恢复回放 / Resume replay"""
        self._is_paused = False
        logger.info("Replay resumed")
    
    def stop(self) -> None:
        """停止回放 / Stop replay"""
        self._is_running = False
        logger.info("Replay stopped")
    
    def reset(self) -> None:
        """重置回放 / Reset replay"""
        self._current_index = 0
        self._current_time = None
        self._is_running = False
        self._is_paused = False
        logger.info("Replay reset")
    
    @property
    def current_time(self) -> Optional[datetime]:
        """当前回放时间 / Current replay time"""
        return self._current_time
    
    @property
    def progress(self) -> float:
        """回放进度(0-100) / Replay progress (0-100)"""
        if not self._data:
            return 0.0
        return (self._current_index / len(self._data)) * 100
    
    @property
    def total_bars(self) -> int:
        """总K线数 / Total bar count"""
        return len(self._data)
    
    @property
    def processed_bars(self) -> int:
        """已处理K线数 / Processed bar count"""
        return self._current_index
    
    @property
    def data_version(self) -> Optional[str]:
        """数据版本 / Data version"""
        return self._data_version
    
    @property
    def is_running(self) -> bool:
        """是否运行中 / Is running"""
        return self._is_running
    
    @property
    def is_paused(self) -> bool:
        """是否暂停 / Is paused"""
        return self._is_paused
