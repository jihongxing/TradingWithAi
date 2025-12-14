"""
认证服务模块 / Auth Service Module

提供用户认证、授权和审计功能
Provides user authentication, authorization and audit functionality
"""

from src.services.auth_service.models import (
    Role,
    UserStatus,
    Action,
    Permission,
    User,
    TokenPair,
    TokenPayload,
    AuditEntry,
    ROLE_PERMISSIONS,
)
from src.services.auth_service.interfaces import (
    IAuthService,
    IUserService,
    IPermissionService,
    IAuditService,
)
from src.services.auth_service.exceptions import (
    AuthError,
    AuthenticationError,
    AuthorizationError,
    TokenError,
    UserError,
)

__all__ = [
    # Enums
    "Role",
    "UserStatus",
    "Action",
    # Models
    "Permission",
    "User",
    "TokenPair",
    "TokenPayload",
    "AuditEntry",
    "ROLE_PERMISSIONS",
    # Interfaces
    "IAuthService",
    "IUserService",
    "IPermissionService",
    "IAuditService",
    # Exceptions
    "AuthError",
    "AuthenticationError",
    "AuthorizationError",
    "TokenError",
    "UserError",
]
