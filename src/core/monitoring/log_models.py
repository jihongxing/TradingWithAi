"""
日志模型 / Log Models

定义不同类型日志事件的数据模型
Defines data models for different types of log events

模型列表 / Model List:
- BaseLogEntry: 基础日志条目 / Base log entry
- RequestLogEntry: 请求日志条目 / Request log entry
- ErrorLogEntry: 错误日志条目 / Error log entry
- BusinessEventLog: 业务事件日志 / Business event log
"""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class LogLevel(str, Enum):
    """
    日志级别枚举 / Log Level Enum
    """
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class BaseLogEntry(BaseModel):
    """
    基础日志条目 / Base Log Entry
    
    所有日志条目的基类
    Base class for all log entries
    
    必需字段 / Required Fields:
    - timestamp: 时间戳 / Timestamp
    - level: 日志级别 / Log level
    - message: 日志消息 / Log message
    - service: 服务名称 / Service name
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "timestamp": "2023-10-27T10:30:00Z",
                "level": "INFO",
                "message": "Operation completed",
                "service": "quant_platform",
                "trace_id": "abc123",
                "extra": {}
            }
        }
    )
    
    # 时间戳 / Timestamp
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="日志时间戳(UTC) / Log timestamp (UTC)"
    )
    
    # 日志级别 / Log level
    level: LogLevel = Field(
        default=LogLevel.INFO,
        description="日志级别 / Log level"
    )
    
    # 日志消息 / Log message
    message: str = Field(
        ...,
        description="日志消息 / Log message"
    )
    
    # 服务名称 / Service name
    service: str = Field(
        default="quant_platform",
        description="服务名称 / Service name"
    )
    
    # 追踪ID / Trace ID
    trace_id: Optional[str] = Field(
        default=None,
        description="分布式追踪ID / Distributed trace ID"
    )
    
    # 额外字段 / Extra fields
    extra: Dict[str, Any] = Field(
        default_factory=dict,
        description="额外字段 / Extra fields"
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        
        Returns:
            Dict[str, Any]: 日志字典 / Log dictionary
        """
        return {
            "timestamp": self.timestamp.isoformat(),
            "level": self.level.value,
            "message": self.message,
            "service": self.service,
            "trace_id": self.trace_id,
            **self.extra
        }


class RequestLogEntry(BaseLogEntry):
    """
    请求日志条目 / Request Log Entry
    
    记录HTTP请求的日志
    Logs for HTTP requests
    
    必需字段 / Required Fields:
    - request_id: 请求ID / Request ID
    - method: HTTP方法 / HTTP method
    - path: 请求路径 / Request path
    - status_code: 响应状态码 / Response status code
    - duration_ms: 请求时长 / Request duration
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "timestamp": "2023-10-27T10:30:00Z",
                "level": "INFO",
                "message": "HTTP Request",
                "service": "quant_platform",
                "trace_id": "abc123",
                "request_id": "req-456",
                "user_id": "user-789",
                "method": "GET",
                "path": "/api/v1/data/symbols",
                "status_code": 200,
                "duration_ms": 45.5,
                "client_ip": "192.168.1.1",
                "user_agent": "Mozilla/5.0"
            }
        }
    )
    
    # 请求ID / Request ID
    request_id: str = Field(
        ...,
        description="请求ID / Request ID"
    )
    
    # 用户ID / User ID
    user_id: Optional[str] = Field(
        default=None,
        description="用户ID / User ID"
    )
    
    # HTTP方法 / HTTP method
    method: str = Field(
        ...,
        description="HTTP方法 / HTTP method"
    )
    
    # 请求路径 / Request path
    path: str = Field(
        ...,
        description="请求路径 / Request path"
    )
    
    # 响应状态码 / Response status code
    status_code: int = Field(
        ...,
        ge=100,
        le=599,
        description="HTTP响应状态码 / HTTP response status code"
    )
    
    # 请求时长 / Request duration
    duration_ms: float = Field(
        ...,
        ge=0,
        description="请求处理时长(毫秒) / Request processing duration (ms)"
    )
    
    # 客户端IP / Client IP
    client_ip: Optional[str] = Field(
        default=None,
        description="客户端IP地址 / Client IP address"
    )
    
    # 用户代理 / User agent
    user_agent: Optional[str] = Field(
        default=None,
        description="用户代理字符串 / User agent string"
    )
    
    # 请求体大小 / Request body size
    request_size: Optional[int] = Field(
        default=None,
        ge=0,
        description="请求体大小(字节) / Request body size (bytes)"
    )
    
    # 响应体大小 / Response body size
    response_size: Optional[int] = Field(
        default=None,
        ge=0,
        description="响应体大小(字节) / Response body size (bytes)"
    )


class ErrorLogEntry(BaseLogEntry):
    """
    错误日志条目 / Error Log Entry
    
    记录错误和异常的日志
    Logs for errors and exceptions
    
    必需字段 / Required Fields:
    - error_code: 错误代码 / Error code
    - error_type: 错误类型 / Error type
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "timestamp": "2023-10-27T10:30:00Z",
                "level": "ERROR",
                "message": "Database connection failed",
                "service": "quant_platform",
                "trace_id": "abc123",
                "error_code": "DB_CONNECTION_ERROR",
                "error_type": "ConnectionError",
                "stack_trace": "Traceback...",
                "context": {"host": "localhost", "port": 5432}
            }
        }
    )
    
    # 错误代码 / Error code
    error_code: str = Field(
        ...,
        description="错误代码 / Error code"
    )
    
    # 错误类型 / Error type
    error_type: str = Field(
        ...,
        description="错误类型(异常类名) / Error type (exception class name)"
    )
    
    # 堆栈跟踪 / Stack trace
    stack_trace: Optional[str] = Field(
        default=None,
        description="堆栈跟踪 / Stack trace"
    )
    
    # 错误上下文 / Error context
    context: Dict[str, Any] = Field(
        default_factory=dict,
        description="错误上下文信息 / Error context information"
    )
    
    # 请求ID / Request ID
    request_id: Optional[str] = Field(
        default=None,
        description="关联的请求ID / Associated request ID"
    )
    
    # 用户ID / User ID
    user_id: Optional[str] = Field(
        default=None,
        description="关联的用户ID / Associated user ID"
    )
    
    # 是否已处理 / Whether handled
    handled: bool = Field(
        default=False,
        description="错误是否已被处理 / Whether error has been handled"
    )


