"""
影子交易引擎数据模型 / Shadow Trading Engine Data Models

定义影子交易相关的数据结构
Defines data structures for shadow trading
"""
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, ConfigDict


class ShadowSessionStatus(str, Enum):
    """
    影子会话状态枚举 / Shadow Session Status Enum
    """
    PENDING = "pending"         # 等待开始 / Pending start
    RUNNING = "running"         # 运行中 / Running
    PAUSED = "paused"           # 已暂停 / Paused
    STOPPED = "stopped"         # 已停止 / Stopped
    SWITCHED = "switched"       # 已切换到实盘 / Switched to live


class ShadowOrderStatus(str, Enum):
    """
    影子订单状态枚举 / Shadow Order Status Enum
    """
    GENERATED = "generated"     # 已生成 / Generated
    SIMULATED = "simulated"     # 已模拟成交 / Simulated fill
    EXPIRED = "expired"         # 已过期 / Expired


class ShadowOrder(BaseModel):
    """
    影子订单模型 / Shadow Order Model
    
    记录影子交易中的虚拟订单
    Records virtual orders in shadow trading
    
    Attributes:
        order_id: 订单ID / Order ID
        session_id: 会话ID / Session ID
        symbol: 标的代码 / Symbol code
        side: 买卖方向 / Side
        quantity: 数量 / Quantity
        signal_price: 信号时价格 / Price at signal time
        market_price: 当前市场价格 / Current market price
        simulated_fill_price: 模拟成交价格 / Simulated fill price
        data_latency_ms: 数据延迟(毫秒) / Data latency in ms
    """
    order_id: UUID = Field(default_factory=uuid4, description="订单ID / Order ID")
    session_id: UUID = Field(..., description="会话ID / Session ID")
    symbol: str = Field(..., description="标的代码 / Symbol code")
    side: str = Field(..., description="买卖方向 / Side (buy/sell)")
    order_type: str = Field(default="market", description="订单类型 / Order type")
    quantity: float = Field(..., gt=0, description="数量 / Quantity")
    
    # 价格信息 / Price info
    signal_price: float = Field(..., gt=0, description="信号时价格 / Signal price")
    market_price: float = Field(default=0.0, ge=0, description="当前市场价格 / Market price")
    simulated_fill_price: float = Field(default=0.0, ge=0, description="模拟成交价 / Simulated fill")
    
    # 延迟追踪 / Latency tracking
    data_latency_ms: float = Field(default=0.0, ge=0, description="数据延迟(ms) / Data latency")
    signal_latency_ms: float = Field(default=0.0, ge=0, description="信号延迟(ms) / Signal latency")
    total_latency_ms: float = Field(default=0.0, ge=0, description="总延迟(ms) / Total latency")
    
    # 盈亏信息 / P&L info
    unrealized_pnl: float = Field(default=0.0, description="未实现盈亏 / Unrealized P&L")
    realized_pnl: float = Field(default=0.0, description="已实现盈亏 / Realized P&L")
    
    # 成本信息 / Cost info
    estimated_commission: float = Field(default=0.0, ge=0, description="预估佣金 / Est. commission")
    estimated_slippage: float = Field(default=0.0, ge=0, description="预估滑点 / Est. slippage")
    
    # 风控信息 / Risk info
    risk_check_passed: bool = Field(default=True, description="风控检查通过 / Risk passed")
    risk_check_result: Optional[Dict[str, Any]] = Field(None, description="风控结果 / Risk result")
    
    # 状态和时间 / Status and time
    status: ShadowOrderStatus = Field(default=ShadowOrderStatus.GENERATED, description="状态 / Status")
    signal_time: datetime = Field(..., description="信号时间 / Signal time")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间 / Updated at")
    
    # 关联信息 / Related info
    signal_id: Optional[str] = Field(None, description="信号ID / Signal ID")
    strategy_id: Optional[str] = Field(None, description="策略ID / Strategy ID")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "000001.SZ",
                "side": "buy",
                "quantity": 1000,
                "signal_price": 10.50,
                "market_price": 10.52,
                "data_latency_ms": 15.5
            }
        }
    )
    
    def calculate_pnl(self, current_price: float) -> float:
        """
        计算盈亏 / Calculate P&L
        
        Args:
            current_price: 当前价格 / Current price
            
        Returns:
            float: 盈亏金额 / P&L amount
        """
        if self.status != ShadowOrderStatus.SIMULATED:
            return 0.0
        
        fill_price = self.simulated_fill_price or self.signal_price
        if self.side == "buy":
            self.unrealized_pnl = (current_price - fill_price) * self.quantity
        else:
            self.unrealized_pnl = (fill_price - current_price) * self.quantity
        
        # 扣除预估成本 / Deduct estimated costs
        self.unrealized_pnl -= (self.estimated_commission + self.estimated_slippage)
        self.updated_at = datetime.utcnow()
        return self.unrealized_pnl


