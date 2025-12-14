"""
回测服务数据模型 / Backtest Service Data Models

定义回测相关的数据结构
Defines data structures for backtest operations
"""
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, ConfigDict


class MarketType(str, Enum):
    """
    市场类型枚举 / Market Type Enum
    
    定义支持的市场类型
    Defines supported market types
    """
    A_SHARE = "a_share"       # A股市场 / A-share market
    US_STOCK = "us_stock"     # 美股市场 / US stock market
    CRYPTO = "crypto"         # 加密货币 / Cryptocurrency
    FUTURES = "futures"       # 期货市场 / Futures market
    CUSTOM = "custom"         # 自定义 / Custom


class BacktestStatus(str, Enum):
    """
    回测状态枚举 / Backtest Status Enum
    
    定义回测任务的状态
    Defines backtest task status
    """
    PENDING = "pending"         # 等待执行 / Pending execution
    RUNNING = "running"         # 执行中 / Running
    COMPLETED = "completed"     # 已完成 / Completed
    FAILED = "failed"           # 失败 / Failed
    TIMEOUT = "timeout"         # 超时 / Timeout
    CANCELLED = "cancelled"     # 已取消 / Cancelled


class CommissionConfig(BaseModel):
    """
    佣金配置 / Commission Configuration
    
    定义交易佣金的计算方式
    Defines how trading commission is calculated
    
    Attributes:
        rate: 佣金费率(百分比) / Commission rate (percentage)
        min_fee: 最低佣金 / Minimum commission fee
        fixed_fee: 固定佣金(每笔) / Fixed commission per trade
        per_share: 每股佣金 / Commission per share
    """
    rate: float = Field(default=0.0003, ge=0, description="佣金费率 / Commission rate")
    min_fee: float = Field(default=5.0, ge=0, description="最低佣金 / Minimum fee")
    fixed_fee: float = Field(default=0.0, ge=0, description="固定佣金 / Fixed fee")
    per_share: float = Field(default=0.0, ge=0, description="每股佣金 / Per share fee")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "rate": 0.0003,
                "min_fee": 5.0,
                "fixed_fee": 0.0,
                "per_share": 0.0
            }
        }
    )


class SlippageConfig(BaseModel):
    """
    滑点配置 / Slippage Configuration
    
    定义交易滑点的计算方式
    Defines how trading slippage is calculated
    
    Attributes:
        rate: 滑点比例(百分比) / Slippage rate (percentage)
        fixed: 固定滑点(价格单位) / Fixed slippage (price units)
    """
    rate: float = Field(default=0.001, ge=0, description="滑点比例 / Slippage rate")
    fixed: float = Field(default=0.0, ge=0, description="固定滑点 / Fixed slippage")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "rate": 0.001,
                "fixed": 0.0
            }
        }
    )


class CostTemplate(BaseModel):
    """
    成本模板 / Cost Template
    
    预定义的市场成本配置模板
    Predefined market cost configuration template
    
    Attributes:
        market_type: 市场类型 / Market type
        name: 模板名称 / Template name
        commission: 佣金配置 / Commission configuration
        slippage: 滑点配置 / Slippage configuration
        stamp_duty_rate: 印花税率(仅卖出) / Stamp duty rate (sell only)
        transfer_fee_rate: 过户费率 / Transfer fee rate
    """
    market_type: MarketType = Field(..., description="市场类型 / Market type")
    name: str = Field(..., description="模板名称 / Template name")
    commission: CommissionConfig = Field(default_factory=CommissionConfig, description="佣金配置 / Commission config")
    slippage: SlippageConfig = Field(default_factory=SlippageConfig, description="滑点配置 / Slippage config")
    stamp_duty_rate: float = Field(default=0.0, ge=0, description="印花税率 / Stamp duty rate")
    transfer_fee_rate: float = Field(default=0.0, ge=0, description="过户费率 / Transfer fee rate")
    description: str = Field(default="", description="描述 / Description")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "market_type": "a_share",
                "name": "A股默认",
                "commission": {"rate": 0.0003, "min_fee": 5.0},
                "slippage": {"rate": 0.001},
                "stamp_duty_rate": 0.001
            }
        }
    )


