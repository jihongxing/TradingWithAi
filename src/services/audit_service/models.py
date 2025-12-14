"""
审计服务数据模型 / Audit Service Data Models

定义审计日志相关的数据结构
Defines data structures for audit logs
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from enum import Enum

from pydantic import BaseModel, Field


class AuditEventType(str, Enum):
    """
    审计事件类型 / Audit Event Type
    """
    # 密钥相关 / Secret related
    SECRET_ACCESS = "secret_access"
    SECRET_CREATE = "secret_create"
    SECRET_UPDATE = "secret_update"
    SECRET_DELETE = "secret_delete"
    SECRET_ROTATE = "secret_rotate"
    
    # 代码执行相关 / Code execution related
    CODE_EXECUTE = "code_execute"
    CODE_ANALYZE = "code_analyze"
    
    # 模型相关 / Model related
    MODEL_PREDICT = "model_predict"
    MODEL_COMPARE = "model_compare"
    MODEL_REGISTER = "model_register"
    
    # 用户相关 / User related
    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    USER_CREATE = "user_create"
    USER_UPDATE = "user_update"


class AuditLogEntry(BaseModel):
    """
    审计日志条目 / Audit Log Entry
    """
    id: str = Field(..., description="日志ID / Log ID")
    event_type: AuditEventType = Field(..., description="事件类型 / Event type")
    user_id: Optional[str] = Field(None, description="用户ID / User ID")
    resource_type: str = Field(..., description="资源类型 / Resource type")
    resource_id: Optional[str] = Field(None, description="资源ID / Resource ID")
    action: str = Field(..., description="操作 / Action")
    result: str = Field(default="success", description="结果 / Result")
    details: Dict[str, Any] = Field(default_factory=dict, description="详情 / Details")
    ip_address: Optional[str] = Field(None, description="IP地址 / IP address")
    user_agent: Optional[str] = Field(None, description="用户代理 / User agent")
    duration_ms: Optional[int] = Field(None, description="耗时(毫秒) / Duration in ms")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    
    class Config:
        use_enum_values = True


class AuditLogFilter(BaseModel):
    """
    审计日志过滤器 / Audit Log Filter
    """
    event_types: Optional[List[AuditEventType]] = Field(
        None, 
        description="事件类型过滤 / Event type filter"
    )
    user_ids: Optional[List[str]] = Field(
        None, 
        description="用户ID过滤 / User ID filter"
    )
    resource_types: Optional[List[str]] = Field(
        None, 
        description="资源类型过滤 / Resource type filter"
    )
    start_time: Optional[datetime] = Field(
        None, 
        description="开始时间 / Start time"
    )
    end_time: Optional[datetime] = Field(
        None, 
        description="结束时间 / End time"
    )
    result: Optional[str] = Field(
        None, 
        description="结果过滤 / Result filter"
    )
    
    class Config:
        use_enum_values = True


class AuditExportConfig(BaseModel):
    """
    审计导出配置 / Audit Export Configuration
    """
    format: str = Field(
        default="json", 
        description="导出格式 / Export format (json/csv)"
    )
    filter: Optional[AuditLogFilter] = Field(
        None, 
        description="过滤条件 / Filter conditions"
    )
    include_details: bool = Field(
        default=True, 
        description="是否包含详情 / Whether to include details"
    )
    max_records: int = Field(
        default=10000, 
        ge=1, 
        le=100000,
        description="最大记录数 / Maximum records"
    )


class RetentionConfig(BaseModel):
    """
    日志保留配置 / Log Retention Configuration
    """
    retention_days: int = Field(
        default=90, 
        ge=1,
        description="保留天数 / Retention days"
    )
    archive_before_delete: bool = Field(
        default=True, 
        description="删除前归档 / Archive before delete"
    )
    archive_path: str = Field(
        default="data/audit_archive",
        description="归档路径 / Archive path"
    )
    compress: bool = Field(
        default=True, 
        description="是否压缩 / Whether to compress"
    )
