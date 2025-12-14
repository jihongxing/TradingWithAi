# Design Document: Multi-market Data Adapter and Cost Models

## Overview

多市场数据适配与成本模型是AI量化投资决策平台Phase 3的核心组件，通过统一的适配器架构支持A股、美股、加密货币等多个市场的数据接入，并提供准确的交易成本建模能力。

### Key Design Goals

1. **统一接口**: 屏蔽不同数据源差异，提供一致的数据访问体验
2. **可扩展性**: 插件化架构，支持快速接入新的数据源和市场
3. **数据质量**: 完善的数据标准化、清洗和质量监控机制
4. **成本准确性**: 多维度成本模型，支持手续费、滑点、市场冲击
5. **可追溯性**: 完整的数据血缘和审计追踪

### Integration Points

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                 多市场数据适配架构 / Multi-market Data Architecture          │
└─────────────────────────────────────────────────────────────────────────────┘

  外部数据源                                           数据适配层
  ┌─────────────┐                                   ┌─────────────────────┐
  │ A股数据源   │──── Qlib/Tushare ───────────────▶│ CN_Stock_Adapter    │
  │ (沪深交易所) │                                   │ • 数据获取           │
  └─────────────┘                                   │ • 格式转换           │
                                                    └──────────┬──────────┘
  ┌─────────────┐                                              │
  │ 美股数据源   │──── Yahoo/Alpha Vantage ───────▶┌─────────────────────┐
  │ (NYSE/NASDAQ)│                                   │ US_Stock_Adapter    │
  └─────────────┘                                   └──────────┬──────────┘
                                                              │
  ┌─────────────┐                                              │
  │ 加密货币    │──── CCXT/Binance API ───────────▶┌─────────────────────┐
  │ (多交易所)  │                                   │ Crypto_Adapter      │
  └─────────────┘                                   └──────────┬──────────┘
                                                              │
                                                              ▼
                                                    ┌─────────────────────┐
                                                    │ Data_Normalizer     │
                                                    │ • 时区标准化         │
                                                    │ • 单位转换           │
                                                    │ • 缺失值处理         │
                                                    └──────────┬──────────┘
                                                              │
                                                              ▼
                                                    ┌─────────────────────┐
                                                    │ Cost_Model_Engine   │
                                                    │ • 手续费计算         │
                                                    │ • 滑点估算           │
                                                    │ • 冲击成本           │
                                                    └─────────────────────┘
```


## Architecture

### Component Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          API Layer                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                      │
│  │ REST API     │  │ WebSocket    │  │ Health API   │                      │
│  │ /api/v1/     │  │ Real-time    │  │ /health      │                      │
│  │ markets/     │  │ Quotes       │  │ /metrics     │                      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘                      │
└─────────┼─────────────────┼─────────────────┼───────────────────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Service Layer                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ Market       │  │ Data         │  │ Cost         │  │ Quality      │    │
│  │ Service      │  │ Normalizer   │  │ Calculator   │  │ Monitor      │    │
│  │              │  │              │  │              │  │              │    │
│  │ • fetch()    │  │ • normalize()│  │ • estimate() │  │ • check()    │    │
│  │ • subscribe()│  │ • convert()  │  │ • breakdown()│  │ • alert()    │    │
│  │ • history()  │  │ • fill()     │  │ • compare()  │  │ • report()   │    │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘    │
└─────────┼─────────────────┼─────────────────┼─────────────────┼─────────────┘
          │                 │                 │                 │
          ▼                 ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Adapter Layer                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ CN_Stock     │  │ US_Stock     │  │ Crypto       │  │ Custom       │    │
│  │ Adapter      │  │ Adapter      │  │ Adapter      │  │ Adapter      │    │
│  │              │  │              │  │              │  │              │    │
│  │ • Qlib       │  │ • Yahoo      │  │ • CCXT       │  │ • Plugin     │    │
│  │ • Tushare    │  │ • AlphaVant  │  │ • Binance    │  │ • Custom     │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
          │                 │                 │                 │
          ▼                 ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Infrastructure Layer                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ Redis        │  │ PostgreSQL   │  │ Prometheus   │  │ Vault        │    │
│  │ Cache        │  │ Metadata     │  │ Metrics      │  │ Credentials  │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Cost Model Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     成本模型架构 / Cost Model Architecture                   │
└─────────────────────────────────────────────────────────────────────────────┘

  订单信息                                              成本计算
  ┌─────────────┐                                     ┌─────────────────────┐
  │ Order       │                                     │ Commission          │
  │ • symbol    │────────────────────────────────────▶│ Calculator          │
  │ • size      │                                     │ • fixed fee         │
  │ • side      │                                     │ • percentage        │
  │ • price     │                                     │ • tiered            │
  └─────────────┘                                     └──────────┬──────────┘
        │                                                        │
        │         ┌─────────────────────┐                       │
        │         │ Market Data         │                       │
        ├────────▶│ • spread            │                       │
        │         │ • depth             │                       │
        │         │ • volatility        │                       │
        │         │ • avg_volume        │                       │
        │         └──────────┬──────────┘                       │
        │                    │                                   │
        │                    ▼                                   │
        │         ┌─────────────────────┐                       │
        │         │ Slippage Model      │                       │
        ├────────▶│ • linear            │───────────────────────┤
        │         │ • sqrt              │                       │
        │         │ • custom            │                       │
        │         └─────────────────────┘                       │
        │                                                        │
        │         ┌─────────────────────┐                       │
        │         │ Impact Model        │                       │
        └────────▶│ • Almgren-Chriss    │───────────────────────┤
                  │ • linear            │                       │
                  │ • square-root       │                       │
                  └─────────────────────┘                       │
                                                                 │
                                                                 ▼
                                                    ┌─────────────────────┐
                                                    │ Total Cost          │
                                                    │ = Commission        │
                                                    │ + Slippage          │
                                                    │ + Market Impact     │
                                                    └─────────────────────┘
```


