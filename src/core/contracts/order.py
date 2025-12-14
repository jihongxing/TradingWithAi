"""
订单契约 / Order Contract

定义订单的标准格式
Defines standard format for orders
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import uuid

from .base import SerializableMixin


@dataclass
class Order(SerializableMixin):
    """
    订单标准格式 / Standard Order Format
    
    用途: 统一策略输出和交易执行的订单格式
    Purpose: Unify order format between strategy output and trade execution
    
    Fields:
        order_id: 订单唯一ID / Order unique ID (auto-generated)
        timestamp: 订单创建时间 / Order creation time
        symbol: 标的代码 / Symbol code
        side: 买卖方向 "buy"/"sell" / Side
        order_type: 订单类型 "market"/"limit" / Order type
        quantity: 数量 / Quantity
        price: 限价(市价单为None) / Limit price (None for market orders)
        status: 状态 / Status
        filled_quantity: 已成交数量 / Filled quantity
        filled_price: 成交均价 / Average filled price
        strategy_id: 策略ID / Strategy ID
        signal_id: 触发信号ID / Triggering signal ID
        
    Example:
        >>> from datetime import datetime
        >>> order = Order(
        ...     symbol="AAPL",
        ...     timestamp=datetime.utcnow(),
        ...     side="buy",
        ...     order_type="limit",
        ...     quantity=100.0,
        ...     price=150.0,
        ...     strategy_id="momentum_v1"
        ... )
    """
    # 必填字段 / Required fields
    symbol: str
    timestamp: datetime
    side: str  # "buy" or "sell"
    order_type: str  # "market" or "limit"
    quantity: float
    
    # 可选字段 / Optional fields
    price: Optional[float] = None
    
    # 自动生成字段 / Auto-generated fields
    order_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # 状态字段 / Status fields
    status: str = "pending"
    filled_quantity: float = 0.0
    filled_price: float = 0.0
    
    # 关联字段 / Related fields
    strategy_id: str = ""
    signal_id: str = ""