class VersionBinding(BaseModel):
    """
    版本绑定 / Version Binding
    
    记录回测使用的代码、数据、模型版本
    Records code, data, and model versions used in backtest
    
    Attributes:
        strategy_version: 策略代码版本(Git commit) / Strategy code version (Git commit)
        data_version: 数据版本(DVC) / Data version (DVC)
        model_version: 模型版本(MLflow) / Model version (MLflow)
        model_id: 模型ID / Model ID
    """
    strategy_version: str = Field(..., description="策略代码版本(Git commit) / Strategy version")
    data_version: str = Field(..., description="数据版本(DVC) / Data version")
    model_version: Optional[str] = Field(None, description="模型版本(MLflow) / Model version")
    model_id: Optional[str] = Field(None, description="模型ID / Model ID")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "strategy_version": "abc123def",
                "data_version": "v20231027",
                "model_version": "1",
                "model_id": "lstm_predictor"
            }
        }
    )



class BacktestConfig(BaseModel):
    """
    回测配置 / Backtest Configuration
    
    定义回测的完整配置参数
    Defines complete configuration parameters for backtest
    
    Attributes:
        strategy_id: 策略ID / Strategy ID
        symbols: 标的列表 / List of symbols
        start_date: 开始日期 / Start date
        end_date: 结束日期 / End date
        initial_capital: 初始资金 / Initial capital
        market_type: 市场类型 / Market type
        commission: 佣金配置 / Commission configuration
        slippage: 滑点配置 / Slippage configuration
        benchmark: 基准标的 / Benchmark symbol
        timeout_seconds: 超时时间(秒) / Timeout in seconds
    """
    strategy_id: str = Field(..., description="策略ID / Strategy ID")
    symbols: List[str] = Field(..., min_length=1, description="标的列表 / Symbol list")
    start_date: datetime = Field(..., description="开始日期 / Start date")
    end_date: datetime = Field(..., description="结束日期 / End date")
    initial_capital: float = Field(default=1000000.0, gt=0, description="初始资金 / Initial capital")
    market_type: MarketType = Field(default=MarketType.A_SHARE, description="市场类型 / Market type")
    commission: CommissionConfig = Field(default_factory=CommissionConfig, description="佣金配置 / Commission")
    slippage: SlippageConfig = Field(default_factory=SlippageConfig, description="滑点配置 / Slippage")
    stamp_duty_rate: float = Field(default=0.001, ge=0, description="印花税率 / Stamp duty rate")
    benchmark: Optional[str] = Field(None, description="基准标的 / Benchmark symbol")
    timeout_seconds: int = Field(default=300, gt=0, description="超时时间(秒) / Timeout seconds")
    model_id: Optional[str] = Field(None, description="模型ID / Model ID")
    model_version: Optional[int] = Field(None, description="模型版本 / Model version")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="策略参数 / Strategy parameters")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "strategy_id": "momentum_v1",
                "symbols": ["000001.SZ", "600000.SH"],
                "start_date": "2023-01-01T00:00:00Z",
                "end_date": "2023-12-31T00:00:00Z",
                "initial_capital": 1000000.0,
                "market_type": "a_share"
            }
        }
    )


class TradeRecord(BaseModel):
    """
    交易记录 / Trade Record
    
    记录单笔交易的详细信息
    Records detailed information of a single trade
    
    Attributes:
        trade_id: 交易ID / Trade ID
        backtest_id: 回测ID / Backtest ID
        timestamp: 交易时间 / Trade timestamp
        symbol: 标的代码 / Symbol code
        side: 买卖方向 / Side (buy/sell)
        quantity: 数量 / Quantity
        price: 成交价格 / Execution price
        gross_value: 交易总值(不含成本) / Gross value (before costs)
        commission: 佣金 / Commission
        slippage_cost: 滑点成本 / Slippage cost
        stamp_duty: 印花税 / Stamp duty
        net_value: 净值(含成本) / Net value (after costs)
    """
    trade_id: UUID = Field(default_factory=uuid4, description="交易ID / Trade ID")
    backtest_id: UUID = Field(..., description="回测ID / Backtest ID")
    timestamp: datetime = Field(..., description="交易时间 / Trade timestamp")
    symbol: str = Field(..., description="标的代码 / Symbol code")
    side: str = Field(..., description="买卖方向 / Side")
    quantity: float = Field(..., gt=0, description="数量 / Quantity")
    price: float = Field(..., gt=0, description="成交价格 / Execution price")
    gross_value: float = Field(..., description="交易总值 / Gross value")
    commission: float = Field(default=0.0, ge=0, description="佣金 / Commission")
    slippage_cost: float = Field(default=0.0, ge=0, description="滑点成本 / Slippage cost")
    stamp_duty: float = Field(default=0.0, ge=0, description="印花税 / Stamp duty")
    net_value: float = Field(..., description="净值 / Net value")
    pnl: float = Field(default=0.0, description="盈亏 / Profit and loss")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "000001.SZ",
                "side": "buy",
                "quantity": 100,
                "price": 10.5,
                "gross_value": 1050.0,
                "commission": 5.0,
                "net_value": 1055.0
            }
        }
    )


