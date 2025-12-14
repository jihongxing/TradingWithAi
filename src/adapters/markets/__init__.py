"""
多市场数据适配器模块 / Multi-Market Data Adapter Module

提供统一的多市场数据访问接口
Provides unified multi-market data access interface
"""

from src.adapters.markets.interfaces import (
    MarketAdapterInterface,
    DataNormalizerInterface,
    CostModelInterface,
    MarketCalendarInterface,
    SymbolMapperInterface,
    DataQualityMonitorInterface,
    DataLineageInterface,
)
from src.adapters.markets.models import (
    MarketType,
    DataFrequency,
    FeeType,
    SlippageModelType,
    ImpactModelType,
    SessionType,
    QualityCheckType,
    OHLCVBar,
    MarketDepth,
    SymbolInfo,
    TradingSession,
    FeeStructure,
    CostModelConfig,
    CostEstimate,
    DataQualityReport,
    DataLineageRecord,
)
from src.adapters.markets.cn_stock import CNStockAdapter, CNStockAdapterWithFailover
from src.adapters.markets.us_stock import USStockAdapter, RateLimiter
from src.adapters.markets.crypto import CryptoAdapter, MultiExchangeCryptoAdapter

__all__ = [
    # Interfaces / 接口
    "MarketAdapterInterface",
    "DataNormalizerInterface",
    "CostModelInterface",
    "MarketCalendarInterface",
    "SymbolMapperInterface",
    "DataQualityMonitorInterface",
    "DataLineageInterface",
    # Enums / 枚举
    "MarketType",
    "DataFrequency",
    "FeeType",
    "SlippageModelType",
    "ImpactModelType",
    "SessionType",
    "QualityCheckType",
    # Models / 模型
    "OHLCVBar",
    "MarketDepth",
    "SymbolInfo",
    "TradingSession",
    "FeeStructure",
    "CostModelConfig",
    "CostEstimate",
    "DataQualityReport",
    "DataLineageRecord",
    # Adapters / 适配器
    "CNStockAdapter",
    "CNStockAdapterWithFailover",
    "USStockAdapter",
    "RateLimiter",
    "CryptoAdapter",
    "MultiExchangeCryptoAdapter",
]