class ShadowPosition(BaseModel):
    """
    影子持仓模型 / Shadow Position Model
    
    记录影子交易中的虚拟持仓
    Records virtual positions in shadow trading
    """
    symbol: str = Field(..., description="标的代码 / Symbol code")
    quantity: float = Field(default=0.0, description="持仓数量 / Quantity")
    avg_cost: float = Field(default=0.0, ge=0, description="平均成本 / Average cost")
    market_value: float = Field(default=0.0, description="市值 / Market value")
    unrealized_pnl: float = Field(default=0.0, description="未实现盈亏 / Unrealized P&L")
    realized_pnl: float = Field(default=0.0, description="已实现盈亏 / Realized P&L")
    last_price: float = Field(default=0.0, ge=0, description="最新价格 / Last price")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间 / Updated at")


class ShadowSession(BaseModel):
    """
    影子会话模型 / Shadow Session Model
    
    记录影子交易会话的完整状态
    Records complete state of shadow trading session
    
    Attributes:
        session_id: 会话ID / Session ID
        strategy_id: 策略ID / Strategy ID
        status: 会话状态 / Session status
        initial_capital: 初始资金 / Initial capital
        positions: 影子持仓 / Shadow positions
        orders: 影子订单 / Shadow orders
        total_pnl: 总盈亏 / Total P&L
        data_latency_avg_ms: 平均数据延迟 / Average data latency
    """
    session_id: UUID = Field(default_factory=uuid4, description="会话ID / Session ID")
    strategy_id: str = Field(..., description="策略ID / Strategy ID")
    account_id: Optional[str] = Field(None, description="关联账户ID / Related account ID")
    status: ShadowSessionStatus = Field(default=ShadowSessionStatus.PENDING, description="状态 / Status")
    
    # 资金信息 / Capital info
    initial_capital: float = Field(default=1000000.0, gt=0, description="初始资金 / Initial capital")
    cash: float = Field(default=0.0, description="现金余额 / Cash balance")
    
    # 持仓和订单 / Positions and orders
    positions: Dict[str, ShadowPosition] = Field(default_factory=dict, description="持仓 / Positions")
    order_count: int = Field(default=0, ge=0, description="订单数量 / Order count")
    
    # 盈亏统计 / P&L statistics
    total_pnl: float = Field(default=0.0, description="总盈亏 / Total P&L")
    realized_pnl: float = Field(default=0.0, description="已实现盈亏 / Realized P&L")
    unrealized_pnl: float = Field(default=0.0, description="未实现盈亏 / Unrealized P&L")
    
    # 延迟统计 / Latency statistics
    data_latency_avg_ms: float = Field(default=0.0, ge=0, description="平均数据延迟 / Avg data latency")
    data_latency_max_ms: float = Field(default=0.0, ge=0, description="最大数据延迟 / Max data latency")
    signal_latency_avg_ms: float = Field(default=0.0, ge=0, description="平均信号延迟 / Avg signal latency")
    
    # 风控统计 / Risk statistics
    risk_check_count: int = Field(default=0, ge=0, description="风控检查次数 / Risk check count")
    risk_reject_count: int = Field(default=0, ge=0, description="风控拒绝次数 / Risk reject count")
    
    # 版本绑定 / Version binding
    strategy_version: Optional[str] = Field(None, description="策略版本(Git) / Strategy version")
    model_id: Optional[str] = Field(None, description="模型ID / Model ID")
    model_version: Optional[str] = Field(None, description="模型版本(MLflow) / Model version")
    
    # 配置 / Configuration
    symbols: List[str] = Field(default_factory=list, description="标的列表 / Symbol list")
    cost_model_id: Optional[UUID] = Field(None, description="成本模型ID / Cost model ID")
    
    # 时间戳 / Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    started_at: Optional[datetime] = Field(None, description="开始时间 / Started at")
    stopped_at: Optional[datetime] = Field(None, description="停止时间 / Stopped at")
    switched_at: Optional[datetime] = Field(None, description="切换时间 / Switched at")
    created_by: Optional[UUID] = Field(None, description="创建者ID / Created by")
    deleted_at: Optional[datetime] = Field(None, description="删除时间 / Deleted at")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "strategy_id": "momentum_v1",
                "status": "running",
                "initial_capital": 1000000.0,
                "total_pnl": 5000.0,
                "data_latency_avg_ms": 12.5
            }
        }
    )
    
    def calculate_total_pnl(self) -> float:
        """
        计算总盈亏 / Calculate total P&L
        
        Returns:
            float: 总盈亏 / Total P&L
        """
        self.unrealized_pnl = sum(p.unrealized_pnl for p in self.positions.values())
        self.total_pnl = self.realized_pnl + self.unrealized_pnl
        return self.total_pnl