class BacktestMetrics(BaseModel):
    """
    回测指标 / Backtest Metrics
    
    回测结果的性能指标
    Performance metrics of backtest results
    
    Attributes:
        total_return: 总收益率 / Total return
        annual_return: 年化收益率 / Annual return
        sharpe_ratio: 夏普比率 / Sharpe ratio
        sortino_ratio: 索提诺比率 / Sortino ratio
        calmar_ratio: 卡玛比率 / Calmar ratio
        max_drawdown: 最大回撤 / Maximum drawdown
        max_drawdown_duration: 最大回撤持续天数 / Max drawdown duration (days)
        volatility: 波动率 / Volatility
        win_rate: 胜率 / Win rate
        profit_factor: 盈亏比 / Profit factor
        total_trades: 总交易次数 / Total trades
        winning_trades: 盈利交易次数 / Winning trades
        losing_trades: 亏损交易次数 / Losing trades
        gross_return: 毛收益率(不含成本) / Gross return (before costs)
        net_return: 净收益率(含成本) / Net return (after costs)
        total_commission: 总佣金 / Total commission
        total_slippage: 总滑点成本 / Total slippage cost
        total_stamp_duty: 总印花税 / Total stamp duty
    """
    total_return: float = Field(default=0.0, description="总收益率 / Total return")
    annual_return: float = Field(default=0.0, description="年化收益率 / Annual return")
    sharpe_ratio: float = Field(default=0.0, description="夏普比率 / Sharpe ratio")
    sortino_ratio: float = Field(default=0.0, description="索提诺比率 / Sortino ratio")
    calmar_ratio: float = Field(default=0.0, description="卡玛比率 / Calmar ratio")
    max_drawdown: float = Field(default=0.0, description="最大回撤 / Max drawdown")
    max_drawdown_duration: int = Field(default=0, ge=0, description="最大回撤持续天数 / Max DD duration")
    drawdown_start: Optional[datetime] = Field(None, description="回撤开始日期 / Drawdown start")
    drawdown_end: Optional[datetime] = Field(None, description="回撤结束日期 / Drawdown end")
    drawdown_recovery: Optional[datetime] = Field(None, description="回撤恢复日期 / Drawdown recovery")
    volatility: float = Field(default=0.0, ge=0, description="波动率 / Volatility")
    win_rate: float = Field(default=0.0, ge=0, le=1, description="胜率 / Win rate")
    profit_factor: float = Field(default=0.0, ge=0, description="盈亏比 / Profit factor")
    total_trades: int = Field(default=0, ge=0, description="总交易次数 / Total trades")
    winning_trades: int = Field(default=0, ge=0, description="盈利交易次数 / Winning trades")
    losing_trades: int = Field(default=0, ge=0, description="亏损交易次数 / Losing trades")
    gross_return: float = Field(default=0.0, description="毛收益率 / Gross return")
    net_return: float = Field(default=0.0, description="净收益率 / Net return")
    total_commission: float = Field(default=0.0, ge=0, description="总佣金 / Total commission")
    total_slippage: float = Field(default=0.0, ge=0, description="总滑点成本 / Total slippage")
    total_stamp_duty: float = Field(default=0.0, ge=0, description="总印花税 / Total stamp duty")
    benchmark_return: Optional[float] = Field(None, description="基准收益率 / Benchmark return")
    alpha: Optional[float] = Field(None, description="阿尔法 / Alpha")
    beta: Optional[float] = Field(None, description="贝塔 / Beta")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total_return": 0.25,
                "annual_return": 0.18,
                "sharpe_ratio": 1.5,
                "max_drawdown": 0.15,
                "win_rate": 0.55
            }
        }
    )