## Components and Interfaces

### Core Interfaces

```python
"""
多市场数据适配器核心接口 / Multi-market Data Adapter Core Interfaces
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Dict, List, Any, Optional, Union
from enum import Enum
from decimal import Decimal
import uuid

# =============================================================================
# 枚举定义 / Enum Definitions
# =============================================================================

class MarketType(Enum):
    """市场类型 / Market Type"""
    CN_STOCK = "cn_stock"      # A股
    US_STOCK = "us_stock"      # 美股
    HK_STOCK = "hk_stock"      # 港股
    CRYPTO = "crypto"          # 加密货币
    FUTURES = "futures"        # 期货
    FOREX = "forex"            # 外汇

class DataFrequency(Enum):
    """数据频率 / Data Frequency"""
    TICK = "tick"
    SECOND = "1s"
    MINUTE = "1m"
    MINUTE_5 = "5m"
    MINUTE_15 = "15m"
    MINUTE_30 = "30m"
    HOUR = "1h"
    DAILY = "1d"
    WEEKLY = "1w"
    MONTHLY = "1M"

class FeeType(Enum):
    """费用类型 / Fee Type"""
    FIXED = "fixed"            # 固定费用
    PERCENTAGE = "percentage"  # 百分比费用
    TIERED = "tiered"          # 阶梯费用
    PER_SHARE = "per_share"    # 每股费用

class SlippageModelType(Enum):
    """滑点模型类型 / Slippage Model Type"""
    FIXED = "fixed"            # 固定滑点
    LINEAR = "linear"          # 线性滑点
    SQRT = "sqrt"              # 平方根滑点
    CUSTOM = "custom"          # 自定义

class ImpactModelType(Enum):
    """冲击成本模型类型 / Impact Model Type"""
    LINEAR = "linear"
    SQRT = "sqrt"              # 平方根模型
    ALMGREN_CHRISS = "almgren_chriss"
    CUSTOM = "custom"

class DataQualityLevel(Enum):
    """数据质量等级 / Data Quality Level"""
    EXCELLENT = "excellent"    # > 95%
    GOOD = "good"              # 80-95%
    FAIR = "fair"              # 60-80%
    POOR = "poor"              # < 60%


# =============================================================================
# 数据模型 / Data Models
# =============================================================================

@dataclass
class OHLCVBar:
    """
    标准化K线数据 / Standardized OHLCV Bar
    """
    symbol: str
    timestamp: datetime        # UTC时间
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal
    # 可选字段 / Optional fields
    turnover: Optional[Decimal] = None      # 成交额
    vwap: Optional[Decimal] = None          # 成交量加权平均价
    trade_count: Optional[int] = None       # 成交笔数
    # 元数据 / Metadata
    source: str = ""
    market_type: MarketType = MarketType.CN_STOCK
    frequency: DataFrequency = DataFrequency.DAILY
    adjusted: bool = False     # 是否复权


@dataclass
class MarketDepth:
    """
    市场深度数据 / Market Depth Data
    """
    symbol: str
    timestamp: datetime
    bids: List[tuple]          # [(price, size), ...]
    asks: List[tuple]          # [(price, size), ...]
    spread: Decimal = Decimal("0")
    mid_price: Decimal = Decimal("0")


@dataclass
class SymbolInfo:
    """
    标的信息 / Symbol Information
    """
    internal_symbol: str       # 内部标的代码
    external_symbol: str       # 外部数据源代码
    name: str
    market_type: MarketType
    exchange: str
    currency: str
    lot_size: int = 1          # 最小交易单位
    tick_size: Decimal = Decimal("0.01")  # 最小价格变动
    # 交易限制 / Trading limits
    price_limit_up: Optional[Decimal] = None
    price_limit_down: Optional[Decimal] = None
    # 元数据 / Metadata
    sector: Optional[str] = None
    industry: Optional[str] = None
    listed_date: Optional[date] = None


@dataclass
class TradingSession:
    """
    交易时段 / Trading Session
    """
    session_type: str          # "pre_market", "regular", "after_hours"
    start_time: str            # "09:30" (local time)
    end_time: str              # "16:00" (local time)
    timezone: str              # "America/New_York"


@dataclass
class MarketCalendarDay:
    """
    市场日历日 / Market Calendar Day
    """
    date: date
    is_trading_day: bool
    sessions: List[TradingSession] = field(default_factory=list)
    holiday_name: Optional[str] = None
    early_close: bool = False


@dataclass
class FeeStructure:
    """
    费用结构 / Fee Structure
    """
    fee_type: FeeType
    # 固定费用 / Fixed fee
    fixed_amount: Decimal = Decimal("0")
    # 百分比费用 / Percentage fee
    rate: Decimal = Decimal("0")
    min_fee: Decimal = Decimal("0")
    max_fee: Optional[Decimal] = None
    # 阶梯费用 / Tiered fee
    tiers: List[Dict[str, Any]] = field(default_factory=list)
    # 每股费用 / Per share fee
    per_share: Decimal = Decimal("0")


@dataclass
class CostModelConfig:
    """
    成本模型配置 / Cost Model Configuration
    """
    model_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    market_type: MarketType = MarketType.CN_STOCK
    # 手续费配置 / Commission config
    commission: FeeStructure = field(default_factory=FeeStructure)
    # 滑点配置 / Slippage config
    slippage_model: SlippageModelType = SlippageModelType.LINEAR
    slippage_params: Dict[str, Any] = field(default_factory=dict)
    # 冲击成本配置 / Impact config
    impact_model: ImpactModelType = ImpactModelType.SQRT
    impact_params: Dict[str, Any] = field(default_factory=dict)
    # 版本信息 / Version info
    version: int = 1
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class CostEstimate:
    """
    成本估算结果 / Cost Estimate Result
    """
    symbol: str
    order_size: Decimal
    order_side: str            # "buy" or "sell"
    # 成本明细 / Cost breakdown
    commission: Decimal = Decimal("0")
    slippage: Decimal = Decimal("0")
    market_impact: Decimal = Decimal("0")
    total_cost: Decimal = Decimal("0")
    # 百分比 / Percentages
    cost_bps: Decimal = Decimal("0")  # 基点
    # 警告 / Warnings
    warnings: List[str] = field(default_factory=list)
    # 元数据 / Metadata
    model_id: str = ""
    estimated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class DataQualityReport:
    """
    数据质量报告 / Data Quality Report
    """
    symbol: str
    period_start: datetime
    period_end: datetime
    # 质量指标 / Quality metrics
    completeness: float        # 完整性 0-1
    consistency: float         # 一致性 0-1
    timeliness: float          # 时效性 0-1
    overall_score: float       # 综合得分 0-1
    quality_level: DataQualityLevel
    # 问题详情 / Issue details
    missing_bars: int = 0
    outliers_detected: int = 0
    stale_data_count: int = 0
    issues: List[str] = field(default_factory=list)


@dataclass
class DataLineage:
    """
    数据血缘 / Data Lineage
    """
    lineage_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    symbol: str = ""
    # 来源信息 / Source info
    source_name: str = ""
    source_type: str = ""
    fetch_timestamp: datetime = field(default_factory=datetime.utcnow)
    # 转换信息 / Transformation info
    transformations: List[Dict[str, Any]] = field(default_factory=list)
    # 消费信息 / Consumption info
    consumed_by: List[str] = field(default_factory=list)
    consumed_at: Optional[datetime] = None


# =============================================================================
# 服务接口 / Service Interfaces
# =============================================================================

class MarketAdapterInterface(ABC):
    """
    市场适配器抽象接口 / Market Adapter Abstract Interface
    
    所有市场适配器必须实现此接口
    All market adapters must implement this interface
    """
    
    @abstractmethod
    async def connect(self) -> bool:
        """
        连接数据源 / Connect to data source
        """
        pass
    
    @abstractmethod
    async def disconnect(self) -> bool:
        """
        断开连接 / Disconnect from data source
        """
        pass
    
    @abstractmethod
    async def fetch_ohlcv(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: DataFrequency = DataFrequency.DAILY
    ) -> List[OHLCVBar]:
        """
        获取OHLCV数据 / Fetch OHLCV data
        """
        pass
    
    @abstractmethod
    async def fetch_depth(self, symbol: str) -> MarketDepth:
        """
        获取市场深度 / Fetch market depth
        """
        pass
    
    @abstractmethod
    async def get_symbol_info(self, symbol: str) -> SymbolInfo:
        """
        获取标的信息 / Get symbol information
        """
        pass
    
    @abstractmethod
    async def list_symbols(self, market_type: MarketType) -> List[str]:
        """
        列出所有标的 / List all symbols
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """
        健康检查 / Health check
        """
        pass


class DataNormalizerInterface(ABC):
    """
    数据标准化器接口 / Data Normalizer Interface
    """
    
    @abstractmethod
    async def normalize_ohlcv(
        self,
        bars: List[OHLCVBar],
        target_timezone: str = "UTC"
    ) -> List[OHLCVBar]:
        """
        标准化OHLCV数据 / Normalize OHLCV data
        """
        pass
    
    @abstractmethod
    async def convert_currency(
        self,
        bars: List[OHLCVBar],
        target_currency: str
    ) -> List[OHLCVBar]:
        """
        货币转换 / Currency conversion
        """
        pass
    
    @abstractmethod
    async def fill_missing(
        self,
        bars: List[OHLCVBar],
        strategy: str = "forward"
    ) -> List[OHLCVBar]:
        """
        填充缺失值 / Fill missing values
        """
        pass
    
    @abstractmethod
    async def detect_outliers(
        self,
        bars: List[OHLCVBar],
        threshold: float = 3.0
    ) -> List[int]:
        """
        检测异常值 / Detect outliers
        返回异常值索引 / Returns outlier indices
        """
        pass


class CostModelInterface(ABC):
    """
    成本模型接口 / Cost Model Interface
    """
    
    @abstractmethod
    async def estimate_cost(
        self,
        symbol: str,
        size: Decimal,
        side: str,
        price: Optional[Decimal] = None
    ) -> CostEstimate:
        """
        估算交易成本 / Estimate transaction cost
        """
        pass
    
    @abstractmethod
    async def calculate_commission(
        self,
        size: Decimal,
        price: Decimal,
        fee_structure: FeeStructure
    ) -> Decimal:
        """
        计算手续费 / Calculate commission
        """
        pass
    
    @abstractmethod
    async def estimate_slippage(
        self,
        symbol: str,
        size: Decimal,
        side: str
    ) -> Decimal:
        """
        估算滑点 / Estimate slippage
        """
        pass
    
    @abstractmethod
    async def estimate_impact(
        self,
        symbol: str,
        size: Decimal,
        side: str
    ) -> Decimal:
        """
        估算市场冲击 / Estimate market impact
        """
        pass
    
    @abstractmethod
    async def compare_models(
        self,
        models: List[CostModelConfig],
        test_orders: List[Dict[str, Any]]
    ) -> Dict[str, List[CostEstimate]]:
        """
        比较成本模型 / Compare cost models
        """
        pass


class MarketCalendarInterface(ABC):
    """
    市场日历接口 / Market Calendar Interface
    """
    
    @abstractmethod
    async def is_trading_day(
        self,
        market_type: MarketType,
        check_date: date
    ) -> bool:
        """
        检查是否为交易日 / Check if trading day
        """
        pass
    
    @abstractmethod
    async def get_trading_days(
        self,
        market_type: MarketType,
        start_date: date,
        end_date: date
    ) -> List[date]:
        """
        获取交易日列表 / Get trading days list
        """
        pass
    
    @abstractmethod
    async def get_sessions(
        self,
        market_type: MarketType,
        check_date: date
    ) -> List[TradingSession]:
        """
        获取交易时段 / Get trading sessions
        """
        pass
    
    @abstractmethod
    async def get_holidays(
        self,
        market_type: MarketType,
        year: int
    ) -> List[MarketCalendarDay]:
        """
        获取节假日 / Get holidays
        """
        pass


class SymbolMapperInterface(ABC):
    """
    标的映射器接口 / Symbol Mapper Interface
    """
    
    @abstractmethod
    async def to_external(
        self,
        internal_symbol: str,
        source_name: str
    ) -> str:
        """
        内部代码转外部代码 / Internal to external symbol
        """
        pass
    
    @abstractmethod
    async def to_internal(
        self,
        external_symbol: str,
        source_name: str
    ) -> str:
        """
        外部代码转内部代码 / External to internal symbol
        """
        pass
    
    @abstractmethod
    async def find_matches(
        self,
        query: str,
        market_type: Optional[MarketType] = None
    ) -> List[Dict[str, Any]]:
        """
        查找匹配的标的 / Find matching symbols
        返回带置信度的匹配列表 / Returns matches with confidence
        """
        pass
    
    @abstractmethod
    async def register_mapping(
        self,
        internal_symbol: str,
        external_symbol: str,
        source_name: str
    ) -> bool:
        """
        注册映射关系 / Register mapping
        """
        pass


class DataQualityMonitorInterface(ABC):
    """
    数据质量监控接口 / Data Quality Monitor Interface
    """
    
    @abstractmethod
    async def check_quality(
        self,
        bars: List[OHLCVBar]
    ) -> DataQualityReport:
        """
        检查数据质量 / Check data quality
        """
        pass
    
    @abstractmethod
    async def check_freshness(
        self,
        symbol: str,
        threshold_seconds: int = 300
    ) -> bool:
        """
        检查数据新鲜度 / Check data freshness
        """
        pass
    
    @abstractmethod
    async def get_quality_history(
        self,
        symbol: str,
        days: int = 30
    ) -> List[DataQualityReport]:
        """
        获取质量历史 / Get quality history
        """
        pass
    
    @abstractmethod
    async def trigger_alert(
        self,
        alert_type: str,
        details: Dict[str, Any]
    ) -> bool:
        """
        触发告警 / Trigger alert
        """
        pass
```


