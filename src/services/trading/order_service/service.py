"""
订单服务实现 / Order Service Implementation

处理订单的创建、执行和管理
Handles order creation, execution and management
"""

import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from src.services.trading.base import BaseTradingService, get_trace_id
from src.services.trading.order_service.interfaces import (
    IOrderService,
    IOrderRepository,
    IShadowOrderRepository,
)
from src.services.trading.order_service.models import (
    Order,
    OrderStatus,
    OrderType,
    OrderSide,
    ShadowOrder,
)
from src.services.trading.order_service.repository import (
    InMemoryOrderRepository,
    InMemoryShadowOrderRepository,
)
from src.services.trading.order_service.exceptions import (
    OrderNotFoundError,
    InvalidOrderStateError,
    BrokerConnectionError,
    BrokerRejectionError,
    RetryExhaustedError,
)
from src.adapters.brokers.interface import BrokerAdapter, BrokerOrderResult
from src.adapters.brokers.simulated import SimulatedBrokerAdapter
from src.core.messaging.redis_stream import RedisStreamBus

logger = logging.getLogger(__name__)

# 重试配置 / Retry configuration
MAX_RETRY_ATTEMPTS = 3
RETRY_BASE_DELAY = 0.5  # 秒 / seconds


class OrderService(BaseTradingService, IOrderService):
    """
    订单服务 / Order Service
    
    提供订单创建、提交、取消和查询功能
    Provides order creation, submission, cancellation and query
    
    Features:
        - 订单状态管理 / Order state management
        - 指数退避重试 / Exponential backoff retry
        - 订单事件发布 / Order event publishing
        - 影子交易支持 / Shadow trading support
        
    Example:
        >>> service = OrderService()
        >>> await service.start()
        >>> order = await service.create_order(
        ...     account_id="acc-001",
        ...     symbol="AAPL",
        ...     side="buy",
        ...     order_type="market",
        ...     quantity=100
        ... )
        >>> order = await service.submit_order(order.order_id)
    """
    
    def __init__(
        self,
        repository: Optional[IOrderRepository] = None,
        shadow_repository: Optional[IShadowOrderRepository] = None,
        broker_adapter: Optional[BrokerAdapter] = None,
        message_bus: Optional[RedisStreamBus] = None,
        version: str = "1.0.0"
    ):
        """
        初始化订单服务 / Initialize order service
        
        Args:
            repository: 订单仓库 / Order repository
            shadow_repository: 影子订单仓库 / Shadow order repository
            broker_adapter: 券商适配器 / Broker adapter
            message_bus: 消息总线 / Message bus
            version: 服务版本 / Service version
        """
        super().__init__(version=version)
        
        self._repository = repository or InMemoryOrderRepository()
        self._shadow_repository = shadow_repository or InMemoryShadowOrderRepository()
        self._broker = broker_adapter or SimulatedBrokerAdapter()
        self._message_bus = message_bus
    
    @property
    def service_name(self) -> str:
        """服务名称 / Service name"""
        return "order-service"
    
    async def _check_dependencies(self) -> Dict[str, Dict[str, Any]]:
        """
        检查依赖服务 / Check dependency services
        """
        checks = {}
        
        # 检查券商连接 / Check broker connection
        try:
            if await self._broker.is_connected():
                checks["broker"] = {"status": "healthy", "name": self._broker.broker_name}
            else:
                checks["broker"] = {"status": "disconnected"}
        except Exception as e:
            checks["broker"] = {"status": "unhealthy", "error": str(e)}
        
        # 检查消息总线 / Check message bus
        if self._message_bus:
            try:
                await self._message_bus.publish("health-check", {"ping": True})
                checks["message_bus"] = {"status": "healthy"}
            except Exception as e:
                checks["message_bus"] = {"status": "unhealthy", "error": str(e)}
        else:
            checks["message_bus"] = {"status": "not_configured"}
        
        return checks
    
    async def _on_start(self) -> None:
        """启动时的钩子 / Hook on start"""
        # 连接券商 / Connect to broker
        await self._broker.connect()
        
        # 连接消息总线 / Connect message bus
        if self._message_bus:
            await self._message_bus.connect()
    
    async def _on_stop(self) -> None:
        """停止时的钩子 / Hook on stop"""
        await self._broker.disconnect()
        
        if self._message_bus:
            await self._message_bus.disconnect()
    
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
        trace_id = get_trace_id()
        
        order = Order(
            account_id=account_id,
            symbol=symbol,
            side=OrderSide(side),
            order_type=OrderType(order_type),
            quantity=quantity,
            price=price,
            signal_id=signal_id or "",
        )
        
        created = await self._repository.create(order)
        
        logger.info(
            f"Order created: {created.order_id}",
            extra={"trace_id": trace_id, "order_id": created.order_id}
        )
        
        # 发布订单创建事件 / Publish order created event
        await self._publish_order_event("ORDER_CREATED", created)
        
        return created
    
    async def submit_order(self, order_id: str) -> Order:
        """
        提交订单到券商 / Submit order to broker
        
        使用指数退避重试机制
        Uses exponential backoff retry mechanism
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            Order: 更新后的订单 / Updated order
            
        Raises:
            OrderNotFoundError: 订单不存在 / Order not found
            RetryExhaustedError: 重试耗尽 / Retry exhausted
        """
        trace_id = get_trace_id()
        
        order = await self._repository.get(order_id)
        if not order:
            raise OrderNotFoundError(order_id)
        
        # 验证状态 / Validate status
        if order.status != OrderStatus.PENDING:
            raise InvalidOrderStateError(order_id, order.status.value, "submitted")
        
        last_error = ""
        
        for attempt in range(MAX_RETRY_ATTEMPTS):
            try:
                logger.info(
                    f"Submitting order {order_id}, attempt {attempt + 1}/{MAX_RETRY_ATTEMPTS}",
                    extra={"trace_id": trace_id}
                )
                
                # 提交到券商 / Submit to broker
                result = await self._broker.submit_order(order)
                
                if result.success:
                    # 更新订单状态 / Update order status
                    order.status = result.status
                    order.broker_order_id = result.broker_order_id
                    order.filled_quantity = result.filled_quantity
                    order.filled_price = result.filled_price
                    order.submitted_at = datetime.now(timezone.utc)
                    
                    if result.status == OrderStatus.FILLED:
                        order.filled_at = datetime.now(timezone.utc)
                        # 计算滑点 / Calculate slippage
                        if order.price and result.filled_price:
                            order.slippage = abs(result.filled_price - order.price) / order.price
                    
                    order.retry_count = attempt + 1
                    await self._repository.update(order)
                    
                    logger.info(
                        f"Order submitted successfully: {order_id} -> {result.status.value}",
                        extra={"trace_id": trace_id}
                    )
                    
                    # 发布订单更新事件 / Publish order updated event
                    await self._publish_order_event("ORDER_SUBMITTED", order)
                    
                    return order
                else:
                    # 券商拒绝 / Broker rejection
                    order.status = OrderStatus.REJECTED
                    order.reject_reason = result.message
                    order.retry_count = attempt + 1
                    await self._repository.update(order)
                    
                    await self._publish_order_event("ORDER_REJECTED", order)
                    
                    raise BrokerRejectionError(order_id, result.message)
                    
            except BrokerRejectionError:
                raise
            except Exception as e:
                last_error = str(e)
                logger.warning(
                    f"Order submission failed, attempt {attempt + 1}: {e}",
                    extra={"trace_id": trace_id}
                )
                
                if attempt < MAX_RETRY_ATTEMPTS - 1:
                    # 指数退避 / Exponential backoff
                    delay = RETRY_BASE_DELAY * (2 ** attempt)
                    await asyncio.sleep(delay)
        
        # 重试耗尽 / Retry exhausted
        order.status = OrderStatus.FAILED
        order.reject_reason = f"Retry exhausted: {last_error}"
        order.retry_count = MAX_RETRY_ATTEMPTS
        await self._repository.update(order)
        
        await self._publish_order_event("ORDER_FAILED", order)
        
        raise RetryExhaustedError(order_id, MAX_RETRY_ATTEMPTS, last_error)
    
    async def cancel_order(self, order_id: str) -> Order:
        """
        取消订单 / Cancel order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            Order: 更新后的订单 / Updated order
        """
        trace_id = get_trace_id()
        
        order = await self._repository.get(order_id)
        if not order:
            raise OrderNotFoundError(order_id)
        
        # 验证状态 / Validate status
        if not order.can_transition_to(OrderStatus.CANCELLED):
            raise InvalidOrderStateError(order_id, order.status.value, "cancelled")
        
        # 如果已提交到券商，需要取消券商订单 / If submitted, cancel broker order
        if order.broker_order_id:
            result = await self._broker.cancel_order(order.broker_order_id)
            if not result.success:
                logger.warning(f"Failed to cancel broker order: {result.message}")
        
        order.status = OrderStatus.CANCELLED
        order.cancelled_at = datetime.now(timezone.utc)
        await self._repository.update(order)
        
        logger.info(f"Order cancelled: {order_id}", extra={"trace_id": trace_id})
        
        await self._publish_order_event("ORDER_CANCELLED", order)
        
        return order
    
    async def get_order(self, order_id: str) -> Optional[Order]:
        """
        获取订单 / Get order
        """
        return await self._repository.get(order_id)
    
    async def list_orders(
        self,
        account_id: Optional[str] = None,
        status: Optional[OrderStatus] = None,
        symbol: Optional[str] = None,
        limit: int = 100
    ) -> List[Order]:
        """
        列出订单 / List orders
        """
        return await self._repository.list(
            account_id=account_id,
            status=status,
            symbol=symbol,
            limit=limit
        )
    
    # ==================== 影子交易 / Shadow Trading ====================
    
    async def create_shadow_order(
        self,
        account_id: str,
        strategy_id: str,
        symbol: str,
        side: str,
        quantity: float,
        signal_price: float,
        market_price: float,
        signal_id: str = ""
    ) -> ShadowOrder:
        """
        创建影子订单 / Create shadow order
        
        Args:
            account_id: 账户ID / Account ID
            strategy_id: 策略ID / Strategy ID
            symbol: 标的代码 / Symbol code
            side: 买卖方向 / Side
            quantity: 数量 / Quantity
            signal_price: 信号价格 / Signal price
            market_price: 市场价格 / Market price
            signal_id: 信号ID / Signal ID
            
        Returns:
            ShadowOrder: 创建的影子订单 / Created shadow order
        """
        # 模拟成交价(考虑滑点) / Simulated fill price (with slippage)
        slippage = 0.001  # 0.1%
        if side == "buy":
            simulated_fill_price = market_price * (1 + slippage)
        else:
            simulated_fill_price = market_price * (1 - slippage)
        
        shadow_order = ShadowOrder(
            account_id=account_id,
            strategy_id=strategy_id,
            symbol=symbol,
            side=OrderSide(side),
            quantity=quantity,
            signal_price=signal_price,
            market_price=market_price,
            simulated_fill_price=simulated_fill_price,
            signal_id=signal_id,
        )
        
        created = await self._shadow_repository.create(shadow_order)
        
        logger.info(f"Shadow order created: {created.order_id}")
        
        return created
    
    async def update_shadow_order_pnl(
        self,
        order_id: str,
        current_price: float
    ) -> ShadowOrder:
        """
        更新影子订单盈亏 / Update shadow order P&L
        
        Args:
            order_id: 订单ID / Order ID
            current_price: 当前价格 / Current price
            
        Returns:
            ShadowOrder: 更新后的影子订单 / Updated shadow order
        """
        order = await self._shadow_repository.get(order_id)
        if not order:
            raise OrderNotFoundError(order_id)
        
        order.market_price = current_price
        order.unrealized_pnl = order.calculate_pnl(current_price)
        
        return await self._shadow_repository.update(order)
    
    async def close_shadow_order(
        self,
        order_id: str,
        close_price: float
    ) -> ShadowOrder:
        """
        平仓影子订单 / Close shadow order
        
        Args:
            order_id: 订单ID / Order ID
            close_price: 平仓价格 / Close price
            
        Returns:
            ShadowOrder: 更新后的影子订单 / Updated shadow order
        """
        order = await self._shadow_repository.get(order_id)
        if not order:
            raise OrderNotFoundError(order_id)
        
        order.is_closed = True
        order.closed_at = datetime.now(timezone.utc)
        order.close_price = close_price
        order.simulated_pnl = order.calculate_pnl(close_price)
        order.unrealized_pnl = 0.0
        
        return await self._shadow_repository.update(order)
    
    async def get_shadow_orders(
        self,
        strategy_id: str,
        limit: int = 100
    ) -> List[ShadowOrder]:
        """
        获取策略的影子订单 / Get shadow orders for strategy
        """
        return await self._shadow_repository.list_by_strategy(strategy_id, limit)
    
    async def get_shadow_pnl(self, strategy_id: str) -> Dict[str, float]:
        """
        获取策略的影子盈亏 / Get shadow P&L for strategy
        
        Args:
            strategy_id: 策略ID / Strategy ID
            
        Returns:
            Dict[str, float]: 盈亏统计 / P&L statistics
        """
        total_pnl = await self._shadow_repository.calculate_total_pnl(strategy_id)
        orders = await self._shadow_repository.list_by_strategy(strategy_id, limit=10000)
        
        realized_pnl = sum(o.simulated_pnl for o in orders if o.is_closed)
        unrealized_pnl = sum(o.unrealized_pnl for o in orders if not o.is_closed)
        
        return {
            "total_pnl": total_pnl,
            "realized_pnl": realized_pnl,
            "unrealized_pnl": unrealized_pnl,
            "open_positions": len([o for o in orders if not o.is_closed]),
            "closed_positions": len([o for o in orders if o.is_closed]),
        }
    
    # ==================== 内部方法 / Internal Methods ====================
    
    async def _publish_order_event(self, event_type: str, order: Order) -> None:
        """
        发布订单事件 / Publish order event
        """
        if not self._message_bus:
            return
        
        try:
            await self._message_bus.publish(
                "order_events",
                {
                    "event_type": event_type,
                    "order": order.to_dict(),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                },
                trace_id=get_trace_id()
            )
        except Exception as e:
            logger.error(f"Failed to publish order event: {e}")
