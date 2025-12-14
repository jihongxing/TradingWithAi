"""
认证API模型 / Auth API Schemas

定义认证相关的请求和响应模型
Defines request and response models for authentication
"""

from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel, ConfigDict, Field

from src.services.auth_service.models import Role, UserStatus


# ============ 认证相关 / Authentication Related ============

class LoginRequest(BaseModel):
    """
    登录请求 / Login Request
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "researcher01",
                "password": "SecurePassword123!"
            }
        }
    )
    
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        description="用户名 / Username"
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="密码 / Password"
    )


class TokenResponse(BaseModel):
    """
    令牌响应 / Token Response
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "refresh_token": "dGhpcyBpcyBhIHJlZnJlc2ggdG9rZW4...",
                "token_type": "Bearer",
                "expires_in": 900
            }
        }
    )
    
    access_token: str = Field(..., description="访问令牌 / Access token")
    refresh_token: str = Field(..., description="刷新令牌 / Refresh token")
    token_type: str = Field(default="Bearer", description="令牌类型 / Token type")
    expires_in: int = Field(..., description="过期时间(秒) / Expiration in seconds")


class RefreshTokenRequest(BaseModel):
    """
    刷新令牌请求 / Refresh Token Request
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "refresh_token": "dGhpcyBpcyBhIHJlZnJlc2ggdG9rZW4..."
            }
        }
    )
    
    refresh_token: str = Field(..., description="刷新令牌 / Refresh token")


class LogoutRequest(BaseModel):
    """
    登出请求 / Logout Request
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "refresh_token": "dGhpcyBpcyBhIHJlZnJlc2ggdG9rZW4..."
            }
        }
    )
    
    refresh_token: str = Field(..., description="刷新令牌 / Refresh token")


# ============ 用户相关 / User Related ============

class UserCreate(BaseModel):
    """
    创建用户请求 / Create User Request
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "username": "researcher01",
                "email": "researcher@example.com",
                "password": "SecurePassword123!",
                "role": "researcher"
            }
        }
    )
    
    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
        pattern=r"^[a-zA-Z0-9_]+$",
        description="用户名 / Username"
    )
    email: str = Field(
        ...,
        pattern=r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$",
        description="邮箱 / Email"
    )
    password: str = Field(
        ...,
        min_length=8,
        max_length=128,
        description="密码 / Password"
    )
    role: str = Field(
        default="researcher",
        description="角色 / Role"
    )


class UserUpdate(BaseModel):
    """
    更新用户请求 / Update User Request
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "newemail@example.com"
            }
        }
    )
    
    email: Optional[str] = Field(
        None,
        pattern=r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$",
        description="邮箱 / Email"
    )
    password: Optional[str] = Field(
        None,
        min_length=8,
        max_length=128,
        description="密码 / Password"
    )


class UserResponse(BaseModel):
    """
    用户响应 / User Response
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "username": "researcher01",
                "email": "researcher@example.com",
                "role": "researcher",
                "status": "active",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
                "last_login": "2024-01-15T10:30:00Z"
            }
        }
    )
    
    id: str = Field(..., description="用户ID / User ID")
    username: str = Field(..., description="用户名 / Username")
    email: str = Field(..., description="邮箱 / Email")
    role: str = Field(..., description="角色 / Role")
    status: str = Field(..., description="状态 / Status")
    created_at: datetime = Field(..., description="创建时间 / Created at")
    updated_at: datetime = Field(..., description="更新时间 / Updated at")
    last_login: Optional[datetime] = Field(None, description="最后登录时间 / Last login")


class RoleAssignRequest(BaseModel):
    """
    角色分配请求 / Role Assign Request
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "role": "trader"
            }
        }
    )
    
    role: str = Field(..., description="角色 / Role")


# ============ 审计相关 / Audit Related ============

class AuditLogResponse(BaseModel):
    """
    审计日志响应 / Audit Log Response
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "user_id": "550e8400-e29b-41d4-a716-446655440001",
                "username": "researcher01",
                "action": "create",
                "resource": "strategies",
                "resource_id": "550e8400-e29b-41d4-a716-446655440002",
                "request_method": "POST",
                "request_path": "/api/v1/strategies",
                "response_status": 201,
                "ip_address": "192.168.1.100",
                "timestamp": "2024-01-15T10:30:00Z",
                "duration_ms": 125.5
            }
        }
    )
    
    id: str = Field(..., description="日志ID / Log ID")
    user_id: Optional[str] = Field(None, description="用户ID / User ID")
    username: Optional[str] = Field(None, description="用户名 / Username")
    action: str = Field(..., description="操作类型 / Action type")
    resource: str = Field(..., description="资源类型 / Resource type")
    resource_id: Optional[str] = Field(None, description="资源ID / Resource ID")
    request_method: Optional[str] = Field(None, description="HTTP方法 / HTTP method")
    request_path: Optional[str] = Field(None, description="请求路径 / Request path")
    response_status: Optional[int] = Field(None, description="响应状态码 / Response status")
    ip_address: Optional[str] = Field(None, description="IP地址 / IP address")
    timestamp: datetime = Field(..., description="时间戳 / Timestamp")
    duration_ms: Optional[float] = Field(None, description="耗时(毫秒) / Duration in ms")


class AuditExportRequest(BaseModel):
    """
    审计日志导出请求 / Audit Log Export Request
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "format": "csv",
                "user_id": "550e8400-e29b-41d4-a716-446655440001",
                "start_time": "2024-01-01T00:00:00Z",
                "end_time": "2024-01-31T23:59:59Z"
            }
        }
    )
    
    format: str = Field(
        default="csv",
        pattern=r"^(csv|json)$",
        description="导出格式 / Export format (csv/json)"
    )
    user_id: Optional[str] = Field(None, description="用户ID过滤 / User ID filter")
    action: Optional[str] = Field(None, description="操作类型过滤 / Action filter")
    resource: Optional[str] = Field(None, description="资源类型过滤 / Resource filter")
    start_time: Optional[datetime] = Field(None, description="开始时间 / Start time")
    end_time: Optional[datetime] = Field(None, description="结束时间 / End time")