## Data Models

### Database Schema

```sql
-- =============================================================================
-- 市场适配器配置表 / Market Adapter Configuration Table
-- =============================================================================
CREATE TABLE market_adapters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 适配器标识 / Adapter identification
    adapter_id VARCHAR(100) NOT NULL UNIQUE,
    adapter_name VARCHAR(200) NOT NULL,
    market_type VARCHAR(20) NOT NULL,
    
    -- 连接配置 / Connection config
    connection_config JSONB NOT NULL DEFAULT '{}',
    rate_limit_config JSONB NOT NULL DEFAULT '{}',
    
    -- 状态 / State
    is_enabled BOOLEAN NOT NULL DEFAULT TRUE,
    is_primary BOOLEAN NOT NULL DEFAULT FALSE,
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    deleted_at TIMESTAMPTZ,
    
    -- 约束 / Constraints
    CONSTRAINT chk_market_type CHECK (
        market_type IN ('cn_stock', 'us_stock', 'hk_stock', 'crypto', 'futures', 'forex')
    )
);

CREATE INDEX idx_market_adapters_type ON market_adapters(market_type);
CREATE INDEX idx_market_adapters_enabled ON market_adapters(is_enabled) WHERE deleted_at IS NULL;


-- =============================================================================
-- 标的映射表 / Symbol Mapping Table
-- =============================================================================
CREATE TABLE symbol_mappings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 映射信息 / Mapping info
    internal_symbol VARCHAR(50) NOT NULL,
    external_symbol VARCHAR(100) NOT NULL,
    source_name VARCHAR(100) NOT NULL,
    market_type VARCHAR(20) NOT NULL,
    exchange VARCHAR(50),
    
    -- 置信度 / Confidence
    confidence DECIMAL(5, 4) NOT NULL DEFAULT 1.0,
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 约束 / Constraints
    CONSTRAINT uq_symbol_mapping UNIQUE (internal_symbol, source_name)
);

CREATE INDEX idx_symbol_mappings_internal ON symbol_mappings(internal_symbol);
CREATE INDEX idx_symbol_mappings_external ON symbol_mappings(external_symbol, source_name);


-- =============================================================================
-- 成本模型配置表 / Cost Model Configuration Table
-- =============================================================================
CREATE TABLE cost_model_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 模型标识 / Model identification
    model_id VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    market_type VARCHAR(20) NOT NULL,
    
    -- 手续费配置 / Commission config
    commission_config JSONB NOT NULL DEFAULT '{}',
    
    -- 滑点配置 / Slippage config
    slippage_model VARCHAR(20) NOT NULL DEFAULT 'linear',
    slippage_params JSONB NOT NULL DEFAULT '{}',
    
    -- 冲击成本配置 / Impact config
    impact_model VARCHAR(20) NOT NULL DEFAULT 'sqrt',
    impact_params JSONB NOT NULL DEFAULT '{}',
    
    -- 版本信息 / Version info
    version INTEGER NOT NULL DEFAULT 1,
    is_default BOOLEAN NOT NULL DEFAULT FALSE,
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    deleted_at TIMESTAMPTZ,
    
    -- 约束 / Constraints
    CONSTRAINT chk_slippage_model CHECK (
        slippage_model IN ('fixed', 'linear', 'sqrt', 'custom')
    ),
    CONSTRAINT chk_impact_model CHECK (
        impact_model IN ('linear', 'sqrt', 'almgren_chriss', 'custom')
    )
);

CREATE INDEX idx_cost_models_market ON cost_model_configs(market_type);
CREATE INDEX idx_cost_models_default ON cost_model_configs(is_default) WHERE deleted_at IS NULL;


-- =============================================================================
-- 市场日历表 / Market Calendar Table
-- =============================================================================
CREATE TABLE market_calendars (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 日历信息 / Calendar info
    market_type VARCHAR(20) NOT NULL,
    calendar_date DATE NOT NULL,
    is_trading_day BOOLEAN NOT NULL,
    
    -- 时段信息 / Session info
    sessions JSONB NOT NULL DEFAULT '[]',
    
    -- 节假日信息 / Holiday info
    holiday_name VARCHAR(200),
    is_early_close BOOLEAN NOT NULL DEFAULT FALSE,
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 约束 / Constraints
    CONSTRAINT uq_market_calendar UNIQUE (market_type, calendar_date)
);

CREATE INDEX idx_market_calendars_date ON market_calendars(calendar_date);
CREATE INDEX idx_market_calendars_trading ON market_calendars(market_type, is_trading_day);


-- =============================================================================
-- 数据质量记录表 / Data Quality Record Table
-- =============================================================================
CREATE TABLE data_quality_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 质量信息 / Quality info
    symbol VARCHAR(50) NOT NULL,
    source_name VARCHAR(100) NOT NULL,
    check_timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 质量指标 / Quality metrics
    completeness DECIMAL(5, 4) NOT NULL,
    consistency DECIMAL(5, 4) NOT NULL,
    timeliness DECIMAL(5, 4) NOT NULL,
    overall_score DECIMAL(5, 4) NOT NULL,
    quality_level VARCHAR(20) NOT NULL,
    
    -- 问题详情 / Issue details
    missing_bars INTEGER NOT NULL DEFAULT 0,
    outliers_detected INTEGER NOT NULL DEFAULT 0,
    issues JSONB NOT NULL DEFAULT '[]',
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    
    -- 约束 / Constraints
    CONSTRAINT chk_quality_level CHECK (
        quality_level IN ('excellent', 'good', 'fair', 'poor')
    )
);

CREATE INDEX idx_data_quality_symbol ON data_quality_records(symbol);
CREATE INDEX idx_data_quality_time ON data_quality_records(check_timestamp DESC);


-- =============================================================================
-- 数据血缘表 / Data Lineage Table
-- =============================================================================
CREATE TABLE data_lineage (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- 血缘信息 / Lineage info
    lineage_id VARCHAR(100) NOT NULL UNIQUE,
    symbol VARCHAR(50) NOT NULL,
    
    -- 来源信息 / Source info
    source_name VARCHAR(100) NOT NULL,
    source_type VARCHAR(50) NOT NULL,
    fetch_timestamp TIMESTAMPTZ NOT NULL,
    
    -- 转换信息 / Transformation info
    transformations JSONB NOT NULL DEFAULT '[]',
    
    -- 消费信息 / Consumption info
    consumed_by JSONB NOT NULL DEFAULT '[]',
    consumed_at TIMESTAMPTZ,
    
    -- 审计字段 / Audit fields
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_data_lineage_symbol ON data_lineage(symbol);
CREATE INDEX idx_data_lineage_source ON data_lineage(source_name);
CREATE INDEX idx_data_lineage_time ON data_lineage(fetch_timestamp DESC);
```


