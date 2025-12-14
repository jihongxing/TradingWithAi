"""
模拟引擎数据模型 / Simulation Engine Data Models

定义模拟交易相关的数据结构
Defines data structures for simulation trading
"""
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, ConfigDict


class SimulationStatus(str, Enum):
    """
    模拟状态枚举 / Simulation Status Enum
    
    定义模拟会话的状态
    Defines simulation session status
    """
    PENDING = "pending"         # 等待开始 / Pending start
    RUNNING = "running"         # 运行中 / Running
    PAUSED = "paused"           # 已暂停 / Paused
    COMPLETED = "completed"     # 已完成 / Completed
    FAILED = "failed"           # 失败 / Failed
    CANCELLED = "cancelled"     # 已取消 / Cancelled


class PositionSide(str, Enum):
    """
    持仓方向枚举 / Position Side Enum
    """
    LONG = "long"       # 多头 / Long
    SHORT = "short"     # 空头 / Short


class CommissionType(str, Enum):
    """
    佣金类型枚举 / Commission Type Enum
    """
    FIXED = "fixed"             # 固定金额 / Fixed amount
    PERCENTAGE = "percentage"   # 百分比 / Percentage
    PER_SHARE = "per_share"     # 每股 / Per share


class SlippageType(str, Enum):
    """
    滑点类型枚举 / Slippage Type Enum
    """
    FIXED = "fixed"             # 固定金额 / Fixed amount
    PERCENTAGE = "percentage"   # 百分比 / Percentage
    VOLUME_BASED = "volume_based"  # 基于成交量 / Volume based


class Position(BaseModel):
    """
    持仓模型 / Position Model
    
    记录单个标的的持仓信息
    Records position information for a single symbol
    
    Attributes:
        symbol: 标的代码 / Symbol code
        quantity: 持仓数量 / Position quantity
        avg_cost: 平均成本 / Average cost
        side: 持仓方向 / Position side
        market_value: 市值 / Market value
        unrealized_pnl: 未实现盈亏 / Unrealized P&L
        realized_pnl: 已实现盈亏 / Realized P&L
    """
    symbol: str = Field(..., description="标的代码 / Symbol code")
    quantity: float = Field(default=0.0, description="持仓数量 / Quantity")
    avg_cost: float = Field(default=0.0, ge=0, description="平均成本 / Average cost")
    side: PositionSide = Field(default=PositionSide.LONG, description="持仓方向 / Side")
    market_value: float = Field(default=0.0, description="市值 / Market value")
    unrealized_pnl: float = Field(default=0.0, description="未实现盈亏 / Unrealized P&L")
    realized_pnl: float = Field(default=0.0, description="已实现盈亏 / Realized P&L")
    last_price: float = Field(default=0.0, ge=0, description="最新价格 / Last price")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间 / Updated at")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "000001.SZ",
                "quantity": 1000,
                "avg_cost": 10.5,
                "side": "long",
                "market_value": 10800.0,
                "unrealized_pnl": 300.0
            }
        }
    )
    
    def update_market_value(self, current_price: float) -> None:
        """
        更新市值和未实现盈亏 / Update market value and unrealized P&L
        
        Args:
            current_price: 当前价格 / Current price
        """
        self.last_price = current_price
        self.market_value = self.quantity * current_price
        if self.side == PositionSide.LONG:
            self.unrealized_pnl = (current_price - self.avg_cost) * self.quantity
        else:
            self.unrealized_pnl = (self.avg_cost - current_price) * self.quantity
        self.updated_at = datetime.utcnow()


