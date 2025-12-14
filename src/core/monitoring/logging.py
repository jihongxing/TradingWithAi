"""
结构化日志模块 / Structured Logging Module

提供JSON格式的结构化日志功能
Provides JSON-formatted structured logging functionality

主要组件 / Main Components:
- StructuredLogger: 结构化日志器 / Structured logger
- configure_logging: 日志配置函数 / Logging configuration function
"""

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from src.core.monitoring.interfaces import LoggerInterface

# 尝试导入structlog / Try to import structlog
try:
    import structlog
    from structlog.processors import JSONRenderer, TimeStamper, add_log_level
    STRUCTLOG_AVAILABLE = True
except ImportError:
    STRUCTLOG_AVAILABLE = False


class JSONFormatter(logging.Formatter):
    """
    JSON日志格式化器 / JSON Log Formatter
    
    将日志记录格式化为JSON格式
    Formats log records as JSON
    
    使用示例 / Usage Example:
        handler = logging.StreamHandler()
        handler.setFormatter(JSONFormatter())
        logger.addHandler(handler)
    """
    
    def format(self, record: logging.LogRecord) -> str:
        """
        格式化日志记录 / Format log record
        
        Args:
            record: 日志记录 / Log record
        
        Returns:
            str: JSON格式的日志字符串 / JSON formatted log string
        """
        log_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # 添加额外字段 / Add extra fields
        if hasattr(record, "extra_fields"):
            log_data.update(record.extra_fields)
        
        # 添加异常信息 / Add exception info
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        return json.dumps(log_data, ensure_ascii=False, default=str)


class StructuredLogger(LoggerInterface):
    """
    结构化日志器 / Structured Logger
    
    提供带上下文绑定的结构化日志功能
    Provides structured logging with context binding
    
    特性 / Features:
    - JSON格式输出 / JSON format output
    - 上下文绑定 / Context binding
    - 支持trace_id, request_id, user_id / Supports trace_id, request_id, user_id
    
    使用示例 / Usage Example:
        logger = StructuredLogger("my_service")
        logger = logger.bind(request_id="abc123", user_id="user1")
        logger.info("Processing request", action="process")
    """
    
    def __init__(
        self,
        name: str = "quant_platform",
        level: int = logging.INFO,
        context: Optional[Dict[str, Any]] = None
    ):
        """
        初始化结构化日志器 / Initialize structured logger
        
        Args:
            name: 日志器名称 / Logger name
            level: 日志级别 / Log level
            context: 初始上下文 / Initial context
        """
        self._name = name
        self._level = level
        self._context = context or {}
        
        if STRUCTLOG_AVAILABLE:
            self._logger = structlog.get_logger(name)
            if context:
                self._logger = self._logger.bind(**context)
        else:
            self._logger = logging.getLogger(name)
            self._logger.setLevel(level)
            
            # 如果没有处理器，添加默认处理器 / Add default handler if none exists
            if not self._logger.handlers:
                handler = logging.StreamHandler(sys.stdout)
                handler.setFormatter(JSONFormatter())
                self._logger.addHandler(handler)
    
    def _log(self, level: str, message: str, **kwargs: Any) -> None:
        """
        内部日志方法 / Internal log method
        
        Args:
            level: 日志级别 / Log level
            message: 日志消息 / Log message
            **kwargs: 额外字段 / Additional fields
        """
        # 合并上下文和额外字段 / Merge context and extra fields
        all_fields = {**self._context, **kwargs}
        
        if STRUCTLOG_AVAILABLE:
            log_method = getattr(self._logger, level)
            log_method(message, **all_fields)
        else:
            # 使用标准logging / Use standard logging
            log_level = getattr(logging, level.upper())
            
            # 创建带额外字段的记录 / Create record with extra fields
            extra = {"extra_fields": all_fields}
            self._logger.log(log_level, message, extra=extra)
    
    def debug(self, message: str, **kwargs: Any) -> None:
        """
        记录调试日志 / Log debug message
        
        Args:
            message: 日志消息 / Log message
            **kwargs: 额外字段 / Additional fields
        """
        self._log("debug", message, **kwargs)
    
    def info(self, message: str, **kwargs: Any) -> None:
        """
        记录信息日志 / Log info message
        
        Args:
            message: 日志消息 / Log message
            **kwargs: 额外字段 / Additional fields
        """
        self._log("info", message, **kwargs)
    
    def warning(self, message: str, **kwargs: Any) -> None:
        """
        记录警告日志 / Log warning message
        
        Args:
            message: 日志消息 / Log message
            **kwargs: 额外字段 / Additional fields
        """
        self._log("warning", message, **kwargs)
    
    def error(self, message: str, **kwargs: Any) -> None:
        """
        记录错误日志 / Log error message
        
        Args:
            message: 日志消息 / Log message
            **kwargs: 额外字段 / Additional fields
        """
        self._log("error", message, **kwargs)
    
    def exception(self, message: str, **kwargs: Any) -> None:
        """
        记录异常日志 / Log exception message
        
        Args:
            message: 日志消息 / Log message
            **kwargs: 额外字段 / Additional fields
        """
        if STRUCTLOG_AVAILABLE:
            self._logger.exception(message, **{**self._context, **kwargs})
        else:
            self._logger.exception(message, extra={"extra_fields": {**self._context, **kwargs}})
    
    def bind(self, **kwargs: Any) -> "StructuredLogger":
        """
        绑定上下文字段 / Bind context fields
        
        创建一个新的日志器实例，包含绑定的上下文
        Creates a new logger instance with bound context
        
        Args:
            **kwargs: 上下文字段 / Context fields
        
        Returns:
            StructuredLogger: 绑定后的日志器 / Logger with bound context
        """
        new_context = {**self._context, **kwargs}
        return StructuredLogger(
            name=self._name,
            level=self._level,
            context=new_context
        )
    
    def unbind(self, *keys: str) -> "StructuredLogger":
        """
        解绑上下文字段 / Unbind context fields
        
        Args:
            *keys: 要解绑的键 / Keys to unbind
        
        Returns:
            StructuredLogger: 解绑后的日志器 / Logger with unbound context
        """
        new_context = {k: v for k, v in self._context.items() if k not in keys}
        return StructuredLogger(
            name=self._name,
            level=self._level,
            context=new_context
        )
    
    @property
    def context(self) -> Dict[str, Any]:
        """
        获取当前上下文 / Get current context
        
        Returns:
            Dict[str, Any]: 当前上下文 / Current context
        """
        return self._context.copy()


