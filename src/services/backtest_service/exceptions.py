"""
回测服务异常 / Backtest Service Exceptions

提供回测相关的异常类
Provides exception classes for backtest operations
"""
from typing import Optional, Dict, Any, List
from src.core.exceptions import QuantPlatformError


class BacktestServiceError(QuantPlatformError):
    """
    回测服务基础异常 / Backtest Service Base Exception
    
    所有回测服务异常的基类
    Base class for all backtest service exceptions
    """
    
    def __init__(
        self,
        message: str,
        backtest_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        初始化异常 / Initialize exception
        
        Args:
            message: 错误消息 / Error message
            backtest_id: 回测ID / Backtest ID
            details: 错误详情 / Error details
        """
        self.backtest_id = backtest_id
        error_details = details or {}
        if backtest_id:
            error_details["backtest_id"] = backtest_id
        super().__init__(message, "BACKTEST_SERVICE_ERROR", error_details)


class BacktestNotFoundError(BacktestServiceError):
    """
    回测未找到异常 / Backtest Not Found Exception
    
    当请求的回测不存在时抛出
    Raised when requested backtest does not exist
    """
    
    def __init__(
        self,
        message: str,
        backtest_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, backtest_id, details)
        self.error_code = "BACKTEST_NOT_FOUND"


class BacktestConfigError(BacktestServiceError):
    """
    回测配置异常 / Backtest Configuration Exception
    
    当回测配置无效时抛出
    Raised when backtest configuration is invalid
    """
    
    def __init__(
        self,
        message: str,
        backtest_id: Optional[str] = None,
        field: Optional[str] = None,
        value: Any = None,
        expected: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.field = field
        self.value = value
        self.expected = expected
        error_details = details or {}
        if field:
            error_details["field"] = field
        if value is not None:
            error_details["value"] = str(value)
        if expected:
            error_details["expected"] = expected
        super().__init__(message, backtest_id, error_details)
        self.error_code = "BACKTEST_CONFIG_ERROR"


class BacktestExecutionError(BacktestServiceError):
    """
    回测执行异常 / Backtest Execution Exception
    
    当回测执行过程中发生错误时抛出
    Raised when an error occurs during backtest execution
    """
    
    def __init__(
        self,
        message: str,
        backtest_id: Optional[str] = None,
        current_date: Optional[str] = None,
        symbol: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.current_date = current_date
        self.symbol = symbol
        error_details = details or {}
        if current_date:
            error_details["current_date"] = current_date
        if symbol:
            error_details["symbol"] = symbol
        super().__init__(message, backtest_id, error_details)
        self.error_code = "BACKTEST_EXECUTION_ERROR"


class BacktestTimeoutError(BacktestServiceError):
    """
    回测超时异常 / Backtest Timeout Exception
    
    当回测执行超时时抛出
    Raised when backtest execution times out
    """
    
    def __init__(
        self,
        message: str,
        backtest_id: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        elapsed_seconds: Optional[float] = None,
        progress_pct: Optional[float] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.timeout_seconds = timeout_seconds
        self.elapsed_seconds = elapsed_seconds
        self.progress_pct = progress_pct
        error_details = details or {}
        if timeout_seconds is not None:
            error_details["timeout_seconds"] = timeout_seconds
        if elapsed_seconds is not None:
            error_details["elapsed_seconds"] = elapsed_seconds
        if progress_pct is not None:
            error_details["progress_pct"] = progress_pct
        super().__init__(message, backtest_id, error_details)
        self.error_code = "BACKTEST_TIMEOUT"


class BacktestReproductionError(BacktestServiceError):
    """
    回测复现异常 / Backtest Reproduction Exception
    
    当回测复现失败时抛出
    Raised when backtest reproduction fails
    """
    
    def __init__(
        self,
        message: str,
        backtest_id: Optional[str] = None,
        original_result: Optional[Dict[str, Any]] = None,
        reproduced_result: Optional[Dict[str, Any]] = None,
        differences: Optional[List[str]] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.original_result = original_result
        self.reproduced_result = reproduced_result
        self.differences = differences or []
        error_details = details or {}
        if differences:
            error_details["differences"] = differences
        super().__init__(message, backtest_id, error_details)
        self.error_code = "BACKTEST_REPRODUCTION_ERROR"


class CostModelError(BacktestServiceError):
    """
    成本模型异常 / Cost Model Exception
    
    当成本计算失败时抛出
    Raised when cost calculation fails
    """
    
    def __init__(
        self,
        message: str,
        backtest_id: Optional[str] = None,
        cost_type: Optional[str] = None,
        trade_value: Optional[float] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.cost_type = cost_type
        self.trade_value = trade_value
        error_details = details or {}
        if cost_type:
            error_details["cost_type"] = cost_type
        if trade_value is not None:
            error_details["trade_value"] = trade_value
        super().__init__(message, backtest_id, error_details)
        self.error_code = "COST_MODEL_ERROR"


class VersionBindingError(BacktestServiceError):
    """
    版本绑定异常 / Version Binding Exception
    
    当版本绑定操作失败时抛出
    Raised when version binding operation fails
    """
    
    def __init__(
        self,
        message: str,
        backtest_id: Optional[str] = None,
        version_type: Optional[str] = None,
        version_value: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.version_type = version_type
        self.version_value = version_value
        error_details = details or {}
        if version_type:
            error_details["version_type"] = version_type
        if version_value:
            error_details["version_value"] = version_value
        super().__init__(message, backtest_id, error_details)
        self.error_code = "VERSION_BINDING_ERROR"


class TaskQueueError(BacktestServiceError):
    """
    任务队列异常 / Task Queue Exception
    
    当任务队列操作失败时抛出
    Raised when task queue operation fails
    """
    
    def __init__(
        self,
        message: str,
        backtest_id: Optional[str] = None,
        queue_depth: Optional[int] = None,
        max_depth: Optional[int] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.queue_depth = queue_depth
        self.max_depth = max_depth
        error_details = details or {}
        if queue_depth is not None:
            error_details["queue_depth"] = queue_depth
        if max_depth is not None:
            error_details["max_depth"] = max_depth
        super().__init__(message, backtest_id, error_details)
        self.error_code = "TASK_QUEUE_ERROR"