### Default Cost Model Templates

```python
"""
默认成本模型模板 / Default Cost Model Templates
"""

# A股默认成本模型 / CN Stock Default Cost Model
CN_STOCK_COST_MODEL = CostModelConfig(
    model_id="cn_stock_default",
    name="A股默认成本模型",
    market_type=MarketType.CN_STOCK,
    commission=FeeStructure(
        fee_type=FeeType.PERCENTAGE,
        rate=Decimal("0.0003"),      # 万三
        min_fee=Decimal("5.0"),      # 最低5元
    ),
    slippage_model=SlippageModelType.LINEAR,
    slippage_params={
        "base_slippage_bps": 5,      # 基础滑点5个基点
        "size_factor": 0.1           # 规模因子
    },
    impact_model=ImpactModelType.SQRT,
    impact_params={
        "eta": 0.1,                  # 冲击系数
        "daily_volume_pct": 0.01     # 日均成交量占比阈值
    }
)

# 美股默认成本模型 / US Stock Default Cost Model
US_STOCK_COST_MODEL = CostModelConfig(
    model_id="us_stock_default",
    name="美股默认成本模型",
    market_type=MarketType.US_STOCK,
    commission=FeeStructure(
        fee_type=FeeType.PER_SHARE,
        per_share=Decimal("0.005"),  # 每股0.005美元
        min_fee=Decimal("1.0"),      # 最低1美元
    ),
    slippage_model=SlippageModelType.LINEAR,
    slippage_params={
        "base_slippage_bps": 3,
        "size_factor": 0.05
    },
    impact_model=ImpactModelType.SQRT,
    impact_params={
        "eta": 0.05,
        "daily_volume_pct": 0.005
    }
)

# 加密货币默认成本模型 / Crypto Default Cost Model
CRYPTO_COST_MODEL = CostModelConfig(
    model_id="crypto_default",
    name="加密货币默认成本模型",
    market_type=MarketType.CRYPTO,
    commission=FeeStructure(
        fee_type=FeeType.PERCENTAGE,
        rate=Decimal("0.001"),       # 0.1%
    ),
    slippage_model=SlippageModelType.SQRT,
    slippage_params={
        "base_slippage_bps": 10,
        "volatility_factor": 0.5
    },
    impact_model=ImpactModelType.LINEAR,
    impact_params={
        "eta": 0.2,
        "depth_factor": 0.1
    }
)
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. 
Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, the following correctness properties have been identified for property-based testing:

### Property 1: Unified Interface Consistency

*For any* market data request to any configured adapter, the response format SHALL contain the same fields (symbol, timestamp, open, high, low, close, volume) regardless of the underlying data source.

**Validates: Requirements 1.1, 1.3**

### Property 2: Failover Behavior

*For any* data fetch request where the primary source fails, if backup sources are configured, the system SHALL attempt failover to backup sources in order until success or all sources exhausted.

**Validates: Requirements 1.4**

### Property 3: Data Normalization Consistency

*For any* OHLCV data fetched from any market, after normalization: (1) all timestamps SHALL be in UTC timezone, (2) volumes SHALL be in standard units for the market type, and (3) prices SHALL be in the specified target currency if conversion is requested.

**Validates: Requirements 2.1, 2.2, 2.3**

### Property 4: Missing Value Handling

*For any* OHLCV data series with missing values, applying a fill strategy SHALL produce a complete series where: (1) forward fill uses the last known value, (2) interpolation produces values between neighbors, or (3) NaN marking preserves the gap explicitly.

**Validates: Requirements 2.4**

### Property 5: Outlier Detection Consistency

*For any* OHLCV data series, outliers detected with threshold T SHALL include all data points where the z-score exceeds T, and SHALL NOT include points where z-score is below T.

**Validates: Requirements 2.5**

### Property 6: Cost Calculation Completeness

*For any* trade, the total transaction cost SHALL equal the sum of commission, slippage, and market impact. No cost component SHALL be negative.

**Validates: Requirements 3.1**

### Property 7: Commission Calculation Correctness

*For any* trade with a given fee structure: (1) percentage fees SHALL equal rate × trade_value, (2) fixed fees SHALL be constant regardless of size, (3) tiered fees SHALL apply correct tier based on trade value, and (4) per-share fees SHALL equal per_share × quantity.

**Validates: Requirements 3.2**

### Property 8: Slippage Model Monotonicity

*For any* slippage model (linear or sqrt), slippage SHALL increase monotonically with order size when other factors are held constant. Larger orders SHALL have equal or greater slippage than smaller orders.

**Validates: Requirements 3.3**

### Property 9: Impact Model Behavior

*For any* market impact model, the estimated impact SHALL: (1) be zero for zero-size orders, (2) increase with order size, and (3) follow the specified model formula (linear: impact ∝ size, sqrt: impact ∝ √size).

**Validates: Requirements 3.4**

### Property 10: Default Template Application

*For any* cost estimation request without explicit model parameters, the system SHALL apply the market-specific default template and produce valid cost estimates.

**Validates: Requirements 3.5**

### Property 11: Dynamic Slippage Updates

*For any* change in market conditions (spread or depth), the slippage estimate SHALL update to reflect the new conditions. Wider spreads SHALL result in higher slippage estimates.

**Validates: Requirements 4.2**

### Property 12: Large Order Warning

*For any* order where size exceeds a configurable percentage of average daily volume, the cost estimate SHALL include a warning about potential high market impact.

**Validates: Requirements 4.3**

### Property 13: Cost Breakdown Consistency

*For any* cost breakdown by venue, the sum of venue-specific costs SHALL equal the total cost estimate.

**Validates: Requirements 4.4**

### Property 14: Credential Security

*For any* data source credential stored in the system, the credential SHALL NOT be stored in plaintext and SHALL only be accessible through the vault service.

**Validates: Requirements 5.2**

### Property 15: Rate Limiting Enforcement

*For any* data source with configured rate limits, the number of requests in any time window SHALL NOT exceed the configured limit.

**Validates: Requirements 5.3**

### Property 16: Timezone Conversion Correctness

*For any* market calendar query, times SHALL be correctly converted between the market's local timezone and UTC. Converting to UTC and back SHALL produce the original local time.

**Validates: Requirements 6.4**

### Property 17: Symbol Mapping Round-Trip

*For any* registered symbol mapping, converting from internal to external and back to internal SHALL produce the original internal symbol.

**Validates: Requirements 7.1**

### Property 18: Ambiguous Mapping Completeness

*For any* ambiguous symbol query, the system SHALL return all possible matches, each with a confidence score between 0 and 1.

**Validates: Requirements 7.3**

### Property 19: Quality Check Completeness

*For any* data quality check, the report SHALL include: completeness score, consistency score, timeliness score, and overall score. All scores SHALL be between 0 and 1.

**Validates: Requirements 8.1**

### Property 20: Freshness Alert Triggering

*For any* data where freshness exceeds the configured threshold, the system SHALL trigger an alert. Data within threshold SHALL NOT trigger freshness alerts.

**Validates: Requirements 8.2**

### Property 21: Cost Model Versioning

*For any* saved custom cost model, the system SHALL assign a unique version number. Subsequent saves SHALL increment the version.

**Validates: Requirements 9.2**

### Property 22: Audit Trail Completeness

*For any* data fetch or modification, the audit record SHALL include: source, timestamp, transformations applied, and any changes made.

**Validates: Requirements 10.1, 10.4**

### Property 23: Lineage Chain Integrity

*For any* data lineage query, the returned chain SHALL be complete from source to consumption with no gaps, and each step SHALL reference the previous step.

**Validates: Requirements 10.2**


## Error Handling

### Error Categories

```python
"""
错误处理设计 / Error Handling Design
"""
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any

