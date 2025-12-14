"""
多市场数据模型 / Multi-Market Data Models

定义市场类型、数据频率、费用结构等核心数据模型
Defines market types, data frequencies, fee structures and core data models
"""

from dataclasses import dataclass, field
from datetime import datetime, time
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, ConfigDict


# ============================================================================
# 枚举类型 / Enum Types
# ============================================================================

class MarketType(str, Enum):
    """
    市场类型枚举 / Market Type Enum
    
    支持的市场类型:
    - CN_STOCK: A股市场 / China A-Share Market
    - US_STOCK: 美股市场 / US Stock Market
    - HK_STOCK: 港股市场 / Hong Kong Stock Market
    - CRYPTO: 加密货币市场 / Cryptocurrency Market
    - FOREX: 外汇市场 / Forex Market
    - FUTURES: 期货市场 / Futures Market
    """
    CN_STOCK = "cn_stock"
    US_STOCK = "us_stock"
    HK_STOCK = "hk_stock"
    CRYPTO = "crypto"
    FOREX = "forex"
    FUTURES = "futures"


class DataFrequency(str, Enum):
    """
    数据频率枚举 / Data Frequency Enum
    
    支持的数据频率:
    - TICK: 逐笔数据 / Tick data
    - SECOND: 秒级数据 / Second-level data
    - MINUTE_1: 1分钟K线 / 1-minute bars
    - MINUTE_5: 5分钟K线 / 5-minute bars
    - MINUTE_15: 15分钟K线 / 15-minute bars
    - MINUTE_30: 30分钟K线 / 30-minute bars
    - HOUR_1: 1小时K线 / 1-hour bars
    - HOUR_4: 4小时K线 / 4-hour bars
    - DAILY: 日K线 / Daily bars
    - WEEKLY: 周K线 / Weekly bars
    - MONTHLY: 月K线 / Monthly bars
    """
    TICK = "tick"
    SECOND = "1s"
    MINUTE_1 = "1m"
    MINUTE_5 = "5m"
    MINUTE_15 = "15m"
    MINUTE_30 = "30m"
    HOUR_1 = "1h"
    HOUR_4 = "4h"
    DAILY = "1d"
    WEEKLY = "1w"
    MONTHLY = "1M"


class FeeType(str, Enum):
    """
    费用类型枚举 / Fee Type Enum
    
    支持的费用类型:
    - FIXED: 固定费用 / Fixed fee
    - PERCENTAGE: 百分比费用 / Percentage fee
    - TIERED: 阶梯费用 / Tiered fee
    - PER_SHARE: 每股费用 / Per-share fee
    """
    FIXED = "fixed"
    PERCENTAGE = "percentage"
    TIERED = "tiered"
    PER_SHARE = "per_share"


class SlippageModelType(str, Enum):
    """
    滑点模型类型枚举 / Slippage Model Type Enum
    
    支持的滑点模型:
    - FIXED: 固定滑点 / Fixed slippage
    - LINEAR: 线性滑点 / Linear slippage
    - SQRT: 平方根滑点 / Square-root slippage
    - VOLUME_BASED: 基于成交量的滑点 / Volume-based slippage
    """
    FIXED = "fixed"
    LINEAR = "linear"
    SQRT = "sqrt"
    VOLUME_BASED = "volume_based"


class ImpactModelType(str, Enum):
    """
    市场冲击模型类型枚举 / Market Impact Model Type Enum
    
    支持的冲击模型:
    - LINEAR: 线性冲击 / Linear impact
    - SQRT: 平方根冲击 / Square-root impact
    - ALMGREN_CHRISS: Almgren-Chriss模型 / Almgren-Chriss model
    - POWER_LAW: 幂律模型 / Power-law model
    """
    LINEAR = "linear"
    SQRT = "sqrt"
    ALMGREN_CHRISS = "almgren_chriss"
    POWER_LAW = "power_law"


class SessionType(str, Enum):
    """
    交易时段类型枚举 / Trading Session Type Enum
    """
    PRE_MARKET = "pre_market"
    REGULAR = "regular"
    AFTER_HOURS = "after_hours"
    CONTINUOUS = "continuous"


