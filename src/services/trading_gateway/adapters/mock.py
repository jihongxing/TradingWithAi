"""
模拟券商适配器 / Mock Broker Adapter

用于测试和开发的模拟券商实现
Mock broker implementation for testing and development
"""

import asyncio
import logging
import random
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from src.services.trading_gateway.adapters.base import BaseBrokerAdapter
from src.services.trading_gateway.models import (
    GatewayOrder,
    Position,
    ExecutionReport,
    BrokerConfig,
    OrderType,
    OrderSide,
    OrderStatus,
    BrokerProtocol,
)

logger = logging.getLogger(__name__)


class MockBrokerAdapter(BaseBrokerAdapter):
    """
    模拟券商适配器 / Mock Broker Adapter
    
    提供模拟的券商功能用于测试:
    - 模拟订单提交/取消/修改 / Simulated order submit/cancel/modify
    - 模拟成交 / Simulated fills
    - 模拟持仓 / Simulated positions
    
    Provides simulated broker functionality for testing:
    - Simulated order submit/cancel/modify
    - Simulated fills
    - Simulated positions
    
    Example:
        >>> config = BrokerConfig(
        ...     name="mock-broker",
        ...     protocol=BrokerProtocol.MOCK,
        ...     api_endpoint="mock://localhost"
        ... )
        >>> adapter = MockBrokerAdapter(config)
        >>> await adapter.connect()
        >>> report = await adapter.submit_order(order)
    """
    
    def __init__(
        self,
        config: BrokerConfig,
        fill_probability: float = 1.0,
        fill_delay_ms: int = 100,
        partial_fill_probability: float = 0.0,
        rejection_probability: float = 0.0
    ):
        """
        初始化模拟适配器 / Initialize mock adapter
        
        Args:
            config: 券商配置 / Broker configuration
            fill_probability: 成交概率 / Fill probability (0-1)
            fill_delay_ms: 成交延迟毫秒 / Fill delay in milliseconds
            partial_fill_probability: 部分成交概率 / Partial fill probability
            rejection_probability: 拒绝概率 / Rejection probability
        """
        super().__init__(config)
        
        self._fill_probability = fill_probability
        self._fill_delay_ms = fill_delay_ms
        self._partial_fill_probability = partial_fill_probability
        self._rejection_probability = rejection_probability
        
        # Internal state / 内部状态
        self._orders: Dict[str, GatewayOrder] = {}
        self._positions: Dict[str, Position] = {}
        self._is_connected = False
        self._order_counter = 0
    
    # ========================================================================
    # Connection Methods / 连接方法
    # ========================================================================
    
    async def _do_connect(self) -> bool:
        """
        执行模拟连接 / Perform mock connection
        """
        await asyncio.sleep(0.01)  # Simulate connection delay
        self._is_connected = True
        self._session_id = str(uuid.uuid4())
        logger.info(f"Mock broker connected, session: {self._session_id}")
        return True
    
    async def _do_disconnect(self) -> None:
        """
        执行模拟断开 / Perform mock disconnection
        """
        self._is_connected = False
        logger.info("Mock broker disconnected")
    
    # ========================================================================
    # Order Methods / 订单方法
    # ========================================================================
    
    async def submit_order(self, order: GatewayOrder) -> ExecutionReport:
        """
        提交订单 / Submit order
        
        Args:
            order: 订单 / Order
            
        Returns:
            ExecutionReport: 执行报告 / Execution report
        """
        # Generate broker order ID / 生成券商订单ID
        self._order_counter += 1
        broker_order_id = f"MOCK-{self._order_counter:08d}"
        
        # Check for rejection / 检查是否拒绝
        if random.random() < self._rejection_probability:
            return ExecutionReport(
                order_id=order.order_id,
                broker_order_id=broker_order_id,
                exec_type="rejected",
                status=OrderStatus.REJECTED,
                reject_reason="Mock rejection for testing",
            )
        
        # Store order / 存储订单
        order.broker_order_id = broker_order_id
        order.status = OrderStatus.SUBMITTED
        order.submitted_at = datetime.now(timezone.utc)
        self._orders[broker_order_id] = order
        self.add_pending_order(order)
        
        # Create new order report / 创建新订单报告
        report = ExecutionReport(
            order_id=order.order_id,
            broker_order_id=broker_order_id,
            exec_type="new",
            status=OrderStatus.SUBMITTED,
            remaining_quantity=order.quantity,
        )
        
        # Schedule fill simulation / 安排成交模拟
        if self._fill_probability > 0:
            asyncio.create_task(self._simulate_fill(order))
        
        logger.info(f"Mock order submitted: {broker_order_id}")
        return report
    
    async def _simulate_fill(self, order: GatewayOrder) -> None:
        """
        模拟成交 / Simulate fill
        
        Args:
            order: 订单 / Order
        """
        await asyncio.sleep(self._fill_delay_ms / 1000)
        
        if random.random() > self._fill_probability:
            return
        
        # Determine fill quantity / 确定成交数量
        if random.random() < self._partial_fill_probability:
            fill_qty = order.quantity * random.uniform(0.3, 0.7)
        else:
            fill_qty = order.remaining_quantity
        
        # Calculate fill price / 计算成交价格
        if order.order_type == OrderType.MARKET:
            # Simulate market price with small slippage
            base_price = order.price or 100.0
            slippage = base_price * random.uniform(-0.001, 0.001)
            fill_price = base_price + slippage
        else:
            fill_price = order.price or 100.0
        
        # Update order state / 更新订单状态
        order.filled_quantity += fill_qty
        order.remaining_quantity = order.quantity - order.filled_quantity
        
        # Calculate average price / 计算平均价格
        if order.average_fill_price == 0:
            order.average_fill_price = fill_price
        else:
            total_value = (order.average_fill_price * (order.filled_quantity - fill_qty) +
                         fill_price * fill_qty)
            order.average_fill_price = total_value / order.filled_quantity
        
        # Update status / 更新状态
        if order.remaining_quantity <= 0:
            order.status = OrderStatus.FILLED
            order.filled_at = datetime.now(timezone.utc)
            self.remove_pending_order(order.order_id)
        else:
            order.status = OrderStatus.PARTIAL_FILLED
        
        # Update position / 更新持仓
        await self._update_position(order, fill_qty, fill_price)
        
        logger.info(
            f"Mock fill: {order.broker_order_id}, "
            f"qty={fill_qty}, price={fill_price}, status={order.status.value}"
        )
    
    async def _update_position(
        self,
        order: GatewayOrder,
        fill_qty: float,
        fill_price: float
    ) -> None:
        """
        更新持仓 / Update position
        
        Args:
            order: 订单 / Order
            fill_qty: 成交数量 / Fill quantity
            fill_price: 成交价格 / Fill price
        """
        key = f"{order.account_id}:{order.symbol}"
        
        if key not in self._positions:
            self._positions[key] = Position(
                account_id=order.account_id,
                broker_id=self.broker_id,
                symbol=order.symbol,
            )
        
        position = self._positions[key]
        
        if order.side == OrderSide.BUY:
            new_qty = position.quantity + fill_qty
            if position.quantity >= 0:
                # Adding to long
                new_cost = position.cost_basis + (fill_qty * fill_price)
                position.cost_basis = new_cost
            else:
                # Closing short
                if new_qty >= 0:
                    position.cost_basis = new_qty * fill_price if new_qty > 0 else 0
                else:
                    position.cost_basis = abs(new_qty) * position.average_cost
            position.quantity = new_qty
        else:
            new_qty = position.quantity - fill_qty
            if position.quantity <= 0:
                # Adding to short
                new_cost = position.cost_basis + (fill_qty * fill_price)
                position.cost_basis = new_cost
            else:
                # Closing long
                if new_qty <= 0:
                    position.cost_basis = abs(new_qty) * fill_price if new_qty < 0 else 0
                else:
                    position.cost_basis = new_qty * position.average_cost
            position.quantity = new_qty
        
        if position.quantity != 0:
            position.average_cost = position.cost_basis / abs(position.quantity)
        else:
            position.average_cost = 0
        
        position.market_price = fill_price
        position.updated_at = datetime.now(timezone.utc)
    
    async def cancel_order(self, order_id: str, broker_order_id: str) -> ExecutionReport:
        """
        取消订单 / Cancel order
        
        Args:
            order_id: 订单ID / Order ID
            broker_order_id: 券商订单ID / Broker order ID
            
        Returns:
            ExecutionReport: 执行报告 / Execution report
        """
        order = self._orders.get(broker_order_id)
        
        if not order:
            return ExecutionReport(
                order_id=order_id,
                broker_order_id=broker_order_id,
                exec_type="rejected",
                status=OrderStatus.REJECTED,
                reject_reason="Order not found",
            )
        
        if order.status in {OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED}:
            return ExecutionReport(
                order_id=order_id,
                broker_order_id=broker_order_id,
                exec_type="rejected",
                status=order.status,
                reject_reason=f"Cannot cancel order in {order.status.value} status",
            )
        
        order.status = OrderStatus.CANCELLED
        order.cancelled_at = datetime.now(timezone.utc)
        self.remove_pending_order(order_id)
        
        logger.info(f"Mock order cancelled: {broker_order_id}")
        
        return ExecutionReport(
            order_id=order_id,
            broker_order_id=broker_order_id,
            exec_type="cancelled",
            status=OrderStatus.CANCELLED,
            cumulative_quantity=order.filled_quantity,
            average_price=order.average_fill_price,
            remaining_quantity=order.remaining_quantity,
        )
    
    async def modify_order(
        self,
        order_id: str,
        broker_order_id: str,
        quantity: Optional[float] = None,
        price: Optional[float] = None
    ) -> ExecutionReport:
        """
        修改订单 / Modify order
        
        Args:
            order_id: 订单ID / Order ID
            broker_order_id: 券商订单ID / Broker order ID
            quantity: 新数量 / New quantity
            price: 新价格 / New price
            
        Returns:
            ExecutionReport: 执行报告 / Execution report
        """
        order = self._orders.get(broker_order_id)
        
        if not order:
            return ExecutionReport(
                order_id=order_id,
                broker_order_id=broker_order_id,
                exec_type="rejected",
                status=OrderStatus.REJECTED,
                reject_reason="Order not found",
            )
        
        if order.status not in {OrderStatus.SUBMITTED, OrderStatus.PARTIAL_FILLED}:
            return ExecutionReport(
                order_id=order_id,
                broker_order_id=broker_order_id,
                exec_type="rejected",
                status=order.status,
                reject_reason=f"Cannot modify order in {order.status.value} status",
            )
        
        # Apply modifications / 应用修改
        if quantity is not None:
            if quantity < order.filled_quantity:
                return ExecutionReport(
                    order_id=order_id,
                    broker_order_id=broker_order_id,
                    exec_type="rejected",
                    status=order.status,
                    reject_reason="New quantity less than filled quantity",
                )
            order.quantity = quantity
            order.remaining_quantity = quantity - order.filled_quantity
        
        if price is not None:
            order.price = price
        
        order.updated_at = datetime.now(timezone.utc)
        
        logger.info(f"Mock order modified: {broker_order_id}")
        
        return ExecutionReport(
            order_id=order_id,
            broker_order_id=broker_order_id,
            exec_type="replaced",
            status=order.status,
            cumulative_quantity=order.filled_quantity,
            average_price=order.average_fill_price,
            remaining_quantity=order.remaining_quantity,
        )
    
    async def get_order_status(self, broker_order_id: str) -> ExecutionReport:
        """
        获取订单状态 / Get order status
        
        Args:
            broker_order_id: 券商订单ID / Broker order ID
            
        Returns:
            ExecutionReport: 执行报告 / Execution report
        """
        order = self._orders.get(broker_order_id)
        
        if not order:
            return ExecutionReport(
                order_id="",
                broker_order_id=broker_order_id,
                exec_type="rejected",
                status=OrderStatus.REJECTED,
                reject_reason="Order not found",
            )
        
        return ExecutionReport(
            order_id=order.order_id,
            broker_order_id=broker_order_id,
            exec_type="status",
            status=order.status,
            filled_quantity=order.filled_quantity,
            filled_price=order.average_fill_price,
            cumulative_quantity=order.filled_quantity,
            average_price=order.average_fill_price,
            remaining_quantity=order.remaining_quantity,
        )
    
    async def get_positions(self) -> List[Position]:
        """
        获取持仓列表 / Get position list
        
        Returns:
            List[Position]: 持仓列表 / Position list
        """
        return list(self._positions.values())
    
    # ========================================================================
    # Test Helpers / 测试辅助方法
    # ========================================================================
    
    def set_fill_probability(self, probability: float) -> None:
        """
        设置成交概率 / Set fill probability
        
        Args:
            probability: 概率(0-1) / Probability (0-1)
        """
        self._fill_probability = max(0.0, min(1.0, probability))
    
    def set_rejection_probability(self, probability: float) -> None:
        """
        设置拒绝概率 / Set rejection probability
        
        Args:
            probability: 概率(0-1) / Probability (0-1)
        """
        self._rejection_probability = max(0.0, min(1.0, probability))
    
    def reset(self) -> None:
        """
        重置适配器状态 / Reset adapter state
        """
        self._orders.clear()
        self._positions.clear()
        self._pending_orders.clear()
        self._order_counter = 0
        logger.info("Mock broker adapter reset")
