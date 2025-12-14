"""
认证服务接口定义 / Auth Service Interface Definitions

定义认证、用户、权限、审计服务的抽象接口
Defines abstract interfaces for auth, user, permission, audit services
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Dict, Any

from src.services.auth_service.models import (
    Role,
    Permission,
    User,
    TokenPair,
    TokenPayload,
    AuditEntry,
)


class IAuthService(ABC):
    """
    认证服务接口 / Auth Service Interface
    
    处理用户登录、登出、令牌管理
    Handles user login, logout, token management
    """
    
    @abstractmethod
    async def login(self, username: str, password: str) -> TokenPair:
        """
        用户登录 / User login
        
        验证用户凭证并返回令牌对
        Validates user credentials and returns token pair
        
        Args:
            username: 用户名 / Username
            password: 密码 / Password
            
        Returns:
            TokenPair: 包含访问令牌和刷新令牌 / Contains access and refresh tokens
            
        Raises:
            AuthenticationError: 凭证无效或账户被锁定 / Invalid credentials or account locked
        """
        pass
    
    @abstractmethod
    async def logout(self, refresh_token: str) -> bool:
        """
        用户登出 / User logout
        
        使刷新令牌失效
        Invalidates the refresh token
        
        Args:
            refresh_token: 刷新令牌 / Refresh token
            
        Returns:
            bool: 是否成功登出 / Whether logout was successful
        """
        pass
    
    @abstractmethod
    async def refresh_token(self, refresh_token: str) -> TokenPair:
        """
        刷新令牌 / Refresh token
        
        使用有效的刷新令牌获取新的令牌对
        Gets new token pair using valid refresh token
        
        Args:
            refresh_token: 刷新令牌 / Refresh token
            
        Returns:
            TokenPair: 新的令牌对 / New token pair
            
        Raises:
            TokenError: 刷新令牌无效或已过期 / Refresh token invalid or expired
        """
        pass
    
    @abstractmethod
    async def validate_token(self, token: str) -> TokenPayload:
        """
        验证令牌 / Validate token
        
        验证JWT令牌的签名、过期时间和发行者
        Validates JWT token signature, expiration, and issuer
        
        Args:
            token: JWT令牌 / JWT token
            
        Returns:
            TokenPayload: 令牌载荷 / Token payload
            
        Raises:
            TokenError: 令牌无效、过期或已被撤销 / Token invalid, expired, or revoked
        """
        pass
    
    @abstractmethod
    async def revoke_token(self, token: str) -> bool:
        """
        撤销令牌 / Revoke token
        
        将令牌加入黑名单，立即失效
        Adds token to blacklist for immediate invalidation
        
        Args:
            token: JWT令牌 / JWT token
            
        Returns:
            bool: 是否成功撤销 / Whether revocation was successful
        """
        pass
    
    @abstractmethod
    async def revoke_all_user_tokens(self, user_id: str) -> bool:
        """
        撤销用户所有令牌 / Revoke all user tokens
        
        使用户的所有活跃会话失效
        Invalidates all active sessions for a user
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            bool: 是否成功撤销 / Whether revocation was successful
        """
        pass


class IUserService(ABC):
    """
    用户服务接口 / User Service Interface
    
    处理用户CRUD操作和角色管理
    Handles user CRUD operations and role management
    """
    
    @abstractmethod
    async def create_user(
        self,
        username: str,
        email: str,
        password: str,
        role: Role = Role.RESEARCHER
    ) -> User:
        """
        创建用户 / Create user
        
        创建新用户，密码将被哈希存储
        Creates new user, password will be hashed
        
        Args:
            username: 用户名 / Username
            email: 邮箱 / Email
            password: 密码 / Password
            role: 角色 / Role
            
        Returns:
            User: 创建的用户 / Created user
            
        Raises:
            UserError: 用户名或邮箱已存在 / Username or email already exists
        """
        pass
    
    @abstractmethod
    async def get_user(self, user_id: str) -> Optional[User]:
        """
        获取用户 / Get user
        
        根据ID获取用户信息
        Gets user information by ID
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            Optional[User]: 用户信息或None / User info or None
        """
        pass
    
    @abstractmethod
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """
        根据用户名获取用户 / Get user by username
        
        Args:
            username: 用户名 / Username
            
        Returns:
            Optional[User]: 用户信息或None / User info or None
        """
        pass
    
    @abstractmethod
    async def update_user(
        self,
        user_id: str,
        email: Optional[str] = None,
        password: Optional[str] = None
    ) -> User:
        """
        更新用户 / Update user
        
        更新用户信息
        Updates user information
        
        Args:
            user_id: 用户ID / User ID
            email: 新邮箱 / New email
            password: 新密码 / New password
            
        Returns:
            User: 更新后的用户 / Updated user
            
        Raises:
            UserError: 用户不存在 / User not found
        """
        pass
    
    @abstractmethod
    async def disable_user(self, user_id: str) -> bool:
        """
        禁用用户 / Disable user
        
        禁用用户并使所有会话失效
        Disables user and invalidates all sessions
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            bool: 是否成功禁用 / Whether disable was successful
        """
        pass
    
    @abstractmethod
    async def enable_user(self, user_id: str) -> bool:
        """
        启用用户 / Enable user
        
        将用户状态设置为活跃
        Sets user status to active
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            bool: 是否成功启用 / Whether enable was successful
        """
        pass
    
    @abstractmethod
    async def delete_user(self, user_id: str) -> bool:
        """
        删除用户 / Delete user
        
        软删除用户，保留审计记录
        Soft deletes user, preserving audit trail
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            bool: 是否成功删除 / Whether delete was successful
        """
        pass
    
    @abstractmethod
    async def list_users(
        self,
        page: int = 1,
        page_size: int = 20,
        role: Optional[Role] = None,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        列出用户 / List users
        
        分页获取用户列表，支持按角色和状态过滤
        Gets paginated user list with role and status filters
        
        Args:
            page: 页码 / Page number
            page_size: 每页大小 / Page size
            role: 角色过滤 / Role filter
            status: 状态过滤 / Status filter
            
        Returns:
            Dict: 包含items, total, page, page_size等 / Contains items, total, page, page_size
        """
        pass
    
    @abstractmethod
    async def assign_role(self, user_id: str, role: Role) -> User:
        """
        分配角色 / Assign role
        
        为用户分配新角色，权限立即生效
        Assigns new role to user, permissions take effect immediately
        
        Args:
            user_id: 用户ID / User ID
            role: 新角色 / New role
            
        Returns:
            User: 更新后的用户 / Updated user
        """
        pass


