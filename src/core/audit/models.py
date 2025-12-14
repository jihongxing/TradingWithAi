"""
审计事件模型定义 / Audit Event Models

定义审计日志的数据模型
Defines data models for audit logs
"""
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_serializer

from .constants import AuditEventType, OperationType, DEFAULT_SERVICE_NAME


def _utc_now() -> datetime:
    """
    获取当前UTC时间 / Get current UTC time
    
    Returns:
        datetime: 当前UTC时间 / Current UTC time
    """
    return datetime.now(timezone.utc)


class AuditEvent(BaseModel):
    """
    审计事件基类 / Base audit event
    
    所有审计事件的基类，包含通用字段
    Base class for all audit events with common fields
    
    Attributes:
        id: 事件唯一标识 / Event unique identifier
        event_type: 事件类型 / Event type
        timestamp: 事件时间戳 / Event timestamp
        trace_id: 链路追踪ID / Trace ID
        request_id: 请求ID / Request ID
        service_name: 服务名称 / Service name
    """
    model_config = ConfigDict(
        ser_json_timedelta="iso8601",
        ser_json_bytes="base64",
    )
    
    id: UUID = Field(default_factory=uuid4, description="事件ID / Event ID")
    event_type: AuditEventType = Field(..., description="事件类型 / Event type")
    timestamp: datetime = Field(
        default_factory=_utc_now,
        description="时间戳 / Timestamp"
    )
    trace_id: str = Field(..., description="链路追踪ID / Trace ID")
    request_id: str = Field(..., description="请求ID / Request ID")
    service_name: str = Field(
        default=DEFAULT_SERVICE_NAME,
        description="服务名称 / Service name"
    )
    
    @field_serializer("id")
    def serialize_uuid(self, v: UUID) -> str:
        """序列化UUID / Serialize UUID"""
        return str(v)
    
    @field_serializer("timestamp")
    def serialize_datetime(self, v: datetime) -> str:
        """序列化时间 / Serialize datetime"""
        return v.isoformat()


class OperationAuditEvent(AuditEvent):
    """
    操作审计事件 / Operation audit event
    
    记录用户的创建、更新、删除等操作
    Records user operations like create, update, delete
    
    Attributes:
        user_id: 操作用户ID / Operating user ID
        operation_type: 操作类型 / Operation type
        resource_type: 资源类型 / Resource type
        resource_id: 资源ID / Resource ID
        old_value: 变更前值 / Value before change
        new_value: 变更后值 / Value after change
        success: 操作是否成功 / Whether operation succeeded
        error_code: 错误代码 / Error code
        error_message: 错误消息 / Error message
        ip_address: 客户端IP / Client IP
        user_agent: 用户代理 / User agent
    """
    event_type: AuditEventType = Field(
        default=AuditEventType.OPERATION,
        description="事件类型 / Event type"
    )
    user_id: UUID = Field(..., description="操作用户ID / Operating user ID")
    operation_type: OperationType = Field(..., description="操作类型 / Operation type")
    resource_type: str = Field(..., description="资源类型 / Resource type")
    resource_id: str = Field(..., description="资源ID / Resource ID")
    old_value: Optional[Dict[str, Any]] = Field(
        None,
        description="变更前值 / Value before change"
    )
    new_value: Optional[Dict[str, Any]] = Field(
        None,
        description="变更后值 / Value after change"
    )
    success: bool = Field(True, description="操作是否成功 / Whether operation succeeded")
    error_code: Optional[str] = Field(None, description="错误代码 / Error code")
    error_message: Optional[str] = Field(None, description="错误消息 / Error message")
    ip_address: str = Field(..., description="客户端IP / Client IP")
    user_agent: Optional[str] = Field(None, description="用户代理 / User agent")


