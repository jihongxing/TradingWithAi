"""
券商适配器基类 / Broker Adapter Base Class

提供券商适配器的通用功能实现
Provides common functionality for broker adapters
"""

import asyncio
import logging
from abc import abstractmethod
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from src.services.trading_gateway.interfaces import BrokerAdapterInterface
from src.services.trading_gateway.models import (
    GatewayOrder,
    Position,
    ExecutionReport,
    BrokerConfig,
    OrderType,
    OrderStatus,
    ConnectionStatus,
)
from src.services.trading_gateway.exceptions import (
    BrokerConnectionError,
    BrokerSessionError,
)

logger = logging.getLogger(__name__)


# 默认重试配置 / Default retry configuration
DEFAULT_MAX_RETRIES = 3
DEFAULT_BASE_DELAY_MS = 1000
DEFAULT_MAX_DELAY_MS = 30000
DEFAULT_BACKOFF_MULTIPLIER = 2.0


class BaseBrokerAdapter(BrokerAdapterInterface):
    """
    券商适配器基类 / Broker Adapter Base Class
    
    提供通用功能:
    - 连接状态管理 / Connection state management
    - 指数退避重试 / Exponential backoff retry
    - 会话恢复 / Session recovery
    - 订单序列化 / Order serialization
    
    Provides common functionality:
    - Connection state management
    - Exponential backoff retry
    - Session recovery
    - Order serialization
    
    Example:
        >>> class MyBrokerAdapter(BaseBrokerAdapter):
        ...     async def _do_connect(self) -> bool:
        ...         # Broker-specific connection logic
        ...         return True
    """
    
    def __init__(self, config: BrokerConfig):
        """
        初始化适配器 / Initialize adapter
        
        Args:
            config: 券商配置 / Broker configuration
        """
        self._config = config
        self._connection_status = ConnectionStatus.DISCONNECTED
        self._session_id: Optional[str] = None
        self._last_heartbeat: Optional[datetime] = None
        self._retry_count = 0
        self._pending_orders: Dict[str, GatewayOrder] = {}
        
        # Retry configuration / 重试配置
        self._max_retries = config.max_retries or DEFAULT_MAX_RETRIES
        self._base_delay_ms = config.retry_delay_ms or DEFAULT_BASE_DELAY_MS
        self._max_delay_ms = DEFAULT_MAX_DELAY_MS
        self._backoff_multiplier = DEFAULT_BACKOFF_MULTIPLIER
    
    @property
    def broker_id(self) -> str:
        """
        券商ID / Broker ID
        """
        return self._config.broker_id
    
    @property
    def broker_name(self) -> str:
        """
        券商名称 / Broker name
        """
        return self._config.name
    
    @property
    def connection_status(self) -> ConnectionStatus:
        """
        连接状态 / Connection status
        """
        return self._connection_status
    
    @property
    def config(self) -> BrokerConfig:
        """
        券商配置 / Broker configuration
        """
        return self._config
    
    # ========================================================================
    # Connection Management / 连接管理
    # ========================================================================
    
    async def connect(self) -> bool:
        """
        连接到券商(带重试) / Connect to broker (with retry)
        
        Returns:
            bool: 是否连接成功 / Whether connection successful
        """
        self._connection_status = ConnectionStatus.CONNECTING
        self._retry_count = 0
        
        while self._retry_count <= self._max_retries:
            try:
                logger.info(
                    f"Connecting to broker {self.broker_name}, "
                    f"attempt {self._retry_count + 1}/{self._max_retries + 1}"
                )
                
                success = await self._do_connect()
                
                if success:
                    self._connection_status = ConnectionStatus.CONNECTED
                    self._retry_count = 0
                    self._last_heartbeat = datetime.now(timezone.utc)
                    logger.info(f"Connected to broker {self.broker_name}")
                    return True
                
            except Exception as e:
                logger.warning(
                    f"Connection attempt {self._retry_count + 1} failed: {e}"
                )
            
            # Calculate delay with exponential backoff
            # 计算指数退避延迟
            delay_ms = self._calculate_retry_delay(self._retry_count)
            self._retry_count += 1
            
            if self._retry_count <= self._max_retries:
                logger.info(f"Retrying in {delay_ms}ms...")
                await asyncio.sleep(delay_ms / 1000)
        
        self._connection_status = ConnectionStatus.ERROR
        raise BrokerConnectionError(
            message=f"Failed to connect to broker {self.broker_name} after {self._max_retries + 1} attempts",
            broker_id=self.broker_id,
            retry_count=self._retry_count
        )
    
    async def disconnect(self) -> None:
        """
        断开连接 / Disconnect
        """
        try:
            await self._do_disconnect()
        finally:
            self._connection_status = ConnectionStatus.DISCONNECTED
            self._session_id = None
            logger.info(f"Disconnected from broker {self.broker_name}")
    
    async def is_connected(self) -> bool:
        """
        检查连接状态 / Check connection status
        
        Returns:
            bool: 是否已连接 / Whether connected
        """
        return self._connection_status == ConnectionStatus.CONNECTED
    
    def _calculate_retry_delay(self, retry_count: int) -> int:
        """
        计算重试延迟(指数退避) / Calculate retry delay (exponential backoff)
        
        Args:
            retry_count: 当前重试次数 / Current retry count
            
        Returns:
            int: 延迟毫秒数 / Delay in milliseconds
        """
        delay = self._base_delay_ms * (self._backoff_multiplier ** retry_count)
        return min(int(delay), self._max_delay_ms)
    
    # ========================================================================
    # Session Recovery / 会话恢复
    # ========================================================================
    
    async def recover_session(self) -> bool:
        """
        恢复会话 / Recover session
        
        保留待处理订单状态并重新连接
        Preserves pending order state and reconnects
        
        Returns:
            bool: 是否恢复成功 / Whether recovery successful
        """
        logger.info(f"Recovering session for broker {self.broker_name}")
        
        # Save pending orders state / 保存待处理订单状态
        pending_orders_backup = dict(self._pending_orders)
        
        try:
            self._connection_status = ConnectionStatus.RECONNECTING
            
            # Disconnect if still connected / 如果仍连接则断开
            await self._do_disconnect()
            
            # Reconnect / 重新连接
            success = await self.connect()
            
            if success:
                # Restore pending orders / 恢复待处理订单
                self._pending_orders = pending_orders_backup
                
                # Re-authenticate if needed / 如需要则重新认证
                await self._do_reauthenticate()
                
                # Sync order states / 同步订单状态
                await self._sync_pending_orders()
                
                logger.info(
                    f"Session recovered for broker {self.broker_name}, "
                    f"{len(self._pending_orders)} pending orders restored"
                )
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Session recovery failed: {e}")
            # Restore pending orders even on failure
            self._pending_orders = pending_orders_backup
            self._connection_status = ConnectionStatus.ERROR
            raise BrokerSessionError(
                message=f"Session recovery failed: {e}",
                broker_id=self.broker_id,
                session_id=self._session_id or ""
            )
    
    async def _sync_pending_orders(self) -> None:
        """
        同步待处理订单状态 / Sync pending order states
        """
        for order_id, order in list(self._pending_orders.items()):
            if order.broker_order_id:
                try:
                    report = await self.get_order_status(order.broker_order_id)
                    # Update local state based on broker state
                    if report.status in {OrderStatus.FILLED, OrderStatus.CANCELLED, OrderStatus.REJECTED}:
                        del self._pending_orders[order_id]
                except Exception as e:
                    logger.warning(f"Failed to sync order {order_id}: {e}")
    
    # ========================================================================
    # Order Serialization / 订单序列化
    # ========================================================================
    
    def serialize_order(self, order: GatewayOrder) -> Dict[str, Any]:
        """
        序列化订单 / Serialize order
        
        将订单转换为可传输的字典格式
        Converts order to transmittable dictionary format
        
        Args:
            order: 订单 / Order
            
        Returns:
            Dict[str, Any]: 序列化后的订单 / Serialized order
        """
        return order.to_dict()
    
    def deserialize_order(self, data: Dict[str, Any]) -> GatewayOrder:
        """
        反序列化订单 / Deserialize order
        
        从字典格式恢复订单对象
        Restores order object from dictionary format
        
        Args:
            data: 序列化数据 / Serialized data
            
        Returns:
            GatewayOrder: 订单 / Order
        """
        return GatewayOrder.from_dict(data)
    
    def supports_order_type(self, order_type: OrderType) -> bool:
        """
        检查是否支持订单类型 / Check if order type is supported
        
        Args:
            order_type: 订单类型 / Order type
            
        Returns:
            bool: 是否支持 / Whether supported
        """
        return order_type in self._config.supported_order_types
    
    # ========================================================================
    # Pending Order Management / 待处理订单管理
    # ========================================================================
    
    def add_pending_order(self, order: GatewayOrder) -> None:
        """
        添加待处理订单 / Add pending order
        
        Args:
            order: 订单 / Order
        """
        self._pending_orders[order.order_id] = order
    
    def remove_pending_order(self, order_id: str) -> Optional[GatewayOrder]:
        """
        移除待处理订单 / Remove pending order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            Optional[GatewayOrder]: 移除的订单 / Removed order
        """
        return self._pending_orders.pop(order_id, None)
    
    def get_pending_orders(self) -> List[GatewayOrder]:
        """
        获取所有待处理订单 / Get all pending orders
        
        Returns:
            List[GatewayOrder]: 待处理订单列表 / Pending order list
        """
        return list(self._pending_orders.values())
    
    # ========================================================================
    # Abstract Methods (to be implemented by subclasses)
    # 抽象方法 (由子类实现)
    # ========================================================================
    
    @abstractmethod
    async def _do_connect(self) -> bool:
        """
        执行实际连接 / Perform actual connection
        
        子类必须实现此方法
        Subclasses must implement this method
        
        Returns:
            bool: 是否连接成功 / Whether connection successful
        """
        pass
    
    @abstractmethod
    async def _do_disconnect(self) -> None:
        """
        执行实际断开 / Perform actual disconnection
        
        子类必须实现此方法
        Subclasses must implement this method
        """
        pass
    
    async def _do_reauthenticate(self) -> None:
        """
        执行重新认证 / Perform re-authentication
        
        子类可重写此方法
        Subclasses can override this method
        """
        pass
    
    @abstractmethod
    async def submit_order(self, order: GatewayOrder) -> ExecutionReport:
        """
        提交订单 / Submit order
        """
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str, broker_order_id: str) -> ExecutionReport:
        """
        取消订单 / Cancel order
        """
        pass
    
    @abstractmethod
    async def modify_order(
        self,
        order_id: str,
        broker_order_id: str,
        quantity: Optional[float] = None,
        price: Optional[float] = None
    ) -> ExecutionReport:
        """
        修改订单 / Modify order
        """
        pass
    
    @abstractmethod
    async def get_order_status(self, broker_order_id: str) -> ExecutionReport:
        """
        获取订单状态 / Get order status
        """
        pass
    
    @abstractmethod
    async def get_positions(self) -> List[Position]:
        """
        获取持仓列表 / Get position list
        """
        pass