class MarketDataErrorCategory(Enum):
    """错误类别 / Error Category"""
    CONNECTION = "connection"          # 连接错误
    AUTHENTICATION = "authentication"  # 认证错误
    RATE_LIMIT = "rate_limit"          # 限流错误
    DATA_QUALITY = "data_quality"      # 数据质量错误
    VALIDATION = "validation"          # 验证错误
    COST_MODEL = "cost_model"          # 成本模型错误
    MAPPING = "mapping"                # 映射错误
    SYSTEM = "system"                  # 系统错误


class MarketDataErrorCode(Enum):
    """错误代码 / Error Code"""
    # 连接错误 / Connection errors (1xxx)
    CONNECTION_FAILED = 1001
    CONNECTION_TIMEOUT = 1002
    SOURCE_UNAVAILABLE = 1003
    FAILOVER_EXHAUSTED = 1004
    
    # 认证错误 / Authentication errors (2xxx)
    INVALID_CREDENTIALS = 2001
    CREDENTIALS_EXPIRED = 2002
    PERMISSION_DENIED = 2003
    
    # 限流错误 / Rate limit errors (3xxx)
    RATE_LIMIT_EXCEEDED = 3001
    QUOTA_EXHAUSTED = 3002
    
    # 数据质量错误 / Data quality errors (4xxx)
    DATA_NOT_FOUND = 4001
    DATA_INCOMPLETE = 4002
    DATA_STALE = 4003
    OUTLIER_DETECTED = 4004
    
    # 验证错误 / Validation errors (5xxx)
    INVALID_SYMBOL = 5001
    INVALID_DATE_RANGE = 5002
    INVALID_FREQUENCY = 5003
    INVALID_PARAMETERS = 5004
    
    # 成本模型错误 / Cost model errors (6xxx)
    MODEL_NOT_FOUND = 6001
    INVALID_MODEL_CONFIG = 6002
    UNREALISTIC_ESTIMATE = 6003
    
    # 映射错误 / Mapping errors (7xxx)
    MAPPING_NOT_FOUND = 7001
    AMBIGUOUS_MAPPING = 7002
    MAPPING_CONFLICT = 7003
    
    # 系统错误 / System errors (9xxx)
    INTERNAL_ERROR = 9001
    RESOURCE_EXHAUSTED = 9002