class EquityPoint(BaseModel):
    """
    权益曲线点 / Equity Curve Point
    
    记录单个时间点的权益信息
    Records equity information at a single point in time
    """
    timestamp: datetime = Field(..., description="时间戳 / Timestamp")
    equity: float = Field(..., description="总权益 / Total equity")
    cash: float = Field(..., description="现金 / Cash")
    position_value: float = Field(..., description="持仓市值 / Position value")
    daily_return: float = Field(default=0.0, description="日收益率 / Daily return")
    cumulative_return: float = Field(default=0.0, description="累计收益率 / Cumulative return")
    drawdown: float = Field(default=0.0, description="回撤 / Drawdown")


class BacktestResult(BaseModel):
    """
    回测结果 / Backtest Result
    
    完整的回测结果数据
    Complete backtest result data
    
    Attributes:
        backtest_id: 回测ID / Backtest ID
        config: 回测配置 / Backtest configuration
        version_binding: 版本绑定 / Version binding
        status: 回测状态 / Backtest status
        metrics: 性能指标 / Performance metrics
        trades: 交易记录列表 / List of trade records
        equity_curve: 权益曲线 / Equity curve
        created_at: 创建时间 / Created at
        completed_at: 完成时间 / Completed at
        execution_time_ms: 执行时间(毫秒) / Execution time in ms
        error_message: 错误信息 / Error message
    """
    backtest_id: UUID = Field(default_factory=uuid4, description="回测ID / Backtest ID")
    config: BacktestConfig = Field(..., description="回测配置 / Backtest config")
    version_binding: VersionBinding = Field(..., description="版本绑定 / Version binding")
    status: BacktestStatus = Field(default=BacktestStatus.PENDING, description="回测状态 / Status")
    metrics: Optional[BacktestMetrics] = Field(None, description="性能指标 / Metrics")
    trades: List[TradeRecord] = Field(default_factory=list, description="交易记录 / Trades")
    equity_curve: List[EquityPoint] = Field(default_factory=list, description="权益曲线 / Equity curve")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    completed_at: Optional[datetime] = Field(None, description="完成时间 / Completed at")
    execution_time_ms: Optional[float] = Field(None, description="执行时间(毫秒) / Execution time")
    error_message: Optional[str] = Field(None, description="错误信息 / Error message")
    created_by: Optional[UUID] = Field(None, description="创建者ID / Created by")
    deleted_at: Optional[datetime] = Field(None, description="删除时间(软删除) / Deleted at")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "completed",
                "execution_time_ms": 1500.0
            }
        }
    )


class BacktestProgress(BaseModel):
    """
    回测进度 / Backtest Progress
    
    回测执行进度信息
    Backtest execution progress information
    
    Attributes:
        backtest_id: 回测ID / Backtest ID
        status: 当前状态 / Current status
        progress_pct: 进度百分比 / Progress percentage
        current_date: 当前处理日期 / Current processing date
        elapsed_time_ms: 已用时间(毫秒) / Elapsed time in ms
        estimated_remaining_ms: 预计剩余时间(毫秒) / Estimated remaining time
        processed_bars: 已处理K线数 / Processed bars
        total_bars: 总K线数 / Total bars
    """
    backtest_id: UUID = Field(..., description="回测ID / Backtest ID")
    status: BacktestStatus = Field(..., description="当前状态 / Current status")
    progress_pct: float = Field(default=0.0, ge=0, le=100, description="进度百分比 / Progress %")
    current_date: Optional[datetime] = Field(None, description="当前处理日期 / Current date")
    elapsed_time_ms: float = Field(default=0.0, ge=0, description="已用时间(毫秒) / Elapsed time")
    estimated_remaining_ms: Optional[float] = Field(None, description="预计剩余时间 / Est. remaining")
    processed_bars: int = Field(default=0, ge=0, description="已处理K线数 / Processed bars")
    total_bars: int = Field(default=0, ge=0, description="总K线数 / Total bars")
    message: Optional[str] = Field(None, description="进度消息 / Progress message")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "running",
                "progress_pct": 45.5,
                "elapsed_time_ms": 5000.0
            }
        }
    )