class QualityCheckType(str, Enum):
    """
    数据质量检查类型枚举 / Data Quality Check Type Enum
    """
    COMPLETENESS = "completeness"
    CONSISTENCY = "consistency"
    TIMELINESS = "timeliness"
    ACCURACY = "accuracy"


# ============================================================================
# 数据模型 / Data Models
# ============================================================================

class OHLCVBar(BaseModel):
    """
    OHLCV K线数据 / OHLCV Bar Data
    
    标准化的K线数据格式，用于跨市场数据统一
    Standardized bar data format for cross-market data unification
    
    Attributes:
        symbol: 标的代码 / Symbol code
        timestamp: 时间戳(UTC) / Timestamp (UTC)
        open: 开盘价 / Open price
        high: 最高价 / High price
        low: 最低价 / Low price
        close: 收盘价 / Close price
        volume: 成交量 / Volume
        turnover: 成交额 / Turnover amount
        market_type: 市场类型 / Market type
        frequency: 数据频率 / Data frequency
        source: 数据源 / Data source
        adj_factor: 复权因子 / Adjustment factor
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "AAPL",
                "timestamp": "2024-01-15T09:30:00Z",
                "open": 150.0,
                "high": 155.0,
                "low": 149.0,
                "close": 154.0,
                "volume": 1000000.0,
            }
        }
    )
    
    symbol: str = Field(..., description="标的代码 / Symbol code")
    timestamp: datetime = Field(..., description="时间戳(UTC) / Timestamp (UTC)")
    open: float = Field(..., ge=0, description="开盘价 / Open price")
    high: float = Field(..., ge=0, description="最高价 / High price")
    low: float = Field(..., ge=0, description="最低价 / Low price")
    close: float = Field(..., ge=0, description="收盘价 / Close price")
    volume: float = Field(..., ge=0, description="成交量 / Volume")
    turnover: Optional[float] = Field(None, ge=0, description="成交额 / Turnover amount")
    market_type: Optional[MarketType] = Field(None, description="市场类型 / Market type")
    frequency: Optional[DataFrequency] = Field(None, description="数据频率 / Data frequency")
    source: Optional[str] = Field(None, description="数据源 / Data source")
    adj_factor: Optional[float] = Field(1.0, gt=0, description="复权因子 / Adjustment factor")
    
    def validate_ohlc(self) -> bool:
        """
        验证OHLC数据有效性 / Validate OHLC data validity
        
        Returns:
            bool: 数据是否有效 / Whether data is valid
        """
        return (
            self.high >= self.low and
            self.high >= self.open and
            self.high >= self.close and
            self.low <= self.open and
            self.low <= self.close
        )


class MarketDepth(BaseModel):
    """
    市场深度数据 / Market Depth Data
    
    盘口数据，包含买卖档位信息
    Order book data with bid/ask levels
    
    Attributes:
        symbol: 标的代码 / Symbol code
        timestamp: 时间戳(UTC) / Timestamp (UTC)
        bids: 买盘列表 [(价格, 数量)] / Bid list [(price, quantity)]
        asks: 卖盘列表 [(价格, 数量)] / Ask list [(price, quantity)]
        market_type: 市场类型 / Market type
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "AAPL",
                "timestamp": "2024-01-15T09:30:00Z",
                "bids": [[150.0, 100], [149.9, 200]],
                "asks": [[150.1, 150], [150.2, 250]],
            }
        }
    )
    
    symbol: str = Field(..., description="标的代码 / Symbol code")
    timestamp: datetime = Field(..., description="时间戳(UTC) / Timestamp (UTC)")
    bids: List[List[float]] = Field(
        default_factory=list,
        description="买盘列表 [(价格, 数量)] / Bid list [(price, quantity)]"
    )
    asks: List[List[float]] = Field(
        default_factory=list,
        description="卖盘列表 [(价格, 数量)] / Ask list [(price, quantity)]"
    )
    market_type: Optional[MarketType] = Field(None, description="市场类型 / Market type")
    source: Optional[str] = Field(None, description="数据源 / Data source")
    
    @property
    def best_bid(self) -> Optional[float]:
        """获取最优买价 / Get best bid price"""
        return self.bids[0][0] if self.bids else None
    
    @property
    def best_ask(self) -> Optional[float]:
        """获取最优卖价 / Get best ask price"""
        return self.asks[0][0] if self.asks else None
    
    @property
    def spread(self) -> Optional[float]:
        """获取买卖价差 / Get bid-ask spread"""
        if self.best_bid and self.best_ask:
            return self.best_ask - self.best_bid
        return None


