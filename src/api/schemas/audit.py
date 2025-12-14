"""
审计日志API模式 / Audit Log API Schemas

定义审计日志API的请求和响应模型
Defines request and response models for audit log API
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class AuditLogResponse(BaseModel):
    """
    审计日志响应 / Audit log response
    
    单条审计日志的响应模型
    Response model for single audit log
    """
    id: UUID = Field(..., description="日志ID / Log ID")
    event_type: str = Field(..., description="事件类型 / Event type")
    timestamp: datetime = Field(..., description="时间戳 / Timestamp")
    trace_id: str = Field(..., description="链路追踪ID / Trace ID")
    request_id: str = Field(..., description="请求ID / Request ID")
    service_name: str = Field(..., description="服务名称 / Service name")
    user_id: Optional[UUID] = Field(None, description="用户ID / User ID")
    
    # 操作相关 / Operation related
    operation_type: Optional[str] = Field(None, description="操作类型 / Operation type")
    resource_type: Optional[str] = Field(None, description="资源类型 / Resource type")
    resource_id: Optional[str] = Field(None, description="资源ID / Resource ID")
    
    # 通用字段 / Common fields
    success: bool = Field(True, description="是否成功 / Whether succeeded")
    error_code: Optional[str] = Field(None, description="错误代码 / Error code")
    error_message: Optional[str] = Field(None, description="错误消息 / Error message")
    ip_address: Optional[str] = Field(None, description="IP地址 / IP address")
    details: Optional[Dict[str, Any]] = Field(None, description="详细信息 / Details")


class AuditLogQueryRequest(BaseModel):
    """
    审计日志查询请求 / Audit log query request
    
    查询审计日志的请求参数
    Request parameters for querying audit logs
    """
    event_type: Optional[str] = Field(None, description="事件类型 / Event type")
    user_id: Optional[UUID] = Field(None, description="用户ID / User ID")
    resource_type: Optional[str] = Field(None, description="资源类型 / Resource type")
    operation_type: Optional[str] = Field(None, description="操作类型 / Operation type")
    start_time: Optional[datetime] = Field(None, description="开始时间 / Start time")
    end_time: Optional[datetime] = Field(None, description="结束时间 / End time")
    trace_id: Optional[str] = Field(None, description="链路追踪ID / Trace ID")
    page: int = Field(1, ge=1, description="页码 / Page number")
    page_size: int = Field(20, ge=1, le=100, description="每页数量 / Page size")


class AuditLogListResponse(BaseModel):
    """
    审计日志列表响应 / Audit log list response
    
    分页查询审计日志的响应模型
    Response model for paginated audit log query
    """
    items: List[AuditLogResponse] = Field(..., description="日志列表 / Log list")
    total: int = Field(..., description="总数 / Total count")
    page: int = Field(..., description="当前页码 / Current page")
    page_size: int = Field(..., description="每页数量 / Page size")
    has_next: bool = Field(..., description="是否有下一页 / Has next page")
    has_prev: bool = Field(..., description="是否有上一页 / Has previous page")


class TraceLogResponse(BaseModel):
    """
    链路日志响应 / Trace log response
    
    链路追踪查询的响应模型
    Response model for trace query
    """
    trace_id: str = Field(..., description="链路追踪ID / Trace ID")
    logs: List[AuditLogResponse] = Field(..., description="日志列表 / Log list")
    start_time: datetime = Field(..., description="开始时间 / Start time")
    end_time: datetime = Field(..., description="结束时间 / End time")
    duration_ms: float = Field(..., description="持续时间(毫秒) / Duration (ms)")
    services: List[str] = Field(..., description="涉及服务 / Involved services")


class ExportRequest(BaseModel):
    """
    导出请求 / Export request
    
    导出审计日志的请求参数
    Request parameters for exporting audit logs
    """
    format: str = Field("csv", description="导出格式 / Export format: csv, excel")
    event_type: Optional[str] = Field(None, description="事件类型 / Event type")
    user_id: Optional[UUID] = Field(None, description="用户ID / User ID")
    resource_type: Optional[str] = Field(None, description="资源类型 / Resource type")
    start_time: Optional[datetime] = Field(None, description="开始时间 / Start time")
    end_time: Optional[datetime] = Field(None, description="结束时间 / End time")
    include_details: bool = Field(False, description="是否包含详情 / Include details")
    mask_sensitive: bool = Field(True, description="是否脱敏 / Mask sensitive data")


class ExportResponse(BaseModel):
    """
    导出响应 / Export response
    
    导出任务的响应模型
    Response model for export task
    """
    export_id: str = Field(..., description="导出任务ID / Export task ID")
    status: str = Field(..., description="状态 / Status")
    message: str = Field(..., description="消息 / Message")


class RetentionPolicyResponse(BaseModel):
    """
    保留策略响应 / Retention policy response
    
    保留策略的响应模型
    Response model for retention policy
    """
    event_type: str = Field(..., description="事件类型 / Event type")
    retention_days: int = Field(..., description="保留天数 / Retention days")
    archive_enabled: bool = Field(..., description="是否启用归档 / Archive enabled")


class RetentionPolicyUpdateRequest(BaseModel):
    """
    保留策略更新请求 / Retention policy update request
    
    更新保留策略的请求参数
    Request parameters for updating retention policy
    """
    retention_days: int = Field(..., ge=1, description="保留天数 / Retention days")
    archive_enabled: bool = Field(True, description="是否启用归档 / Archive enabled")
