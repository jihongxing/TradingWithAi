"""
数据库版认证服务 / Database-backed Auth Service

使用PostgreSQL存储用户和令牌数据
Uses PostgreSQL to store user and token data
"""
import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, List

from src.services.auth_service.interfaces import IAuthService, IUserService
from src.services.auth_service.models import (
    Role, UserStatus, User, TokenPair, TokenPayload,
)
from src.services.auth_service.exceptions import (
    AuthenticationError, TokenError, UserError,
    AccountLockedError, AccountDisabledError, AuthErrorCode,
)
from src.services.auth_service.repository import UserRepository, RefreshTokenRepository
from src.services.auth_service.service import PasswordHasher, TokenManager

# 配置常量 / Configuration constants
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7
MAX_FAILED_LOGIN_ATTEMPTS = 5
ACCOUNT_LOCKOUT_MINUTES = 15


class DbAuthService(IAuthService):
    """
    数据库版认证服务 / Database-backed Auth Service
    
    使用PostgreSQL存储用户和令牌数据
    Uses PostgreSQL to store user and token data
    """
    
    def __init__(self, secret_key: str):
        """
        初始化认证服务 / Initialize auth service
        
        Args:
            secret_key: JWT签名密钥 / JWT signing secret
        """
        self._token_manager = TokenManager(secret_key)
        self._password_hasher = PasswordHasher()
        self._user_repo = UserRepository()
        self._token_repo = RefreshTokenRepository()
    
    async def login(self, username: str, password: str) -> TokenPair:
        """
        用户登录 / User login
        
        验证凭证并返回令牌对
        Validates credentials and returns token pair
        """
        # 查找用户 / Find user
        user_data = await self._user_repo.get_by_username(username)
        
        if not user_data:
            raise AuthenticationError()
        
        # 检查账户状态 / Check account status
        if user_data.get("status") == UserStatus.DISABLED.value:
            raise AccountDisabledError()
        
        if user_data.get("status") == UserStatus.LOCKED.value:
            locked_until = user_data.get("locked_until")
            if locked_until and datetime.now(timezone.utc) < locked_until:
                raise AccountLockedError(
                    details={"locked_until": locked_until.isoformat()}
                )
            else:
                # 锁定已过期，重置状态 / Lock expired, reset status
                await self._user_repo.update_login_status(
                    user_data["id"],
                    failed_attempts=0,
                    locked_until=None,
                    status=UserStatus.ACTIVE.value
                )
        
        # 验证密码 / Verify password
        if not self._password_hasher.verify_password(
            password, user_data.get("password_hash", "")
        ):
            await self._handle_failed_login(user_data)
            raise AuthenticationError()
        
        # 重置失败次数并更新最后登录时间 / Reset failed attempts and update last login
        await self._user_repo.update_login_status(
            user_data["id"],
            failed_attempts=0,
            last_login=datetime.now(timezone.utc)
        )
        
        # 生成令牌 / Generate tokens
        user_id = user_data["id"]
        role = Role(user_data["role"])
        
        access_token, jti, exp = self._token_manager.generate_access_token(
            user_id, username, role
        )
        refresh_token, token_hash, refresh_exp = self._token_manager.generate_refresh_token(
            user_id
        )
        
        # 存储刷新令牌到数据库 / Store refresh token to database
        await self._token_repo.create(user_id, token_hash, refresh_exp)
        
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    
    async def _handle_failed_login(self, user_data: Dict[str, Any]) -> None:
        """
        处理登录失败 / Handle failed login
        
        增加失败次数，必要时锁定账户
        Increments failed attempts, locks account if necessary
        """
        failed_attempts = user_data.get("failed_login_attempts", 0) + 1
        locked_until = None
        status = None
        
        if failed_attempts >= MAX_FAILED_LOGIN_ATTEMPTS:
            locked_until = datetime.now(timezone.utc) + timedelta(minutes=ACCOUNT_LOCKOUT_MINUTES)
            status = UserStatus.LOCKED.value
        
        await self._user_repo.update_login_status(
            user_data["id"],
            failed_attempts=failed_attempts,
            locked_until=locked_until,
            status=status
        )
    
    async def logout(self, refresh_token: str) -> bool:
        """
        用户登出 / User logout
        """
        token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        return await self._token_repo.revoke(token_hash)
    
    async def refresh_token(self, refresh_token: str) -> TokenPair:
        """
        刷新令牌 / Refresh token
        """
        token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        token_data = await self._token_repo.get_by_hash(token_hash)
        
        if not token_data:
            raise TokenError(
                "Invalid refresh token / 刷新令牌无效",
                AuthErrorCode.REFRESH_TOKEN_INVALID
            )
        
        if token_data.get("revoked"):
            raise TokenError(
                "Refresh token has been revoked / 刷新令牌已被撤销",
                AuthErrorCode.REFRESH_TOKEN_INVALID
            )
        
        if datetime.now(timezone.utc) > token_data["expires_at"]:
            raise TokenError(
                "Refresh token has expired / 刷新令牌已过期",
                AuthErrorCode.REFRESH_TOKEN_EXPIRED
            )
        
        # 获取用户信息 / Get user info
        user = await self._user_repo.get_by_id(token_data["user_id"])
        if not user:
            raise TokenError(
                "User not found / 用户不存在",
                AuthErrorCode.TOKEN_INVALID
            )
        
        # 撤销旧令牌 / Revoke old token
        await self._token_repo.revoke(token_hash)
        
        # 生成新令牌 / Generate new tokens
        access_token, jti, exp = self._token_manager.generate_access_token(
            user.id, user.username, user.role
        )
        new_refresh_token, new_token_hash, refresh_exp = self._token_manager.generate_refresh_token(
            user.id
        )
        
        # 存储新刷新令牌 / Store new refresh token
        await self._token_repo.create(user.id, new_token_hash, refresh_exp)
        
        return TokenPair(
            access_token=access_token,
            refresh_token=new_refresh_token,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    
    async def validate_token(self, token: str) -> TokenPayload:
        """
        验证访问令牌 / Validate access token
        """
        return self._token_manager.validate_access_token(token)
    
    async def revoke_token(self, token: str) -> bool:
        """
        撤销访问令牌 / Revoke access token
        
        将令牌加入黑名单
        Adds token to blacklist
        """
        try:
            payload = self._token_manager.validate_access_token(token)
            return self._token_manager.revoke_token(payload.jti, payload.exp)
        except Exception:
            return False
    
    async def revoke_all_user_tokens(self, user_id: str) -> bool:
        """
        撤销用户所有令牌 / Revoke all user tokens
        """
        count = await self._token_repo.revoke_all_for_user(user_id)
        self._token_manager.revoke_all_user_tokens(user_id)
        return count > 0


class DbUserService(IUserService):
    """
    数据库版用户服务 / Database-backed User Service
    
    处理用户CRUD操作
    Handles user CRUD operations
    """
    
    def __init__(self, auth_service: DbAuthService):
        """
        初始化用户服务 / Initialize user service
        
        Args:
            auth_service: 认证服务实例 / Auth service instance
        """
        self._auth_service = auth_service
        self._password_hasher = PasswordHasher()
        self._user_repo = UserRepository()
    
    async def create_user(
        self,
        username: str,
        email: str,
        password: str,
        role: Role = Role.RESEARCHER
    ) -> User:
        """
        创建用户 / Create user
        """
        # 检查用户名是否存在 / Check if username exists
        if await self._user_repo.username_exists(username):
            raise UserError(
                "Username already exists / 用户名已存在",
                AuthErrorCode.USER_EXISTS
            )
        
        # 检查邮箱是否存在 / Check if email exists
        if await self._user_repo.email_exists(email):
            raise UserError(
                "Email already exists / 邮箱已存在",
                AuthErrorCode.USER_EXISTS
            )
        
        # 哈希密码 / Hash password
        password_hash = self._password_hasher.hash_password(password)
        
        # 创建用户 / Create user
        return await self._user_repo.create(username, email, password_hash, role)
    
    async def get_user(self, user_id: str) -> Optional[User]:
        """
        获取用户 / Get user
        """
        return await self._user_repo.get_by_id(user_id)
    
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """
        根据用户名获取用户 / Get user by username
        """
        data = await self._user_repo.get_by_username(username)
        if data:
            return User(
                id=data["id"],
                username=data["username"],
                email=data["email"],
                role=Role(data["role"]),
                status=UserStatus(data["status"]),
                created_at=data["created_at"],
                updated_at=data["updated_at"],
                last_login=data.get("last_login"),
            )
        return None
    
    async def update_user(
        self,
        user_id: str,
        email: Optional[str] = None,
        password: Optional[str] = None
    ) -> User:
        """
        更新用户 / Update user
        """
        user = await self._user_repo.get_by_id(user_id)
        if not user:
            raise UserError(
                "User not found / 用户不存在",
                AuthErrorCode.USER_NOT_FOUND
            )
        
        updates = {}
        if email:
            # 检查邮箱是否被其他用户使用 / Check if email is used by another user
            existing = await self._user_repo.get_by_email(email)
            if existing and existing.id != user_id:
                raise UserError(
                    "Email already exists / 邮箱已存在",
                    AuthErrorCode.USER_EXISTS
                )
            updates["email"] = email
        
        if password:
            updates["password_hash"] = self._password_hasher.hash_password(password)
        
        if updates:
            return await self._user_repo.update(user_id, **updates)
        return user
    
    async def delete_user(self, user_id: str) -> bool:
        """
        删除用户 / Delete user
        """
        user = await self._user_repo.get_by_id(user_id)
        if not user:
            raise UserError(
                "User not found / 用户不存在",
                AuthErrorCode.USER_NOT_FOUND
            )
        
        return await self._user_repo.soft_delete(user_id)
    
    async def disable_user(self, user_id: str) -> bool:
        """
        禁用用户 / Disable user
        """
        user = await self._user_repo.get_by_id(user_id)
        if not user:
            raise UserError(
                "User not found / 用户不存在",
                AuthErrorCode.USER_NOT_FOUND
            )
        
        await self._user_repo.update(user_id, status=UserStatus.DISABLED.value)
        await self._auth_service.revoke_all_user_tokens(user_id)
        return True
    
    async def enable_user(self, user_id: str) -> bool:
        """
        启用用户 / Enable user
        
        将用户状态设置为活跃
        Sets user status to active
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            bool: 是否成功 / Whether successful
            
        Raises:
            UserError: 用户不存在 / User not found
        """
        user = await self._user_repo.get_by_id(user_id)
        if not user:
            raise UserError(
                "User not found / 用户不存在",
                AuthErrorCode.USER_NOT_FOUND
            )
        
        await self._user_repo.update(
            user_id,
            status=UserStatus.ACTIVE.value,
            failed_login_attempts=0,
            locked_until=None
        )
        return True
    
    async def assign_role(self, user_id: str, role: Role) -> User:
        """
        分配角色 / Assign role
        """
        user = await self._user_repo.get_by_id(user_id)
        if not user:
            raise UserError(
                "User not found / 用户不存在",
                AuthErrorCode.USER_NOT_FOUND
            )
        
        return await self._user_repo.update(user_id, role=role.value)
    
    async def list_users(
        self,
        page: int = 1,
        page_size: int = 20,
        role: Optional[Role] = None,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        列出用户 / List users
        """
        return await self._user_repo.list_users(page, page_size, role, status)