class SymbolInfo(BaseModel):
    """
    标的信息 / Symbol Information
    
    标的的基本信息，包括名称、市场、交易规则等
    Basic symbol information including name, market, trading rules
    
    Attributes:
        symbol: 标的代码 / Symbol code
        name: 标的名称 / Symbol name
        market_type: 市场类型 / Market type
        exchange: 交易所 / Exchange
        currency: 计价货币 / Quote currency
        lot_size: 最小交易单位 / Minimum trading unit
        tick_size: 最小价格变动 / Minimum price increment
        is_tradable: 是否可交易 / Whether tradable
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "AAPL",
                "name": "Apple Inc.",
                "market_type": "us_stock",
                "exchange": "NASDAQ",
                "currency": "USD",
            }
        }
    )
    
    symbol: str = Field(..., description="标的代码 / Symbol code")
    name: str = Field(..., description="标的名称 / Symbol name")
    market_type: MarketType = Field(..., description="市场类型 / Market type")
    exchange: str = Field(..., description="交易所 / Exchange")
    currency: str = Field(default="USD", description="计价货币 / Quote currency")
    lot_size: float = Field(default=1.0, gt=0, description="最小交易单位 / Minimum trading unit")
    tick_size: float = Field(default=0.01, gt=0, description="最小价格变动 / Minimum price increment")
    is_tradable: bool = Field(default=True, description="是否可交易 / Whether tradable")
    sector: Optional[str] = Field(None, description="行业板块 / Sector")
    industry: Optional[str] = Field(None, description="细分行业 / Industry")
    list_date: Optional[datetime] = Field(None, description="上市日期 / Listing date")
    delist_date: Optional[datetime] = Field(None, description="退市日期 / Delisting date")
    extra: Dict[str, Any] = Field(default_factory=dict, description="扩展字段 / Extra fields")


class TradingSession(BaseModel):
    """
    交易时段 / Trading Session
    
    定义市场的交易时段信息
    Defines market trading session information
    
    Attributes:
        session_type: 时段类型 / Session type
        start_time: 开始时间 / Start time
        end_time: 结束时间 / End time
        timezone: 时区 / Timezone
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "session_type": "regular",
                "start_time": "09:30:00",
                "end_time": "16:00:00",
                "timezone": "America/New_York",
            }
        }
    )
    
    session_type: SessionType = Field(..., description="时段类型 / Session type")
    start_time: time = Field(..., description="开始时间 / Start time")
    end_time: time = Field(..., description="结束时间 / End time")
    timezone: str = Field(..., description="时区 / Timezone")
    market_type: Optional[MarketType] = Field(None, description="市场类型 / Market type")
    is_active: bool = Field(default=True, description="是否启用 / Whether active")


# ============================================================================
# 成本模型 / Cost Models
# ============================================================================

