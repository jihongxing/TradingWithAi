"""
影子交易引擎服务 / Shadow Trading Engine Service

提供实时影子交易功能
Provides real-time shadow trading functionality
"""
import asyncio
import logging
import time
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple
from uuid import UUID, uuid4

from src.services.simulation.shadow_engine.models import (
    ShadowSession,
    ShadowSessionStatus,
    ShadowOrder,
    ShadowOrderStatus,
    ShadowPosition,
)
from src.services.simulation.simulation_engine.cost_model import CostModelEngine

logger = logging.getLogger(__name__)


class ShadowService:
    """
    影子交易服务 / Shadow Trading Service
    
    管理影子交易会话，实时跟踪虚拟订单和盈亏
    Manages shadow trading sessions, tracks virtual orders and P&L in real-time
    
    Features:
        - 会话管理 / Session management
        - 实时数据消费(Kafka) / Real-time data consumption (Kafka)
        - 影子订单生成 / Shadow order generation
        - 实时盈亏计算 / Real-time P&L calculation
        - 风控检查集成 / Risk check integration
        - 延迟追踪 / Latency tracking
        
    Example:
        >>> service = ShadowService()
        >>> session = await service.create_session(
        ...     strategy_id="momentum_v1",
        ...     symbols=["000001.SZ"]
        ... )
        >>> await service.start_session(session.session_id)
    """
    
    def __init__(
        self,
        kafka_consumer: Optional[Any] = None,
        risk_service: Optional[Any] = None,
        redis_client: Optional[Any] = None
    ):
        """
        初始化影子交易服务 / Initialize shadow trading service
        
        Args:
            kafka_consumer: Kafka消费者 / Kafka consumer
            risk_service: 风控服务 / Risk service
            redis_client: Redis客户端 / Redis client
        """
        self._kafka = kafka_consumer
        self._risk_service = risk_service
        self._redis = redis_client
        self._cost_engine = CostModelEngine()
        
        # 会话存储 / Session storage
        self._sessions: Dict[UUID, ShadowSession] = {}
        self._orders: Dict[UUID, List[ShadowOrder]] = {}
        self._running_tasks: Dict[UUID, asyncio.Task] = {}
        
        # 延迟统计 / Latency statistics
        self._latency_samples: Dict[UUID, List[float]] = {}
    
    async def create_session(
        self,
        strategy_id: str,
        symbols: List[str],
        initial_capital: float = 1000000.0,
        account_id: Optional[str] = None,
        cost_model_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None
    ) -> ShadowSession:
        """
        创建影子会话 / Create shadow session
        
        Args:
            strategy_id: 策略ID / Strategy ID
            symbols: 标的列表 / Symbol list
            initial_capital: 初始资金 / Initial capital
            account_id: 关联账户ID / Related account ID
            cost_model_id: 成本模型ID / Cost model ID
            user_id: 用户ID / User ID
            
        Returns:
            ShadowSession: 创建的会话 / Created session
        """
        session = ShadowSession(
            strategy_id=strategy_id,
            symbols=symbols,
            initial_capital=initial_capital,
            cash=initial_capital,
            account_id=account_id,
            cost_model_id=cost_model_id,
            created_by=user_id,
        )
        
        self._sessions[session.session_id] = session
        self._orders[session.session_id] = []
        self._latency_samples[session.session_id] = []
        
        logger.info(
            f"Created shadow session {session.session_id} "
            f"for strategy {strategy_id}"
        )
        
        return session
    
    async def start_session(self, session_id: UUID) -> ShadowSession:
        """
        启动影子会话 / Start shadow session
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            ShadowSession: 更新后的会话 / Updated session
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        if session.status == ShadowSessionStatus.RUNNING:
            raise ValueError(f"Session {session_id} is already running")
        
        session.status = ShadowSessionStatus.RUNNING
        session.started_at = datetime.utcnow()
        
        # 启动数据消费任务 / Start data consumption task
        task = asyncio.create_task(self._consume_market_data(session))
        self._running_tasks[session_id] = task
        
        logger.info(f"Started shadow session {session_id}")
        
        return session
    
    async def _consume_market_data(self, session: ShadowSession) -> None:
        """
        消费实时市场数据 / Consume real-time market data
        
        Args:
            session: 影子会话 / Shadow session
        """
        try:
            if self._kafka:
                # 从Kafka消费数据 / Consume from Kafka
                async for message in self._kafka.consume(session.symbols):
                    if session.status != ShadowSessionStatus.RUNNING:
                        break
                    
                    await self._process_market_data(session, message)
            else:
                # 模拟数据流(用于测试) / Simulate data stream (for testing)
                while session.status == ShadowSessionStatus.RUNNING:
                    await asyncio.sleep(1)
                    
        except asyncio.CancelledError:
            logger.info(f"Shadow session {session.session_id} data consumption cancelled")
        except Exception as e:
            logger.error(f"Shadow session {session.session_id} error: {e}")
            session.status = ShadowSessionStatus.STOPPED
    
    async def _process_market_data(
        self,
        session: ShadowSession,
        data: Dict[str, Any]
    ) -> None:
        """
        处理市场数据 / Process market data
        
        Args:
            session: 影子会话 / Shadow session
            data: 市场数据 / Market data
        """
        receive_time = datetime.utcnow()
        data_time = data.get("timestamp", receive_time)
        
        # 计算数据延迟 / Calculate data latency
        if isinstance(data_time, datetime):
            latency_ms = (receive_time - data_time).total_seconds() * 1000
        else:
            latency_ms = 0.0
        
        # 更新延迟统计 / Update latency statistics
        self._latency_samples[session.session_id].append(latency_ms)
        self._update_latency_stats(session)
        
        # 更新持仓市值 / Update position values
        symbol = data.get("symbol")
        price = data.get("price") or data.get("close")
        
        if symbol and price and symbol in session.positions:
            position = session.positions[symbol]
            position.last_price = price
            position.market_value = position.quantity * price
            if position.quantity > 0:
                position.unrealized_pnl = (price - position.avg_cost) * position.quantity
            position.updated_at = receive_time
        
        # 更新所有影子订单的盈亏 / Update P&L for all shadow orders
        for order in self._orders.get(session.session_id, []):
            if order.symbol == symbol and order.status == ShadowOrderStatus.SIMULATED:
                order.market_price = price
                order.calculate_pnl(price)
        
        # 重新计算总盈亏 / Recalculate total P&L
        session.calculate_total_pnl()
    
    def _update_latency_stats(self, session: ShadowSession) -> None:
        """
        更新延迟统计 / Update latency statistics
        
        Args:
            session: 影子会话 / Shadow session
        """
        samples = self._latency_samples.get(session.session_id, [])
        if samples:
            # 只保留最近1000个样本 / Keep only last 1000 samples
            if len(samples) > 1000:
                samples = samples[-1000:]
                self._latency_samples[session.session_id] = samples
            
            session.data_latency_avg_ms = sum(samples) / len(samples)
            session.data_latency_max_ms = max(samples)
    
    async def generate_shadow_order(
        self,
        session_id: UUID,
        symbol: str,
        side: str,
        quantity: float,
        signal_price: float,
        signal_time: datetime,
        signal_id: Optional[str] = None
    ) -> ShadowOrder:
        """
        生成影子订单 / Generate shadow order
        
        Args:
            session_id: 会话ID / Session ID
            symbol: 标的代码 / Symbol code
            side: 买卖方向 / Side
            quantity: 数量 / Quantity
            signal_price: 信号时价格 / Signal price
            signal_time: 信号时间 / Signal time
            signal_id: 信号ID / Signal ID
            
        Returns:
            ShadowOrder: 影子订单 / Shadow order
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        # 计算延迟 / Calculate latency
        receive_time = datetime.utcnow()
        signal_latency_ms = (receive_time - signal_time).total_seconds() * 1000
        
        # 创建影子订单 / Create shadow order
        order = ShadowOrder(
            session_id=session_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            signal_price=signal_price,
            signal_time=signal_time,
            signal_id=signal_id,
            strategy_id=session.strategy_id,
            signal_latency_ms=signal_latency_ms,
            total_latency_ms=session.data_latency_avg_ms + signal_latency_ms,
        )
        
        # 风控检查 / Risk check
        if self._risk_service:
            risk_result = await self._check_risk(session, order)
            order.risk_check_passed = risk_result.get("passed", True)
            order.risk_check_result = risk_result
            
            session.risk_check_count += 1
            if not order.risk_check_passed:
                session.risk_reject_count += 1
        
        # 计算预估成本 / Calculate estimated costs
        costs = self._cost_engine.calculate_costs(
            price=signal_price,
            quantity=quantity,
            side=side
        )
        order.estimated_commission = costs["commission"]
        order.estimated_slippage = costs["slippage"]
        
        # 模拟成交 / Simulate fill
        fill_price = self._cost_engine.calculate_fill_price(
            price=signal_price,
            side=side
        )
        order.simulated_fill_price = fill_price
        order.status = ShadowOrderStatus.SIMULATED
        
        # 更新持仓 / Update position
        await self._update_shadow_position(session, order)
        
        # 存储订单 / Store order
        self._orders[session_id].append(order)
        session.order_count += 1
        
        logger.info(
            f"Generated shadow order: {symbol} {side} {quantity} "
            f"@ {signal_price:.4f}, latency={order.total_latency_ms:.2f}ms"
        )
        
        return order
    
    async def _check_risk(
        self,
        session: ShadowSession,
        order: ShadowOrder
    ) -> Dict[str, Any]:
        """
        执行风控检查 / Execute risk check
        
        Args:
            session: 影子会话 / Shadow session
            order: 影子订单 / Shadow order
            
        Returns:
            Dict[str, Any]: 风控结果 / Risk result
        """
        if not self._risk_service:
            return {"passed": True}
        
        try:
            result = await self._risk_service.check_risk(
                account_id=session.account_id or str(session.session_id),
                symbol=order.symbol,
                side=order.side,
                quantity=order.quantity,
                price=order.signal_price
            )
            return {
                "passed": result.passed if hasattr(result, "passed") else True,
                "message": getattr(result, "message", None),
                "details": getattr(result, "rule_details", []),
            }
        except Exception as e:
            logger.error(f"Risk check error: {e}")
            return {"passed": True, "error": str(e)}
    
    async def _update_shadow_position(
        self,
        session: ShadowSession,
        order: ShadowOrder
    ) -> None:
        """
        更新影子持仓 / Update shadow position
        
        Args:
            session: 影子会话 / Shadow session
            order: 影子订单 / Shadow order
        """
        symbol = order.symbol
        fill_price = order.simulated_fill_price
        quantity = order.quantity
        
        if order.side == "buy":
            if symbol in session.positions:
                position = session.positions[symbol]
                old_value = position.quantity * position.avg_cost
                new_value = quantity * fill_price
                total_qty = position.quantity + quantity
                position.avg_cost = (old_value + new_value) / total_qty if total_qty > 0 else 0
                position.quantity = total_qty
            else:
                session.positions[symbol] = ShadowPosition(
                    symbol=symbol,
                    quantity=quantity,
                    avg_cost=fill_price,
                    last_price=fill_price,
                    market_value=quantity * fill_price,
                )
            
            # 扣除现金 / Deduct cash
            trade_value = quantity * fill_price + order.estimated_commission
            session.cash -= trade_value
            
        else:  # sell
            if symbol in session.positions:
                position = session.positions[symbol]
                
                # 计算实现盈亏 / Calculate realized P&L
                realized = (fill_price - position.avg_cost) * quantity
                realized -= order.estimated_commission
                
                position.realized_pnl += realized
                session.realized_pnl += realized
                
                position.quantity -= quantity
                if position.quantity <= 0:
                    del session.positions[symbol]
                
                # 增加现金 / Add cash
                trade_value = quantity * fill_price - order.estimated_commission
                session.cash += trade_value
    
    async def stop_session(self, session_id: UUID) -> ShadowSession:
        """
        停止影子会话 / Stop shadow session
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            ShadowSession: 更新后的会话 / Updated session
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        # 取消运行中的任务 / Cancel running task
        if session_id in self._running_tasks:
            task = self._running_tasks[session_id]
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
            del self._running_tasks[session_id]
        
        session.status = ShadowSessionStatus.STOPPED
        session.stopped_at = datetime.utcnow()
        
        logger.info(f"Stopped shadow session {session_id}")
        
        return session
    
    async def get_session(self, session_id: UUID) -> Optional[ShadowSession]:
        """
        获取影子会话 / Get shadow session
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            Optional[ShadowSession]: 会话或None / Session or None
        """
        return self._sessions.get(session_id)
    
    async def list_sessions(
        self,
        status: Optional[ShadowSessionStatus] = None,
        strategy_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[ShadowSession], int]:
        """
        列出影子会话 / List shadow sessions
        
        Args:
            status: 状态过滤 / Status filter
            strategy_id: 策略ID过滤 / Strategy ID filter
            page: 页码 / Page number
            page_size: 每页大小 / Page size
            
        Returns:
            Tuple[List[ShadowSession], int]: (会话列表, 总数)
        """
        sessions = list(self._sessions.values())
        
        if status:
            sessions = [s for s in sessions if s.status == status]
        if strategy_id:
            sessions = [s for s in sessions if s.strategy_id == strategy_id]
        
        sessions = [s for s in sessions if s.deleted_at is None]
        sessions.sort(key=lambda s: s.created_at, reverse=True)
        
        total = len(sessions)
        start = (page - 1) * page_size
        end = start + page_size
        
        return sessions[start:end], total
    
    async def get_orders(
        self,
        session_id: UUID,
        status: Optional[ShadowOrderStatus] = None
    ) -> List[ShadowOrder]:
        """
        获取影子订单 / Get shadow orders
        
        Args:
            session_id: 会话ID / Session ID
            status: 状态过滤 / Status filter
            
        Returns:
            List[ShadowOrder]: 订单列表 / Order list
        """
        orders = self._orders.get(session_id, [])
        if status:
            orders = [o for o in orders if o.status == status]
        return orders
    
    async def get_pnl(self, session_id: UUID) -> Dict[str, float]:
        """
        获取盈亏信息 / Get P&L information
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            Dict[str, float]: 盈亏信息 / P&L info
        """
        session = self._sessions.get(session_id)
        if not session:
            return {"realized": 0.0, "unrealized": 0.0, "total": 0.0}
        
        session.calculate_total_pnl()
        
        return {
            "realized": session.realized_pnl,
            "unrealized": session.unrealized_pnl,
            "total": session.total_pnl,
            "return_rate": session.total_pnl / session.initial_capital if session.initial_capital > 0 else 0,
        }
    
    async def delete_session(
        self,
        session_id: UUID,
        hard_delete: bool = False
    ) -> bool:
        """
        删除影子会话 / Delete shadow session
        
        Args:
            session_id: 会话ID / Session ID
            hard_delete: 是否硬删除 / Hard delete
            
        Returns:
            bool: 是否成功 / Success
        """
        session = self._sessions.get(session_id)
        if not session:
            return False
        
        if session.status == ShadowSessionStatus.RUNNING:
            await self.stop_session(session_id)
        
        if hard_delete:
            del self._sessions[session_id]
            if session_id in self._orders:
                del self._orders[session_id]
            if session_id in self._latency_samples:
                del self._latency_samples[session_id]
        else:
            session.deleted_at = datetime.utcnow()
        
        return True
