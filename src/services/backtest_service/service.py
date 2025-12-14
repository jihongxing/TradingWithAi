"""
回测服务 / Backtest Service

提供回测执行、管理和复现的核心服务
Provides core service for backtest execution, management and reproduction
"""
import asyncio
import logging
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple
from uuid import UUID

from .interfaces import IBacktestService, ITaskManager
from .models import (
    BacktestStatus,
    BacktestConfig,
    BacktestResult,
    BacktestMetrics,
    BacktestProgress,
    TradeRecord,
    VersionBinding,
)
from .repository import BacktestRepository
from .cost_model import CostModelService
from .report_service import ReportService
from .version_service import VersionService
from .exceptions import (
    BacktestNotFoundError,
    BacktestConfigError,
    BacktestExecutionError,
    BacktestTimeoutError,
    BacktestReproductionError,
)
from src.adapters.backtest import BacktraderAdapter

logger = logging.getLogger(__name__)


class TaskManager(ITaskManager):
    """
    任务管理器实现 / Task Manager Implementation
    
    管理回测任务队列、进度跟踪和资源控制
    Manages backtest task queue, progress tracking and resource control
    """
    
    def __init__(
        self,
        max_concurrent: int = 5,
        max_queue_depth: int = 100,
        default_timeout: int = 300
    ):
        """
        初始化任务管理器 / Initialize task manager
        
        Args:
            max_concurrent: 最大并发数 / Maximum concurrent tasks
            max_queue_depth: 最大队列深度 / Maximum queue depth
            default_timeout: 默认超时时间(秒) / Default timeout in seconds
        """
        self._max_concurrent = max_concurrent
        self._max_queue_depth = max_queue_depth
        self._default_timeout = default_timeout
        self._active_tasks: Dict[UUID, asyncio.Task] = {}
        self._task_timeouts: Dict[UUID, int] = {}
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=max_queue_depth)
        self._repository: Optional[BacktestRepository] = None
    
    def set_repository(self, repository: BacktestRepository) -> None:
        """设置仓库 / Set repository"""
        self._repository = repository
    
    async def submit_task(
        self,
        config: BacktestConfig,
        user_id: Optional[UUID] = None
    ) -> UUID:
        """
        提交回测任务 / Submit backtest task
        
        Args:
            config: 回测配置 / Backtest configuration
            user_id: 用户ID / User ID
            
        Returns:
            UUID: 任务ID / Task ID
        """
        from .exceptions import TaskQueueError
        
        # 检查队列深度 / Check queue depth
        if self._queue.qsize() >= self._max_queue_depth:
            raise TaskQueueError(
                "Task queue is full",
                queue_depth=self._queue.qsize(),
                max_depth=self._max_queue_depth
            )
        
        # 创建回测记录 / Create backtest record
        # 这里只是占位，实际由BacktestService处理
        # Placeholder, actual handling by BacktestService
        
        logger.info(f"Task submitted for strategy: {config.strategy_id}")
        return None  # 由BacktestService返回实际ID / Actual ID returned by BacktestService
    
    async def get_progress(self, backtest_id: UUID) -> Optional[BacktestProgress]:
        """获取任务进度 / Get task progress"""
        if self._repository:
            return await self._repository.get_progress(backtest_id)
        return None
    
    async def cancel_task(self, backtest_id: UUID) -> bool:
        """取消任务 / Cancel task"""
        if backtest_id in self._active_tasks:
            task = self._active_tasks[backtest_id]
            task.cancel()
            del self._active_tasks[backtest_id]
            
            if self._repository:
                await self._repository.update(
                    backtest_id,
                    status=BacktestStatus.CANCELLED
                )
            
            logger.info(f"Cancelled task: {backtest_id}")
            return True
        return False
    
    async def get_queue_status(self) -> Dict[str, Any]:
        """获取队列状态 / Get queue status"""
        return {
            "queue_depth": self._queue.qsize(),
            "active_tasks": len(self._active_tasks),
            "max_concurrent": self._max_concurrent,
            "max_queue_depth": self._max_queue_depth,
            "resource_utilization": len(self._active_tasks) / self._max_concurrent
        }
    
    async def set_timeout(
        self,
        backtest_id: UUID,
        timeout_seconds: int
    ) -> bool:
        """设置任务超时 / Set task timeout"""
        self._task_timeouts[backtest_id] = timeout_seconds
        return True
    
    def get_timeout(self, backtest_id: UUID) -> int:
        """获取任务超时 / Get task timeout"""
        return self._task_timeouts.get(backtest_id, self._default_timeout)