class FeeStructure(BaseModel):
    """
    费用结构 / Fee Structure
    
    定义交易费用的计算方式
    Defines how trading fees are calculated
    
    Attributes:
        fee_type: 费用类型 / Fee type
        rate: 费率 / Fee rate
        min_fee: 最低费用 / Minimum fee
        max_fee: 最高费用 / Maximum fee
        tiers: 阶梯费率 / Tiered rates
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "fee_type": "percentage",
                "rate": 0.0003,
                "min_fee": 5.0,
            }
        }
    )
    
    fee_type: FeeType = Field(..., description="费用类型 / Fee type")
    rate: float = Field(default=0.0, ge=0, description="费率 / Fee rate")
    min_fee: float = Field(default=0.0, ge=0, description="最低费用 / Minimum fee")
    max_fee: Optional[float] = Field(None, ge=0, description="最高费用 / Maximum fee")
    tiers: Optional[List[Dict[str, float]]] = Field(
        None,
        description="阶梯费率 [{'threshold': x, 'rate': y}] / Tiered rates"
    )
    currency: str = Field(default="USD", description="费用货币 / Fee currency")


class CostModelConfig(BaseModel):
    """
    成本模型配置 / Cost Model Configuration
    
    完整的交易成本模型配置
    Complete trading cost model configuration
    
    Attributes:
        id: 配置ID / Configuration ID
        name: 配置名称 / Configuration name
        market_type: 市场类型 / Market type
        commission: 佣金结构 / Commission structure
        stamp_duty: 印花税结构 / Stamp duty structure
        slippage_model: 滑点模型类型 / Slippage model type
        slippage_params: 滑点模型参数 / Slippage model parameters
        impact_model: 冲击模型类型 / Impact model type
        impact_params: 冲击模型参数 / Impact model parameters
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "CN Stock Default",
                "market_type": "cn_stock",
            }
        }
    )
    
    id: UUID = Field(default_factory=uuid4, description="配置ID / Configuration ID")
    name: str = Field(..., min_length=1, max_length=100, description="配置名称 / Configuration name")
    market_type: MarketType = Field(..., description="市场类型 / Market type")
    version: int = Field(default=1, ge=1, description="版本号 / Version number")
    
    # 佣金配置 / Commission configuration
    commission: FeeStructure = Field(..., description="佣金结构 / Commission structure")
    
    # 印花税配置 / Stamp duty configuration
    stamp_duty: Optional[FeeStructure] = Field(None, description="印花税结构 / Stamp duty structure")
    
    # 过户费配置 / Transfer fee configuration
    transfer_fee: Optional[FeeStructure] = Field(None, description="过户费结构 / Transfer fee structure")
    
    # 滑点模型配置 / Slippage model configuration
    slippage_model: SlippageModelType = Field(
        default=SlippageModelType.LINEAR,
        description="滑点模型类型 / Slippage model type"
    )
    slippage_params: Dict[str, float] = Field(
        default_factory=dict,
        description="滑点模型参数 / Slippage model parameters"
    )
    
    # 市场冲击模型配置 / Market impact model configuration
    impact_model: ImpactModelType = Field(
        default=ImpactModelType.SQRT,
        description="冲击模型类型 / Impact model type"
    )
    impact_params: Dict[str, float] = Field(
        default_factory=dict,
        description="冲击模型参数 / Impact model parameters"
    )
    
    # 元数据 / Metadata
    is_default: bool = Field(default=False, description="是否为默认配置 / Whether default")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间 / Updated at")
    created_by: Optional[UUID] = Field(None, description="创建人 / Created by")


