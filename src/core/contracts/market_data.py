"""
市场数据契约 / Market Data Contract

定义市场行情数据的标准格式
Defines standard format for market data
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any

from .base import SerializableMixin


@dataclass
class MarketData(SerializableMixin):
    """
    市场数据标准格式 / Standard Market Data Format
    
    用途: 统一所有数据源的行情数据格式
    Purpose: Unify market data format from all data sources
    
    Fields:
        symbol: 标的代码 / Symbol code (e.g., "AAPL", "600000.SH")
        timestamp: 数据时间戳(UTC) / Data timestamp (UTC)
        open: 开盘价 / Open price
        high: 最高价 / High price
        low: 最低价 / Low price
        close: 收盘价 / Close price
        volume: 成交量 / Volume
        source: 数据源标识 / Data source identifier
        version: 数据版本(DVC) / Data version (DVC)
        extra: 扩展字段 / Extended fields
        
    Example:
        >>> from datetime import datetime
        >>> data = MarketData(
        ...     symbol="AAPL",
        ...     timestamp=datetime.utcnow(),
        ...     open=150.0,
        ...     high=155.0,
        ...     low=149.0,
        ...     close=154.0,
        ...     volume=1000000.0,
        ...     source="yahoo",
        ...     version="v1.0"
        ... )
    """
    # 必填字段 / Required fields
    symbol: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    
    # 可选字段 / Optional fields
    source: str = ""
    version: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)
