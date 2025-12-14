"""
模拟订单执行器 / Simulated Order Executor

执行模拟交易订单
Executes simulated trading orders
"""
import asyncio
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4

from src.services.simulation.simulation_engine.models import (
    SimulatedOrder,
    CostConfig,
)
from src.services.simulation.simulation_engine.account_manager import VirtualAccountManager
from src.services.simulation.simulation_engine.cost_model import CostModelEngine

logger = logging.getLogger(__name__)


class SimulatedOrderExecutor:
    """
    模拟订单执行器 / Simulated Order Executor
    
    执行模拟交易订单，计算成交价格和成本
    Executes simulated orders, calculates fill price and costs
    
    Features:
        - 订单执行(市价/限价) / Order execution (market/limit)
        - 成交价格计算(含滑点) / Fill price calculation (with slippage)
        - 佣金和费用计算 / Commission and fee calculation
        - 风控检查集成 / Risk check integration
        - 订单状态管理 / Order state management
        
    Example:
        >>> executor = SimulatedOrderExecutor(account_manager, cost_engine)
        >>> order = await executor.execute_order(
        ...     session_id=session_id,
        ...     symbol="000001.SZ",
        ...     side="buy",
        ...     quantity=1000,
        ...     market_price=10.5,
        ...     simulation_time=datetime.now()
        ... )
    """
    
    def __init__(
        self,
        account_manager: VirtualAccountManager,
        cost_engine: CostModelEngine,
        risk_service: Optional[Any] = None,
        cost_config: Optional[CostConfig] = None,
        market_type: str = "a_share"
    ):
        """
        初始化模拟订单执行器 / Initialize simulated order executor
        
        Args:
            account_manager: 虚拟账户管理器 / Virtual account manager
            cost_engine: 成本模型引擎 / Cost model engine
            risk_service: 风控服务(可选) / Risk service (optional)
            cost_config: 成本配置(可选) / Cost config (optional)
            market_type: 市场类型 / Market type
        """
        self._account_manager = account_manager
        self._cost_engine = cost_engine
        self._risk_service = risk_service
        self._cost_config = cost_config
        self._market_type = market_type
        
        # 订单存储 / Order storage
        self._orders: Dict[UUID, SimulatedOrder] = {}
        self._pending_orders: List[UUID] = []
        
        # 统计 / Statistics
        self._total_orders = 0
        self._filled_orders = 0
        self._rejected_orders = 0
    
    async def execute_order(
        self,
        session_id: UUID,
        account_id: UUID,
        symbol: str,
        side: str,
        quantity: float,
        market_price: float,
        simulation_time: datetime,
        order_type: str = "market",
        limit_price: Optional[float] = None,
        signal_id: Optional[str] = None,
        strategy_id: Optional[str] = None,
        market_volume: Optional[float] = None
    ) -> SimulatedOrder:
        """
        执行模拟订单 / Execute simulated order
        
        Args:
            session_id: 会话ID / Session ID
            account_id: 账户ID / Account ID
            symbol: 标的代码 / Symbol code
            side: 买卖方向 / Side (buy/sell)
            quantity: 数量 / Quantity
            market_price: 市场价格 / Market price
            simulation_time: 模拟时间 / Simulation time
            order_type: 订单类型 / Order type (market/limit)
            limit_price: 限价(限价单) / Limit price
            signal_id: 信号ID / Signal ID
            strategy_id: 策略ID / Strategy ID
            market_volume: 市场成交量 / Market volume
            
        Returns:
            SimulatedOrder: 执行后的订单 / Executed order
        """
        # 创建订单 / Create order
        order = SimulatedOrder(
            session_id=session_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=limit_price,
            simulation_time=simulation_time,
            signal_id=signal_id,
            strategy_id=strategy_id,
        )
        
        self._orders[order.order_id] = order
        self._total_orders += 1
        
        # 风控检查 / Risk check
        if self._risk_service:
            risk_result = await self._check_risk(
                account_id=account_id,
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=market_price
            )
            
            if not risk_result.get("passed", True):
                order.status = "rejected"
                order.risk_check_passed = False
                order.risk_check_message = risk_result.get("message", "Risk check failed")
                self._rejected_orders += 1
                
                logger.warning(
                    f"Order rejected by risk check: {symbol} {side} {quantity} - "
                    f"{order.risk_check_message}"
                )
                return order
        
        order.risk_check_passed = True
        
        # 检查订单类型 / Check order type
        if order_type == "limit":
            # 限价单检查是否可成交 / Check if limit order can be filled
            if side == "buy" and limit_price < market_price:
                order.status = "pending"
                self._pending_orders.append(order.order_id)
                return order
            elif side == "sell" and limit_price > market_price:
                order.status = "pending"
                self._pending_orders.append(order.order_id)
                return order
        
        # 执行成交 / Execute fill
        await self._fill_order(
            order=order,
            account_id=account_id,
            market_price=market_price,
            market_volume=market_volume
        )
        
        return order
    
    async def _fill_order(
        self,
        order: SimulatedOrder,
        account_id: UUID,
        market_price: float,
        market_volume: Optional[float] = None
    ) -> None:
        """
        成交订单 / Fill order
        
        Args:
            order: 订单 / Order
            account_id: 账户ID / Account ID
            market_price: 市场价格 / Market price
            market_volume: 市场成交量 / Market volume
        """
        # 计算成交价格(含滑点) / Calculate fill price (with slippage)
        fill_price = self._cost_engine.calculate_fill_price(
            price=market_price,
            side=order.side,
            config=self._cost_config,
            market_type=self._market_type,
            volume=market_volume,
            quantity=order.quantity
        )
        
        # 计算交易成本 / Calculate trading costs
        costs = self._cost_engine.calculate_costs(
            price=fill_price,
            quantity=order.quantity,
            side=order.side,
            config=self._cost_config,
            market_type=self._market_type,
            volume=market_volume
        )
        
        # 更新订单信息 / Update order info
        order.filled_price = fill_price
        order.filled_quantity = order.quantity
        order.commission = costs["commission"]
        order.slippage_cost = costs["slippage"]
        order.stamp_duty = costs["stamp_duty"]
        order.total_cost = costs["total_cost"]
        order.status = "filled"
        order.filled_at = datetime.utcnow()
        
        # 更新账户持仓 / Update account position
        try:
            if order.side == "buy":
                await self._account_manager.add_position(
                    account_id=account_id,
                    symbol=order.symbol,
                    quantity=order.quantity,
                    price=fill_price,
                    side="long",
                    commission=order.commission,
                    slippage=order.slippage_cost
                )
            else:
                await self._account_manager.close_position(
                    account_id=account_id,
                    symbol=order.symbol,
                    quantity=order.quantity,
                    price=fill_price,
                    commission=order.commission,
                    slippage=order.slippage_cost,
                    stamp_duty=order.stamp_duty
                )
            
            self._filled_orders += 1
            
            logger.info(
                f"Order filled: {order.symbol} {order.side} {order.quantity} "
                f"@ {fill_price:.4f}, cost={order.total_cost:.4f}"
            )
            
        except Exception as e:
            order.status = "rejected"
            order.risk_check_message = str(e)
            self._rejected_orders += 1
            logger.error(f"Order fill failed: {e}")
    
    async def _check_risk(
        self,
        account_id: UUID,
        symbol: str,
        side: str,
        quantity: float,
        price: float
    ) -> Dict[str, Any]:
        """
        执行风控检查 / Execute risk check
        
        Args:
            account_id: 账户ID / Account ID
            symbol: 标的代码 / Symbol code
            side: 买卖方向 / Side
            quantity: 数量 / Quantity
            price: 价格 / Price
            
        Returns:
            Dict[str, Any]: 风控检查结果 / Risk check result
        """
        if not self._risk_service:
            return {"passed": True}
        
        try:
            result = await self._risk_service.check_risk(
                account_id=str(account_id),
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=price
            )
            return {
                "passed": result.passed if hasattr(result, "passed") else True,
                "message": getattr(result, "message", None),
                "details": getattr(result, "rule_details", []),
            }
        except Exception as e:
            logger.error(f"Risk check error: {e}")
            # 风控服务异常时默认通过 / Default pass on risk service error
            return {"passed": True, "message": f"Risk check error: {e}"}
    
    async def process_pending_orders(
        self,
        account_id: UUID,
        current_prices: Dict[str, float],
        market_volumes: Optional[Dict[str, float]] = None
    ) -> List[SimulatedOrder]:
        """
        处理待成交订单 / Process pending orders
        
        Args:
            account_id: 账户ID / Account ID
            current_prices: 当前价格 / Current prices
            market_volumes: 市场成交量 / Market volumes
            
        Returns:
            List[SimulatedOrder]: 成交的订单列表 / Filled orders
        """
        filled_orders = []
        remaining_pending = []
        
        for order_id in self._pending_orders:
            order = self._orders.get(order_id)
            if not order or order.status != "pending":
                continue
            
            symbol = order.symbol
            if symbol not in current_prices:
                remaining_pending.append(order_id)
                continue
            
            current_price = current_prices[symbol]
            market_volume = market_volumes.get(symbol) if market_volumes else None
            
            # 检查限价单是否可成交 / Check if limit order can be filled
            can_fill = False
            if order.side == "buy" and order.price >= current_price:
                can_fill = True
            elif order.side == "sell" and order.price <= current_price:
                can_fill = True
            
            if can_fill:
                await self._fill_order(
                    order=order,
                    account_id=account_id,
                    market_price=current_price,
                    market_volume=market_volume
                )
                filled_orders.append(order)
            else:
                remaining_pending.append(order_id)
        
        self._pending_orders = remaining_pending
        return filled_orders
    
    def get_order(self, order_id: UUID) -> Optional[SimulatedOrder]:
        """
        获取订单 / Get order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            Optional[SimulatedOrder]: 订单或None / Order or None
        """
        return self._orders.get(order_id)
    
    def get_orders_by_session(self, session_id: UUID) -> List[SimulatedOrder]:
        """
        获取会话的所有订单 / Get all orders for session
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            List[SimulatedOrder]: 订单列表 / Order list
        """
        return [
            order for order in self._orders.values()
            if order.session_id == session_id
        ]
    
    def get_filled_orders(self, session_id: UUID) -> List[SimulatedOrder]:
        """
        获取已成交订单 / Get filled orders
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            List[SimulatedOrder]: 已成交订单列表 / Filled order list
        """
        return [
            order for order in self._orders.values()
            if order.session_id == session_id and order.status == "filled"
        ]
    
    def get_pending_orders(self, session_id: UUID) -> List[SimulatedOrder]:
        """
        获取待成交订单 / Get pending orders
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            List[SimulatedOrder]: 待成交订单列表 / Pending order list
        """
        return [
            order for order in self._orders.values()
            if order.session_id == session_id and order.status == "pending"
        ]
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取执行统计 / Get execution statistics
        
        Returns:
            Dict[str, Any]: 统计信息 / Statistics
        """
        return {
            "total_orders": self._total_orders,
            "filled_orders": self._filled_orders,
            "rejected_orders": self._rejected_orders,
            "pending_orders": len(self._pending_orders),
            "fill_rate": self._filled_orders / self._total_orders if self._total_orders > 0 else 0,
        }
    
    def cancel_order(self, order_id: UUID) -> bool:
        """
        取消订单 / Cancel order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            bool: 是否成功 / Success
        """
        order = self._orders.get(order_id)
        if not order or order.status != "pending":
            return False
        
        order.status = "cancelled"
        if order_id in self._pending_orders:
            self._pending_orders.remove(order_id)
        
        logger.info(f"Order cancelled: {order_id}")
        return True
    
    def cancel_all_pending(self, session_id: UUID) -> int:
        """
        取消所有待成交订单 / Cancel all pending orders
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            int: 取消的订单数 / Number of cancelled orders
        """
        cancelled = 0
        for order_id in list(self._pending_orders):
            order = self._orders.get(order_id)
            if order and order.session_id == session_id:
                if self.cancel_order(order_id):
                    cancelled += 1
        return cancelled
