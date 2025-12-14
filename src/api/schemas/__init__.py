"""
API数据模型 / API Data Models

定义API请求和响应的数据结构
Defines data structures for API requests and responses
"""

from src.api.schemas.common import (
    ApiResponse,
    ErrorDetail,
    PaginatedResponse,
)
from src.api.schemas.data import (
    DataVersionInfo,
    OHLCVBar,
    OHLCVRequest,
    SymbolInfo,
    SymbolListRequest,
)
from src.api.schemas.auth import (
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest,
    LogoutRequest,
    UserCreate,
    UserUpdate,
    UserResponse,
    RoleAssignRequest,
    AuditLogResponse,
    AuditExportRequest,
)

__all__ = [
    # 通用响应 / Common responses
    "ApiResponse",
    "ErrorDetail",
    "PaginatedResponse",
    
    # 数据模型 / Data models
    "OHLCVBar",
    "OHLCVRequest",
    "SymbolInfo",
    "SymbolListRequest",
    "DataVersionInfo",
    
    # 认证模型 / Auth models
    "LoginRequest",
    "TokenResponse",
    "RefreshTokenRequest",
    "LogoutRequest",
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "RoleAssignRequest",
    "AuditLogResponse",
    "AuditExportRequest",
]
