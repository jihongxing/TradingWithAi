"""
交易网关数据仓库 / Trading Gateway Repository

提供交易网关数据的持久化操作
Provides persistence operations for trading gateway data
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
import logging

from src.services.trading_gateway.models import (
    GatewayOrder,
    Fill,
    Position,
    BrokerConfig,
    RiskLimit,
    OrderStatus,
)
from src.services.trading_gateway.exceptions import (
    OrderNotFoundError,
    BrokerNotFoundError,
    PositionNotFoundError,
)

logger = logging.getLogger(__name__)


# ============================================================================
# Abstract Repository Interfaces / 抽象仓库接口
# ============================================================================

class IOrderRepository(ABC):
    """
    订单仓库接口 / Order Repository Interface
    
    处理订单的持久化操作
    Handles order persistence operations
    """
    
    @abstractmethod
    async def create(self, order: GatewayOrder) -> GatewayOrder:
        """创建订单 / Create order"""
        pass
    
    @abstractmethod
    async def get(self, order_id: str) -> Optional[GatewayOrder]:
        """获取订单 / Get order"""
        pass
    
    @abstractmethod
    async def update(self, order: GatewayOrder) -> GatewayOrder:
        """更新订单 / Update order"""
        pass
    
    @abstractmethod
    async def list(
        self,
        account_id: Optional[str] = None,
        broker_id: Optional[str] = None,
        symbol: Optional[str] = None,
        status: Optional[OrderStatus] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[GatewayOrder]:
        """列出订单 / List orders"""
        pass
    
    @abstractmethod
    async def get_open_orders(
        self,
        account_id: Optional[str] = None,
        broker_id: Optional[str] = None,
        symbol: Optional[str] = None
    ) -> List[GatewayOrder]:
        """获取未完成订单 / Get open orders"""
        pass
    
    @abstractmethod
    async def count(
        self,
        account_id: Optional[str] = None,
        broker_id: Optional[str] = None,
        status: Optional[OrderStatus] = None
    ) -> int:
        """统计订单数量 / Count orders"""
        pass


class IFillRepository(ABC):
    """
    成交仓库接口 / Fill Repository Interface
    
    处理成交记录的持久化操作
    Handles fill persistence operations
    """
    
    @abstractmethod
    async def create(self, fill: Fill) -> Fill:
        """创建成交记录 / Create fill"""
        pass
    
    @abstractmethod
    async def get(self, fill_id: str) -> Optional[Fill]:
        """获取成交记录 / Get fill"""
        pass
    
    @abstractmethod
    async def list_by_order(self, order_id: str) -> List[Fill]:
        """获取订单的成交记录 / Get fills by order"""
        pass
    
    @abstractmethod
    async def list(
        self,
        account_id: Optional[str] = None,
        symbol: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Fill]:
        """列出成交记录 / List fills"""
        pass


class IPositionRepository(ABC):
    """
    持仓仓库接口 / Position Repository Interface
    
    处理持仓的持久化操作
    Handles position persistence operations
    """
    
    @abstractmethod
    async def create(self, position: Position) -> Position:
        """创建持仓 / Create position"""
        pass
    
    @abstractmethod
    async def get(
        self,
        account_id: str,
        symbol: str,
        broker_id: Optional[str] = None
    ) -> Optional[Position]:
        """获取持仓 / Get position"""
        pass
    
    @abstractmethod
    async def get_by_id(self, position_id: str) -> Optional[Position]:
        """根据ID获取持仓 / Get position by ID"""
        pass
    
    @abstractmethod
    async def update(self, position: Position) -> Position:
        """更新持仓 / Update position"""
        pass
    
    @abstractmethod
    async def upsert(self, position: Position) -> Position:
        """创建或更新持仓 / Create or update position"""
        pass
    
    @abstractmethod
    async def list(
        self,
        account_id: Optional[str] = None,
        broker_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Position]:
        """列出持仓 / List positions"""
        pass


class IBrokerConfigRepository(ABC):
    """
    券商配置仓库接口 / Broker Config Repository Interface
    
    处理券商配置的持久化操作
    Handles broker config persistence operations
    """
    
    @abstractmethod
    async def create(self, config: BrokerConfig) -> BrokerConfig:
        """创建券商配置 / Create broker config"""
        pass
    
    @abstractmethod
    async def get(self, broker_id: str) -> Optional[BrokerConfig]:
        """获取券商配置 / Get broker config"""
        pass
    
    @abstractmethod
    async def get_by_name(self, name: str) -> Optional[BrokerConfig]:
        """根据名称获取券商配置 / Get broker config by name"""
        pass
    
    @abstractmethod
    async def update(self, config: BrokerConfig) -> BrokerConfig:
        """更新券商配置 / Update broker config"""
        pass
    
    @abstractmethod
    async def delete(self, broker_id: str) -> None:
        """删除券商配置(软删除) / Delete broker config (soft delete)"""
        pass
    
    @abstractmethod
    async def list(
        self,
        is_enabled: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[BrokerConfig]:
        """列出券商配置 / List broker configs"""
        pass


class IRiskLimitRepository(ABC):
    """
    风控限制仓库接口 / Risk Limit Repository Interface
    
    处理风控限制的持久化操作
    Handles risk limit persistence operations
    """
    
    @abstractmethod
    async def create(self, limit: RiskLimit) -> RiskLimit:
        """创建风控限制 / Create risk limit"""
        pass
    
    @abstractmethod
    async def get(self, limit_id: str) -> Optional[RiskLimit]:
        """获取风控限制 / Get risk limit"""
        pass
    
    @abstractmethod
    async def update(self, limit: RiskLimit) -> RiskLimit:
        """更新风控限制 / Update risk limit"""
        pass
    
    @abstractmethod
    async def delete(self, limit_id: str) -> None:
        """删除风控限制(软删除) / Delete risk limit (soft delete)"""
        pass
    
    @abstractmethod
    async def list(
        self,
        account_id: Optional[str] = None,
        limit_type: Optional[str] = None,
        is_enabled: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[RiskLimit]:
        """列出风控限制 / List risk limits"""
        pass
    
    @abstractmethod
    async def get_applicable_limits(
        self,
        account_id: str,
        symbol: Optional[str] = None,
        broker_id: Optional[str] = None
    ) -> List[RiskLimit]:
        """获取适用的风控限制 / Get applicable risk limits"""
        pass


# ============================================================================
# In-Memory Repository Implementations / 内存仓库实现
# ============================================================================

class InMemoryOrderRepository(IOrderRepository):
    """
    内存订单仓库实现 / In-Memory Order Repository Implementation
    
    用于测试和开发环境
    For testing and development environments
    """
    
    def __init__(self):
        """初始化 / Initialize"""
        self._orders: Dict[str, GatewayOrder] = {}
    
    async def create(self, order: GatewayOrder) -> GatewayOrder:
        """
        创建订单 / Create order
        
        Args:
            order: 订单 / Order
            
        Returns:
            GatewayOrder: 创建的订单 / Created order
        """
        self._orders[order.order_id] = order
        logger.debug(f"Created order: {order.order_id}")
        return order
    
    async def get(self, order_id: str) -> Optional[GatewayOrder]:
        """
        获取订单 / Get order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            Optional[GatewayOrder]: 订单或None / Order or None
        """
        return self._orders.get(order_id)
    
    async def update(self, order: GatewayOrder) -> GatewayOrder:
        """
        更新订单 / Update order
        
        Args:
            order: 订单 / Order
            
        Returns:
            GatewayOrder: 更新后的订单 / Updated order
            
        Raises:
            OrderNotFoundError: 订单不存在 / Order not found
        """
        if order.order_id not in self._orders:
            raise OrderNotFoundError(order.order_id)
        
        order.updated_at = datetime.now(timezone.utc)
        order.version += 1
        self._orders[order.order_id] = order
        logger.debug(f"Updated order: {order.order_id}")
        return order
    
    async def list(
        self,
        account_id: Optional[str] = None,
        broker_id: Optional[str] = None,
        symbol: Optional[str] = None,
        status: Optional[OrderStatus] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[GatewayOrder]:
        """
        列出订单 / List orders
        """
        orders = list(self._orders.values())
        
        # Apply filters / 应用过滤
        if account_id:
            orders = [o for o in orders if o.account_id == account_id]
        if broker_id:
            orders = [o for o in orders if o.broker_id == broker_id]
        if symbol:
            orders = [o for o in orders if o.symbol == symbol]
        if status:
            orders = [o for o in orders if o.status == status]
        
        # Sort by created_at desc / 按创建时间降序
        orders.sort(key=lambda o: o.created_at, reverse=True)
        
        # Apply pagination / 应用分页
        return orders[offset:offset + limit]
    
    async def get_open_orders(
        self,
        account_id: Optional[str] = None,
        broker_id: Optional[str] = None,
        symbol: Optional[str] = None
    ) -> List[GatewayOrder]:
        """
        获取未完成订单 / Get open orders
        """
        open_statuses = {
            OrderStatus.PENDING,
            OrderStatus.SUBMITTED,
            OrderStatus.PARTIAL_FILLED
        }
        
        orders = [o for o in self._orders.values() if o.status in open_statuses]
        
        if account_id:
            orders = [o for o in orders if o.account_id == account_id]
        if broker_id:
            orders = [o for o in orders if o.broker_id == broker_id]
        if symbol:
            orders = [o for o in orders if o.symbol == symbol]
        
        return orders
    
    async def count(
        self,
        account_id: Optional[str] = None,
        broker_id: Optional[str] = None,
        status: Optional[OrderStatus] = None
    ) -> int:
        """
        统计订单数量 / Count orders
        """
        orders = list(self._orders.values())
        
        if account_id:
            orders = [o for o in orders if o.account_id == account_id]
        if broker_id:
            orders = [o for o in orders if o.broker_id == broker_id]
        if status:
            orders = [o for o in orders if o.status == status]
        
        return len(orders)


class InMemoryFillRepository(IFillRepository):
    """
    内存成交仓库实现 / In-Memory Fill Repository Implementation
    """
    
    def __init__(self):
        """初始化 / Initialize"""
        self._fills: Dict[str, Fill] = {}
    
    async def create(self, fill: Fill) -> Fill:
        """
        创建成交记录 / Create fill
        """
        self._fills[fill.fill_id] = fill
        logger.debug(f"Created fill: {fill.fill_id}")
        return fill
    
    async def get(self, fill_id: str) -> Optional[Fill]:
        """
        获取成交记录 / Get fill
        """
        return self._fills.get(fill_id)
    
    async def list_by_order(self, order_id: str) -> List[Fill]:
        """
        获取订单的成交记录 / Get fills by order
        """
        fills = [f for f in self._fills.values() if f.order_id == order_id]
        fills.sort(key=lambda f: f.timestamp)
        return fills
    
    async def list(
        self,
        account_id: Optional[str] = None,
        symbol: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Fill]:
        """
        列出成交记录 / List fills
        """
        fills = list(self._fills.values())
        
        if account_id:
            fills = [f for f in fills if f.account_id == account_id]
        if symbol:
            fills = [f for f in fills if f.symbol == symbol]
        if start_time:
            fills = [f for f in fills if f.timestamp >= start_time]
        if end_time:
            fills = [f for f in fills if f.timestamp <= end_time]
        
        fills.sort(key=lambda f: f.timestamp, reverse=True)
        return fills[offset:offset + limit]


class InMemoryPositionRepository(IPositionRepository):
    """
    内存持仓仓库实现 / In-Memory Position Repository Implementation
    """
    
    def __init__(self):
        """初始化 / Initialize"""
        self._positions: Dict[str, Position] = {}
    
    def _make_key(self, account_id: str, symbol: str, broker_id: str) -> str:
        """生成唯一键 / Generate unique key"""
        return f"{account_id}:{broker_id}:{symbol}"
    
    async def create(self, position: Position) -> Position:
        """
        创建持仓 / Create position
        """
        key = self._make_key(position.account_id, position.symbol, position.broker_id)
        self._positions[key] = position
        self._positions[position.position_id] = position
        logger.debug(f"Created position: {position.position_id}")
        return position
    
    async def get(
        self,
        account_id: str,
        symbol: str,
        broker_id: Optional[str] = None
    ) -> Optional[Position]:
        """
        获取持仓 / Get position
        """
        if broker_id:
            key = self._make_key(account_id, symbol, broker_id)
            return self._positions.get(key)
        
        # Find any position matching account and symbol
        for pos in self._positions.values():
            if pos.account_id == account_id and pos.symbol == symbol:
                return pos
        return None
    
    async def get_by_id(self, position_id: str) -> Optional[Position]:
        """
        根据ID获取持仓 / Get position by ID
        """
        return self._positions.get(position_id)
    
    async def update(self, position: Position) -> Position:
        """
        更新持仓 / Update position
        """
        key = self._make_key(position.account_id, position.symbol, position.broker_id)
        if key not in self._positions and position.position_id not in self._positions:
            raise PositionNotFoundError(position.account_id, position.symbol)
        
        position.updated_at = datetime.now(timezone.utc)
        position.version += 1
        self._positions[key] = position
        self._positions[position.position_id] = position
        logger.debug(f"Updated position: {position.position_id}")
        return position
    
    async def upsert(self, position: Position) -> Position:
        """
        创建或更新持仓 / Create or update position
        """
        key = self._make_key(position.account_id, position.symbol, position.broker_id)
        if key in self._positions:
            return await self.update(position)
        return await self.create(position)
    
    async def list(
        self,
        account_id: Optional[str] = None,
        broker_id: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Position]:
        """
        列出持仓 / List positions
        """
        # Get unique positions (avoid duplicates from key mapping)
        seen_ids = set()
        positions = []
        for pos in self._positions.values():
            if pos.position_id not in seen_ids:
                seen_ids.add(pos.position_id)
                positions.append(pos)
        
        if account_id:
            positions = [p for p in positions if p.account_id == account_id]
        if broker_id:
            positions = [p for p in positions if p.broker_id == broker_id]
        
        positions.sort(key=lambda p: p.symbol)
        return positions[offset:offset + limit]


class InMemoryBrokerConfigRepository(IBrokerConfigRepository):
    """
    内存券商配置仓库实现 / In-Memory Broker Config Repository Implementation
    """
    
    def __init__(self):
        """初始化 / Initialize"""
        self._configs: Dict[str, BrokerConfig] = {}
        self._name_index: Dict[str, str] = {}  # name -> broker_id
    
    async def create(self, config: BrokerConfig) -> BrokerConfig:
        """
        创建券商配置 / Create broker config
        """
        self._configs[config.broker_id] = config
        self._name_index[config.name] = config.broker_id
        logger.debug(f"Created broker config: {config.broker_id}")
        return config
    
    async def get(self, broker_id: str) -> Optional[BrokerConfig]:
        """
        获取券商配置 / Get broker config
        """
        config = self._configs.get(broker_id)
        # Check soft delete
        if config and hasattr(config, 'deleted_at') and getattr(config, 'deleted_at', None):
            return None
        return config
    
    async def get_by_name(self, name: str) -> Optional[BrokerConfig]:
        """
        根据名称获取券商配置 / Get broker config by name
        """
        broker_id = self._name_index.get(name)
        if broker_id:
            return await self.get(broker_id)
        return None
    
    async def update(self, config: BrokerConfig) -> BrokerConfig:
        """
        更新券商配置 / Update broker config
        """
        if config.broker_id not in self._configs:
            raise BrokerNotFoundError(config.broker_id)
        
        config.updated_at = datetime.now(timezone.utc)
        config.version += 1
        self._configs[config.broker_id] = config
        self._name_index[config.name] = config.broker_id
        logger.debug(f"Updated broker config: {config.broker_id}")
        return config
    
    async def delete(self, broker_id: str) -> None:
        """
        删除券商配置(软删除) / Delete broker config (soft delete)
        """
        config = self._configs.get(broker_id)
        if config:
            # Soft delete by removing from active index
            if config.name in self._name_index:
                del self._name_index[config.name]
            del self._configs[broker_id]
            logger.debug(f"Deleted broker config: {broker_id}")
    
    async def list(
        self,
        is_enabled: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[BrokerConfig]:
        """
        列出券商配置 / List broker configs
        """
        configs = list(self._configs.values())
        
        if is_enabled is not None:
            configs = [c for c in configs if c.is_enabled == is_enabled]
        
        configs.sort(key=lambda c: c.name)
        return configs[offset:offset + limit]


class InMemoryRiskLimitRepository(IRiskLimitRepository):
    """
    内存风控限制仓库实现 / In-Memory Risk Limit Repository Implementation
    """
    
    def __init__(self):
        """初始化 / Initialize"""
        self._limits: Dict[str, RiskLimit] = {}
    
    async def create(self, limit: RiskLimit) -> RiskLimit:
        """
        创建风控限制 / Create risk limit
        """
        self._limits[limit.limit_id] = limit
        logger.debug(f"Created risk limit: {limit.limit_id}")
        return limit
    
    async def get(self, limit_id: str) -> Optional[RiskLimit]:
        """
        获取风控限制 / Get risk limit
        """
        return self._limits.get(limit_id)
    
    async def update(self, limit: RiskLimit) -> RiskLimit:
        """
        更新风控限制 / Update risk limit
        """
        if limit.limit_id not in self._limits:
            raise TradingGatewayError(f"Risk limit not found: {limit.limit_id}")
        
        limit.updated_at = datetime.now(timezone.utc)
        limit.version += 1
        self._limits[limit.limit_id] = limit
        logger.debug(f"Updated risk limit: {limit.limit_id}")
        return limit
    
    async def delete(self, limit_id: str) -> None:
        """
        删除风控限制(软删除) / Delete risk limit (soft delete)
        """
        if limit_id in self._limits:
            del self._limits[limit_id]
            logger.debug(f"Deleted risk limit: {limit_id}")
    
    async def list(
        self,
        account_id: Optional[str] = None,
        limit_type: Optional[str] = None,
        is_enabled: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[RiskLimit]:
        """
        列出风控限制 / List risk limits
        """
        limits = list(self._limits.values())
        
        if account_id:
            limits = [l for l in limits if l.account_id == account_id or l.account_id == ""]
        if limit_type:
            limits = [l for l in limits if l.limit_type == limit_type]
        if is_enabled is not None:
            limits = [l for l in limits if l.is_enabled == is_enabled]
        
        limits.sort(key=lambda l: l.name)
        return limits[offset:offset + limit]
    
    async def get_applicable_limits(
        self,
        account_id: str,
        symbol: Optional[str] = None,
        broker_id: Optional[str] = None
    ) -> List[RiskLimit]:
        """
        获取适用的风控限制 / Get applicable risk limits
        """
        limits = [l for l in self._limits.values() if l.is_enabled]
        
        applicable = []
        for limit in limits:
            # Check account scope
            if limit.account_id and limit.account_id != account_id:
                continue
            
            # Check symbol scope
            if limit.symbol and symbol and limit.symbol != symbol:
                continue
            
            # Check broker scope
            if limit.broker_id and broker_id and limit.broker_id != broker_id:
                continue
            
            applicable.append(limit)
        
        return applicable


# Import for exception
from src.services.trading_gateway.exceptions import TradingGatewayError