class IPermissionService(ABC):
    """
    权限服务接口 / Permission Service Interface
    
    处理权限检查和角色权限管理
    Handles permission checking and role permission management
    """
    
    @abstractmethod
    async def check_permission(
        self,
        user_id: str,
        resource: str,
        action: str,
        resource_owner_id: Optional[str] = None
    ) -> bool:
        """
        检查权限 / Check permission
        
        检查用户是否有权限执行指定操作
        Checks if user has permission to perform specified action
        
        Args:
            user_id: 用户ID / User ID
            resource: 资源类型 / Resource type
            action: 操作类型 / Action type
            resource_owner_id: 资源所有者ID / Resource owner ID
            
        Returns:
            bool: 是否有权限 / Whether has permission
        """
        pass
    
    @abstractmethod
    async def get_role_permissions(self, role: Role) -> List[Permission]:
        """
        获取角色权限 / Get role permissions
        
        获取指定角色的所有权限
        Gets all permissions for specified role
        
        Args:
            role: 角色 / Role
            
        Returns:
            List[Permission]: 权限列表 / Permission list
        """
        pass
    
    @abstractmethod
    async def assign_permission(self, role: Role, permission: Permission) -> bool:
        """
        分配权限 / Assign permission
        
        为角色分配新权限
        Assigns new permission to role
        
        Args:
            role: 角色 / Role
            permission: 权限 / Permission
            
        Returns:
            bool: 是否成功分配 / Whether assignment was successful
        """
        pass
    
    @abstractmethod
    async def revoke_permission(self, role: Role, permission: Permission) -> bool:
        """
        撤销权限 / Revoke permission
        
        从角色撤销权限，立即生效
        Revokes permission from role, takes effect immediately
        
        Args:
            role: 角色 / Role
            permission: 权限 / Permission
            
        Returns:
            bool: 是否成功撤销 / Whether revocation was successful
        """
        pass
    
    @abstractmethod
    async def initialize_default_roles(self) -> bool:
        """
        初始化默认角色 / Initialize default roles
        
        系统启动时创建五个默认角色
        Creates five default roles on system startup
        
        Returns:
            bool: 是否成功初始化 / Whether initialization was successful
        """
        pass


class IAuditService(ABC):
    """
    审计服务接口 / Audit Service Interface
    
    处理审计日志的记录、查询和导出
    Handles audit log recording, querying, and exporting
    """
    
    @abstractmethod
    async def log_action(self, audit_entry: AuditEntry) -> str:
        """
        记录操作 / Log action
        
        记录敏感操作的审计日志
        Records audit log for sensitive operations
        
        Args:
            audit_entry: 审计条目 / Audit entry
            
        Returns:
            str: 审计日志ID / Audit log ID
        """
        pass
    
    @abstractmethod
    async def query_logs(
        self,
        page: int = 1,
        page_size: int = 20,
        user_id: Optional[str] = None,
        action: Optional[str] = None,
        resource: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        查询日志 / Query logs
        
        分页查询审计日志，支持多种过滤条件
        Queries audit logs with pagination and filters
        
        Args:
            page: 页码 / Page number
            page_size: 每页大小 / Page size
            user_id: 用户ID过滤 / User ID filter
            action: 操作类型过滤 / Action type filter
            resource: 资源类型过滤 / Resource type filter
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            
        Returns:
            Dict: 包含items, total, page, page_size等 / Contains items, total, page, page_size
        """
        pass
    
    @abstractmethod
    async def export_logs(
        self,
        format: str,
        user_id: Optional[str] = None,
        action: Optional[str] = None,
        resource: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> bytes:
        """
        导出日志 / Export logs
        
        导出审计日志为CSV或JSON格式
        Exports audit logs in CSV or JSON format
        
        Args:
            format: 导出格式 (csv/json) / Export format
            user_id: 用户ID过滤 / User ID filter
            action: 操作类型过滤 / Action type filter
            resource: 资源类型过滤 / Resource type filter
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            
        Returns:
            bytes: 导出的数据 / Exported data
        """
        pass