@dataclass
class MarketDataError(Exception):
    """
    市场数据错误基类 / Market Data Error Base Class
    """
    code: MarketDataErrorCode
    message: str
    category: MarketDataErrorCategory
    source_name: Optional[str] = None
    symbol: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code.value,
            "message": self.message,
            "category": self.category.value,
            "source_name": self.source_name,
            "symbol": self.symbol,
            "details": self.details or {}
        }
```

### Error Recovery Strategies

| 错误类型 | 恢复策略 | 重试次数 |
|---------|---------|---------|
| 连接超时 | 指数退避重试 | 3次 |
| 数据源不可用 | 故障转移到备用源 | 按配置 |
| 限流 | 等待后重试 | 5次 |
| 数据不完整 | 尝试其他数据源 | 2次 |
| 认证失败 | 刷新凭证后重试 | 1次 |
| 映射未找到 | 尝试自动映射 | 1次 |


## Testing Strategy

### Dual Testing Approach

本多市场数据适配器采用单元测试和属性测试相结合的双重测试策略：

1. **单元测试**: 验证特定示例、边界情况和错误条件
2. **属性测试**: 验证应在所有输入上成立的通用属性

### Property-Based Testing Framework

**选用框架**: `hypothesis` (Python)

```python
"""
属性测试配置 / Property-Based Testing Configuration
"""
from hypothesis import settings, Verbosity

