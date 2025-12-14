"""
模拟券商适配器实现 / Simulated Broker Adapter Implementation

用于开发、测试和影子交易模式
For development, testing and shadow trading mode
"""

import asyncio
import logging
import random
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import uuid

from src.adapters.brokers.interface import (
    BrokerAdapter,
    BrokerOrderResult,
    BrokerPosition,
    BrokerAccount,
)
from src.services.trading.order_service.models import Order, OrderStatus, OrderType

logger = logging.getLogger(__name__)


class SimulatedBrokerAdapter(BrokerAdapter):
    """
    模拟券商适配器 / Simulated Broker Adapter
    
    模拟订单执行，支持配置延迟和成交率
    Simulates order execution with configurable latency and fill rates
    
    Features:
        - 可配置执行延迟 / Configurable execution latency
        - 可配置成交率 / Configurable fill rate
        - 可配置滑点 / Configurable slippage
        - 模拟部分成交 / Simulated partial fills
        
    Example:
        >>> adapter = SimulatedBrokerAdapter(
        ...     latency_ms=50,
        ...     fill_rate=0.95,
        ...     slippage_bps=5
        ... )
        >>> await adapter.connect()
        >>> result = await adapter.submit_order(order)
    """
    
    def __init__(
        self,
        account_id: str = "SIM-001",
        initial_balance: float = 1000000.0,
        latency_ms: float = 50.0,
        fill_rate: float = 0.95,
        slippage_bps: float = 5.0,
        partial_fill_probability: float = 0.1
    ):
        """
        初始化模拟券商适配器 / Initialize simulated broker adapter
        
        Args:
            account_id: 账户ID / Account ID
            initial_balance: 初始余额 / Initial balance
            latency_ms: 执行延迟(毫秒) / Execution latency in ms
            fill_rate: 成交率(0-1) / Fill rate (0-1)
            slippage_bps: 滑点(基点) / Slippage in basis points
            partial_fill_probability: 部分成交概率 / Partial fill probability
        """
        self._account_id = account_id
        self._initial_balance = initial_balance
        self._latency_ms = latency_ms
        self._fill_rate = fill_rate
        self._slippage_bps = slippage_bps
        self._partial_fill_probability = partial_fill_probability
        
        self._connected = False
        self._balance = initial_balance
        self._positions: Dict[str, BrokerPosition] = {}
        self._orders: Dict[str, Dict[str, Any]] = {}
    
    @property
    def broker_name(self) -> str:
        """券商名称 / Broker name"""
        return "simulated"
    
    async def connect(self) -> bool:
        """
        连接到模拟券商 / Connect to simulated broker
        """
        await asyncio.sleep(0.01)  # 模拟连接延迟 / Simulate connection latency
        self._connected = True
        logger.info(f"Connected to simulated broker: {self._account_id}")
        return True
    
    async def disconnect(self) -> None:
        """
        断开连接 / Disconnect
        """
        self._connected = False
        logger.info("Disconnected from simulated broker")
    
    async def is_connected(self) -> bool:
        """
        检查连接状态 / Check connection status
        """
        return self._connected
    
    async def submit_order(self, order: Order) -> BrokerOrderResult:
        """
        提交订单 / Submit order
        
        模拟订单执行过程
        Simulates order execution process
        """
        if not self._connected:
            return BrokerOrderResult(
                success=False,
                message="Not connected to broker / 未连接到券商"
            )
        
        # 模拟执行延迟 / Simulate execution latency
        await asyncio.sleep(self._latency_ms / 1000)
        
        # 生成券商订单ID / Generate broker order ID
        broker_order_id = f"SIM-{uuid.uuid4().hex[:8].upper()}"
        
        # 决定是否成交 / Decide whether to fill
        if random.random() > self._fill_rate:
            # 订单被拒绝 / Order rejected
            self._orders[broker_order_id] = {
                "order": order,
                "status": OrderStatus.REJECTED,
                "filled_quantity": 0.0,
                "filled_price": 0.0,
            }
            
            return BrokerOrderResult(
                success=False,
                broker_order_id=broker_order_id,
                status=OrderStatus.REJECTED,
                message="Order rejected by simulated broker / 订单被模拟券商拒绝"
            )
        
        # 计算成交价格(考虑滑点) / Calculate fill price (with slippage)
        base_price = order.price or 100.0  # 市价单使用默认价格 / Market order uses default
        slippage_factor = self._slippage_bps / 10000
        
        if order.side.value == "buy":
            fill_price = base_price * (1 + slippage_factor)
        else:
            fill_price = base_price * (1 - slippage_factor)
        
        # 决定是否部分成交 / Decide whether partial fill
        if random.random() < self._partial_fill_probability:
            fill_quantity = order.quantity * random.uniform(0.3, 0.9)
            status = OrderStatus.PARTIAL_FILLED
        else:
            fill_quantity = order.quantity
            status = OrderStatus.FILLED
        
        # 更新持仓 / Update positions
        await self._update_position(order.symbol, order.side.value, fill_quantity, fill_price)
        
        # 存储订单 / Store order
        self._orders[broker_order_id] = {
            "order": order,
            "status": status,
            "filled_quantity": fill_quantity,
            "filled_price": fill_price,
        }
        
        logger.info(
            f"Simulated order executed: {broker_order_id} "
            f"{order.side.value} {fill_quantity}/{order.quantity} @ {fill_price}"
        )
        
        return BrokerOrderResult(
            success=True,
            broker_order_id=broker_order_id,
            status=status,
            filled_quantity=fill_quantity,
            filled_price=fill_price,
            message="Order executed successfully / 订单执行成功"
        )
    
    async def cancel_order(self, broker_order_id: str) -> BrokerOrderResult:
        """
        取消订单 / Cancel order
        """
        if not self._connected:
            return BrokerOrderResult(
                success=False,
                message="Not connected to broker / 未连接到券商"
            )
        
        await asyncio.sleep(self._latency_ms / 1000)
        
        if broker_order_id not in self._orders:
            return BrokerOrderResult(
                success=False,
                broker_order_id=broker_order_id,
                message="Order not found / 订单未找到"
            )
        
        order_data = self._orders[broker_order_id]
        
        # 只能取消未完成的订单 / Can only cancel pending orders
        if order_data["status"] in [OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED]:
            return BrokerOrderResult(
                success=False,
                broker_order_id=broker_order_id,
                status=order_data["status"],
                message=f"Cannot cancel order in {order_data['status'].value} status"
            )
        
        order_data["status"] = OrderStatus.CANCELLED
        
        return BrokerOrderResult(
            success=True,
            broker_order_id=broker_order_id,
            status=OrderStatus.CANCELLED,
            filled_quantity=order_data["filled_quantity"],
            filled_price=order_data["filled_price"],
            message="Order cancelled successfully / 订单取消成功"
        )
    
    async def get_order_status(self, broker_order_id: str) -> BrokerOrderResult:
        """
        获取订单状态 / Get order status
        """
        if not self._connected:
            return BrokerOrderResult(
                success=False,
                message="Not connected to broker / 未连接到券商"
            )
        
        if broker_order_id not in self._orders:
            return BrokerOrderResult(
                success=False,
                broker_order_id=broker_order_id,
                message="Order not found / 订单未找到"
            )
        
        order_data = self._orders[broker_order_id]
        
        return BrokerOrderResult(
            success=True,
            broker_order_id=broker_order_id,
            status=order_data["status"],
            filled_quantity=order_data["filled_quantity"],
            filled_price=order_data["filled_price"],
            message="Order status retrieved / 订单状态已获取"
        )
    
    async def get_account(self) -> BrokerAccount:
        """
        获取账户信息 / Get account info
        """
        positions = await self.get_positions()
        
        # 计算持仓市值 / Calculate position market value
        total_market_value = sum(p.market_value for p in positions)
        
        return BrokerAccount(
            account_id=self._account_id,
            balance=self._balance,
            available=self._balance - total_market_value,
            margin_used=0.0,
            positions=positions
        )
    
    async def get_positions(self) -> List[BrokerPosition]:
        """
        获取持仓列表 / Get position list
        """
        return list(self._positions.values())
    
    async def _update_position(
        self,
        symbol: str,
        side: str,
        quantity: float,
        price: float
    ) -> None:
        """
        更新持仓 / Update position
        
        Args:
            symbol: 标的代码 / Symbol code
            side: 买卖方向 / Side
            quantity: 数量 / Quantity
            price: 价格 / Price
        """
        if symbol not in self._positions:
            self._positions[symbol] = BrokerPosition(
                symbol=symbol,
                quantity=0.0,
                average_price=0.0,
                market_value=0.0,
                unrealized_pnl=0.0
            )
        
        pos = self._positions[symbol]
        
        if side == "buy":
            # 计算新的平均成本 / Calculate new average cost
            total_cost = pos.quantity * pos.average_price + quantity * price
            new_quantity = pos.quantity + quantity
            
            if new_quantity > 0:
                pos.average_price = total_cost / new_quantity
            
            pos.quantity = new_quantity
            
            # 更新余额 / Update balance
            self._balance -= quantity * price
            
        else:  # sell
            pos.quantity -= quantity
            
            # 更新余额 / Update balance
            self._balance += quantity * price
        
        # 更新市值 / Update market value
        pos.market_value = pos.quantity * price
        pos.unrealized_pnl = pos.quantity * (price - pos.average_price)
        
        # 如果持仓为0，移除 / Remove if position is 0
        if abs(pos.quantity) < 0.0001:
            del self._positions[symbol]
    
    def reset(self) -> None:
        """
        重置模拟器状态 / Reset simulator state
        """
        self._balance = self._initial_balance
        self._positions.clear()
        self._orders.clear()
        logger.info("Simulated broker reset")
