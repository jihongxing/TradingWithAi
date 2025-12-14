"""
模拟引擎服务 / Simulation Engine Service

提供模拟交易的核心服务
Provides core service for simulation trading
"""
import asyncio
import logging
import time
from datetime import datetime
from typing import Callable, Dict, Any, List, Optional, Tuple
from uuid import UUID, uuid4

from src.services.simulation.simulation_engine.models import (
    SimulationSession,
    SimulationConfig,
    SimulationStatus,
    SimulationReport,
    SimulatedOrder,
    VirtualAccount,
    CostConfig,
)
from src.services.simulation.simulation_engine.account_manager import VirtualAccountManager
from src.services.simulation.simulation_engine.cost_model import CostModelEngine
from src.services.simulation.simulation_engine.market_replay import MarketReplayService
from src.services.simulation.simulation_engine.order_executor import SimulatedOrderExecutor

logger = logging.getLogger(__name__)


class SimulationService:
    """
    模拟引擎服务 / Simulation Engine Service
    
    管理模拟会话的完整生命周期
    Manages complete lifecycle of simulation sessions
    
    Features:
        - 会话管理(创建/启动/停止/删除) / Session management
        - 模拟编排(市场回放/信号生成/订单执行) / Simulation orchestration
        - 报告生成(收益/夏普/回撤) / Report generation
        - 版本绑定 / Version binding
        
    Example:
        >>> service = SimulationService()
        >>> session = await service.create_session(config)
        >>> await service.start_session(session.session_id)
        >>> report = await service.get_report(session.session_id)
    """
    
    def __init__(
        self,
        redis_client: Optional[Any] = None,
        risk_service: Optional[Any] = None,
        data_source: Optional[Any] = None
    ):
        """
        初始化模拟引擎服务 / Initialize simulation engine service
        
        Args:
            redis_client: Redis客户端 / Redis client
            risk_service: 风控服务 / Risk service
            data_source: 数据源适配器 / Data source adapter
        """
        self._redis = redis_client
        self._risk_service = risk_service
        self._data_source = data_source
        
        # 组件 / Components
        self._account_manager = VirtualAccountManager(redis_client)
        self._cost_engine = CostModelEngine()
        
        # 会话存储 / Session storage
        self._sessions: Dict[UUID, SimulationSession] = {}
        self._running_tasks: Dict[UUID, asyncio.Task] = {}
    
    async def create_session(
        self,
        config: SimulationConfig,
        user_id: Optional[UUID] = None
    ) -> SimulationSession:
        """
        创建模拟会话 / Create simulation session
        
        Args:
            config: 模拟配置 / Simulation configuration
            user_id: 用户ID / User ID
            
        Returns:
            SimulationSession: 创建的会话 / Created session
        """
        session = SimulationSession(
            config=config,
            status=SimulationStatus.PENDING,
            created_by=user_id,
            data_version=config.data_version,
        )
        
        # 创建虚拟账户 / Create virtual account
        account = await self._account_manager.create_account(
            session_id=session.session_id,
            initial_capital=config.initial_capital
        )
        session.account = account
        
        self._sessions[session.session_id] = session
        
        logger.info(
            f"Created simulation session {session.session_id} "
            f"for strategy {config.strategy_id}"
        )
        
        return session
    
    async def start_session(
        self,
        session_id: UUID,
        strategy_func: Optional[Callable] = None
    ) -> SimulationSession:
        """
        启动模拟会话 / Start simulation session
        
        Args:
            session_id: 会话ID / Session ID
            strategy_func: 策略函数 / Strategy function
            
        Returns:
            SimulationSession: 更新后的会话 / Updated session
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        if session.status == SimulationStatus.RUNNING:
            raise ValueError(f"Session {session_id} is already running")
        
        session.status = SimulationStatus.RUNNING
        session.started_at = datetime.utcnow()
        
        # 创建并启动模拟任务 / Create and start simulation task
        task = asyncio.create_task(
            self._run_simulation(session, strategy_func)
        )
        self._running_tasks[session_id] = task
        
        logger.info(f"Started simulation session {session_id}")
        
        return session
    
    async def _run_simulation(
        self,
        session: SimulationSession,
        strategy_func: Optional[Callable] = None
    ) -> None:
        """
        运行模拟 / Run simulation
        
        Args:
            session: 模拟会话 / Simulation session
            strategy_func: 策略函数 / Strategy function
        """
        config = session.config
        start_time = time.perf_counter()
        
        try:
            # 初始化组件 / Initialize components
            cost_config = config.cost_config or self._cost_engine.get_market_template("a_share")
            
            replay = MarketReplayService(
                data_source=self._data_source,
                speed_multiplier=config.replay_speed
            )
            
            executor = SimulatedOrderExecutor(
                account_manager=self._account_manager,
                cost_engine=self._cost_engine,
                risk_service=self._risk_service,
                cost_config=cost_config
            )
            
            # 加载数据 / Load data
            total_bars = await replay.load_data(
                symbols=config.symbols,
                start_date=config.start_date,
                end_date=config.end_date,
                data_version=config.data_version
            )
            session.total_bars = total_bars
            
            # 进度回调 / Progress callback
            def update_progress(processed: int, total: int, current_time: datetime):
                session.processed_bars = processed
                session.progress_pct = (processed / total * 100) if total > 0 else 0
                session.current_time = current_time
            
            # 迭代市场数据 / Iterate market data
            async for bar in replay.iterate(progress_callback=update_progress):
                if session.status != SimulationStatus.RUNNING:
                    break
                
                # 获取当前价格 / Get current prices
                current_prices = {bar["symbol"]: bar["close"]}
                
                # 更新持仓市值 / Update position values
                await self._account_manager.update_market_prices(
                    session.account.account_id,
                    current_prices
                )
                
                # 处理待成交订单 / Process pending orders
                await executor.process_pending_orders(
                    session.account.account_id,
                    current_prices
                )
                
                # 执行策略(如果提供) / Execute strategy (if provided)
                if strategy_func:
                    orders = await self._execute_strategy(
                        strategy_func=strategy_func,
                        session=session,
                        bar=bar,
                        replay=replay
                    )
                    
                    # 执行订单 / Execute orders
                    for order_params in orders:
                        await executor.execute_order(
                            session_id=session.session_id,
                            account_id=session.account.account_id,
                            symbol=order_params.get("symbol", bar["symbol"]),
                            side=order_params.get("side", "buy"),
                            quantity=order_params.get("quantity", 0),
                            market_price=bar["close"],
                            simulation_time=bar["timestamp"],
                            order_type=order_params.get("order_type", "market"),
                            limit_price=order_params.get("price"),
                            strategy_id=config.strategy_id
                        )
            
            # 完成模拟 / Complete simulation
            session.status = SimulationStatus.COMPLETED
            session.completed_at = datetime.utcnow()
            session.progress_pct = 100.0
            
            # 更新最终账户状态 / Update final account state
            session.account = await self._account_manager.get_account(
                session.account.account_id
            )
            
            execution_time = (time.perf_counter() - start_time) * 1000
            
            logger.info(
                f"Simulation {session.session_id} completed in {execution_time:.2f}ms"
            )
            
        except asyncio.CancelledError:
            session.status = SimulationStatus.CANCELLED
            logger.info(f"Simulation {session.session_id} cancelled")
            
        except Exception as e:
            session.status = SimulationStatus.FAILED
            session.error_message = str(e)
            logger.error(f"Simulation {session.session_id} failed: {e}")
    
    async def _execute_strategy(
        self,
        strategy_func: Callable,
        session: SimulationSession,
        bar: Dict[str, Any],
        replay: MarketReplayService
    ) -> List[Dict[str, Any]]:
        """
        执行策略函数 / Execute strategy function
        
        Args:
            strategy_func: 策略函数 / Strategy function
            session: 模拟会话 / Simulation session
            bar: 当前K线 / Current bar
            replay: 市场回放服务 / Market replay service
            
        Returns:
            List[Dict[str, Any]]: 订单列表 / Order list
        """
        try:
            # 构建策略上下文 / Build strategy context
            context = {
                "bar": bar,
                "timestamp": bar["timestamp"],
                "symbol": bar["symbol"],
                "account": session.account,
                "positions": session.account.positions,
                "cash": session.account.cash,
                "historical_data": replay.get_data_up_to(bar["timestamp"]),
            }
            
            # 调用策略函数 / Call strategy function
            if asyncio.iscoroutinefunction(strategy_func):
                orders = await strategy_func(context)
            else:
                orders = strategy_func(context)
            
            return orders or []
            
        except Exception as e:
            logger.error(f"Strategy execution error: {e}")
            return []
    
    async def stop_session(self, session_id: UUID) -> SimulationSession:
        """
        停止模拟会话 / Stop simulation session
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            SimulationSession: 更新后的会话 / Updated session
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
        
        session.status = SimulationStatus.CANCELLED
        session.completed_at = datetime.utcnow()
        
        logger.info(f"Stopped simulation session {session_id}")
        
        return session
    
    async def pause_session(self, session_id: UUID) -> SimulationSession:
        """
        暂停模拟会话 / Pause simulation session
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            SimulationSession: 更新后的会话 / Updated session
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        session.status = SimulationStatus.PAUSED
        logger.info(f"Paused simulation session {session_id}")
        
        return session
    
    async def resume_session(self, session_id: UUID) -> SimulationSession:
        """
        恢复模拟会话 / Resume simulation session
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            SimulationSession: 更新后的会话 / Updated session
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        if session.status != SimulationStatus.PAUSED:
            raise ValueError(f"Session {session_id} is not paused")
        
        session.status = SimulationStatus.RUNNING
        logger.info(f"Resumed simulation session {session_id}")
        
        return session
    
    async def get_session(self, session_id: UUID) -> Optional[SimulationSession]:
        """
        获取模拟会话 / Get simulation session
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            Optional[SimulationSession]: 会话或None / Session or None
        """
        return self._sessions.get(session_id)
    
    async def list_sessions(
        self,
        status: Optional[SimulationStatus] = None,
        strategy_id: Optional[str] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[SimulationSession], int]:
        """
        列出模拟会话 / List simulation sessions
        
        Args:
            status: 状态过滤 / Status filter
            strategy_id: 策略ID过滤 / Strategy ID filter
            page: 页码 / Page number
            page_size: 每页大小 / Page size
            
        Returns:
            Tuple[List[SimulationSession], int]: (会话列表, 总数)
        """
        sessions = list(self._sessions.values())
        
        # 过滤 / Filter
        if status:
            sessions = [s for s in sessions if s.status == status]
        if strategy_id:
            sessions = [s for s in sessions if s.config.strategy_id == strategy_id]
        
        # 排除已删除 / Exclude deleted
        sessions = [s for s in sessions if s.deleted_at is None]
        
        # 排序(按创建时间倒序) / Sort by created_at desc
        sessions.sort(key=lambda s: s.created_at, reverse=True)
        
        total = len(sessions)
        
        # 分页 / Paginate
        start = (page - 1) * page_size
        end = start + page_size
        sessions = sessions[start:end]
        
        return sessions, total
    
    async def delete_session(
        self,
        session_id: UUID,
        hard_delete: bool = False
    ) -> bool:
        """
        删除模拟会话 / Delete simulation session
        
        Args:
            session_id: 会话ID / Session ID
            hard_delete: 是否硬删除 / Hard delete
            
        Returns:
            bool: 是否成功 / Success
        """
        session = self._sessions.get(session_id)
        if not session:
            return False
        
        # 停止运行中的会话 / Stop running session
        if session.status == SimulationStatus.RUNNING:
            await self.stop_session(session_id)
        
        if hard_delete:
            del self._sessions[session_id]
            # 删除账户 / Delete account
            if session.account:
                await self._account_manager.delete_account(session.account.account_id)
        else:
            session.deleted_at = datetime.utcnow()
        
        logger.info(f"Deleted simulation session {session_id}")
        
        return True
    
    async def get_report(self, session_id: UUID) -> SimulationReport:
        """
        生成模拟报告 / Generate simulation report
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            SimulationReport: 模拟报告 / Simulation report
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        account = session.account
        config = session.config
        
        # 计算指标 / Calculate metrics
        total_return = account.get_return_rate() if account else 0.0
        
        # 计算年化收益 / Calculate annual return
        if session.started_at and session.completed_at:
            days = (session.completed_at - session.started_at).days
            if days > 0:
                annual_return = ((1 + total_return) ** (365 / days)) - 1
            else:
                annual_return = 0.0
        else:
            annual_return = 0.0
        
        report = SimulationReport(
            session_id=session_id,
            config=config,
            total_return=total_return,
            annual_return=annual_return,
            initial_capital=config.initial_capital,
            final_value=account.total_value if account else config.initial_capital,
            realized_pnl=account.realized_pnl if account else 0.0,
            total_commission=account.total_commission if account else 0.0,
            total_slippage=account.total_slippage if account else 0.0,
            strategy_version=session.strategy_version,
            data_version=session.data_version,
            model_version=session.model_version,
        )
        
        return report