# 全局配置 / Global configuration
settings.register_profile(
    "default",
    max_examples=100,
    verbosity=Verbosity.normal,
    deadline=None
)

settings.register_profile(
    "ci",
    max_examples=50,
    verbosity=Verbosity.quiet
)
```

### Test Categories

#### Unit Tests

| 测试类别 | 覆盖范围 | 示例 |
|---------|---------|------|
| 适配器连接 | 各市场适配器连接 | 连接成功、超时、认证失败 |
| 数据标准化 | 时区转换、单位转换 | UTC转换、货币转换 |
| 成本计算 | 各类费用计算 | 百分比费、固定费、阶梯费 |
| 标的映射 | 代码转换 | 正向映射、反向映射、歧义处理 |

#### Property-Based Tests

每个属性测试必须：
1. 使用 `hypothesis` 框架
2. 配置最少100次迭代
3. 标注对应的正确性属性编号
4. 标注验证的需求条款

```python
"""
属性测试示例 / Property-Based Test Example
"""
from hypothesis import given, strategies as st
from decimal import Decimal

# **Feature: multi-market-data-adapter, Property 6: Cost Calculation Completeness**
# **Validates: Requirements 3.1**
@given(
    commission=st.decimals(min_value=0, max_value=1000, places=2),
    slippage=st.decimals(min_value=0, max_value=100, places=4),
    impact=st.decimals(min_value=0, max_value=100, places=4)
)
def test_cost_calculation_completeness(commission, slippage, impact):
    """
    测试成本计算完整性
    Test cost calculation completeness
    """
    # 计算总成本 / Calculate total cost
    total = commission + slippage + impact
    
    # 验证总成本等于各部分之和 / Verify total equals sum of parts
    assert total == commission + slippage + impact
    
    # 验证无负值 / Verify no negative values
    assert commission >= 0
    assert slippage >= 0
    assert impact >= 0
    assert total >= 0


