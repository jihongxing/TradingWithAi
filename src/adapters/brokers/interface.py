"""
券商适配器接口定义 / Broker Adapter Interface Definition

定义券商适配器的抽象接口
Defines abstract interface for broker adapters
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Any, Optional, List

from src.services.trading.order_service.models import Order, OrderStatus


@dataclass
class BrokerOrderResult:
    """
    券商订单结果 / Broker Order Result
    
    Attributes:
        success: 是否成功 / Whether successful
        broker_order_id: 券商订单ID / Broker order ID
        status: 订单状态 / Order status
        filled_quantity: 成交数量 / Filled quantity
        filled_price: 成交价格 / Filled price
        message: 消息 / Message
        raw_response: 原始响应 / Raw response
    """
    success: bool
    broker_order_id: str = ""
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: float = 0.0
    filled_price: float = 0.0
    message: str = ""
    raw_response: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.raw_response is None:
            self.raw_response = {}


@dataclass
class BrokerPosition:
    """
    券商持仓 / Broker Position
    
    Attributes:
        symbol: 标的代码 / Symbol code
        quantity: 持仓数量 / Position quantity
        average_price: 平均成本 / Average cost
        market_value: 市值 / Market value
        unrealized_pnl: 未实现盈亏 / Unrealized P&L
    """
    symbol: str
    quantity: float
    average_price: float
    market_value: float = 0.0
    unrealized_pnl: float = 0.0


@dataclass
class BrokerAccount:
    """
    券商账户信息 / Broker Account Info
    
    Attributes:
        account_id: 账户ID / Account ID
        balance: 余额 / Balance
        available: 可用资金 / Available funds
        margin_used: 已用保证金 / Used margin
        positions: 持仓列表 / Position list
    """
    account_id: str
    balance: float
    available: float
    margin_used: float = 0.0
    positions: List[BrokerPosition] = None
    
    def __post_init__(self):
        if self.positions is None:
            self.positions = []


class BrokerAdapter(ABC):
    """
    券商适配器抽象基类 / Broker Adapter Abstract Base Class
    
    所有券商适配器必须实现此接口
    All broker adapters must implement this interface
    
    Features:
        - 订单提交 / Order submission
        - 订单取消 / Order cancellation
        - 订单查询 / Order query
        - 账户查询 / Account query
        
    Example:
        >>> class IBAdapter(BrokerAdapter):
        ...     async def submit_order(self, order: Order) -> BrokerOrderResult:
        ...         # IB specific implementation
        ...         pass
    """
    
    @property
    @abstractmethod
    def broker_name(self) -> str:
        """
        券商名称 / Broker name
        """
        pass
    
    @abstractmethod
    async def connect(self) -> bool:
        """
        连接到券商 / Connect to broker
        
        Returns:
            bool: 是否连接成功 / Whether connection successful
        """
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """
        断开连接 / Disconnect
        """
        pass
    
    @abstractmethod
    async def is_connected(self) -> bool:
        """
        检查连接状态 / Check connection status
        
        Returns:
            bool: 是否已连接 / Whether connected
        """
        pass
    
    @abstractmethod
    async def submit_order(self, order: Order) -> BrokerOrderResult:
        """
        提交订单 / Submit order
        
        Args:
            order: 订单 / Order
            
        Returns:
            BrokerOrderResult: 提交结果 / Submission result
        """
        pass
    
    @abstractmethod
    async def cancel_order(self, broker_order_id: str) -> BrokerOrderResult:
        """
        取消订单 / Cancel order
        
        Args:
            broker_order_id: 券商订单ID / Broker order ID
            
        Returns:
            BrokerOrderResult: 取消结果 / Cancellation result
        """
        pass
    
    @abstractmethod
    async def get_order_status(self, broker_order_id: str) -> BrokerOrderResult:
        """
        获取订单状态 / Get order status
        
        Args:
            broker_order_id: 券商订单ID / Broker order ID
            
        Returns:
            BrokerOrderResult: 订单状态 / Order status
        """
        pass
    
    @abstractmethod
    async def get_account(self) -> BrokerAccount:
        """
        获取账户信息 / Get account info
        
        Returns:
            BrokerAccount: 账户信息 / Account info
        """
        pass
    
    @abstractmethod
    async def get_positions(self) -> List[BrokerPosition]:
        """
        获取持仓列表 / Get position list
        
        Returns:
            List[BrokerPosition]: 持仓列表 / Position list
        """
        pass