class VirtualAccount(BaseModel):
    """
    虚拟账户模型 / Virtual Account Model
    
    记录模拟交易的账户状态
    Records account state for simulation trading
    
    Attributes:
        account_id: 账户ID / Account ID
        session_id: 会话ID / Session ID
        initial_capital: 初始资金 / Initial capital
        cash: 现金余额 / Cash balance
        positions: 持仓列表 / Position list
        total_value: 总资产 / Total value
        realized_pnl: 已实现盈亏 / Realized P&L
        unrealized_pnl: 未实现盈亏 / Unrealized P&L
    """
    account_id: UUID = Field(default_factory=uuid4, description="账户ID / Account ID")
    session_id: UUID = Field(..., description="会话ID / Session ID")
    initial_capital: float = Field(..., gt=0, description="初始资金 / Initial capital")
    cash: float = Field(..., description="现金余额 / Cash balance")
    positions: Dict[str, Position] = Field(default_factory=dict, description="持仓 / Positions")
    total_value: float = Field(default=0.0, description="总资产 / Total value")
    realized_pnl: float = Field(default=0.0, description="已实现盈亏 / Realized P&L")
    unrealized_pnl: float = Field(default=0.0, description="未实现盈亏 / Unrealized P&L")
    total_commission: float = Field(default=0.0, ge=0, description="总佣金 / Total commission")
    total_slippage: float = Field(default=0.0, ge=0, description="总滑点成本 / Total slippage")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间 / Updated at")
    version: int = Field(default=1, ge=1, description="版本号(乐观锁) / Version")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "initial_capital": 1000000.0,
                "cash": 950000.0,
                "total_value": 1005000.0,
                "realized_pnl": 5000.0
            }
        }
    )
    
    def calculate_total_value(self) -> float:
        """
        计算总资产 / Calculate total value
        
        Returns:
            float: 总资产 / Total value
        """
        position_value = sum(p.market_value for p in self.positions.values())
        self.total_value = self.cash + position_value
        self.unrealized_pnl = sum(p.unrealized_pnl for p in self.positions.values())
        return self.total_value
    
    def get_return_rate(self) -> float:
        """
        计算收益率 / Calculate return rate
        
        Returns:
            float: 收益率 / Return rate
        """
        if self.initial_capital <= 0:
            return 0.0
        return (self.total_value - self.initial_capital) / self.initial_capital


class CostConfig(BaseModel):
    """
    成本配置模型 / Cost Configuration Model
    
    定义交易成本的计算方式
    Defines how trading costs are calculated
    """
    # 佣金配置 / Commission config
    commission_type: CommissionType = Field(
        default=CommissionType.PERCENTAGE,
        description="佣金类型 / Commission type"
    )
    commission_rate: float = Field(default=0.0003, ge=0, description="佣金费率 / Commission rate")
    commission_min: float = Field(default=5.0, ge=0, description="最低佣金 / Minimum commission")
    commission_fixed: float = Field(default=0.0, ge=0, description="固定佣金 / Fixed commission")
    
    # 滑点配置 / Slippage config
    slippage_type: SlippageType = Field(
        default=SlippageType.PERCENTAGE,
        description="滑点类型 / Slippage type"
    )
    slippage_rate: float = Field(default=0.001, ge=0, description="滑点比例 / Slippage rate")
    slippage_fixed: float = Field(default=0.0, ge=0, description="固定滑点 / Fixed slippage")
    volume_impact_factor: float = Field(default=0.1, ge=0, description="成交量影响因子 / Volume impact")
    
    # 其他费用 / Other fees
    stamp_duty_rate: float = Field(default=0.001, ge=0, description="印花税率(仅卖出) / Stamp duty")
    transfer_fee_rate: float = Field(default=0.00002, ge=0, description="过户费率 / Transfer fee")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "commission_type": "percentage",
                "commission_rate": 0.0003,
                "commission_min": 5.0,
                "slippage_type": "percentage",
                "slippage_rate": 0.001
            }
        }
    )


class CostModel(BaseModel):
    """
    成本模型 / Cost Model
    
    预定义的市场成本配置模板
    Predefined market cost configuration template
    
    Attributes:
        model_id: 模型ID / Model ID
        name: 模型名称 / Model name
        market_type: 市场类型 / Market type
        config: 成本配置 / Cost configuration
        description: 描述 / Description
    """
    model_id: UUID = Field(default_factory=uuid4, description="模型ID / Model ID")
    name: str = Field(..., description="模型名称 / Model name")
    market_type: str = Field(..., description="市场类型 / Market type")
    config: CostConfig = Field(default_factory=CostConfig, description="成本配置 / Cost config")
    description: str = Field(default="", description="描述 / Description")
    is_default: bool = Field(default=False, description="是否默认 / Is default")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "name": "A股默认",
                "market_type": "a_share",
                "description": "A股市场默认成本模型"
            }
        }
    )


