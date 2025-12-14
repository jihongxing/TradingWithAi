"""
订单服务接口定义 / Order Service Interface Definitions

定义订单服务的抽象接口
Defines abstract interfaces for order service
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Dict, Any

from src.services.trading.order_service.models import (
    Order,
    OrderStatus,
    ShadowOrder,
)


class IOrderService(ABC):
    """
    订单服务接口 / Order Service Interface
    
    处理订单的创建、执行和管理
    Handles order creation, execution and management
    """
    
    @abstractmethod
    async def create_order(
        self,
        account_id: str,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        signal_id: Optional[str] = None
    ) -> Order:
        """
        创建订单 / Create order
        
        Args:
            account_id: 账户ID / Account ID
            symbol: 标的代码 / Symbol code
            side: 买卖方向 / Side (buy/sell)
            order_type: 订单类型 / Order type (market/limit)
            quantity: 数量 / Quantity
            price: 价格(限价单) / Price (for limit orders)
            signal_id: 关联信号ID / Related signal ID
            
        Returns:
            Order: 创建的订单 / Created order
        """
        pass
    
    @abstractmethod
    async def submit_order(self, order_id: str) -> Order:
        """
        提交订单到券商 / Submit order to broker
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            Order: 更新后的订单 / Updated order
        """
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str) -> Order:
        """
        取消订单 / Cancel order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            Order: 更新后的订单 / Updated order
        """
        pass
    
    @abstractmethod
    async def get_order(self, order_id: str) -> Optional[Order]:
        """
        获取订单 / Get order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            Optional[Order]: 订单或None / Order or None
        """
        pass
    
    @abstractmethod
    async def list_orders(
        self,
        account_id: Optional[str] = None,
        status: Optional[OrderStatus] = None,
        symbol: Optional[str] = None,
        limit: int = 100
    ) -> List[Order]:
        """
        列出订单 / List orders
        
        Args:
            account_id: 账户ID过滤 / Account ID filter
            status: 状态过滤 / Status filter
            symbol: 标的过滤 / Symbol filter
            limit: 返回数量限制 / Return limit
            
        Returns:
            List[Order]: 订单列表 / Order list
        """
        pass


class IOrderRepository(ABC):
    """
    订单仓库接口 / Order Repository Interface
    
    处理订单的持久化操作
    Handles order persistence operations
    """
    
    @abstractmethod
    async def create(self, order: Order) -> Order:
        """创建订单 / Create order"""
        pass
    
    @abstractmethod
    async def get(self, order_id: str) -> Optional[Order]:
        """获取订单 / Get order"""
        pass
    
    @abstractmethod
    async def update(self, order: Order) -> Order:
        """更新订单 / Update order"""
        pass
    
    @abstractmethod
    async def list(
        self,
        account_id: Optional[str] = None,
        status: Optional[OrderStatus] = None,
        symbol: Optional[str] = None,
        limit: int = 100
    ) -> List[Order]:
        """列出订单 / List orders"""
        pass


class IShadowOrderRepository(ABC):
    """
    影子订单仓库接口 / Shadow Order Repository Interface
    
    处理影子订单的持久化操作
    Handles shadow order persistence operations
    """
    
    @abstractmethod
    async def create(self, order: ShadowOrder) -> ShadowOrder:
        """创建影子订单 / Create shadow order"""
        pass
    
    @abstractmethod
    async def get(self, order_id: str) -> Optional[ShadowOrder]:
        """获取影子订单 / Get shadow order"""
        pass
    
    @abstractmethod
    async def update(self, order: ShadowOrder) -> ShadowOrder:
        """更新影子订单 / Update shadow order"""
        pass
    
    @abstractmethod
    async def list_by_strategy(
        self,
        strategy_id: str,
        limit: int = 100
    ) -> List[ShadowOrder]:
        """列出策略的影子订单 / List shadow orders by strategy"""
        pass
    
    @abstractmethod
    async def calculate_total_pnl(self, strategy_id: str) -> float:
        """计算策略总盈亏 / Calculate strategy total P&L"""
        pass
