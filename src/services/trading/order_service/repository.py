"""
订单仓库实现 / Order Repository Implementation

处理订单的持久化操作
Handles persistence operations for orders
"""

import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
import uuid

from src.services.trading.order_service.interfaces import (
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
from src.services.trading.order_service.exceptions import (
    OrderNotFoundError,
    InvalidOrderStateError,
)

logger = logging.getLogger(__name__)


class InMemoryOrderRepository(IOrderRepository):
    """
    内存订单仓库 / In-Memory Order Repository
    
    用于开发和测试环境
    For development and testing environments
    """
    
    def __init__(self):
        """初始化仓库 / Initialize repository"""
        self._orders: Dict[str, Order] = {}
    
    async def create(self, order: Order) -> Order:
        """
        创建订单 / Create order
        
        Args:
            order: 订单 / Order
            
        Returns:
            Order: 创建的订单 / Created order
        """
        if not order.order_id:
            order.order_id = str(uuid.uuid4())
        
        order.created_at = datetime.now(timezone.utc)
        order.updated_at = datetime.now(timezone.utc)
        
        self._orders[order.order_id] = order
        
        logger.info(f"Created order: {order.order_id} ({order.symbol} {order.side.value})")
        return order
    
    async def get(self, order_id: str) -> Optional[Order]:
        """
        获取订单 / Get order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            Optional[Order]: 订单或None / Order or None
        """
        return self._orders.get(order_id)
    
    async def update(self, order: Order) -> Order:
        """
        更新订单 / Update order
        
        Args:
            order: 订单 / Order
            
        Returns:
            Order: 更新后的订单 / Updated order
            
        Raises:
            OrderNotFoundError: 订单不存在 / Order not found
        """
        if order.order_id not in self._orders:
            raise OrderNotFoundError(order.order_id)
        
        existing = self._orders[order.order_id]
        
        # 验证状态转换 / Validate state transition
        if existing.status != order.status:
            if not existing.can_transition_to(order.status):
                raise InvalidOrderStateError(
                    order.order_id,
                    existing.status.value,
                    order.status.value
                )
        
        order.updated_at = datetime.now(timezone.utc)
        order.version = existing.version + 1
        self._orders[order.order_id] = order
        
        logger.info(f"Updated order: {order.order_id} -> {order.status.value}")
        return order
    
    async def list(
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
        orders = list(self._orders.values())
        
        if account_id:
            orders = [o for o in orders if o.account_id == account_id]
        
        if status:
            orders = [o for o in orders if o.status == status]
        
        if symbol:
            orders = [o for o in orders if o.symbol == symbol]
        
        # 按创建时间倒序 / Sort by creation time descending
        orders.sort(key=lambda o: o.created_at, reverse=True)
        
        return orders[:limit]
    
    async def get_by_signal_id(self, signal_id: str) -> Optional[Order]:
        """
        根据信号ID获取订单 / Get order by signal ID
        
        Args:
            signal_id: 信号ID / Signal ID
            
        Returns:
            Optional[Order]: 订单或None / Order or None
        """
        for order in self._orders.values():
            if order.signal_id == signal_id:
                return order
        return None


class InMemoryShadowOrderRepository(IShadowOrderRepository):
    """
    内存影子订单仓库 / In-Memory Shadow Order Repository
    
    用于开发和测试环境
    For development and testing environments
    """
    
    def __init__(self):
        """初始化仓库 / Initialize repository"""
        self._orders: Dict[str, ShadowOrder] = {}
    
    async def create(self, order: ShadowOrder) -> ShadowOrder:
        """
        创建影子订单 / Create shadow order
        
        Args:
            order: 影子订单 / Shadow order
            
        Returns:
            ShadowOrder: 创建的影子订单 / Created shadow order
        """
        if not order.order_id:
            order.order_id = str(uuid.uuid4())
        
        order.created_at = datetime.now(timezone.utc)
        order.updated_at = datetime.now(timezone.utc)
        
        self._orders[order.order_id] = order
        
        logger.info(f"Created shadow order: {order.order_id}")
        return order
    
    async def get(self, order_id: str) -> Optional[ShadowOrder]:
        """
        获取影子订单 / Get shadow order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            Optional[ShadowOrder]: 影子订单或None / Shadow order or None
        """
        return self._orders.get(order_id)
    
    async def update(self, order: ShadowOrder) -> ShadowOrder:
        """
        更新影子订单 / Update shadow order
        
        Args:
            order: 影子订单 / Shadow order
            
        Returns:
            ShadowOrder: 更新后的影子订单 / Updated shadow order
        """
        if order.order_id not in self._orders:
            raise OrderNotFoundError(order.order_id)
        
        order.updated_at = datetime.now(timezone.utc)
        self._orders[order.order_id] = order
        
        return order
    
    async def list_by_strategy(
        self,
        strategy_id: str,
        limit: int = 100
    ) -> List[ShadowOrder]:
        """
        列出策略的影子订单 / List shadow orders by strategy
        
        Args:
            strategy_id: 策略ID / Strategy ID
            limit: 返回数量限制 / Return limit
            
        Returns:
            List[ShadowOrder]: 影子订单列表 / Shadow order list
        """
        orders = [
            o for o in self._orders.values()
            if o.strategy_id == strategy_id
        ]
        
        # 按创建时间倒序 / Sort by creation time descending
        orders.sort(key=lambda o: o.created_at, reverse=True)
        
        return orders[:limit]
    
    async def calculate_total_pnl(self, strategy_id: str) -> float:
        """
        计算策略总盈亏 / Calculate strategy total P&L
        
        Args:
            strategy_id: 策略ID / Strategy ID
            
        Returns:
            float: 总盈亏 / Total P&L
        """
        orders = await self.list_by_strategy(strategy_id, limit=10000)
        
        total_pnl = 0.0
        for order in orders:
            if order.is_closed:
                total_pnl += order.simulated_pnl
            else:
                total_pnl += order.unrealized_pnl
        
        return total_pnl
    
    async def list_open_orders(self, strategy_id: Optional[str] = None) -> List[ShadowOrder]:
        """
        列出未平仓的影子订单 / List open shadow orders
        
        Args:
            strategy_id: 策略ID过滤 / Strategy ID filter
            
        Returns:
            List[ShadowOrder]: 未平仓订单列表 / Open order list
        """
        orders = [o for o in self._orders.values() if not o.is_closed]
        
        if strategy_id:
            orders = [o for o in orders if o.strategy_id == strategy_id]
        
        return orders


class PostgresOrderRepository(IOrderRepository):
    """
    PostgreSQL订单仓库 / PostgreSQL Order Repository
    
    生产环境使用的持久化仓库
    Persistent repository for production environment
    """
    
    def __init__(self, db_pool):
        """
        初始化仓库 / Initialize repository
        
        Args:
            db_pool: 数据库连接池 / Database connection pool
        """
        self._pool = db_pool
    
    async def create(self, order: Order) -> Order:
        """创建订单 / Create order"""
        query = """
            INSERT INTO orders (
                id, account_id, symbol, side, order_type, quantity, price,
                stop_price, status, filled_quantity, filled_price, signal_id,
                strategy_id, broker_order_id, created_at, updated_at,
                submitted_at, filled_at, cancelled_at, slippage, commission,
                reject_reason, retry_count, metadata, version
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14,
                $15, $16, $17, $18, $19, $20, $21, $22, $23, $24, $25
            )
            RETURNING id
        """
        
        if not order.order_id:
            order.order_id = str(uuid.uuid4())
        
        now = datetime.now(timezone.utc)
        order.created_at = now
        order.updated_at = now
        
        async with self._pool.acquire() as conn:
            import json
            await conn.execute(
                query,
                order.order_id,
                order.account_id,
                order.symbol,
                order.side.value,
                order.order_type.value,
                order.quantity,
                order.price,
                order.stop_price,
                order.status.value,
                order.filled_quantity,
                order.filled_price,
                order.signal_id or None,
                order.strategy_id or None,
                order.broker_order_id or None,
                order.created_at,
                order.updated_at,
                order.submitted_at,
                order.filled_at,
                order.cancelled_at,
                order.slippage,
                order.commission,
                order.reject_reason or None,
                order.retry_count,
                json.dumps(order.metadata),
                order.version,
            )
        
        logger.info(f"Created order in PostgreSQL: {order.order_id}")
        return order
    
    async def get(self, order_id: str) -> Optional[Order]:
        """获取订单 / Get order"""
        query = """
            SELECT * FROM orders WHERE id = $1
        """
        
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, order_id)
            if row:
                return self._row_to_order(row)
        return None
    
    async def update(self, order: Order) -> Order:
        """更新订单 / Update order"""
        query = """
            UPDATE orders SET
                status = $2, filled_quantity = $3, filled_price = $4,
                broker_order_id = $5, updated_at = $6, submitted_at = $7,
                filled_at = $8, cancelled_at = $9, slippage = $10,
                commission = $11, reject_reason = $12, retry_count = $13,
                metadata = $14, version = version + 1
            WHERE id = $1 AND version = $15
            RETURNING version
        """
        
        order.updated_at = datetime.now(timezone.utc)
        
        async with self._pool.acquire() as conn:
            import json
            result = await conn.fetchrow(
                query,
                order.order_id,
                order.status.value,
                order.filled_quantity,
                order.filled_price,
                order.broker_order_id or None,
                order.updated_at,
                order.submitted_at,
                order.filled_at,
                order.cancelled_at,
                order.slippage,
                order.commission,
                order.reject_reason or None,
                order.retry_count,
                json.dumps(order.metadata),
                order.version,
            )
            
            if not result:
                raise OrderNotFoundError(order.order_id)
            
            order.version = result["version"]
        
        return order
    
    async def list(
        self,
        account_id: Optional[str] = None,
        status: Optional[OrderStatus] = None,
        symbol: Optional[str] = None,
        limit: int = 100
    ) -> List[Order]:
        """列出订单 / List orders"""
        query = "SELECT * FROM orders WHERE 1=1"
        params = []
        param_idx = 1
        
        if account_id:
            query += f" AND account_id = ${param_idx}"
            params.append(account_id)
            param_idx += 1
        
        if status:
            query += f" AND status = ${param_idx}"
            params.append(status.value)
            param_idx += 1
        
        if symbol:
            query += f" AND symbol = ${param_idx}"
            params.append(symbol)
            param_idx += 1
        
        query += f" ORDER BY created_at DESC LIMIT ${param_idx}"
        params.append(limit)
        
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
            return [self._row_to_order(row) for row in rows]
    
    def _row_to_order(self, row) -> Order:
        """
        将数据库行转换为订单对象 / Convert database row to order object
        """
        import json
        return Order(
            order_id=str(row["id"]),
            account_id=row["account_id"],
            symbol=row["symbol"],
            side=OrderSide(row["side"]),
            order_type=OrderType(row["order_type"]),
            quantity=float(row["quantity"]),
            price=float(row["price"]) if row["price"] else None,
            stop_price=float(row["stop_price"]) if row["stop_price"] else None,
            status=OrderStatus(row["status"]),
            filled_quantity=float(row["filled_quantity"]),
            filled_price=float(row["filled_price"]),
            signal_id=row["signal_id"] or "",
            strategy_id=row["strategy_id"] or "",
            broker_order_id=row["broker_order_id"] or "",
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            submitted_at=row["submitted_at"],
            filled_at=row["filled_at"],
            cancelled_at=row["cancelled_at"],
            slippage=float(row["slippage"]),
            commission=float(row["commission"]),
            reject_reason=row["reject_reason"] or "",
            retry_count=row["retry_count"],
            metadata=json.loads(row["metadata"]) if isinstance(row["metadata"], str) else row["metadata"],
            version=row["version"],
        )