class SimulationConfig(BaseModel):
    """
    模拟配置 / Simulation Configuration
    
    定义模拟会话的完整配置
    Defines complete configuration for simulation session
    """
    strategy_id: str = Field(..., description="策略ID / Strategy ID")
    symbols: List[str] = Field(..., min_length=1, description="标的列表 / Symbol list")
    start_date: datetime = Field(..., description="开始日期 / Start date")
    end_date: datetime = Field(..., description="结束日期 / End date")
    initial_capital: float = Field(default=1000000.0, gt=0, description="初始资金 / Initial capital")
    cost_model_id: Optional[UUID] = Field(None, description="成本模型ID / Cost model ID")
    cost_config: Optional[CostConfig] = Field(None, description="自定义成本配置 / Custom cost config")
    replay_speed: float = Field(default=1.0, ge=1.0, le=100.0, description="回放速度 / Replay speed")
    data_version: Optional[str] = Field(None, description="数据版本(DVC) / Data version")
    model_id: Optional[str] = Field(None, description="模型ID / Model ID")
    model_version: Optional[str] = Field(None, description="模型版本 / Model version")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="策略参数 / Strategy params")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "strategy_id": "momentum_v1",
                "symbols": ["000001.SZ", "600000.SH"],
                "start_date": "2023-01-01T00:00:00Z",
                "end_date": "2023-12-31T00:00:00Z",
                "initial_capital": 1000000.0,
                "replay_speed": 10.0
            }
        }
    )


class SimulationSession(BaseModel):
    """
    模拟会话模型 / Simulation Session Model
    
    记录模拟会话的完整状态
    Records complete state of simulation session
    
    Attributes:
        session_id: 会话ID / Session ID
        config: 模拟配置 / Simulation configuration
        status: 会话状态 / Session status
        account: 虚拟账户 / Virtual account
        current_time: 当前模拟时间 / Current simulation time
        progress_pct: 进度百分比 / Progress percentage
    """
    session_id: UUID = Field(default_factory=uuid4, description="会话ID / Session ID")
    config: SimulationConfig = Field(..., description="模拟配置 / Simulation config")
    status: SimulationStatus = Field(default=SimulationStatus.PENDING, description="状态 / Status")
    account: Optional[VirtualAccount] = Field(None, description="虚拟账户 / Virtual account")
    current_time: Optional[datetime] = Field(None, description="当前模拟时间 / Current time")
    progress_pct: float = Field(default=0.0, ge=0, le=100, description="进度 / Progress")
    processed_bars: int = Field(default=0, ge=0, description="已处理K线数 / Processed bars")
    total_bars: int = Field(default=0, ge=0, description="总K线数 / Total bars")
    error_message: Optional[str] = Field(None, description="错误信息 / Error message")
    
    # 版本绑定 / Version binding
    strategy_version: Optional[str] = Field(None, description="策略版本(Git) / Strategy version")
    data_version: Optional[str] = Field(None, description="数据版本(DVC) / Data version")
    model_version: Optional[str] = Field(None, description="模型版本(MLflow) / Model version")
    
    # 时间戳 / Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    started_at: Optional[datetime] = Field(None, description="开始时间 / Started at")
    completed_at: Optional[datetime] = Field(None, description="完成时间 / Completed at")
    created_by: Optional[UUID] = Field(None, description="创建者ID / Created by")
    deleted_at: Optional[datetime] = Field(None, description="删除时间 / Deleted at")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "status": "running",
                "progress_pct": 45.5,
                "current_time": "2023-06-15T10:30:00Z"
            }
        }
    )


