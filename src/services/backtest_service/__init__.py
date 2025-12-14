"""
回测服务模块 / Backtest Service Module

提供回测引擎的核心功能
Provides core functionality for backtest engine
"""
from .models import (
    MarketType,
    BacktestStatus,
    CommissionConfig,
    SlippageConfig,
    CostTemplate,
    BacktestConfig,
    VersionBinding,
    TradeRecord,
    BacktestMetrics,
    BacktestResult,
    BacktestProgress,
    EquityPoint,
)
from .exceptions import (
    BacktestServiceError,
    BacktestNotFoundError,
    BacktestConfigError,
    BacktestExecutionError,
    BacktestTimeoutError,
    BacktestReproductionError,
    CostModelError,
    VersionBindingError,
    TaskQueueError,
)
from .interfaces import (
    IBacktestService,
    ICostModelService,
    IReportService,
    IVersionService,
    ITaskManager,
)
from .cost_model import CostModelService
from .report_service import ReportService
from .version_service import VersionService
from .repository import BacktestRepository
from .service import BacktestService, TaskManager

__all__ = [
    # Models
    "MarketType",
    "BacktestStatus",
    "CommissionConfig",
    "SlippageConfig",
    "CostTemplate",
    "BacktestConfig",
    "VersionBinding",
    "TradeRecord",
    "BacktestMetrics",
    "BacktestResult",
    "BacktestProgress",
    "EquityPoint",
    # Exceptions
    "BacktestServiceError",
    "BacktestNotFoundError",
    "BacktestConfigError",
    "BacktestExecutionError",
    "BacktestTimeoutError",
    "BacktestReproductionError",
    "CostModelError",
    "VersionBindingError",
    "TaskQueueError",
    # Interfaces
    "IBacktestService",
    "ICostModelService",
    "IReportService",
    "IVersionService",
    "ITaskManager",
    # Services
    "CostModelService",
    "ReportService",
    "VersionService",
    "BacktestRepository",
    "BacktestService",
    "TaskManager",
]
