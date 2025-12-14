"""
订单路由服务 / Order Router Service

处理订单的验证、路由和管理
Handles order validation, routing and management
"""

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from src.services.trading_gateway.interfaces import (
    OrderRouterInterface,
    BrokerAdapterInterface,
)
from src.services.trading_gateway.models import (
    GatewayOrder,
    OrderStatus,
    OrderType,
    OrderSide,
)
from src.services.trading_gateway.repository import (
    IOrderRepository,
)
from src.services.trading_gateway.exceptions import (
    OrderNotFoundError,
    OrderValidationError,
    OrderStateError,
    OrderSubmissionError,
    OrderCancellationError,
    OrderModificationError,
    BrokerNotFoundError,
)

logger = logging.getLogger(__name__)


class OrderRouter(OrderRouterInterface):
    """
    订单路由器实现 / Order Router Implementation
    
    负责订单的验证、路由和生命周期管理
    Responsible for order validation, routing and lifecycle management
    
    Features:
        - 订单验证 / Order validation
        - 唯一ID分配 / Unique ID assignment
        - 券商路由 / Broker routing
        - 批量订单处理 / Batch order processing
        - 订单取消/修改 / Order cancel/modify
    
    Example:
        >>> router = OrderRouter(order_repo, broker_adapters)
        >>> order = GatewayOrder(...)
        >>> submitted_order = await router.submit_order(order)
    """
    
    def __init__(
        self,
        order_repository: IOrderRepository,
        broker_adapters: Optional[Dict[str, BrokerAdapterInterface]] = None
    ):
        """
        初始化订单路由器 / Initialize order router
        
        Args:
            order_repository: 订单仓库 / Order repository
            broker_adapters: 券商适配器映射 / Broker adapter mapping
        """
        self._order_repo = order_repository
        self._broker_adapters: Dict[str, BrokerAdapterInterface] = broker_adapters or {}
        self._order_id_set: set = set()  # Track generated IDs for uniqueness

    
    # ========================================================================
    # Broker Management / 券商管理
    # ========================================================================
    
    def register_broker(self, broker_id: str, adapter: BrokerAdapterInterface) -> None:
        """
        注册券商适配器 / Register broker adapter
        
        Args:
            broker_id: 券商ID / Broker ID
            adapter: 券商适配器 / Broker adapter
        """
        self._broker_adapters[broker_id] = adapter
        logger.info(f"Registered broker adapter: {broker_id}")
    
    def unregister_broker(self, broker_id: str) -> None:
        """
        注销券商适配器 / Unregister broker adapter
        
        Args:
            broker_id: 券商ID / Broker ID
        """
        if broker_id in self._broker_adapters:
            del self._broker_adapters[broker_id]
            logger.info(f"Unregistered broker adapter: {broker_id}")
    
    def get_broker_adapter(self, broker_id: str) -> BrokerAdapterInterface:
        """
        获取券商适配器 / Get broker adapter
        
        Args:
            broker_id: 券商ID / Broker ID
            
        Returns:
            BrokerAdapterInterface: 券商适配器 / Broker adapter
            
        Raises:
            BrokerNotFoundError: 券商不存在 / Broker not found
        """
        adapter = self._broker_adapters.get(broker_id)
        if not adapter:
            raise BrokerNotFoundError(broker_id)
        return adapter
    
    # ========================================================================
    # Order Validation / 订单验证
    # ========================================================================
    
    async def validate_order(self, order: GatewayOrder) -> List[str]:
        """
        验证订单 / Validate order
        
        检查订单的各项参数是否有效
        Checks if order parameters are valid
        
        Args:
            order: 订单 / Order
            
        Returns:
            List[str]: 验证错误列表(空表示通过) / Validation errors (empty = passed)
        """
        errors = []
        
        # Validate symbol / 验证标的
        if not order.symbol or not order.symbol.strip():
            errors.append("标的代码不能为空 / Symbol cannot be empty")
        
        # Validate quantity / 验证数量
        if order.quantity <= 0:
            errors.append("数量必须大于0 / Quantity must be greater than 0")
        
        # Validate price for limit orders / 验证限价单价格
        if order.order_type in {OrderType.LIMIT, OrderType.STOP_LIMIT}:
            if order.price is None or order.price <= 0:
                errors.append("限价单必须指定有效价格 / Limit order must have valid price")
        
        # Validate stop price for stop orders / 验证止损单止损价
        if order.order_type in {OrderType.STOP, OrderType.STOP_LIMIT}:
            if order.stop_price is None or order.stop_price <= 0:
                errors.append("止损单必须指定有效止损价 / Stop order must have valid stop price")
        
        # Validate broker exists / 验证券商存在
        if order.broker_id not in self._broker_adapters:
            errors.append(f"券商不存在 / Broker not found: {order.broker_id}")
        else:
            # Validate broker supports order type / 验证券商支持订单类型
            adapter = self._broker_adapters[order.broker_id]
            if not adapter.supports_order_type(order.order_type):
                errors.append(
                    f"券商不支持此订单类型 / Broker does not support order type: {order.order_type.value}"
                )
        
        # Validate account_id / 验证账户ID
        if not order.account_id or not order.account_id.strip():
            errors.append("账户ID不能为空 / Account ID cannot be empty")
        
        return errors
    
    def _generate_unique_order_id(self) -> str:
        """
        生成唯一订单ID / Generate unique order ID
        
        Returns:
            str: 唯一订单ID / Unique order ID
        """
        while True:
            order_id = str(uuid.uuid4())
            if order_id not in self._order_id_set:
                self._order_id_set.add(order_id)
                return order_id

    
    # ========================================================================
    # Order Submission / 订单提交
    # ========================================================================
    
    async def submit_order(self, order: GatewayOrder) -> GatewayOrder:
        """
        提交订单 / Submit order
        
        验证订单并路由到相应券商
        Validates order and routes to appropriate broker
        
        Args:
            order: 订单 / Order
            
        Returns:
            GatewayOrder: 更新后的订单 / Updated order
            
        Raises:
            OrderValidationError: 订单验证失败 / Order validation failed
            OrderSubmissionError: 订单提交失败 / Order submission failed
        """
        # Assign unique ID if not set / 分配唯一ID
        if not order.order_id or order.order_id in self._order_id_set:
            order.order_id = self._generate_unique_order_id()
        else:
            self._order_id_set.add(order.order_id)
        
        # Validate order / 验证订单
        errors = await self.validate_order(order)
        if errors:
            raise OrderValidationError(
                message="订单验证失败 / Order validation failed",
                order_id=order.order_id,
                validation_errors=errors
            )
        
        # Persist order / 持久化订单
        order = await self._order_repo.create(order)
        
        try:
            # Get broker adapter / 获取券商适配器
            adapter = self.get_broker_adapter(order.broker_id)
            
            # Submit to broker / 提交到券商
            report = await adapter.submit_order(order)
            
            # Update order with broker response / 更新订单
            order.broker_order_id = report.broker_order_id
            order.status = report.status
            order.submitted_at = datetime.now(timezone.utc)
            
            if report.status == OrderStatus.REJECTED:
                order.reject_reason = report.reject_reason
            
            # Update in repository / 更新仓库
            order = await self._order_repo.update(order)
            
            logger.info(f"Order submitted: {order.order_id} -> {order.broker_order_id}")
            return order
            
        except Exception as e:
            # Mark order as failed / 标记订单失败
            order.status = OrderStatus.FAILED
            order.reject_reason = str(e)
            await self._order_repo.update(order)
            
            logger.error(f"Order submission failed: {order.order_id}, error: {e}")
            raise OrderSubmissionError(
                message=f"订单提交失败 / Order submission failed: {e}",
                order_id=order.order_id
            )
    
    async def submit_batch_orders(
        self,
        orders: List[GatewayOrder]
    ) -> List[GatewayOrder]:
        """
        批量提交订单 / Submit batch orders
        
        原子性处理批量订单，支持部分失败报告
        Atomically processes batch orders with partial failure reporting
        
        Args:
            orders: 订单列表 / Order list
            
        Returns:
            List[GatewayOrder]: 更新后的订单列表 / Updated order list
        """
        results = []
        
        for order in orders:
            try:
                submitted = await self.submit_order(order)
                results.append(submitted)
            except Exception as e:
                # Mark failed order / 标记失败订单
                order.status = OrderStatus.FAILED
                order.reject_reason = str(e)
                results.append(order)
                logger.warning(f"Batch order failed: {order.order_id}, error: {e}")
        
        return results
    
    # ========================================================================
    # Order Cancellation / 订单取消
    # ========================================================================
    
    async def cancel_order(self, order_id: str) -> GatewayOrder:
        """
        取消订单 / Cancel order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            GatewayOrder: 更新后的订单 / Updated order
            
        Raises:
            OrderNotFoundError: 订单不存在 / Order not found
            OrderCancellationError: 取消失败 / Cancellation failed
        """
        # Get order / 获取订单
        order = await self._order_repo.get(order_id)
        if not order:
            raise OrderNotFoundError(order_id)
        
        # Check if cancellable / 检查是否可取消
        if order.is_terminal():
            raise OrderCancellationError(
                message=f"无法取消终态订单 / Cannot cancel terminal order: {order.status.value}",
                order_id=order_id,
                reason=f"Order in terminal status: {order.status.value}"
            )
        
        # Save original state for rollback / 保存原始状态用于回滚
        original_status = order.status
        
        try:
            # Get broker adapter / 获取券商适配器
            adapter = self.get_broker_adapter(order.broker_id)
            
            # Send cancel request / 发送取消请求
            report = await adapter.cancel_order(order_id, order.broker_order_id)
            
            # Update order / 更新订单
            order.status = report.status
            if report.status == OrderStatus.CANCELLED:
                order.cancelled_at = datetime.now(timezone.utc)
            elif report.status == OrderStatus.REJECTED:
                order.reject_reason = report.reject_reason
            
            order = await self._order_repo.update(order)
            
            logger.info(f"Order cancelled: {order_id}")
            return order
            
        except Exception as e:
            # Preserve original state on failure / 失败时保留原始状态
            order.status = original_status
            logger.error(f"Order cancellation failed: {order_id}, error: {e}")
            raise OrderCancellationError(
                message=f"订单取消失败 / Order cancellation failed: {e}",
                order_id=order_id,
                reason=str(e)
            )
    
    # ========================================================================
    # Order Modification / 订单修改
    # ========================================================================
    
    async def modify_order(
        self,
        order_id: str,
        quantity: Optional[float] = None,
        price: Optional[float] = None
    ) -> GatewayOrder:
        """
        修改订单 / Modify order
        
        Args:
            order_id: 订单ID / Order ID
            quantity: 新数量 / New quantity
            price: 新价格 / New price
            
        Returns:
            GatewayOrder: 更新后的订单 / Updated order
            
        Raises:
            OrderNotFoundError: 订单不存在 / Order not found
            OrderModificationError: 修改失败 / Modification failed
        """
        # Get order / 获取订单
        order = await self._order_repo.get(order_id)
        if not order:
            raise OrderNotFoundError(order_id)
        
        # Check if modifiable / 检查是否可修改
        if order.status not in {OrderStatus.SUBMITTED, OrderStatus.PARTIAL_FILLED}:
            raise OrderModificationError(
                message=f"无法修改此状态订单 / Cannot modify order in status: {order.status.value}",
                order_id=order_id,
                reason=f"Order in status: {order.status.value}"
            )
        
        # Validate new quantity / 验证新数量
        if quantity is not None and quantity < order.filled_quantity:
            raise OrderModificationError(
                message="新数量不能小于已成交数量 / New quantity cannot be less than filled quantity",
                order_id=order_id,
                reason=f"New qty {quantity} < filled qty {order.filled_quantity}"
            )
        
        # Save original state / 保存原始状态
        original_quantity = order.quantity
        original_price = order.price
        
        try:
            # Get broker adapter / 获取券商适配器
            adapter = self.get_broker_adapter(order.broker_id)
            
            # Send modify request / 发送修改请求
            report = await adapter.modify_order(
                order_id,
                order.broker_order_id,
                quantity,
                price
            )
            
            if report.status == OrderStatus.REJECTED:
                raise OrderModificationError(
                    message=f"券商拒绝修改 / Broker rejected modification: {report.reject_reason}",
                    order_id=order_id,
                    reason=report.reject_reason
                )
            
            # Update order / 更新订单
            if quantity is not None:
                order.quantity = quantity
                order.remaining_quantity = quantity - order.filled_quantity
            if price is not None:
                order.price = price
            
            order.updated_at = datetime.now(timezone.utc)
            order = await self._order_repo.update(order)
            
            logger.info(f"Order modified: {order_id}")
            return order
            
        except OrderModificationError:
            raise
        except Exception as e:
            # Preserve original state on failure / 失败时保留原始状态
            order.quantity = original_quantity
            order.price = original_price
            logger.error(f"Order modification failed: {order_id}, error: {e}")
            raise OrderModificationError(
                message=f"订单修改失败 / Order modification failed: {e}",
                order_id=order_id,
                reason=str(e)
            )
    
    # ========================================================================
    # Order Query / 订单查询
    # ========================================================================
    
    async def get_order(self, order_id: str) -> Optional[GatewayOrder]:
        """
        获取订单 / Get order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            Optional[GatewayOrder]: 订单或None / Order or None
        """
        return await self._order_repo.get(order_id)
    
    async def get_open_orders(
        self,
        account_id: Optional[str] = None,
        broker_id: Optional[str] = None,
        symbol: Optional[str] = None
    ) -> List[GatewayOrder]:
        """
        获取未完成订单 / Get open orders
        
        返回所有活跃订单及其当前状态
        Returns all active orders with current status
        
        Args:
            account_id: 账户ID过滤 / Account ID filter
            broker_id: 券商ID过滤 / Broker ID filter
            symbol: 标的过滤 / Symbol filter
            
        Returns:
            List[GatewayOrder]: 订单列表 / Order list
        """
        return await self._order_repo.get_open_orders(
            account_id=account_id,
            broker_id=broker_id,
            symbol=symbol
        )