class SimulatedOrder(BaseModel):
    """
    模拟订单模型 / Simulated Order Model
    
    记录模拟交易中的订单
    Records orders in simulation trading
    """
    order_id: UUID = Field(default_factory=uuid4, description="订单ID / Order ID")
    session_id: UUID = Field(..., description="会话ID / Session ID")
    symbol: str = Field(..., description="标的代码 / Symbol code")
    side: str = Field(..., description="买卖方向 / Side")
    order_type: str = Field(default="market", description="订单类型 / Order type")
    quantity: float = Field(..., gt=0, description="数量 / Quantity")
    price: Optional[float] = Field(None, description="限价 / Limit price")
    
    # 成交信息 / Fill info
    status: str = Field(default="pending", description="状态 / Status")
    filled_quantity: float = Field(default=0.0, ge=0, description="成交数量 / Filled quantity")
    filled_price: float = Field(default=0.0, ge=0, description="成交价格 / Filled price")
    
    # 成本信息 / Cost info
    commission: float = Field(default=0.0, ge=0, description="佣金 / Commission")
    slippage_cost: float = Field(default=0.0, ge=0, description="滑点成本 / Slippage cost")
    stamp_duty: float = Field(default=0.0, ge=0, description="印花税 / Stamp duty")
    total_cost: float = Field(default=0.0, ge=0, description="总成本 / Total cost")
    
    # 风控信息 / Risk info
    risk_check_passed: bool = Field(default=True, description="风控检查通过 / Risk check passed")
    risk_check_message: Optional[str] = Field(None, description="风控信息 / Risk message")
    
    # 时间戳 / Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    filled_at: Optional[datetime] = Field(None, description="成交时间 / Filled at")
    simulation_time: datetime = Field(..., description="模拟时间 / Simulation time")
    
    # 关联信息 / Related info
    signal_id: Optional[str] = Field(None, description="信号ID / Signal ID")
    strategy_id: Optional[str] = Field(None, description="策略ID / Strategy ID")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "000001.SZ",
                "side": "buy",
                "quantity": 1000,
                "filled_price": 10.52,
                "commission": 5.0
            }
        }
    )


class SimulationReport(BaseModel):
    """
    模拟报告模型 / Simulation Report Model
    
    模拟会话的完整报告
    Complete report for simulation session
    """
    session_id: UUID = Field(..., description="会话ID / Session ID")
    config: SimulationConfig = Field(..., description="模拟配置 / Simulation config")
    
    # 性能指标 / Performance metrics
    total_return: float = Field(default=0.0, description="总收益率 / Total return")
    annual_return: float = Field(default=0.0, description="年化收益率 / Annual return")
    sharpe_ratio: float = Field(default=0.0, description="夏普比率 / Sharpe ratio")
    max_drawdown: float = Field(default=0.0, description="最大回撤 / Max drawdown")
    win_rate: float = Field(default=0.0, ge=0, le=1, description="胜率 / Win rate")
    profit_factor: float = Field(default=0.0, ge=0, description="盈亏比 / Profit factor")
    
    # 交易统计 / Trade statistics
    total_trades: int = Field(default=0, ge=0, description="总交易次数 / Total trades")
    winning_trades: int = Field(default=0, ge=0, description="盈利交易 / Winning trades")
    losing_trades: int = Field(default=0, ge=0, description="亏损交易 / Losing trades")
    
    # 成本统计 / Cost statistics
    total_commission: float = Field(default=0.0, ge=0, description="总佣金 / Total commission")
    total_slippage: float = Field(default=0.0, ge=0, description="总滑点 / Total slippage")
    total_stamp_duty: float = Field(default=0.0, ge=0, description="总印花税 / Total stamp duty")
    
    # 账户信息 / Account info
    initial_capital: float = Field(..., description="初始资金 / Initial capital")
    final_value: float = Field(default=0.0, description="最终资产 / Final value")
    realized_pnl: float = Field(default=0.0, description="已实现盈亏 / Realized P&L")
    
    # 版本信息 / Version info
    strategy_version: Optional[str] = Field(None, description="策略版本 / Strategy version")
    data_version: Optional[str] = Field(None, description="数据版本 / Data version")
    model_version: Optional[str] = Field(None, description="模型版本 / Model version")
    
    # 时间信息 / Time info
    execution_time_ms: float = Field(default=0.0, ge=0, description="执行时间(ms) / Execution time")
    generated_at: datetime = Field(default_factory=datetime.utcnow, description="生成时间 / Generated at")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total_return": 0.25,
                "sharpe_ratio": 1.5,
                "max_drawdown": 0.15,
                "total_trades": 50
            }
        }
    )
