"""
回测服务数据访问层 / Backtest Service Repository Layer

提供回测数据的持久化操作
Provides persistence operations for backtest data
"""
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from uuid import UUID, uuid4
import logging

from .models import (
    BacktestStatus,
    BacktestConfig,
    BacktestResult,
    BacktestMetrics,
    TradeRecord,
    EquityPoint,
    VersionBinding,
    BacktestProgress,
)
from .exceptions import BacktestNotFoundError

logger = logging.getLogger(__name__)


class BacktestRepository:
    """
    回测仓库 / Backtest Repository
    
    管理回测的CRUD操作
    Manages CRUD operations for backtests
    
    Note: 当前使用内存存储，后续将迁移到PostgreSQL
    Currently uses in-memory storage, will migrate to PostgreSQL later
    """
    
    def __init__(self):
        """初始化仓库 / Initialize repository"""
        self._backtests: Dict[UUID, BacktestResult] = {}
        self._progress: Dict[UUID, BacktestProgress] = {}
    
    async def create(
        self,
        config: BacktestConfig,
        version_binding: VersionBinding,
        user_id: Optional[UUID] = None
    ) -> BacktestResult:
        """
        创建回测记录 / Create backtest record
        
        Args:
            config: 回测配置 / Backtest configuration
            version_binding: 版本绑定 / Version binding
            user_id: 用户ID / User ID
            
        Returns:
            BacktestResult: 创建的回测记录 / Created backtest record
        """
        backtest = BacktestResult(
            backtest_id=uuid4(),
            config=config,
            version_binding=version_binding,
            status=BacktestStatus.PENDING,
            created_at=datetime.utcnow(),
            created_by=user_id
        )
        
        self._backtests[backtest.backtest_id] = backtest
        
        # 初始化进度 / Initialize progress
        self._progress[backtest.backtest_id] = BacktestProgress(
            backtest_id=backtest.backtest_id,
            status=BacktestStatus.PENDING,
            progress_pct=0.0
        )
        
        logger.info(f"Created backtest: {backtest.backtest_id}")
        return backtest
    
    async def get(self, backtest_id: UUID) -> Optional[BacktestResult]:
        """
        获取回测记录 / Get backtest record
        
        Args:
            backtest_id: 回测ID / Backtest ID
            
        Returns:
            Optional[BacktestResult]: 回测记录 / Backtest record
        """
        backtest = self._backtests.get(backtest_id)
        # 过滤软删除的记录 / Filter soft-deleted records
        if backtest and backtest.deleted_at is None:
            return backtest
        return None
    
    async def update(
        self,
        backtest_id: UUID,
        status: Optional[BacktestStatus] = None,
        metrics: Optional[BacktestMetrics] = None,
        trades: Optional[List[TradeRecord]] = None,
        equity_curve: Optional[List[EquityPoint]] = None,
        completed_at: Optional[datetime] = None,
        execution_time_ms: Optional[float] = None,
        error_message: Optional[str] = None
    ) -> Optional[BacktestResult]:
        """
        更新回测记录 / Update backtest record
        
        Args:
            backtest_id: 回测ID / Backtest ID
            status: 状态 / Status
            metrics: 指标 / Metrics
            trades: 交易记录 / Trade records
            equity_curve: 权益曲线 / Equity curve
            completed_at: 完成时间 / Completed at
            execution_time_ms: 执行时间 / Execution time
            error_message: 错误信息 / Error message
            
        Returns:
            Optional[BacktestResult]: 更新后的记录 / Updated record
        """
        backtest = self._backtests.get(backtest_id)
        if not backtest:
            return None
        
        if status is not None:
            backtest.status = status
        if metrics is not None:
            backtest.metrics = metrics
        if trades is not None:
            backtest.trades = trades
        if equity_curve is not None:
            backtest.equity_curve = equity_curve
        if completed_at is not None:
            backtest.completed_at = completed_at
        if execution_time_ms is not None:
            backtest.execution_time_ms = execution_time_ms
        if error_message is not None:
            backtest.error_message = error_message
        
        logger.debug(f"Updated backtest: {backtest_id}")
        return backtest
    
    async def list(
        self,
        strategy_id: Optional[str] = None,
        status: Optional[BacktestStatus] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        user_id: Optional[UUID] = None,
        page: int = 1,
        page_size: int = 20,
        include_deleted: bool = False
    ) -> Tuple[List[BacktestResult], int]:
        """
        列出回测记录 / List backtest records
        
        Args:
            strategy_id: 策略ID过滤 / Strategy ID filter
            status: 状态过滤 / Status filter
            start_date: 开始日期过滤 / Start date filter
            end_date: 结束日期过滤 / End date filter
            user_id: 用户ID过滤 / User ID filter
            page: 页码 / Page number
            page_size: 每页数量 / Page size
            include_deleted: 是否包含已删除 / Include deleted
            
        Returns:
            Tuple[List[BacktestResult], int]: (回测列表, 总数) / (List, total)
        """
        results = list(self._backtests.values())
        
        # 过滤软删除 / Filter soft-deleted
        if not include_deleted:
            results = [r for r in results if r.deleted_at is None]
        
        # 应用过滤条件 / Apply filters
        if strategy_id:
            results = [r for r in results if r.config.strategy_id == strategy_id]
        if status:
            results = [r for r in results if r.status == status]
        if start_date:
            results = [r for r in results if r.created_at >= start_date]
        if end_date:
            results = [r for r in results if r.created_at <= end_date]
        if user_id:
            results = [r for r in results if r.created_by == user_id]
        
        # 按创建时间降序排序 / Sort by created_at descending
        results.sort(key=lambda r: r.created_at, reverse=True)
        
        total = len(results)
        
        # 分页 / Pagination
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        results = results[start_idx:end_idx]
        
        return results, total
    
    async def soft_delete(self, backtest_id: UUID) -> bool:
        """
        软删除回测 / Soft delete backtest
        
        Args:
            backtest_id: 回测ID / Backtest ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        backtest = self._backtests.get(backtest_id)
        if not backtest:
            return False
        
        backtest.deleted_at = datetime.utcnow()
        logger.info(f"Soft deleted backtest: {backtest_id}")
        return True
    
    async def hard_delete(self, backtest_id: UUID) -> bool:
        """
        硬删除回测 / Hard delete backtest
        
        Args:
            backtest_id: 回测ID / Backtest ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        if backtest_id not in self._backtests:
            return False
        
        del self._backtests[backtest_id]
        if backtest_id in self._progress:
            del self._progress[backtest_id]
        
        logger.info(f"Hard deleted backtest: {backtest_id}")
        return True
    
    async def get_progress(self, backtest_id: UUID) -> Optional[BacktestProgress]:
        """
        获取回测进度 / Get backtest progress
        
        Args:
            backtest_id: 回测ID / Backtest ID
            
        Returns:
            Optional[BacktestProgress]: 进度信息 / Progress information
        """
        return self._progress.get(backtest_id)
    
    async def update_progress(
        self,
        backtest_id: UUID,
        status: Optional[BacktestStatus] = None,
        progress_pct: Optional[float] = None,
        current_date: Optional[datetime] = None,
        elapsed_time_ms: Optional[float] = None,
        processed_bars: Optional[int] = None,
        total_bars: Optional[int] = None,
        message: Optional[str] = None
    ) -> Optional[BacktestProgress]:
        """
        更新回测进度 / Update backtest progress
        
        Args:
            backtest_id: 回测ID / Backtest ID
            status: 状态 / Status
            progress_pct: 进度百分比 / Progress percentage
            current_date: 当前处理日期 / Current date
            elapsed_time_ms: 已用时间 / Elapsed time
            processed_bars: 已处理K线数 / Processed bars
            total_bars: 总K线数 / Total bars
            message: 进度消息 / Progress message
            
        Returns:
            Optional[BacktestProgress]: 更新后的进度 / Updated progress
        """
        progress = self._progress.get(backtest_id)
        if not progress:
            return None
        
        if status is not None:
            progress.status = status
        if progress_pct is not None:
            progress.progress_pct = progress_pct
        if current_date is not None:
            progress.current_date = current_date
        if elapsed_time_ms is not None:
            progress.elapsed_time_ms = elapsed_time_ms
            # 估算剩余时间 / Estimate remaining time
            if progress.progress_pct > 0:
                progress.estimated_remaining_ms = (
                    elapsed_time_ms * (100 - progress.progress_pct) / progress.progress_pct
                )
        if processed_bars is not None:
            progress.processed_bars = processed_bars
        if total_bars is not None:
            progress.total_bars = total_bars
        if message is not None:
            progress.message = message
        
        return progress
    
    async def query_by_metrics(
        self,
        min_sharpe: Optional[float] = None,
        max_drawdown: Optional[float] = None,
        min_return: Optional[float] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[BacktestResult], int]:
        """
        按指标查询回测 / Query backtests by metrics
        
        Args:
            min_sharpe: 最小夏普比率 / Minimum Sharpe ratio
            max_drawdown: 最大回撤上限 / Maximum drawdown limit
            min_return: 最小收益率 / Minimum return
            page: 页码 / Page number
            page_size: 每页数量 / Page size
            
        Returns:
            Tuple[List[BacktestResult], int]: (回测列表, 总数) / (List, total)
        """
        results = [
            r for r in self._backtests.values()
            if r.deleted_at is None and r.metrics is not None
        ]
        
        if min_sharpe is not None:
            results = [r for r in results if r.metrics.sharpe_ratio >= min_sharpe]
        if max_drawdown is not None:
            results = [r for r in results if r.metrics.max_drawdown <= max_drawdown]
        if min_return is not None:
            results = [r for r in results if r.metrics.total_return >= min_return]
        
        # 按夏普比率降序排序 / Sort by Sharpe ratio descending
        results.sort(key=lambda r: r.metrics.sharpe_ratio if r.metrics else 0, reverse=True)
        
        total = len(results)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        
        return results[start_idx:end_idx], total