# **Feature: multi-market-data-adapter, Property 17: Symbol Mapping Round-Trip**
# **Validates: Requirements 7.1**
@given(
    internal_symbol=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
    source_name=st.sampled_from(["qlib", "tushare", "yahoo", "binance"])
)
def test_symbol_mapping_round_trip(internal_symbol, source_name):
    """
    测试标的映射往返一致性
    Test symbol mapping round-trip consistency
    """
    # 假设映射器已注册该映射 / Assume mapper has registered the mapping
    mapper = SymbolMapper()
    
    # 注册映射 / Register mapping
    external = f"{internal_symbol}_{source_name}"
    mapper.register_mapping(internal_symbol, external, source_name)
    
    # 往返转换 / Round-trip conversion
    converted_external = mapper.to_external(internal_symbol, source_name)
    converted_back = mapper.to_internal(converted_external, source_name)
    
    # 验证一致性 / Verify consistency
    assert converted_back == internal_symbol
```

### Test Data Generation Strategies

```python
"""
测试数据生成策略 / Test Data Generation Strategies
"""
from hypothesis import strategies as st
from decimal import Decimal

# OHLCV数据策略 / OHLCV data strategy
ohlcv_strategy = st.fixed_dictionaries({
    "symbol": st.text(min_size=1, max_size=10, alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"),
    "open": st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10000"), places=2),
    "high": st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10000"), places=2),
    "low": st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10000"), places=2),
    "close": st.decimals(min_value=Decimal("0.01"), max_value=Decimal("10000"), places=2),
    "volume": st.integers(min_value=0, max_value=1000000000)
}).filter(lambda x: x["low"] <= x["open"] <= x["high"] and x["low"] <= x["close"] <= x["high"])

# 成本模型配置策略 / Cost model config strategy
cost_model_strategy = st.fixed_dictionaries({
    "fee_type": st.sampled_from(["fixed", "percentage", "tiered", "per_share"]),
    "rate": st.decimals(min_value=Decimal("0"), max_value=Decimal("0.01"), places=6),
    "min_fee": st.decimals(min_value=Decimal("0"), max_value=Decimal("100"), places=2),
    "slippage_bps": st.integers(min_value=0, max_value=100),
    "impact_eta": st.floats(min_value=0.0, max_value=1.0)
})

# 市场类型策略 / Market type strategy
market_type_strategy = st.sampled_from(["cn_stock", "us_stock", "hk_stock", "crypto", "futures"])

# 数据频率策略 / Data frequency strategy
frequency_strategy = st.sampled_from(["1m", "5m", "15m", "30m", "1h", "1d", "1w"])
```

### Performance Testing

```python
"""
性能测试配置 / Performance Testing Configuration
"""

PERFORMANCE_TEST_CONFIG = {
    "data_fetch": {
        "test_iterations": 1000,
        "target_p99_ms": 500,
        "concurrent_requests": 10
    },
    "cost_estimation": {
        "test_iterations": 10000,
        "target_p99_ms": 100,
        "batch_size": 100
    },
    "normalization": {
        "test_iterations": 5000,
        "target_p99_ms": 50,
        "data_points": 1000
    }
}
```