class LoginAuditEvent(AuditEvent):
    """
    登录审计事件 / Login audit event
    
    记录用户登录和登出事件
    Records user login and logout events
    
    Attributes:
        user_id: 用户ID（登录成功时） / User ID (when login succeeds)
        username: 用户名 / Username
        login_method: 登录方式 / Login method
        success: 登录是否成功 / Whether login succeeded
        failure_reason: 失败原因 / Failure reason
        ip_address: 客户端IP / Client IP
        device_info: 设备信息 / Device info
        is_suspicious: 是否可疑 / Whether suspicious
        session_duration: 会话时长（登出时） / Session duration (on logout)
    """
    event_type: AuditEventType = Field(
        default=AuditEventType.LOGIN,
        description="事件类型 / Event type"
    )
    user_id: Optional[UUID] = Field(
        None,
        description="用户ID / User ID"
    )
    username: str = Field(..., description="用户名 / Username")
    login_method: str = Field(..., description="登录方式 / Login method")
    success: bool = Field(..., description="登录是否成功 / Whether login succeeded")
    failure_reason: Optional[str] = Field(
        None,
        description="失败原因 / Failure reason"
    )
    ip_address: str = Field(..., description="客户端IP / Client IP")
    device_info: Dict[str, str] = Field(
        default_factory=dict,
        description="设备信息 / Device info"
    )
    is_suspicious: bool = Field(
        False,
        description="是否可疑 / Whether suspicious"
    )
    session_duration: Optional[float] = Field(
        None,
        description="会话时长（秒） / Session duration (seconds)"
    )


class TradeAuditEvent(AuditEvent):
    """
    交易审计事件 / Trade audit event
    
    记录交易相关的所有操作
    Records all trade-related operations
    
    Attributes:
        user_id: 操作用户ID / Operating user ID
        trade_type: 交易事件类型 / Trade event type
        order_id: 订单ID / Order ID
        signal_id: 信号ID / Signal ID
        strategy_id: 策略ID / Strategy ID
        symbol: 交易标的 / Trading symbol
        details: 详细信息 / Details
    """
    event_type: AuditEventType = Field(
        default=AuditEventType.TRADE,
        description="事件类型 / Event type"
    )
    user_id: UUID = Field(..., description="操作用户ID / Operating user ID")
    trade_type: str = Field(..., description="交易事件类型 / Trade event type")
    order_id: Optional[str] = Field(None, description="订单ID / Order ID")
    signal_id: Optional[str] = Field(None, description="信号ID / Signal ID")
    strategy_id: Optional[str] = Field(None, description="策略ID / Strategy ID")
    symbol: Optional[str] = Field(None, description="交易标的 / Trading symbol")
    details: Dict[str, Any] = Field(
        default_factory=dict,
        description="详细信息 / Details"
    )


class SystemAuditEvent(AuditEvent):
    """
    系统审计事件 / System audit event
    
    记录系统级别的事件和操作
    Records system-level events and operations
    
    Attributes:
        system_event_type: 系统事件类型 / System event type
        operator: 操作者 / Operator
        config_key: 配置键 / Config key
        old_value: 变更前值 / Value before change
        new_value: 变更后值 / Value after change
        service_name: 服务名称 / Service name
        task_name: 任务名称 / Task name
        status: 状态 / Status
        details: 详细信息 / Details
    """
    event_type: AuditEventType = Field(
        default=AuditEventType.SYSTEM,
        description="事件类型 / Event type"
    )
    system_event_type: str = Field(..., description="系统事件类型 / System event type")
    operator: Optional[str] = Field(None, description="操作者 / Operator")
    config_key: Optional[str] = Field(None, description="配置键 / Config key")
    old_value: Optional[Dict[str, Any]] = Field(
        None,
        description="变更前值 / Value before change"
    )
    new_value: Optional[Dict[str, Any]] = Field(
        None,
        description="变更后值 / Value after change"
    )
    target_service: Optional[str] = Field(
        None,
        description="目标服务 / Target service"
    )
    task_name: Optional[str] = Field(None, description="任务名称 / Task name")
    status: Optional[str] = Field(None, description="状态 / Status")
    details: Dict[str, Any] = Field(
        default_factory=dict,
        description="详细信息 / Details"
    )
