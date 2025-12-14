"""
订单服务数据模型 / Order Service Data Models

定义订单相关的数据结构
Defines data structures for orders
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from enum import Enum
import uuid


class OrderStatus(str, Enum):
    """
    订单状态枚举 / Order Status Enum
    
    定义订单的生命周期状态
    Defines order lifecycle status
    """
    PENDING = "pending"           # 待提交 / Pending submission
    SUBMITTED = "submitted"       # 已提交 / Submitted
    PARTIAL_FILLED = "partial_filled"  # 部分成交 / Partially filled
    FILLED = "filled"             # 完全成交 / Fully filled
    CANCELLED = "cancelled"       # 已取消 / Cancelled
    REJECTED = "rejected"         # 已拒绝 / Rejected
    EXPIRED = "expired"           # 已过期 / Expired
    FAILED = "failed"             # 失败 / Failed


class OrderType(str, Enum):
    """
    订单类型枚举 / Order Type Enum
    """
    MARKET = "market"   # 市价单 / Market order
    LIMIT = "limit"     # 限价单 / Limit order
    STOP = "stop"       # 止损单 / Stop order
    STOP_LIMIT = "stop_limit"  # 止损限价单 / Stop limit order


class OrderSide(str, Enum):
    """
    订单方向枚举 / Order Side Enum
    """
    BUY = "buy"     # 买入 / Buy
    SELL = "sell"   # 卖出 / Sell


# 有效的状态转换 / Valid state transitions
VALID_STATE_TRANSITIONS: Dict[OrderStatus, List[OrderStatus]] = {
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
    OrderStatus.FILLED: [],  # 终态 / Terminal state
    OrderStatus.CANCELLED: [],  # 终态 / Terminal state
    OrderStatus.REJECTED: [],  # 终态 / Terminal state
    OrderStatus.EXPIRED: [],  # 终态 / Terminal state
    OrderStatus.FAILED: [],  # 终态 / Terminal state
}


def is_valid_transition(current: OrderStatus, target: OrderStatus) -> bool:
    """
    检查状态转换是否有效 / Check if state transition is valid
    
    Args:
        current: 当前状态 / Current status
        target: 目标状态 / Target status
        
    Returns:
        bool: 是否有效 / Whether valid
    """
    return target in VALID_STATE_TRANSITIONS.get(current, [])


@dataclass
class Order:
    """
    订单数据模型 / Order Data Model
    
    表示一个订单的完整信息
    Represents complete information of an order
    
    Attributes:
        order_id: 订单唯一ID / Order unique ID
        account_id: 账户ID / Account ID
        symbol: 标的代码 / Symbol code
        side: 买卖方向 / Side
        order_type: 订单类型 / Order type
        quantity: 数量 / Quantity
        price: 限价(市价单为None) / Limit price
        status: 订单状态 / Order status
        filled_quantity: 已成交数量 / Filled quantity
        filled_price: 成交均价 / Average filled price
        signal_id: 触发信号ID / Triggering signal ID
        strategy_id: 策略ID / Strategy ID
        broker_order_id: 券商订单ID / Broker order ID
        created_at: 创建时间 / Creation time
        updated_at: 更新时间 / Update time
        submitted_at: 提交时间 / Submission time
        filled_at: 成交时间 / Fill time
        slippage: 滑点 / Slippage
        commission: 手续费 / Commission
        reject_reason: 拒绝原因 / Rejection reason
        retry_count: 重试次数 / Retry count
        metadata: 元数据 / Metadata
    """
    # 必填字段 / Required fields
    account_id: str
    symbol: str
    side: OrderSide
    order_type: OrderType
    quantity: float
    
    # 自动生成字段 / Auto-generated fields
    order_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # 可选字段 / Optional fields
    price: Optional[float] = None
    stop_price: Optional[float] = None
    
    # 状态字段 / Status fields
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0.0
    filled_price: float = 0.0
    
    # 关联字段 / Related fields
    signal_id: str = ""
    strategy_id: str = ""
    broker_order_id: str = ""
    
    # 时间字段 / Time fields
    submitted_at: Optional[datetime] = None
    filled_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    
    # 执行详情 / Execution details
    slippage: float = 0.0
    commission: float = 0.0
    reject_reason: str = ""
    retry_count: int = 0
    
    # 元数据 / Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    # 版本控制 / Version control
    version: int = 1
    
    def can_transition_to(self, target_status: OrderStatus) -> bool:
        """
        检查是否可以转换到目标状态 / Check if can transition to target status
        """
        return is_valid_transition(self.status, target_status)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "order_id": self.order_id,
            "account_id": self.account_id,
            "symbol": self.symbol,
            "side": self.side.value,
            "order_type": self.order_type.value,
            "quantity": self.quantity,
            "price": self.price,
            "stop_price": self.stop_price,
            "status": self.status.value,
            "filled_quantity": self.filled_quantity,
            "filled_price": self.filled_price,
            "signal_id": self.signal_id,
            "strategy_id": self.strategy_id,
            "broker_order_id": self.broker_order_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "submitted_at": self.submitted_at.isoformat() if self.submitted_at else None,
            "filled_at": self.filled_at.isoformat() if self.filled_at else None,
            "cancelled_at": self.cancelled_at.isoformat() if self.cancelled_at else None,
            "slippage": self.slippage,
            "commission": self.commission,
            "reject_reason": self.reject_reason,
            "retry_count": self.retry_count,
            "metadata": self.metadata,
            "version": self.version,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Order":
        """从字典创建 / Create from dictionary"""
        def parse_datetime(val):
            if val is None:
                return None
            if isinstance(val, datetime):
                return val
            return datetime.fromisoformat(val)
        
        return cls(
            order_id=data.get("order_id", str(uuid.uuid4())),
            account_id=data["account_id"],
            symbol=data["symbol"],
            side=OrderSide(data["side"]),
            order_type=OrderType(data["order_type"]),
            quantity=data["quantity"],
            price=data.get("price"),
            stop_price=data.get("stop_price"),
            status=OrderStatus(data.get("status", "pending")),
            filled_quantity=data.get("filled_quantity", 0.0),
            filled_price=data.get("filled_price", 0.0),
            signal_id=data.get("signal_id", ""),
            strategy_id=data.get("strategy_id", ""),
            broker_order_id=data.get("broker_order_id", ""),
            created_at=parse_datetime(data.get("created_at")) or datetime.now(timezone.utc),
            updated_at=parse_datetime(data.get("updated_at")) or datetime.now(timezone.utc),
            submitted_at=parse_datetime(data.get("submitted_at")),
            filled_at=parse_datetime(data.get("filled_at")),
            cancelled_at=parse_datetime(data.get("cancelled_at")),
            slippage=data.get("slippage", 0.0),
            commission=data.get("commission", 0.0),
            reject_reason=data.get("reject_reason", ""),
            retry_count=data.get("retry_count", 0),
            metadata=data.get("metadata", {}),
            version=data.get("version", 1),
        )


@dataclass
class ShadowOrder:
    """
    影子订单数据模型 / Shadow Order Data Model
    
    用于影子交易模式，不实际提交到券商
    Used for shadow trading mode, not actually submitted to broker
    
    Attributes:
        order_id: 订单唯一ID / Order unique ID
        account_id: 账户ID / Account ID
        strategy_id: 策略ID / Strategy ID
        symbol: 标的代码 / Symbol code
        side: 买卖方向 / Side
        quantity: 数量 / Quantity
        signal_price: 信号价格 / Signal price
        market_price: 市场价格 / Market price
        simulated_fill_price: 模拟成交价 / Simulated fill price
        simulated_pnl: 模拟盈亏 / Simulated P&L
        created_at: 创建时间 / Creation time
        updated_at: 更新时间 / Update time
        closed_at: 平仓时间 / Close time
        is_closed: 是否已平仓 / Whether closed
    """
    # 必填字段 / Required fields
    account_id: str
    strategy_id: str
    symbol: str
    side: OrderSide
    quantity: float
    signal_price: float
    
    # 自动生成字段 / Auto-generated fields
    order_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # 市场价格字段 / Market price fields
    market_price: float = 0.0
    simulated_fill_price: float = 0.0
    
    # 盈亏字段 / P&L fields
    simulated_pnl: float = 0.0
    unrealized_pnl: float = 0.0
    
    # 状态字段 / Status fields
    is_closed: bool = False
    closed_at: Optional[datetime] = None
    close_price: float = 0.0
    
    # 关联字段 / Related fields
    signal_id: str = ""
    
    # 元数据 / Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def calculate_pnl(self, current_price: float) -> float:
        """
        计算盈亏 / Calculate P&L
        
        Args:
            current_price: 当前价格 / Current price
            
        Returns:
            float: 盈亏金额 / P&L amount
        """
        if self.side == OrderSide.BUY:
            return (current_price - self.simulated_fill_price) * self.quantity
        else:
            return (self.simulated_fill_price - current_price) * self.quantity
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "order_id": self.order_id,
            "account_id": self.account_id,
            "strategy_id": self.strategy_id,
            "symbol": self.symbol,
            "side": self.side.value,
            "quantity": self.quantity,
            "signal_price": self.signal_price,
            "market_price": self.market_price,
            "simulated_fill_price": self.simulated_fill_price,
            "simulated_pnl": self.simulated_pnl,
            "unrealized_pnl": self.unrealized_pnl,
            "is_closed": self.is_closed,
            "closed_at": self.closed_at.isoformat() if self.closed_at else None,
            "close_price": self.close_price,
            "signal_id": self.signal_id,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ShadowOrder":
        """从字典创建 / Create from dictionary"""
        def parse_datetime(val):
            if val is None:
                return None
            if isinstance(val, datetime):
                return val
            return datetime.fromisoformat(val)
        
        return cls(
            order_id=data.get("order_id", str(uuid.uuid4())),
            account_id=data["account_id"],
            strategy_id=data["strategy_id"],
            symbol=data["symbol"],
            side=OrderSide(data["side"]),
            quantity=data["quantity"],
            signal_price=data["signal_price"],
            market_price=data.get("market_price", 0.0),
            simulated_fill_price=data.get("simulated_fill_price", 0.0),
            simulated_pnl=data.get("simulated_pnl", 0.0),
            unrealized_pnl=data.get("unrealized_pnl", 0.0),
            is_closed=data.get("is_closed", False),
            closed_at=parse_datetime(data.get("closed_at")),
            close_price=data.get("close_price", 0.0),
            signal_id=data.get("signal_id", ""),
            created_at=parse_datetime(data.get("created_at")) or datetime.now(timezone.utc),
            updated_at=parse_datetime(data.get("updated_at")) or datetime.now(timezone.utc),
            metadata=data.get("metadata", {}),
        )
