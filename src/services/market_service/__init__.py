"""
市场服务模块 / Market Service Module

提供市场数据访问、标的映射、日历查询、质量监控、数据血缘等功能
Provides market data access, symbol mapping, calendar queries, 
quality monitoring, data lineage, etc.
"""

from src.services.market_service.repository import (
    MarketAdapterRepository,
    SymbolMappingRepository,
    CostModelRepository,
    MarketCalendarRepository,
    DataQualityRepository,
    DataLineageRepository,
)
from src.services.market_service.normalizer import DataNormalizer
from src.services.market_service.calendar import MarketCalendarService
from src.services.market_service.symbol_mapper import SymbolMapperService
from src.services.market_service.quality_monitor import DataQualityMonitor
from src.services.market_service.lineage import DataLineageService
from src.services.market_service.metrics import (
    MarketMetrics,
    HealthCheckService,
    metrics,
    health_service,
)

__all__ = [
    # Repositories / 仓储
    "MarketAdapterRepository",
    "SymbolMappingRepository",
    "CostModelRepository",
    "MarketCalendarRepository",
    "DataQualityRepository",
    "DataLineageRepository",
    # Services / 服务
    "DataNormalizer",
    "MarketCalendarService",
    "SymbolMapperService",
    "DataQualityMonitor",
    "DataLineageService",
    # Metrics / 指标
    "MarketMetrics",
    "HealthCheckService",
    "metrics",
    "health_service",
]