class BacktestService(IBacktestService):
    """
    回测服务实现 / Backtest Service Implementation
    
    提供回测执行、管理和复现功能
    Provides backtest execution, management and reproduction
    """
    
    def __init__(
        self,
        repository: Optional[BacktestRepository] = None,
        cost_model: Optional[CostModelService] = None,
        report_service: Optional[ReportService] = None,
        version_service: Optional[VersionService] = None,
        task_manager: Optional[TaskManager] = None
    ):
        """
        初始化回测服务 / Initialize backtest service
        
        Args:
            repository: 回测仓库 / Backtest repository
            cost_model: 成本模型服务 / Cost model service
            report_service: 报告服务 / Report service
            version_service: 版本服务 / Version service
            task_manager: 任务管理器 / Task manager
        """
        self._repository = repository or BacktestRepository()
        self._cost_model = cost_model or CostModelService()
        self._report_service = report_service or ReportService()
        self._version_service = version_service or VersionService()
        self._task_manager = task_manager or TaskManager()
        self._task_manager.set_repository(self._repository)
    
    async def run_backtest(
        self,
        config: BacktestConfig,
        user_id: Optional[UUID] = None,
        market_data: Optional[Dict[str, List[Dict[str, Any]]]] = None,
        strategy_func: Optional[Callable] = None
    ) -> BacktestResult:
        """
        执行回测 / Run backtest
        
        Args:
            config: 回测配置 / Backtest configuration
            user_id: 用户ID / User ID
            market_data: 市场数据(可选，用于测试) / Market data (optional, for testing)
            strategy_func: 策略函数(可选) / Strategy function (optional)
            
        Returns:
            BacktestResult: 回测结果 / Backtest result
        """
        start_time = time.perf_counter()
        
        # 1. 验证配置 / Validate configuration
        self._validate_config(config)
        
        # 2. 捕获版本 / Capture versions
        version_binding = await self._version_service.capture_current_versions(
            model_id=config.model_id,
            model_version=config.model_version
        )
        
        # 3. 创建回测记录 / Create backtest record
        backtest = await self._repository.create(config, version_binding, user_id)
        backtest_id = backtest.backtest_id
        
        # 4. 更新状态为运行中 / Update status to running
        await self._repository.update(backtest_id, status=BacktestStatus.RUNNING)
        await self._repository.update_progress(
            backtest_id,
            status=BacktestStatus.RUNNING,
            message="回测开始执行 / Backtest started"
        )
        
        try:
            # 5. 设置超时 / Set timeout
            timeout = config.timeout_seconds
            
            # 6. 执行回测(带超时) / Execute backtest (with timeout)
            trades, final_state = await asyncio.wait_for(
                self._execute_backtest(
                    backtest_id, config, market_data, strategy_func
                ),
                timeout=timeout
            )
            
            # 7. 生成权益曲线 / Generate equity curve
            equity_curve = self._report_service.generate_equity_curve(
                trades=trades,
                initial_capital=config.initial_capital,
                start_date=config.start_date,
                end_date=config.end_date
            )
            
            # 8. 计算指标 / Calculate metrics
            metrics = self._report_service.calculate_metrics(
                equity_curve=equity_curve,
                trades=trades,
                initial_capital=config.initial_capital
            )
            
            # 9. 更新回测结果 / Update backtest result
            execution_time_ms = (time.perf_counter() - start_time) * 1000
            
            await self._repository.update(
                backtest_id,
                status=BacktestStatus.COMPLETED,
                metrics=metrics,
                trades=trades,
                equity_curve=equity_curve,
                completed_at=datetime.utcnow(),
                execution_time_ms=execution_time_ms
            )
            
            await self._repository.update_progress(
                backtest_id,
                status=BacktestStatus.COMPLETED,
                progress_pct=100.0,
                message="回测完成 / Backtest completed"
            )
            
            logger.info(
                f"Backtest {backtest_id} completed: "
                f"return={metrics.total_return:.2%}, sharpe={metrics.sharpe_ratio:.2f}"
            )
            
        except asyncio.TimeoutError:
            # 超时处理 / Timeout handling
            execution_time_ms = (time.perf_counter() - start_time) * 1000
            
            await self._repository.update(
                backtest_id,
                status=BacktestStatus.TIMEOUT,
                completed_at=datetime.utcnow(),
                execution_time_ms=execution_time_ms,
                error_message=f"Backtest timed out after {timeout} seconds"
            )
            
            logger.warning(f"Backtest {backtest_id} timed out after {timeout}s")
            
            raise BacktestTimeoutError(
                f"Backtest timed out after {timeout} seconds",
                backtest_id=str(backtest_id),
                timeout_seconds=timeout,
                elapsed_seconds=execution_time_ms / 1000
            )
            
        except Exception as e:
            # 错误处理 / Error handling
            execution_time_ms = (time.perf_counter() - start_time) * 1000
            
            await self._repository.update(
                backtest_id,
                status=BacktestStatus.FAILED,
                completed_at=datetime.utcnow(),
                execution_time_ms=execution_time_ms,
                error_message=str(e)
            )
            
            logger.error(f"Backtest {backtest_id} failed: {e}")
            
            raise BacktestExecutionError(
                f"Backtest execution failed: {e}",
                backtest_id=str(backtest_id)
            )
        
        return await self._repository.get(backtest_id)
    
    async def _execute_backtest(
        self,
        backtest_id: UUID,
        config: BacktestConfig,
        market_data: Optional[Dict[str, List[Dict[str, Any]]]] = None,
        strategy_func: Optional[Callable] = None
    ) -> Tuple[List[TradeRecord], Dict[str, Any]]:
        """
        执行回测核心逻辑 / Execute backtest core logic
        
        Args:
            backtest_id: 回测ID / Backtest ID
            config: 回测配置 / Backtest configuration
            market_data: 市场数据 / Market data
            strategy_func: 策略函数 / Strategy function
            
        Returns:
            Tuple[List[TradeRecord], Dict[str, Any]]: (交易记录, 最终状态)
        """
        # 创建适配器 / Create adapter
        adapter = BacktraderAdapter(cost_model=self._cost_model)
        adapter.set_config(config, backtest_id)
        
        # 添加数据源 / Add data feeds
        if market_data:
            for symbol, data in market_data.items():
                adapter.add_data_feed(
                    symbol=symbol,
                    data=data,
                    start_date=config.start_date,
                    end_date=config.end_date
                )
        else:
            # 从数据服务获取数据 / Get data from data service
            # 这里需要集成DataService / Need to integrate DataService
            for symbol in config.symbols:
                # 生成模拟数据用于测试 / Generate mock data for testing
                mock_data = self._generate_mock_data(
                    symbol, config.start_date, config.end_date
                )
                adapter.add_data_feed(
                    symbol=symbol,
                    data=mock_data,
                    start_date=config.start_date,
                    end_date=config.end_date
                )
        
        # 定义进度回调 / Define progress callback
        async def progress_callback(processed: int, total: int, current_date: datetime):
            progress_pct = (processed / total * 100) if total > 0 else 0
            await self._repository.update_progress(
                backtest_id,
                progress_pct=progress_pct,
                current_date=current_date,
                processed_bars=processed,
                total_bars=total
            )
        
        # 使用默认策略函数(如果未提供) / Use default strategy function if not provided
        if strategy_func is None:
            strategy_func = self._default_strategy
        
        # 执行回测 / Run backtest
        trades, final_state = adapter.run(
            strategy_func=strategy_func,
            progress_callback=lambda p, t, d: asyncio.create_task(progress_callback(p, t, d))
        )
        
        return trades, final_state
    
    def _default_strategy(
        self,
        current_data: Dict[str, Any],
        adapter: BacktraderAdapter
    ) -> List[Dict[str, Any]]:
        """
        默认策略(买入持有) / Default strategy (buy and hold)
        
        Args:
            current_data: 当前市场数据 / Current market data
            adapter: 回测适配器 / Backtest adapter
            
        Returns:
            List[Dict[str, Any]]: 订单列表 / Order list
        """
        orders = []
        
        # 简单的买入持有策略 / Simple buy and hold strategy
        for symbol, bar in current_data.get("bars", {}).items():
            position = adapter.get_position(symbol)
            
            # 如果没有持仓，买入 / If no position, buy
            if position["quantity"] == 0:
                cash = adapter.get_cash()
                price = bar.get("close", 0)
                
                if price > 0 and cash > 0:
                    # 使用10%资金买入 / Use 10% of cash to buy
                    quantity = int((cash * 0.1) / price)
                    if quantity > 0:
                        orders.append({
                            "symbol": symbol,
                            "side": "buy",
                            "quantity": quantity,
                            "price": price
                        })
        
        return orders
    
    def _generate_mock_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime
    ) -> List[Dict[str, Any]]:
        """
        生成模拟数据(用于测试) / Generate mock data (for testing)
        
        Args:
            symbol: 标的代码 / Symbol code
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            List[Dict[str, Any]]: OHLCV数据列表 / OHLCV data list
        """
        import random
        from datetime import timedelta
        
        data = []
        current_date = start_date
        price = 100.0
        
        while current_date <= end_date:
            # 跳过周末 / Skip weekends
            if current_date.weekday() < 5:
                # 随机价格变动 / Random price movement
                change = random.uniform(-0.03, 0.03)
                open_price = price
                close_price = price * (1 + change)
                high_price = max(open_price, close_price) * (1 + random.uniform(0, 0.01))
                low_price = min(open_price, close_price) * (1 - random.uniform(0, 0.01))
                volume = random.uniform(1000000, 5000000)
                
                data.append({
                    "timestamp": current_date,
                    "symbol": symbol,
                    "open": round(open_price, 2),
                    "high": round(high_price, 2),
                    "low": round(low_price, 2),
                    "close": round(close_price, 2),
                    "volume": round(volume, 0)
                })
                
                price = close_price
            
            current_date += timedelta(days=1)
        
        return data
    
    def _validate_config(self, config: BacktestConfig) -> None:
        """
        验证回测配置 / Validate backtest configuration
        
        Args:
            config: 回测配置 / Backtest configuration
            
        Raises:
            BacktestConfigError: 配置无效 / Invalid configuration
        """
        if not config.strategy_id:
            raise BacktestConfigError(
                "Strategy ID is required",
                field="strategy_id",
                expected="non-empty string"
            )
        
        if not config.symbols:
            raise BacktestConfigError(
                "At least one symbol is required",
                field="symbols",
                expected="non-empty list"
            )
        
        if config.start_date >= config.end_date:
            raise BacktestConfigError(
                "Start date must be before end date",
                field="start_date",
                value=str(config.start_date),
                expected=f"before {config.end_date}"
            )
        
        if config.initial_capital <= 0:
            raise BacktestConfigError(
                "Initial capital must be positive",
                field="initial_capital",
                value=str(config.initial_capital),
                expected="positive number"
            )
    
    async def get_backtest(self, backtest_id: UUID) -> Optional[BacktestResult]:
        """获取回测结果 / Get backtest result"""
        return await self._repository.get(backtest_id)
    
    async def list_backtests(
        self,
        strategy_id: Optional[str] = None,
        status: Optional[BacktestStatus] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[BacktestResult], int]:
        """列出回测记录 / List backtest records"""
        return await self._repository.list(
            strategy_id=strategy_id,
            status=status,
            start_date=start_date,
            end_date=end_date,
            page=page,
            page_size=page_size
        )
    
    async def reproduce_backtest(
        self,
        backtest_id: UUID
    ) -> BacktestResult:
        """
        复现回测 / Reproduce backtest
        
        使用存储的版本绑定重新执行回测
        Re-execute backtest using stored version binding
        
        Args:
            backtest_id: 原始回测ID / Original backtest ID
            
        Returns:
            BacktestResult: 复现的回测结果 / Reproduced backtest result
        """
        # 获取原始回测 / Get original backtest
        original = await self._repository.get(backtest_id)
        if not original:
            raise BacktestNotFoundError(
                f"Backtest {backtest_id} not found",
                backtest_id=str(backtest_id)
            )
        
        # 检出版本 / Checkout versions
        checkout_success = await self._version_service.checkout_versions(
            original.version_binding
        )
        
        if not checkout_success:
            raise BacktestReproductionError(
                "Failed to checkout versions for reproduction",
                backtest_id=str(backtest_id)
            )
        
        # 重新执行回测 / Re-execute backtest
        reproduced = await self.run_backtest(
            config=original.config,
            user_id=original.created_by
        )
        
        # 验证结果一致性 / Verify result consistency
        if original.metrics and reproduced.metrics:
            if abs(original.metrics.total_return - reproduced.metrics.total_return) > 0.0001:
                logger.warning(
                    f"Reproduction result differs: "
                    f"original={original.metrics.total_return:.4%}, "
                    f"reproduced={reproduced.metrics.total_return:.4%}"
                )
        
        return reproduced
    
    async def delete_backtest(
        self,
        backtest_id: UUID,
        hard_delete: bool = False
    ) -> bool:
        """删除回测 / Delete backtest"""
        if hard_delete:
            return await self._repository.hard_delete(backtest_id)
        return await self._repository.soft_delete(backtest_id)
    
    async def compare_backtests(
        self,
        backtest_ids: List[UUID]
    ) -> Dict[str, Any]:
        """
        比较多个回测 / Compare multiple backtests
        
        Args:
            backtest_ids: 回测ID列表 / List of backtest IDs
            
        Returns:
            Dict[str, Any]: 比较结果 / Comparison result
        """
        backtests = []
        for bid in backtest_ids:
            bt = await self._repository.get(bid)
            if bt:
                backtests.append(bt)
        
        if len(backtests) < 2:
            return {"error": "Need at least 2 backtests to compare"}
        
        comparison = {
            "backtests": [],
            "best_return": None,
            "best_sharpe": None,
            "lowest_drawdown": None
        }
        
        best_return_idx = 0
        best_sharpe_idx = 0
        lowest_dd_idx = 0
        
        for i, bt in enumerate(backtests):
            metrics = bt.metrics
            bt_info = {
                "backtest_id": str(bt.backtest_id),
                "strategy_id": bt.config.strategy_id,
                "total_return": metrics.total_return if metrics else None,
                "sharpe_ratio": metrics.sharpe_ratio if metrics else None,
                "max_drawdown": metrics.max_drawdown if metrics else None,
                "win_rate": metrics.win_rate if metrics else None
            }
            comparison["backtests"].append(bt_info)
            
            if metrics:
                if metrics.total_return > (backtests[best_return_idx].metrics.total_return if backtests[best_return_idx].metrics else float('-inf')):
                    best_return_idx = i
                if metrics.sharpe_ratio > (backtests[best_sharpe_idx].metrics.sharpe_ratio if backtests[best_sharpe_idx].metrics else float('-inf')):
                    best_sharpe_idx = i
                if metrics.max_drawdown < (backtests[lowest_dd_idx].metrics.max_drawdown if backtests[lowest_dd_idx].metrics else float('inf')):
                    lowest_dd_idx = i
        
        comparison["best_return"] = str(backtests[best_return_idx].backtest_id)
        comparison["best_sharpe"] = str(backtests[best_sharpe_idx].backtest_id)
        comparison["lowest_drawdown"] = str(backtests[lowest_dd_idx].backtest_id)
        
        return comparison