class CostEstimate(BaseModel):
    """
    成本估算结果 / Cost Estimate Result
    
    交易成本估算的详细结果
    Detailed result of transaction cost estimation
    
    Attributes:
        symbol: 标的代码 / Symbol code
        quantity: 交易数量 / Trade quantity
        price: 交易价格 / Trade price
        direction: 交易方向 / Trade direction (buy/sell)
        commission: 佣金 / Commission
        stamp_duty: 印花税 / Stamp duty
        transfer_fee: 过户费 / Transfer fee
        slippage: 滑点成本 / Slippage cost
        market_impact: 市场冲击成本 / Market impact cost
        total_cost: 总成本 / Total cost
        cost_ratio: 成本占比 / Cost ratio
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "AAPL",
                "quantity": 100,
                "price": 150.0,
                "direction": "buy",
                "total_cost": 15.5,
            }
        }
    )
    
    symbol: str = Field(..., description="标的代码 / Symbol code")
    quantity: float = Field(..., gt=0, description="交易数量 / Trade quantity")
    price: float = Field(..., gt=0, description="交易价格 / Trade price")
    direction: str = Field(..., pattern="^(buy|sell)$", description="交易方向 / Trade direction")
    
    # 成本明细 / Cost breakdown
    commission: float = Field(default=0.0, ge=0, description="佣金 / Commission")
    stamp_duty: float = Field(default=0.0, ge=0, description="印花税 / Stamp duty")
    transfer_fee: float = Field(default=0.0, ge=0, description="过户费 / Transfer fee")
    slippage: float = Field(default=0.0, ge=0, description="滑点成本 / Slippage cost")
    market_impact: float = Field(default=0.0, ge=0, description="市场冲击成本 / Market impact cost")
    
    # 汇总 / Summary
    total_cost: float = Field(default=0.0, ge=0, description="总成本 / Total cost")
    cost_ratio: float = Field(default=0.0, ge=0, description="成本占比 / Cost ratio")
    
    # 警告信息 / Warnings
    warnings: List[str] = Field(default_factory=list, description="警告信息 / Warnings")
    
    # 使用的成本模型 / Cost model used
    cost_model_id: Optional[UUID] = Field(None, description="成本模型ID / Cost model ID")
    cost_model_name: Optional[str] = Field(None, description="成本模型名称 / Cost model name")
    
    def calculate_total(self) -> float:
        """
        计算总成本 / Calculate total cost
        
        Returns:
            float: 总成本 / Total cost
        """
        self.total_cost = (
            self.commission +
            self.stamp_duty +
            self.transfer_fee +
            self.slippage +
            self.market_impact
        )
        trade_value = self.quantity * self.price
        self.cost_ratio = self.total_cost / trade_value if trade_value > 0 else 0.0
        return self.total_cost


# ============================================================================
# 数据质量模型 / Data Quality Models
# ============================================================================

class DataQualityReport(BaseModel):
    """
    数据质量报告 / Data Quality Report
    
    数据质量检查的结果报告
    Result report of data quality check
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "AAPL",
                "overall_score": 0.95,
            }
        }
    )
    
    symbol: str = Field(..., description="标的代码 / Symbol code")
    market_type: MarketType = Field(..., description="市场类型 / Market type")
    check_time: datetime = Field(default_factory=datetime.utcnow, description="检查时间 / Check time")
    
    # 质量分数 / Quality scores
    completeness_score: float = Field(default=0.0, ge=0, le=1, description="完整性分数 / Completeness score")
    consistency_score: float = Field(default=0.0, ge=0, le=1, description="一致性分数 / Consistency score")
    timeliness_score: float = Field(default=0.0, ge=0, le=1, description="时效性分数 / Timeliness score")
    accuracy_score: float = Field(default=0.0, ge=0, le=1, description="准确性分数 / Accuracy score")
    overall_score: float = Field(default=0.0, ge=0, le=1, description="综合分数 / Overall score")
    
    # 问题详情 / Issue details
    issues: List[Dict[str, Any]] = Field(default_factory=list, description="问题列表 / Issue list")
    
    # 数据统计 / Data statistics
    total_records: int = Field(default=0, ge=0, description="总记录数 / Total records")
    missing_records: int = Field(default=0, ge=0, description="缺失记录数 / Missing records")
    outlier_records: int = Field(default=0, ge=0, description="异常记录数 / Outlier records")


class DataLineageRecord(BaseModel):
    """
    数据血缘记录 / Data Lineage Record
    
    记录数据的来源和转换历史
    Records data source and transformation history
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "AAPL",
                "source": "yahoo",
                "operation": "fetch",
            }
        }
    )
    
    id: UUID = Field(default_factory=uuid4, description="记录ID / Record ID")
    symbol: str = Field(..., description="标的代码 / Symbol code")
    market_type: MarketType = Field(..., description="市场类型 / Market type")
    
    # 来源信息 / Source information
    source: str = Field(..., description="数据源 / Data source")
    source_version: Optional[str] = Field(None, description="数据源版本 / Source version")
    
    # 操作信息 / Operation information
    operation: str = Field(..., description="操作类型 / Operation type")
    operation_params: Dict[str, Any] = Field(default_factory=dict, description="操作参数 / Operation parameters")
    
    # 时间信息 / Time information
    fetch_time: datetime = Field(default_factory=datetime.utcnow, description="获取时间 / Fetch time")
    data_start: Optional[datetime] = Field(None, description="数据开始时间 / Data start time")
    data_end: Optional[datetime] = Field(None, description="数据结束时间 / Data end time")
    
    # 转换链 / Transformation chain
    parent_id: Optional[UUID] = Field(None, description="父记录ID / Parent record ID")
    transformations: List[str] = Field(default_factory=list, description="转换列表 / Transformation list")
    
    # 消费信息 / Consumption information
    consumed_by: List[str] = Field(default_factory=list, description="消费者列表 / Consumer list")