class ModeSwitchRequest(BaseModel):
    """
    模式切换请求 / Mode Switch Request
    
    从影子交易切换到实盘交易的请求
    Request to switch from shadow trading to live trading
    """
    session_id: UUID = Field(..., description="影子会话ID / Shadow session ID")
    target_account_id: str = Field(..., description="目标实盘账户ID / Target live account ID")
    preserve_positions: bool = Field(default=False, description="保留持仓 / Preserve positions")
    approval_user_id: Optional[UUID] = Field(None, description="审批人ID / Approver ID")
    approval_note: Optional[str] = Field(None, description="审批备注 / Approval note")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "target_account_id": "live-account-001",
                "preserve_positions": False
            }
        }
    )


class ModeSwitchValidation(BaseModel):
    """
    模式切换验证结果 / Mode Switch Validation Result
    
    验证影子交易是否可以切换到实盘
    Validates if shadow trading can switch to live
    """
    session_id: UUID = Field(..., description="会话ID / Session ID")
    can_switch: bool = Field(default=False, description="是否可切换 / Can switch")
    validation_errors: List[str] = Field(default_factory=list, description="验证错误 / Errors")
    validation_warnings: List[str] = Field(default_factory=list, description="验证警告 / Warnings")
    
    # 验证项 / Validation items
    strategy_config_valid: bool = Field(default=False, description="策略配置有效 / Strategy valid")
    risk_config_valid: bool = Field(default=False, description="风控配置有效 / Risk valid")
    account_valid: bool = Field(default=False, description="账户有效 / Account valid")
    min_shadow_duration_met: bool = Field(default=False, description="最小影子时长满足 / Min duration met")
    performance_acceptable: bool = Field(default=False, description="性能可接受 / Performance OK")
    
    # 统计信息 / Statistics
    shadow_duration_hours: float = Field(default=0.0, ge=0, description="影子运行时长(小时) / Duration")
    shadow_pnl: float = Field(default=0.0, description="影子盈亏 / Shadow P&L")
    shadow_order_count: int = Field(default=0, ge=0, description="影子订单数 / Order count")
    
    validated_at: datetime = Field(default_factory=datetime.utcnow, description="验证时间 / Validated at")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "can_switch": True,
                "strategy_config_valid": True,
                "shadow_duration_hours": 48.5,
                "shadow_pnl": 5000.0
            }
        }
    )


class ModeSwitchResult(BaseModel):
    """
    模式切换结果 / Mode Switch Result
    
    记录模式切换的执行结果
    Records mode switch execution result
    """
    switch_id: UUID = Field(default_factory=uuid4, description="切换ID / Switch ID")
    session_id: UUID = Field(..., description="影子会话ID / Shadow session ID")
    target_account_id: str = Field(..., description="目标账户ID / Target account ID")
    success: bool = Field(default=False, description="是否成功 / Success")
    error_message: Optional[str] = Field(None, description="错误信息 / Error message")
    
    # 切换前状态 / Pre-switch state
    pre_switch_pnl: float = Field(default=0.0, description="切换前盈亏 / Pre-switch P&L")
    pre_switch_positions: Dict[str, Any] = Field(default_factory=dict, description="切换前持仓 / Positions")
    
    # 审计信息 / Audit info
    approved_by: Optional[UUID] = Field(None, description="审批人 / Approved by")
    approval_note: Optional[str] = Field(None, description="审批备注 / Approval note")
    switched_at: datetime = Field(default_factory=datetime.utcnow, description="切换时间 / Switched at")
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "pre_switch_pnl": 5000.0
            }
        }
    )