def configure_logging(
    level: int = logging.INFO,
    json_format: bool = True,
    service_name: str = "quant_platform"
) -> None:
    """
    配置全局日志 / Configure global logging
    
    Args:
        level: 日志级别 / Log level
        json_format: 是否使用JSON格式 / Whether to use JSON format
        service_name: 服务名称 / Service name
    """
    if STRUCTLOG_AVAILABLE:
        processors = [
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
        ]
        
        if json_format:
            processors.append(structlog.processors.JSONRenderer())
        else:
            processors.append(structlog.dev.ConsoleRenderer())
        
        structlog.configure(
            processors=processors,
            wrapper_class=structlog.make_filtering_bound_logger(level),
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )
    else:
        # 配置标准logging / Configure standard logging
        root_logger = logging.getLogger()
        root_logger.setLevel(level)
        
        # 清除现有处理器 / Clear existing handlers
        root_logger.handlers.clear()
        
        # 添加处理器 / Add handler
        handler = logging.StreamHandler(sys.stdout)
        if json_format:
            handler.setFormatter(JSONFormatter())
        else:
            handler.setFormatter(logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            ))
        root_logger.addHandler(handler)


# 全局日志器实例 / Global logger instance
_default_logger: Optional[StructuredLogger] = None


def get_logger(name: Optional[str] = None) -> StructuredLogger:
    """
    获取日志器实例 / Get logger instance
    
    Args:
        name: 日志器名称 / Logger name
    
    Returns:
        StructuredLogger: 日志器实例 / Logger instance
    """
    global _default_logger
    
    if name:
        return StructuredLogger(name=name)
    
    if _default_logger is None:
        _default_logger = StructuredLogger()
    
    return _default_logger
