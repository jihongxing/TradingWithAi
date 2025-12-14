"""
交易网关数据模型 / Trading Gateway Data Models

定义交易网关的核心数据结构
Defines core data structures for trading gateway
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from enum import Enum
import uuid
import hashlib
import json


# ============================================================================
# Enums / 枚举定义
# ============================================================================

class OrderSide(str, Enum):
    """
    订单方向枚举 / Order Side Enum
    """
    BUY = "buy"     # 买入 / Buy
    SELL = "sell"   # 卖出 / Sell


class OrderType(str, Enum):
    """
    订单类型枚举 / Order Type Enum
    """
    MARKET = "market"           # 市价单 / Market order
    LIMIT = "limit"             # 限价单 / Limit order
    STOP = "stop"               # 止损单 / Stop order
    STOP_LIMIT = "stop_limit"   # 止损限价单 / Stop limit order


class OrderStatus(str, Enum):
    """
    订单状态枚举 / Order Status Enum
    """
    PENDING = "pending"                 # 待提交 / Pending
    SUBMITTED = "submitted"             # 已提交 / Submitted
    PARTIAL_FILLED = "partial_filled"   # 部分成交 / Partially filled
    FILLED = "filled"                   # 完全成交 / Fully filled
    CANCELLED = "cancelled"             # 已取消 / Cancelled
    REJECTED = "rejected"               # 已拒绝 / Rejected
    EXPIRED = "expired"                 # 已过期 / Expired
    FAILED = "failed"                   # 失败 / Failed


class TimeInForce(str, Enum):
    """
    订单有效期枚举 / Time In Force Enum
    """
    DAY = "day"         # 当日有效 / Day order
    GTC = "gtc"         # 撤销前有效 / Good till cancelled
    IOC = "ioc"         # 立即成交或取消 / Immediate or cancel
    FOK = "fok"         # 全部成交或取消 / Fill or kill
    GTD = "gtd"         # 指定日期前有效 / Good till date


class BrokerProtocol(str, Enum):
    """
    券商协议类型枚举 / Broker Protocol Enum
    """
    REST = "rest"           # REST API
    WEBSOCKET = "websocket" # WebSocket
    FIX = "fix"             # FIX Protocol
    MOCK = "mock"           # Mock for testing


class ConnectionStatus(str, Enum):
    """
    连接状态枚举 / Connection Status Enum
    """
    DISCONNECTED = "disconnected"   # 未连接 / Disconnected
    CONNECTING = "connecting"       # 连接中 / Connecting
    CONNECTED = "connected"         # 已连接 / Connected
    RECONNECTING = "reconnecting"   # 重连中 / Reconnecting
    ERROR = "error"                 # 错误 / Error


class RiskCheckResultType(str, Enum):
    """
    风控检查结果类型枚举 / Risk Check Result Type Enum
    """
    PASSED = "passed"               # 通过 / Passed
    REJECTED = "rejected"           # 拒绝 / Rejected
    WARNING = "warning"             # 警告 / Warning


# ============================================================================
# Valid State Transitions / 有效状态转换
# ============================================================================

VALID_ORDER_TRANSITIONS: Dict[OrderStatus, List[OrderStatus]] = {
    OrderStatus.PENDING: [
        OrderStatus.SUBMITTED,
        OrderStatus.CANCELLED,
        OrderStatus.REJECTED,
        OrderStatus.FAILED,
    ],
    OrderStatus.SUBMITTED: [
        OrderStatus.PARTIAL_FILLED,
        OrderStatus.FILLED,
        OrderStatus.CANCELLED,
        OrderStatus.REJECTED,
        OrderStatus.EXPIRED,
    ],
    OrderStatus.PARTIAL_FILLED: [
        OrderStatus.FILLED,
        OrderStatus.CANCELLED,
    ],
    OrderStatus.FILLED: [],      # Terminal state / 终态
    OrderStatus.CANCELLED: [],   # Terminal state / 终态
    OrderStatus.REJECTED: [],    # Terminal state / 终态
    OrderStatus.EXPIRED: [],     # Terminal state / 终态
    OrderStatus.FAILED: [],      # Terminal state / 终态
}


def is_valid_order_transition(current: OrderStatus, target: OrderStatus) -> bool:
    """
    检查订单状态转换是否有效 / Check if order state transition is valid
    
    Args:
        current: 当前状态 / Current status
        target: 目标状态 / Target status
        
    Returns:
        bool: 是否有效 / Whether valid
    """
    return target in VALID_ORDER_TRANSITIONS.get(current, [])


def is_terminal_status(status: OrderStatus) -> bool:
    """
    检查是否为终态 / Check if status is terminal
    
    Args:
        status: 订单状态 / Order status
        
    Returns:
        bool: 是否为终态 / Whether terminal
    """
    return len(VALID_ORDER_TRANSITIONS.get(status, [])) == 0


# ============================================================================
# Data Models / 数据模型
# ============================================================================

@dataclass
class GatewayOrder:
    """
    网关订单数据模型 / Gateway Order Data Model
    
    表示交易网关中的订单完整信息
    Represents complete order information in trading gateway
    
    Attributes:
        order_id: 订单唯一ID / Order unique ID
        account_id: 账户ID / Account ID
        broker_id: 券商ID / Broker ID
        symbol: 标的代码 / Symbol code
        side: 买卖方向 / Side
        order_type: 订单类型 / Order type
        quantity: 数量 / Quantity
        price: 限价 / Limit price
        stop_price: 止损价 / Stop price
        time_in_force: 有效期类型 / Time in force
        status: 订单状态 / Order status
        filled_quantity: 已成交数量 / Filled quantity
        average_fill_price: 平均成交价 / Average fill price
        remaining_quantity: 剩余数量 / Remaining quantity
        broker_order_id: 券商订单ID / Broker order ID
        strategy_id: 策略ID / Strategy ID
        signal_id: 信号ID / Signal ID
        created_at: 创建时间 / Creation time
        updated_at: 更新时间 / Update time
        submitted_at: 提交时间 / Submission time
        filled_at: 成交时间 / Fill time
        cancelled_at: 取消时间 / Cancellation time
        reject_reason: 拒绝原因 / Rejection reason
        commission: 手续费 / Commission
        slippage: 滑点 / Slippage
        metadata: 元数据 / Metadata
        version: 版本号(乐观锁) / Version (optimistic lock)
    """
    # Required fields / 必填字段
    account_id: str
    broker_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    
    # Auto-generated fields / 自动生成字段
    order_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Optional fields / 可选字段
    price: Optional[float] = None
    stop_price: Optional[float] = None
    time_in_force: TimeInForce = TimeInForce.DAY
    expire_time: Optional[datetime] = None
    
    # Status fields / 状态字段
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0.0
    average_fill_price: float = 0.0
    remaining_quantity: float = 0.0
    
    # Related fields / 关联字段
    broker_order_id: str = ""
    strategy_id: str = ""
    signal_id: str = ""
    
    # Time fields / 时间字段
    submitted_at: Optional[datetime] = None
    filled_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    
    # Execution details / 执行详情
    reject_reason: str = ""
    commission: float = 0.0
    slippage: float = 0.0
    retry_count: int = 0
    
    # Metadata / 元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Version control / 版本控制
    version: int = 1
    
    def __post_init__(self):
        """初始化后处理 / Post initialization"""
        if self.remaining_quantity == 0.0:
            self.remaining_quantity = self.quantity
    
    def can_transition_to(self, target_status: OrderStatus) -> bool:
        """
        检查是否可以转换到目标状态 / Check if can transition to target status
        """
        return is_valid_order_transition(self.status, target_status)
    
    def is_terminal(self) -> bool:
        """
        检查是否为终态 / Check if in terminal state
        """
        return is_terminal_status(self.status)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "order_id": self.order_id,
            "account_id": self.account_id,
            "broker_id": self.broker_id,
            "symbol": self.symbol,
            "side": self.side.value,
            "order_type": self.order_type.value,
            "quantity": self.quantity,
            "price": self.price,
            "stop_price": self.stop_price,
            "time_in_force": self.time_in_force.value,
            "expire_time": self.expire_time.isoformat() if self.expire_time else None,
            "status": self.status.value,
            "filled_quantity": self.filled_quantity,
            "average_fill_price": self.average_fill_price,
            "remaining_quantity": self.remaining_quantity,
            "broker_order_id": self.broker_order_id,
            "strategy_id": self.strategy_id,
            "signal_id": self.signal_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
            "filled_at": self.filled_at.isoformat() if self.filled_at else None,
            "cancelled_at": self.cancelled_at.isoformat() if self.cancelled_at else None,
            "reject_reason": self.reject_reason,
            "commission": self.commission,
            "slippage": self.slippage,
            "retry_count": self.retry_count,
            "metadata": self.metadata,
            "version": self.version,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GatewayOrder":
        """从字典创建 / Create from dictionary"""
        def parse_dt(val):
            if val is None:
                return None
            if isinstance(val, datetime):
                return val
            return datetime.fromisoformat(val)
        
        return cls(
            order_id=data.get("order_id", str(uuid.uuid4())),
            account_id=data["account_id"],
            broker_id=data["broker_id"],
            symbol=data["symbol"],
            side=OrderSide(data["side"]),
            order_type=OrderType(data["order_type"]),
            quantity=data["quantity"],
            price=data.get("price"),
            stop_price=data.get("stop_price"),
            time_in_force=TimeInForce(data.get("time_in_force", "day")),
            expire_time=parse_dt(data.get("expire_time")),
            status=OrderStatus(data.get("status", "pending")),
            filled_quantity=data.get("filled_quantity", 0.0),
            average_fill_price=data.get("average_fill_price", 0.0),
            remaining_quantity=data.get("remaining_quantity", 0.0),
            broker_order_id=data.get("broker_order_id", ""),
            strategy_id=data.get("strategy_id", ""),
            signal_id=data.get("signal_id", ""),
            created_at=parse_dt(data.get("created_at")) or datetime.now(timezone.utc),
            updated_at=parse_dt(data.get("updated_at")) or datetime.now(timezone.utc),
            submitted_at=parse_dt(data.get("submitted_at")),
            filled_at=parse_dt(data.get("filled_at")),
            cancelled_at=parse_dt(data.get("cancelled_at")),
            reject_reason=data.get("reject_reason", ""),
            commission=data.get("commission", 0.0),
            slippage=data.get("slippage", 0.0),
            retry_count=data.get("retry_count", 0),
            metadata=data.get("metadata", {}),
            version=data.get("version", 1),
        )


@dataclass
class Fill:
    """
    成交记录数据模型 / Fill Data Model
    
    表示一笔成交的完整信息
    Represents complete information of a fill
    
    Attributes:
        fill_id: 成交唯一ID / Fill unique ID
        order_id: 订单ID / Order ID
        broker_fill_id: 券商成交ID / Broker fill ID
        symbol: 标的代码 / Symbol code
        side: 买卖方向 / Side
        quantity: 成交数量 / Fill quantity
        price: 成交价格 / Fill price
        commission: 手续费 / Commission
        timestamp: 成交时间 / Fill time
        account_id: 账户ID / Account ID
        broker_id: 券商ID / Broker ID
        is_partial: 是否部分成交 / Whether partial fill
        metadata: 元数据 / Metadata
    """
    # Required fields / 必填字段
    order_id: str
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    
    # Auto-generated fields / 自动生成字段
    fill_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Optional fields / 可选字段
    broker_fill_id: str = ""
    commission: float = 0.0
    account_id: str = ""
    broker_id: str = ""
    is_partial: bool = False
    
    # Metadata / 元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def notional_value(self) -> float:
        """
        计算成交金额 / Calculate notional value
        """
        return self.quantity * self.price
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "fill_id": self.fill_id,
            "order_id": self.order_id,
            "broker_fill_id": self.broker_fill_id,
            "symbol": self.symbol,
            "side": self.side.value,
            "quantity": self.quantity,
            "price": self.price,
            "commission": self.commission,
            "timestamp": self.timestamp.isoformat(),
            "account_id": self.account_id,
            "broker_id": self.broker_id,
            "is_partial": self.is_partial,
            "notional_value": self.notional_value,
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Fill":
        """从字典创建 / Create from dictionary"""
        def parse_dt(val):
            if val is None:
                return None
            if isinstance(val, datetime):
                return val
            return datetime.fromisoformat(val)
        
        return cls(
            fill_id=data.get("fill_id", str(uuid.uuid4())),
            order_id=data["order_id"],
            broker_fill_id=data.get("broker_fill_id", ""),
            symbol=data["symbol"],
            side=OrderSide(data["side"]),
            quantity=data["quantity"],
            price=data["price"],
            commission=data.get("commission", 0.0),
            timestamp=parse_dt(data.get("timestamp")) or datetime.now(timezone.utc),
            account_id=data.get("account_id", ""),
            broker_id=data.get("broker_id", ""),
            is_partial=data.get("is_partial", False),
            metadata=data.get("metadata", {}),
        )


@dataclass
class Position:
    """
    持仓数据模型 / Position Data Model
    
    表示账户持仓的完整信息
    Represents complete position information
    
    Attributes:
        position_id: 持仓唯一ID / Position unique ID
        account_id: 账户ID / Account ID
        broker_id: 券商ID / Broker ID
        symbol: 标的代码 / Symbol code
        quantity: 持仓数量(正为多头,负为空头) / Position quantity
        average_cost: 平均成本 / Average cost
        market_price: 市场价格 / Market price
        market_value: 市值 / Market value
        unrealized_pnl: 未实现盈亏 / Unrealized P&L
        realized_pnl: 已实现盈亏 / Realized P&L
        cost_basis: 成本基础 / Cost basis
        created_at: 创建时间 / Creation time
        updated_at: 更新时间 / Update time
        last_fill_id: 最后成交ID / Last fill ID
        metadata: 元数据 / Metadata
    """
    # Required fields / 必填字段
    account_id: str
    broker_id: str
    symbol: str
    
    # Auto-generated fields / 自动生成字段
    position_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Position fields / 持仓字段
    quantity: float = 0.0
    average_cost: float = 0.0
    market_price: float = 0.0
    
    # P&L fields / 盈亏字段
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    cost_basis: float = 0.0
    
    # Related fields / 关联字段
    last_fill_id: str = ""
    
    # Metadata / 元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Version control / 版本控制
    version: int = 1
    
    @property
    def market_value(self) -> float:
        """
        计算市值 / Calculate market value
        """
        return abs(self.quantity) * self.market_price
    
    @property
    def is_long(self) -> bool:
        """
        是否为多头 / Whether long position
        """
        return self.quantity > 0
    
    @property
    def is_short(self) -> bool:
        """
        是否为空头 / Whether short position
        """
        return self.quantity < 0
    
    @property
    def is_flat(self) -> bool:
        """
        是否为空仓 / Whether flat
        """
        return self.quantity == 0
    
    def update_from_fill(self, fill: Fill) -> None:
        """
        根据成交更新持仓 / Update position from fill
        
        Args:
            fill: 成交记录 / Fill record
        """
        old_quantity = self.quantity
        old_cost_basis = self.cost_basis
        
        if fill.side == OrderSide.BUY:
            # 买入增加持仓 / Buy increases position
            new_quantity = old_quantity + fill.quantity
            if old_quantity >= 0:
                # 加仓 / Adding to long
                self.cost_basis = old_cost_basis + (fill.quantity * fill.price)
            else:
                # 平空仓 / Closing short
                if new_quantity >= 0:
                    # 完全平仓或反向 / Fully closed or reversed
                    closed_qty = abs(old_quantity)
                    self.realized_pnl += closed_qty * (self.average_cost - fill.price)
                    if new_quantity > 0:
                        self.cost_basis = new_quantity * fill.price
                    else:
                        self.cost_basis = 0.0
                else:
                    # 部分平仓 / Partial close
                    self.realized_pnl += fill.quantity * (self.average_cost - fill.price)
                    self.cost_basis = abs(new_quantity) * self.average_cost
        else:
            # 卖出减少持仓 / Sell decreases position
            new_quantity = old_quantity - fill.quantity
            if old_quantity <= 0:
                # 加空仓 / Adding to short
                self.cost_basis = old_cost_basis + (fill.quantity * fill.price)
            else:
                # 平多仓 / Closing long
                if new_quantity <= 0:
                    # 完全平仓或反向 / Fully closed or reversed
                    closed_qty = old_quantity
                    self.realized_pnl += closed_qty * (fill.price - self.average_cost)
                    if new_quantity < 0:
                        self.cost_basis = abs(new_quantity) * fill.price
                    else:
                        self.cost_basis = 0.0
                else:
                    # 部分平仓 / Partial close
                    self.realized_pnl += fill.quantity * (fill.price - self.average_cost)
                    self.cost_basis = new_quantity * self.average_cost
        
        self.quantity = new_quantity
        if self.quantity != 0:
            self.average_cost = self.cost_basis / abs(self.quantity)
        else:
            self.average_cost = 0.0
        
        self.last_fill_id = fill.fill_id
        self.updated_at = datetime.now(timezone.utc)
    
    def update_market_price(self, price: float) -> None:
        """
        更新市场价格和未实现盈亏 / Update market price and unrealized P&L
        
        Args:
            price: 市场价格 / Market price
        """
        self.market_price = price
        if self.quantity > 0:
            self.unrealized_pnl = self.quantity * (price - self.average_cost)
        elif self.quantity < 0:
            self.unrealized_pnl = abs(self.quantity) * (self.average_cost - price)
        else:
            self.unrealized_pnl = 0.0
        self.updated_at = datetime.now(timezone.utc)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "position_id": self.position_id,
            "account_id": self.account_id,
            "broker_id": self.broker_id,
            "symbol": self.symbol,
            "quantity": self.quantity,
            "average_cost": self.average_cost,
            "market_price": self.market_price,
            "market_value": self.market_value,
            "unrealized_pnl": self.unrealized_pnl,
            "realized_pnl": self.realized_pnl,
            "cost_basis": self.cost_basis,
            "is_long": self.is_long,
            "is_short": self.is_short,
            "is_flat": self.is_flat,
            "last_fill_id": self.last_fill_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata,
            "version": self.version,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Position":
        """从字典创建 / Create from dictionary"""
        def parse_dt(val):
            if val is None:
                return None
            if isinstance(val, datetime):
                return val
            return datetime.fromisoformat(val)
        
        return cls(
            position_id=data.get("position_id", str(uuid.uuid4())),
            account_id=data["account_id"],
            broker_id=data["broker_id"],
            symbol=data["symbol"],
            quantity=data.get("quantity", 0.0),
            average_cost=data.get("average_cost", 0.0),
            market_price=data.get("market_price", 0.0),
            unrealized_pnl=data.get("unrealized_pnl", 0.0),
            realized_pnl=data.get("realized_pnl", 0.0),
            cost_basis=data.get("cost_basis", 0.0),
            last_fill_id=data.get("last_fill_id", ""),
            created_at=parse_dt(data.get("created_at")) or datetime.now(timezone.utc),
            updated_at=parse_dt(data.get("updated_at")) or datetime.now(timezone.utc),
            metadata=data.get("metadata", {}),
            version=data.get("version", 1),
        )


@dataclass
class BrokerConfig:
    """
    券商配置数据模型 / Broker Config Data Model
    
    表示券商连接配置
    Represents broker connection configuration
    
    Attributes:
        broker_id: 券商唯一ID / Broker unique ID
        name: 券商名称 / Broker name
        protocol: 协议类型 / Protocol type
        api_endpoint: API端点 / API endpoint
        credentials: 认证凭据(加密存储) / Credentials (encrypted)
        settings: 其他设置 / Other settings
        is_enabled: 是否启用 / Whether enabled
        is_paper_trading: 是否模拟交易 / Whether paper trading
        supported_order_types: 支持的订单类型 / Supported order types
        supported_symbols: 支持的标的 / Supported symbols
        rate_limit: 速率限制 / Rate limit
        created_at: 创建时间 / Creation time
        updated_at: 更新时间 / Update time
        created_by: 创建人 / Created by
    """
    # Required fields / 必填字段
    name: str
    protocol: BrokerProtocol
    api_endpoint: str
    
    # Auto-generated fields / 自动生成字段
    broker_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Credentials / 认证凭据
    credentials: Dict[str, str] = field(default_factory=dict)
    
    # Settings / 设置
    settings: Dict[str, Any] = field(default_factory=dict)
    is_enabled: bool = True
    is_paper_trading: bool = False
    
    # Capabilities / 能力
    supported_order_types: List[OrderType] = field(default_factory=lambda: [OrderType.MARKET, OrderType.LIMIT])
    supported_symbols: List[str] = field(default_factory=list)  # Empty = all
    rate_limit: int = 100  # Requests per second
    
    # Retry settings / 重试设置
    max_retries: int = 3
    retry_delay_ms: int = 1000
    connection_timeout_ms: int = 5000
    
    # Audit / 审计
    created_by: str = ""
    
    # Version control / 版本控制
    version: int = 1
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "broker_id": self.broker_id,
            "name": self.name,
            "protocol": self.protocol.value,
            "api_endpoint": self.api_endpoint,
            "credentials": self.credentials,
            "settings": self.settings,
            "is_enabled": self.is_enabled,
            "is_paper_trading": self.is_paper_trading,
            "supported_order_types": [ot.value for ot in self.supported_order_types],
            "supported_symbols": self.supported_symbols,
            "rate_limit": self.rate_limit,
            "max_retries": self.max_retries,
            "retry_delay_ms": self.retry_delay_ms,
            "connection_timeout_ms": self.connection_timeout_ms,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "created_by": self.created_by,
            "version": self.version,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BrokerConfig":
        """从字典创建 / Create from dictionary"""
        def parse_dt(val):
            if val is None:
                return None
            if isinstance(val, datetime):
                return val
            return datetime.fromisoformat(val)
        
        return cls(
            broker_id=data.get("broker_id", str(uuid.uuid4())),
            name=data["name"],
            protocol=BrokerProtocol(data["protocol"]),
            api_endpoint=data["api_endpoint"],
            credentials=data.get("credentials", {}),
            settings=data.get("settings", {}),
            is_enabled=data.get("is_enabled", True),
            is_paper_trading=data.get("is_paper_trading", False),
            supported_order_types=[OrderType(ot) for ot in data.get("supported_order_types", ["market", "limit"])],
            supported_symbols=data.get("supported_symbols", []),
            rate_limit=data.get("rate_limit", 100),
            max_retries=data.get("max_retries", 3),
            retry_delay_ms=data.get("retry_delay_ms", 1000),
            connection_timeout_ms=data.get("connection_timeout_ms", 5000),
            created_at=parse_dt(data.get("created_at")) or datetime.now(timezone.utc),
            updated_at=parse_dt(data.get("updated_at")) or datetime.now(timezone.utc),
            created_by=data.get("created_by", ""),
            version=data.get("version", 1),
        )


@dataclass
class RiskLimit:
    """
    风控限制数据模型 / Risk Limit Data Model
    
    表示风控限制规则
    Represents risk limit rules
    
    Attributes:
        limit_id: 限制唯一ID / Limit unique ID
        name: 限制名称 / Limit name
        limit_type: 限制类型 / Limit type
        account_id: 账户ID(空为全局) / Account ID (empty = global)
        symbol: 标的(空为所有) / Symbol (empty = all)
        max_value: 最大值 / Maximum value
        current_value: 当前值 / Current value
        is_enabled: 是否启用 / Whether enabled
        created_at: 创建时间 / Creation time
        updated_at: 更新时间 / Update time
    """
    # Required fields / 必填字段
    name: str
    limit_type: str  # position_limit, order_size_limit, daily_loss_limit, etc.
    max_value: float
    
    # Auto-generated fields / 自动生成字段
    limit_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Scope fields / 范围字段
    account_id: str = ""  # Empty = global
    symbol: str = ""  # Empty = all symbols
    broker_id: str = ""  # Empty = all brokers
    
    # Value fields / 值字段
    current_value: float = 0.0
    warning_threshold: float = 0.8  # 80% of max
    
    # Status / 状态
    is_enabled: bool = True
    is_breached: bool = False
    last_breach_at: Optional[datetime] = None
    
    # Metadata / 元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # Version control / 版本控制
    version: int = 1
    
    @property
    def usage_ratio(self) -> float:
        """
        计算使用率 / Calculate usage ratio
        """
        if self.max_value == 0:
            return 0.0
        return self.current_value / self.max_value
    
    @property
    def is_warning(self) -> bool:
        """
        是否达到警告阈值 / Whether at warning threshold
        """
        return self.usage_ratio >= self.warning_threshold
    
    def check(self, value: float) -> bool:
        """
        检查值是否超限 / Check if value exceeds limit
        
        Args:
            value: 要检查的值 / Value to check
            
        Returns:
            bool: 是否通过(未超限) / Whether passed (not exceeded)
        """
        return (self.current_value + value) <= self.max_value
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "limit_id": self.limit_id,
            "name": self.name,
            "limit_type": self.limit_type,
            "account_id": self.account_id,
            "symbol": self.symbol,
            "broker_id": self.broker_id,
            "max_value": self.max_value,
            "current_value": self.current_value,
            "warning_threshold": self.warning_threshold,
            "usage_ratio": self.usage_ratio,
            "is_enabled": self.is_enabled,
            "is_breached": self.is_breached,
            "is_warning": self.is_warning,
            "last_breach_at": self.last_breach_at.isoformat() if self.last_breach_at else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata,
            "version": self.version,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RiskLimit":
        """从字典创建 / Create from dictionary"""
        def parse_dt(val):
            if val is None:
                return None
            if isinstance(val, datetime):
                return val
            return datetime.fromisoformat(val)
        
        return cls(
            limit_id=data.get("limit_id", str(uuid.uuid4())),
            name=data["name"],
            limit_type=data["limit_type"],
            account_id=data.get("account_id", ""),
            symbol=data.get("symbol", ""),
            broker_id=data.get("broker_id", ""),
            max_value=data["max_value"],
            current_value=data.get("current_value", 0.0),
            warning_threshold=data.get("warning_threshold", 0.8),
            is_enabled=data.get("is_enabled", True),
            is_breached=data.get("is_breached", False),
            last_breach_at=parse_dt(data.get("last_breach_at")),
            created_at=parse_dt(data.get("created_at")) or datetime.now(timezone.utc),
            updated_at=parse_dt(data.get("updated_at")) or datetime.now(timezone.utc),
            metadata=data.get("metadata", {}),
            version=data.get("version", 1),
        )


@dataclass
class ExecutionReport:
    """
    执行报告数据模型 / Execution Report Data Model
    
    表示订单执行状态变更报告
    Represents order execution status change report
    
    Attributes:
        report_id: 报告唯一ID / Report unique ID
        order_id: 订单ID / Order ID
        broker_order_id: 券商订单ID / Broker order ID
        exec_type: 执行类型 / Execution type
        status: 订单状态 / Order status
        filled_quantity: 本次成交数量 / This fill quantity
        filled_price: 本次成交价格 / This fill price
        cumulative_quantity: 累计成交数量 / Cumulative filled quantity
        average_price: 平均成交价 / Average fill price
        remaining_quantity: 剩余数量 / Remaining quantity
        commission: 手续费 / Commission
        text: 文本说明 / Text description
        timestamp: 时间戳 / Timestamp
    """
    # Required fields / 必填字段
    order_id: str
    exec_type: str  # new, partial_fill, fill, cancelled, rejected, expired
    status: OrderStatus
    
    # Auto-generated fields / 自动生成字段
    report_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Broker fields / 券商字段
    broker_order_id: str = ""
    broker_exec_id: str = ""
    
    # Fill fields / 成交字段
    filled_quantity: float = 0.0
    filled_price: float = 0.0
    cumulative_quantity: float = 0.0
    average_price: float = 0.0
    remaining_quantity: float = 0.0
    
    # Cost fields / 费用字段
    commission: float = 0.0
    
    # Info fields / 信息字段
    text: str = ""
    reject_reason: str = ""
    
    # Metadata / 元数据
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "report_id": self.report_id,
            "order_id": self.order_id,
            "broker_order_id": self.broker_order_id,
            "broker_exec_id": self.broker_exec_id,
            "exec_type": self.exec_type,
            "status": self.status.value,
            "filled_quantity": self.filled_quantity,
            "filled_price": self.filled_price,
            "cumulative_quantity": self.cumulative_quantity,
            "average_price": self.average_price,
            "remaining_quantity": self.remaining_quantity,
            "commission": self.commission,
            "text": self.text,
            "reject_reason": self.reject_reason,
            "timestamp": self.timestamp.isoformat(),
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ExecutionReport":
        """从字典创建 / Create from dictionary"""
        def parse_dt(val):
            if val is None:
                return None
            if isinstance(val, datetime):
                return val
            return datetime.fromisoformat(val)
        
        return cls(
            report_id=data.get("report_id", str(uuid.uuid4())),
            order_id=data["order_id"],
            broker_order_id=data.get("broker_order_id", ""),
            broker_exec_id=data.get("broker_exec_id", ""),
            exec_type=data["exec_type"],
            status=OrderStatus(data["status"]),
            filled_quantity=data.get("filled_quantity", 0.0),
            filled_price=data.get("filled_price", 0.0),
            cumulative_quantity=data.get("cumulative_quantity", 0.0),
            average_price=data.get("average_price", 0.0),
            remaining_quantity=data.get("remaining_quantity", 0.0),
            commission=data.get("commission", 0.0),
            text=data.get("text", ""),
            reject_reason=data.get("reject_reason", ""),
            timestamp=parse_dt(data.get("timestamp")) or datetime.now(timezone.utc),
            metadata=data.get("metadata", {}),
        )


@dataclass
class AuditEntry:
    """
    审计日志条目数据模型 / Audit Entry Data Model
    
    表示一条审计日志记录
    Represents an audit log entry
    
    Attributes:
        entry_id: 条目唯一ID / Entry unique ID
        timestamp: 时间戳 / Timestamp
        action: 操作类型 / Action type
        entity_type: 实体类型 / Entity type
        entity_id: 实体ID / Entity ID
        user_id: 用户ID / User ID
        account_id: 账户ID / Account ID
        before_state: 操作前状态 / State before action
        after_state: 操作后状态 / State after action
        details: 详细信息 / Details
        ip_address: IP地址 / IP address
        user_agent: 用户代理 / User agent
        hash: 哈希值(用于完整性验证) / Hash (for integrity verification)
        prev_hash: 前一条记录哈希 / Previous entry hash
    """
    # Required fields / 必填字段
    action: str  # create_order, submit_order, cancel_order, fill_order, etc.
    entity_type: str  # order, position, fill, broker_config, risk_limit
    entity_id: str
    
    # Auto-generated fields / 自动生成字段
    entry_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Context fields / 上下文字段
    user_id: str = ""
    account_id: str = ""
    session_id: str = ""
    request_id: str = ""
    trace_id: str = ""
    
    # State fields / 状态字段
    before_state: Dict[str, Any] = field(default_factory=dict)
    after_state: Dict[str, Any] = field(default_factory=dict)
    details: Dict[str, Any] = field(default_factory=dict)
    
    # Client info / 客户端信息
    ip_address: str = ""
    user_agent: str = ""
    
    # Integrity fields / 完整性字段
    hash: str = ""
    prev_hash: str = ""
    sequence: int = 0
    
    def compute_hash(self) -> str:
        """
        计算条目哈希 / Compute entry hash
        
        Returns:
            str: SHA256哈希值 / SHA256 hash
        """
        data = {
            "entry_id": self.entry_id,
            "timestamp": self.timestamp.isoformat(),
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "user_id": self.user_id,
            "account_id": self.account_id,
            "before_state": self.before_state,
            "after_state": self.after_state,
            "prev_hash": self.prev_hash,
            "sequence": self.sequence,
        }
        content = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(content.encode()).hexdigest()
    
    def set_hash(self) -> None:
        """
        设置条目哈希 / Set entry hash
        """
        self.hash = self.compute_hash()
    
    def verify_hash(self) -> bool:
        """
        验证条目哈希 / Verify entry hash
        
        Returns:
            bool: 哈希是否有效 / Whether hash is valid
        """
        return self.hash == self.compute_hash()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "entry_id": self.entry_id,
            "timestamp": self.timestamp.isoformat(),
            "action": self.action,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "user_id": self.user_id,
            "account_id": self.account_id,
            "session_id": self.session_id,
            "request_id": self.request_id,
            "trace_id": self.trace_id,
            "before_state": self.before_state,
            "after_state": self.after_state,
            "details": self.details,
            "ip_address": self.ip_address,
            "user_agent": self.user_agent,
            "hash": self.hash,
            "prev_hash": self.prev_hash,
            "sequence": self.sequence,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AuditEntry":
        """从字典创建 / Create from dictionary"""
        def parse_dt(val):
            if val is None:
                return None
            if isinstance(val, datetime):
                return val
            return datetime.fromisoformat(val)
        
        return cls(
            entry_id=data.get("entry_id", str(uuid.uuid4())),
            timestamp=parse_dt(data.get("timestamp")) or datetime.now(timezone.utc),
            action=data["action"],
            entity_type=data["entity_type"],
            entity_id=data["entity_id"],
            user_id=data.get("user_id", ""),
            account_id=data.get("account_id", ""),
            session_id=data.get("session_id", ""),
            request_id=data.get("request_id", ""),
            trace_id=data.get("trace_id", ""),
            before_state=data.get("before_state", {}),
            after_state=data.get("after_state", {}),
            details=data.get("details", {}),
            ip_address=data.get("ip_address", ""),
            user_agent=data.get("user_agent", ""),
            hash=data.get("hash", ""),
            prev_hash=data.get("prev_hash", ""),
            sequence=data.get("sequence", 0),
        )


@dataclass
class RiskCheckRequest:
    """
    风控检查请求 / Risk Check Request
    
    用于提交风控检查的请求数据
    Request data for risk check submission
    """
    account_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    price: Optional[float] = None
    broker_id: str = ""
    strategy_id: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "account_id": self.account_id,
            "symbol": self.symbol,
            "side": self.side.value,
            "order_type": self.order_type.value,
            "quantity": self.quantity,
            "price": self.price,
            "broker_id": self.broker_id,
            "strategy_id": self.strategy_id,
        }


@dataclass
class RiskCheckResponse:
    """
    风控检查响应 / Risk Check Response
    
    风控检查的结果
    Result of risk check
    """
    passed: bool
    result_type: RiskCheckResultType
    violations: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[Dict[str, Any]] = field(default_factory=list)
    check_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    latency_ms: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "check_id": self.check_id,
            "passed": self.passed,
            "result_type": self.result_type.value,
            "violations": self.violations,
            "warnings": self.warnings,
            "timestamp": self.timestamp.isoformat(),
            "latency_ms": self.latency_ms,
        }
