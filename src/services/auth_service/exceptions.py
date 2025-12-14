"""
认证服务异常 / Auth Service Exceptions

定义认证、授权、令牌相关的异常类
Defines exceptions for authentication, authorization, and token operations
"""

from typing import Optional, Dict, Any
from enum import Enum

from src.core.exceptions import QuantPlatformError


class AuthErrorCode(str, Enum):
    """
    认证错误代码 / Auth Error Codes
    
    定义所有认证相关的错误代码
    Defines all authentication-related error codes
    """
    INVALID_CREDENTIALS = "40101"   # 凭证无效 / Invalid credentials
    TOKEN_EXPIRED = "40102"         # 令牌过期 / Token expired
    TOKEN_INVALID = "40103"         # 令牌无效 / Token invalid
    TOKEN_REVOKED = "40104"         # 令牌已撤销 / Token revoked
    ACCOUNT_LOCKED = "40105"        # 账户锁定 / Account locked
    ACCOUNT_DISABLED = "40106"      # 账户禁用 / Account disabled
    PERMISSION_DENIED = "40301"     # 权限拒绝 / Permission denied
    USER_NOT_FOUND = "40401"        # 用户不存在 / User not found
    USER_EXISTS = "40901"           # 用户已存在 / User already exists
    REFRESH_TOKEN_INVALID = "40107" # 刷新令牌无效 / Refresh token invalid
    REFRESH_TOKEN_EXPIRED = "40108" # 刷新令牌过期 / Refresh token expired


class AuthError(QuantPlatformError):
    """
    认证基础异常 / Auth Base Exception
    
    所有认证相关异常的基类
    Base class for all authentication-related exceptions
    
    Example:
        >>> raise AuthError("Authentication failed", AuthErrorCode.INVALID_CREDENTIALS)
    """
    
    def __init__(
        self,
        message: str,
        error_code: AuthErrorCode = AuthErrorCode.INVALID_CREDENTIALS,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        初始化认证异常 / Initialize auth exception
        
        Args:
            message: 错误消息 / Error message
            error_code: 错误代码 / Error code
            details: 错误详情 / Error details
        """
        super().__init__(message, error_code.value, details)
        self.auth_error_code = error_code


class AuthenticationError(AuthError):
    """
    认证失败异常 / Authentication Failed Exception
    
    用于登录失败、凭证无效等场景
    Used for login failure, invalid credentials scenarios
    
    注意: 错误消息不应透露具体是用户名还是密码错误
    Note: Error message should not reveal whether username or password is wrong
    
    Example:
        >>> raise AuthenticationError("Invalid username or password")
    """
    
    def __init__(
        self,
        message: str = "Invalid username or password / 用户名或密码错误",
        error_code: AuthErrorCode = AuthErrorCode.INVALID_CREDENTIALS,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, error_code, details)


class AuthorizationError(AuthError):
    """
    授权失败异常 / Authorization Failed Exception
    
    用于权限不足、访问被拒绝等场景
    Used for insufficient permissions, access denied scenarios
    
    Example:
        >>> raise AuthorizationError(
        ...     "You don't have permission to access this resource",
        ...     details={"resource": "strategies", "action": "delete"}
        ... )
    """
    
    def __init__(
        self,
        message: str = "Permission denied / 权限不足",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, AuthErrorCode.PERMISSION_DENIED, details)


class TokenError(AuthError):
    """
    令牌异常 / Token Exception
    
    用于令牌无效、过期、已撤销等场景
    Used for token invalid, expired, revoked scenarios
    
    Example:
        >>> raise TokenError("Token has expired", AuthErrorCode.TOKEN_EXPIRED)
    """
    
    def __init__(
        self,
        message: str = "Token is invalid / 令牌无效",
        error_code: AuthErrorCode = AuthErrorCode.TOKEN_INVALID,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, error_code, details)


class AccountLockedError(AuthError):
    """
    账户锁定异常 / Account Locked Exception
    
    用于账户因多次登录失败被锁定的场景
    Used when account is locked due to multiple failed login attempts
    
    Example:
        >>> raise AccountLockedError(
        ...     "Account is locked for 15 minutes",
        ...     details={"locked_until": "2024-01-01T12:15:00Z"}
        ... )
    """
    
    def __init__(
        self,
        message: str = "Account is locked / 账户已锁定",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, AuthErrorCode.ACCOUNT_LOCKED, details)


class AccountDisabledError(AuthError):
    """
    账户禁用异常 / Account Disabled Exception
    
    用于账户被管理员禁用的场景
    Used when account is disabled by administrator
    
    Example:
        >>> raise AccountDisabledError("Your account has been disabled")
    """
    
    def __init__(
        self,
        message: str = "Account is disabled / 账户已禁用",
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, AuthErrorCode.ACCOUNT_DISABLED, details)


class UserError(AuthError):
    """
    用户操作异常 / User Operation Exception
    
    用于用户CRUD操作失败的场景
    Used for user CRUD operation failures
    
    Example:
        >>> raise UserError("User not found", AuthErrorCode.USER_NOT_FOUND)
        >>> raise UserError("Username already exists", AuthErrorCode.USER_EXISTS)
    """
    
    def __init__(
        self,
        message: str,
        error_code: AuthErrorCode = AuthErrorCode.USER_NOT_FOUND,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(message, error_code, details)