class BusinessEventType(str, Enum):
    """
    业务事件类型枚举 / Business Event Type Enum
    """
    # 数据事件 / Data events
    DATA_SYNC_STARTED = "data_sync_started"
    DATA_SYNC_COMPLETED = "data_sync_completed"
    DATA_SYNC_FAILED = "data_sync_failed"
    
    # 模型事件 / Model events
    MODEL_TRAINED = "model_trained"
    MODEL_DEPLOYED = "model_deployed"
    MODEL_INFERENCE = "model_inference"
    
    # 回测事件 / Backtest events
    BACKTEST_STARTED = "backtest_started"
    BACKTEST_COMPLETED = "backtest_completed"
    BACKTEST_FAILED = "backtest_failed"
    
    # 交易事件 / Trading events
    ORDER_SUBMITTED = "order_submitted"
    ORDER_FILLED = "order_filled"
    ORDER_CANCELLED = "order_cancelled"
    
    # 用户事件 / User events
    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    USER_ACTION = "user_action"


class BusinessEventLog(BaseLogEntry):
    """
    业务事件日志 / Business Event Log
    
    记录业务相关事件的日志
    Logs for business-related events
    
    必需字段 / Required Fields:
    - event_type: 事件类型 / Event type
    - entity_type: 实体类型 / Entity type
    - entity_id: 实体ID / Entity ID
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "timestamp": "2023-10-27T10:30:00Z",
                "level": "INFO",
                "message": "Backtest completed successfully",
                "service": "quant_platform",
                "trace_id": "abc123",
                "event_type": "backtest_completed",
                "entity_type": "backtest",
                "entity_id": "bt-123",
                "user_id": "user-456",
                "metadata": {
                    "strategy_id": "strat-789",
                    "duration_seconds": 120.5,
                    "total_trades": 50
                }
            }
        }
    )
    
    # 事件类型 / Event type
    event_type: BusinessEventType = Field(
        ...,
        description="业务事件类型 / Business event type"
    )
    
    # 实体类型 / Entity type
    entity_type: str = Field(
        ...,
        description="实体类型(strategy/backtest/order等) / Entity type"
    )
    
    # 实体ID / Entity ID
    entity_id: str = Field(
        ...,
        description="实体ID / Entity ID"
    )
    
    # 用户ID / User ID
    user_id: Optional[str] = Field(
        default=None,
        description="触发事件的用户ID / User ID who triggered the event"
    )
    
    # 事件元数据 / Event metadata
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="事件元数据 / Event metadata"
    )
    
    # 前置状态 / Previous state
    previous_state: Optional[str] = Field(
        default=None,
        description="实体前置状态 / Entity previous state"
    )
    
    # 当前状态 / Current state
    current_state: Optional[str] = Field(
        default=None,
        description="实体当前状态 / Entity current state"
    )


class AuditLogEntry(BaseLogEntry):
    """
    审计日志条目 / Audit Log Entry
    
    记录需要审计的操作
    Logs for operations that need auditing
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "timestamp": "2023-10-27T10:30:00Z",
                "level": "INFO",
                "message": "User updated strategy",
                "service": "quant_platform",
                "action": "update",
                "resource_type": "strategy",
                "resource_id": "strat-123",
                "user_id": "user-456",
                "changes": {"name": {"old": "Old Name", "new": "New Name"}}
            }
        }
    )
    
    # 操作类型 / Action type
    action: str = Field(
        ...,
        description="操作类型(create/read/update/delete) / Action type"
    )
    
    # 资源类型 / Resource type
    resource_type: str = Field(
        ...,
        description="资源类型 / Resource type"
    )
    
    # 资源ID / Resource ID
    resource_id: str = Field(
        ...,
        description="资源ID / Resource ID"
    )
    
    # 用户ID / User ID
    user_id: str = Field(
        ...,
        description="执行操作的用户ID / User ID who performed the action"
    )
    
    # 变更内容 / Changes
    changes: Optional[Dict[str, Any]] = Field(
        default=None,
        description="变更内容 / Changes made"
    )
    
    # 客户端IP / Client IP
    client_ip: Optional[str] = Field(
        default=None,
        description="客户端IP地址 / Client IP address"
    )
    
    # 操作结果 / Operation result
    success: bool = Field(
        default=True,
        description="操作是否成功 / Whether operation succeeded"
    )
