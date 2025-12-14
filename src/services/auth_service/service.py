"""
认证服务实现 / Auth Service Implementation

实现用户认证、令牌管理、密码哈希等功能
Implements user authentication, token management, password hashing
"""

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, List

import bcrypt
import jwt

from src.services.auth_service.interfaces import (
    IAuthService,
    IUserService,
    IPermissionService,
    IAuditService,
)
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
from src.services.auth_service.exceptions import (
    AuthenticationError,
    AuthorizationError,
    TokenError,
    AccountLockedError,
    AccountDisabledError,
    UserError,
    AuthErrorCode,
)


# 配置常量 / Configuration constants
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7
BCRYPT_COST_FACTOR = 12
MAX_FAILED_LOGIN_ATTEMPTS = 5
ACCOUNT_LOCKOUT_MINUTES = 15
JWT_ALGORITHM = "HS256"


class PasswordHasher:
    """
    密码哈希工具 / Password Hasher Utility
    
    使用bcrypt进行密码哈希和验证
    Uses bcrypt for password hashing and verification
    """
    
    @staticmethod
    def hash_password(password: str) -> str:
        """
        哈希密码 / Hash password
        
        使用bcrypt算法，cost factor >= 12
        Uses bcrypt algorithm with cost factor >= 12
        
        Args:
            password: 明文密码 / Plain text password
            
        Returns:
            str: 哈希后的密码 / Hashed password
        """
        salt = bcrypt.gensalt(rounds=BCRYPT_COST_FACTOR)
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        """
        验证密码 / Verify password
        
        比较明文密码和哈希值
        Compares plain text password with hash
        
        Args:
            password: 明文密码 / Plain text password
            hashed: 哈希后的密码 / Hashed password
            
        Returns:
            bool: 是否匹配 / Whether matches
        """
        try:
            return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
        except Exception:
            return False
    
    @staticmethod
    def is_bcrypt_hash(hashed: str) -> bool:
        """
        检查是否为有效的bcrypt哈希 / Check if valid bcrypt hash
        
        Args:
            hashed: 待检查的字符串 / String to check
            
        Returns:
            bool: 是否为有效的bcrypt哈希 / Whether is valid bcrypt hash
        """
        try:
            # bcrypt哈希以$2a$, $2b$, $2y$开头
            # bcrypt hash starts with $2a$, $2b$, $2y$
            return (
                hashed.startswith(('$2a$', '$2b$', '$2y$'))
                and len(hashed) == 60
            )
        except Exception:
            return False


class TokenManager:
    """
    令牌管理器 / Token Manager
    
    处理JWT令牌的生成、验证和撤销
    Handles JWT token generation, validation, and revocation
    """
    
    def __init__(self, secret_key: str, issuer: str = "quant-platform"):
        """
        初始化令牌管理器 / Initialize token manager
        
        Args:
            secret_key: JWT签名密钥 / JWT signing secret
            issuer: 令牌发行者 / Token issuer
        """
        self._secret_key = secret_key
        self._issuer = issuer
        # 内存中的黑名单 (生产环境应使用Redis)
        # In-memory blacklist (use Redis in production)
        self._blacklist: Dict[str, datetime] = {}
        # 用户令牌映射 (用于撤销用户所有令牌)
        # User token mapping (for revoking all user tokens)
        self._user_tokens: Dict[str, List[str]] = {}
    
    def generate_access_token(
        self,
        user_id: str,
        username: str,
        role: Role
    ) -> tuple[str, str, datetime]:
        """
        生成访问令牌 / Generate access token
        
        Args:
            user_id: 用户ID / User ID
            username: 用户名 / Username
            role: 角色 / Role
            
        Returns:
            tuple: (token, jti, expiration) 令牌、令牌ID、过期时间
        """
        now = datetime.now(timezone.utc)
        exp = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        jti = str(uuid.uuid4())
        
        payload = {
            "sub": user_id,
            "username": username,
            "role": role.value,
            "exp": exp,
            "iat": now,
            "jti": jti,
            "iss": self._issuer,
            "type": "access"
        }
        
        token = jwt.encode(payload, self._secret_key, algorithm=JWT_ALGORITHM)
        
        # 记录用户令牌 / Record user token
        if user_id not in self._user_tokens:
            self._user_tokens[user_id] = []
        self._user_tokens[user_id].append(jti)
        
        return token, jti, exp
    
    def generate_refresh_token(self, user_id: str) -> tuple[str, str, datetime]:
        """
        生成刷新令牌 / Generate refresh token
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            tuple: (token, token_hash, expiration) 令牌、令牌哈希、过期时间
        """
        now = datetime.now(timezone.utc)
        exp = now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        
        # 生成随机令牌 / Generate random token
        token = secrets.token_urlsafe(64)
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        
        return token, token_hash, exp
    
    def validate_access_token(self, token: str) -> TokenPayload:
        """
        验证访问令牌 / Validate access token
        
        Args:
            token: JWT令牌 / JWT token
            
        Returns:
            TokenPayload: 令牌载荷 / Token payload
            
        Raises:
            TokenError: 令牌无效或已过期 / Token invalid or expired
        """
        try:
            payload = jwt.decode(
                token,
                self._secret_key,
                algorithms=[JWT_ALGORITHM],
                issuer=self._issuer
            )
            
            jti = payload.get("jti")
            
            # 检查黑名单 / Check blacklist
            if jti and jti in self._blacklist:
                raise TokenError(
                    "Token has been revoked / 令牌已被撤销",
                    AuthErrorCode.TOKEN_REVOKED
                )
            
            # 检查用户是否被禁用 / Check if user is disabled
            user_id = payload.get("sub")
            if user_id and self._is_user_revoked(user_id):
                raise TokenError(
                    "User session has been invalidated / 用户会话已失效",
                    AuthErrorCode.TOKEN_REVOKED
                )
            
            return TokenPayload(
                sub=payload["sub"],
                username=payload["username"],
                role=Role(payload["role"]),
                exp=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
                iat=datetime.fromtimestamp(payload["iat"], tz=timezone.utc),
                jti=payload["jti"]
            )
            
        except jwt.ExpiredSignatureError:
            raise TokenError(
                "Token has expired / 令牌已过期",
                AuthErrorCode.TOKEN_EXPIRED
            )
        except jwt.InvalidIssuerError:
            raise TokenError(
                "Invalid token issuer / 令牌发行者无效",
                AuthErrorCode.TOKEN_INVALID
            )
        except jwt.InvalidTokenError as e:
            raise TokenError(
                f"Invalid token / 令牌无效: {str(e)}",
                AuthErrorCode.TOKEN_INVALID
            )
    
    def revoke_token(self, jti: str, exp: datetime) -> bool:
        """
        撤销令牌 / Revoke token
        
        将令牌加入黑名单
        Adds token to blacklist
        
        Args:
            jti: 令牌ID / Token ID
            exp: 过期时间 / Expiration time
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        self._blacklist[jti] = exp
        self._cleanup_blacklist()
        return True
    
    def revoke_all_user_tokens(self, user_id: str) -> bool:
        """
        撤销用户所有令牌 / Revoke all user tokens
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        if user_id in self._user_tokens:
            now = datetime.now(timezone.utc)
            exp = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
            for jti in self._user_tokens[user_id]:
                self._blacklist[jti] = exp
            self._user_tokens[user_id] = []
        return True
    
    def _is_user_revoked(self, user_id: str) -> bool:
        """
        检查用户是否被撤销 / Check if user is revoked
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            bool: 是否被撤销 / Whether revoked
        """
        # 检查用户的所有令牌是否都在黑名单中
        # Check if all user tokens are in blacklist
        if user_id in self._user_tokens:
            tokens = self._user_tokens[user_id]
            if tokens and all(jti in self._blacklist for jti in tokens):
                return True
        return False
    
    def _cleanup_blacklist(self) -> None:
        """
        清理过期的黑名单条目 / Cleanup expired blacklist entries
        """
        now = datetime.now(timezone.utc)
        expired = [jti for jti, exp in self._blacklist.items() if exp < now]
        for jti in expired:
            del self._blacklist[jti]
    
    def is_token_blacklisted(self, jti: str) -> bool:
        """
        检查令牌是否在黑名单中 / Check if token is blacklisted
        
        Args:
            jti: 令牌ID / Token ID
            
        Returns:
            bool: 是否在黑名单中 / Whether in blacklist
        """
        return jti in self._blacklist


class AuthService(IAuthService):
    """
    认证服务实现 / Auth Service Implementation
    
    处理用户登录、登出、令牌刷新等认证操作
    Handles user login, logout, token refresh and other auth operations
    """
    
    def __init__(
        self,
        secret_key: str,
        user_repository: Optional[Any] = None,
        token_repository: Optional[Any] = None
    ):
        """
        初始化认证服务 / Initialize auth service
        
        Args:
            secret_key: JWT签名密钥 / JWT signing secret
            user_repository: 用户数据仓库 / User repository
            token_repository: 令牌数据仓库 / Token repository
        """
        self._token_manager = TokenManager(secret_key)
        self._user_repository = user_repository
        self._token_repository = token_repository
        self._password_hasher = PasswordHasher()
        
        # 内存存储 (生产环境应使用数据库)
        # In-memory storage (use database in production)
        self._users: Dict[str, Dict[str, Any]] = {}
        self._refresh_tokens: Dict[str, Dict[str, Any]] = {}
    
    async def login(self, username: str, password: str) -> TokenPair:
        """
        用户登录 / User login
        
        验证凭证并返回令牌对
        Validates credentials and returns token pair
        """
        # 查找用户 / Find user
        user_data = self._find_user_by_username(username)
        
        if not user_data:
            # 不透露用户是否存在 / Don't reveal if user exists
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
                user_data["status"] = UserStatus.ACTIVE.value
                user_data["failed_login_attempts"] = 0
                user_data["locked_until"] = None
        
        # 验证密码 / Verify password
        if not self._password_hasher.verify_password(
            password, user_data.get("password_hash", "")
        ):
            # 增加失败次数 / Increment failed attempts
            await self._handle_failed_login(user_data)
            raise AuthenticationError()
        
        # 重置失败次数 / Reset failed attempts
        user_data["failed_login_attempts"] = 0
        user_data["last_login"] = datetime.now(timezone.utc)
        
        # 生成令牌 / Generate tokens
        user_id = user_data["id"]
        role = Role(user_data["role"])
        
        access_token, jti, exp = self._token_manager.generate_access_token(
            user_id, username, role
        )
        refresh_token, token_hash, refresh_exp = self._token_manager.generate_refresh_token(
            user_id
        )
        
        # 存储刷新令牌 / Store refresh token
        self._refresh_tokens[token_hash] = {
            "user_id": user_id,
            "expires_at": refresh_exp,
            "revoked_at": None,
            "created_at": datetime.now(timezone.utc)
        }
        
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    
    async def logout(self, refresh_token: str) -> bool:
        """
        用户登出 / User logout
        
        使刷新令牌失效
        Invalidates refresh token
        """
        token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        
        if token_hash in self._refresh_tokens:
            self._refresh_tokens[token_hash]["revoked_at"] = datetime.now(timezone.utc)
            return True
        
        return False
    
    async def refresh_token(self, refresh_token: str) -> TokenPair:
        """
        刷新令牌 / Refresh token
        
        使用刷新令牌获取新的令牌对
        Gets new token pair using refresh token
        """
        token_hash = hashlib.sha256(refresh_token.encode()).hexdigest()
        
        token_data = self._refresh_tokens.get(token_hash)
        
        if not token_data:
            raise TokenError(
                "Invalid refresh token / 刷新令牌无效",
                AuthErrorCode.REFRESH_TOKEN_INVALID
            )
        
        # 检查是否已撤销 / Check if revoked
        if token_data.get("revoked_at"):
            raise TokenError(
                "Refresh token has been revoked / 刷新令牌已被撤销",
                AuthErrorCode.REFRESH_TOKEN_INVALID
            )
        
        # 检查是否过期 / Check if expired
        if datetime.now(timezone.utc) > token_data["expires_at"]:
            raise TokenError(
                "Refresh token has expired / 刷新令牌已过期",
                AuthErrorCode.REFRESH_TOKEN_EXPIRED
            )
        
        # 获取用户信息 / Get user info
        user_id = token_data["user_id"]
        user_data = self._users.get(user_id)
        
        if not user_data:
            raise TokenError(
                "User not found / 用户不存在",
                AuthErrorCode.TOKEN_INVALID
            )
        
        # 检查用户状态 / Check user status
        if user_data.get("status") != UserStatus.ACTIVE.value:
            raise TokenError(
                "User account is not active / 用户账户未激活",
                AuthErrorCode.TOKEN_INVALID
            )
        
        # 撤销旧的刷新令牌 / Revoke old refresh token
        token_data["revoked_at"] = datetime.now(timezone.utc)
        
        # 生成新令牌 / Generate new tokens
        username = user_data["username"]
        role = Role(user_data["role"])
        
        access_token, jti, exp = self._token_manager.generate_access_token(
            user_id, username, role
        )
        new_refresh_token, new_token_hash, refresh_exp = self._token_manager.generate_refresh_token(
            user_id
        )
        
        # 存储新的刷新令牌 / Store new refresh token
        self._refresh_tokens[new_token_hash] = {
            "user_id": user_id,
            "expires_at": refresh_exp,
            "revoked_at": None,
            "created_at": datetime.now(timezone.utc)
        }
        
        return TokenPair(
            access_token=access_token,
            refresh_token=new_refresh_token,
            expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    
    async def validate_token(self, token: str) -> TokenPayload:
        """
        验证令牌 / Validate token
        """
        payload = self._token_manager.validate_access_token(token)
        
        # 额外检查用户状态 / Additional user status check
        user_data = self._users.get(payload.sub)
        if user_data and user_data.get("status") != UserStatus.ACTIVE.value:
            raise TokenError(
                "User account is not active / 用户账户未激活",
                AuthErrorCode.TOKEN_INVALID
            )
        
        return payload
    
    async def revoke_token(self, token: str) -> bool:
        """
        撤销令牌 / Revoke token
        """
        try:
            payload = jwt.decode(
                token,
                self._token_manager._secret_key,
                algorithms=[JWT_ALGORITHM],
                options={"verify_exp": False}
            )
            jti = payload.get("jti")
            exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
            
            if jti:
                return self._token_manager.revoke_token(jti, exp)
            return False
        except jwt.InvalidTokenError:
            return False
    
    async def revoke_all_user_tokens(self, user_id: str) -> bool:
        """
        撤销用户所有令牌 / Revoke all user tokens
        """
        # 撤销所有访问令牌 / Revoke all access tokens
        self._token_manager.revoke_all_user_tokens(user_id)
        
        # 撤销所有刷新令牌 / Revoke all refresh tokens
        now = datetime.now(timezone.utc)
        for token_hash, token_data in self._refresh_tokens.items():
            if token_data["user_id"] == user_id and not token_data.get("revoked_at"):
                token_data["revoked_at"] = now
        
        return True
    
    async def _handle_failed_login(self, user_data: Dict[str, Any]) -> None:
        """
        处理登录失败 / Handle failed login
        
        增加失败次数，必要时锁定账户
        Increments failed attempts, locks account if necessary
        """
        user_data["failed_login_attempts"] = user_data.get("failed_login_attempts", 0) + 1
        
        if user_data["failed_login_attempts"] >= MAX_FAILED_LOGIN_ATTEMPTS:
            user_data["status"] = UserStatus.LOCKED.value
            user_data["locked_until"] = datetime.now(timezone.utc) + timedelta(
                minutes=ACCOUNT_LOCKOUT_MINUTES
            )
    
    def _find_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """
        根据用户名查找用户 / Find user by username
        """
        for user_data in self._users.values():
            if user_data.get("username") == username and not user_data.get("deleted_at"):
                return user_data
        return None
    
    def register_user(self, user_data: Dict[str, Any]) -> None:
        """
        注册用户到内存存储 / Register user to in-memory storage
        
        用于测试和初始化
        For testing and initialization
        """
        self._users[user_data["id"]] = user_data
    
    def get_user_data(self, user_id: str) -> Optional[Dict[str, Any]]:
        """
        获取用户数据 / Get user data
        """
        return self._users.get(user_id)


class UserService(IUserService):
    """
    用户服务实现 / User Service Implementation
    
    处理用户CRUD操作和角色管理
    Handles user CRUD operations and role management
    """
    
    def __init__(self, auth_service: AuthService):
        """
        初始化用户服务 / Initialize user service
        
        Args:
            auth_service: 认证服务实例 / Auth service instance
        """
        self._auth_service = auth_service
        self._password_hasher = PasswordHasher()
    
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
        if self._auth_service._find_user_by_username(username):
            raise UserError(
                "Username already exists / 用户名已存在",
                AuthErrorCode.USER_EXISTS
            )
        
        # 检查邮箱是否存在 / Check if email exists
        for user_data in self._auth_service._users.values():
            if user_data.get("email") == email and not user_data.get("deleted_at"):
                raise UserError(
                    "Email already exists / 邮箱已存在",
                    AuthErrorCode.USER_EXISTS
                )
        
        now = datetime.now(timezone.utc)
        user_id = str(uuid.uuid4())
        
        user_data = {
            "id": user_id,
            "username": username,
            "email": email,
            "password_hash": self._password_hasher.hash_password(password),
            "role": role.value,
            "status": UserStatus.ACTIVE.value,
            "failed_login_attempts": 0,
            "locked_until": None,
            "last_login": None,
            "created_at": now,
            "updated_at": now,
            "deleted_at": None
        }
        
        self._auth_service.register_user(user_data)
        
        return User(
            id=user_id,
            username=username,
            email=email,
            role=role,
            status=UserStatus.ACTIVE,
            created_at=now,
            updated_at=now
        )
    
    async def get_user(self, user_id: str) -> Optional[User]:
        """
        获取用户 / Get user
        """
        user_data = self._auth_service.get_user_data(user_id)
        
        if not user_data or user_data.get("deleted_at"):
            return None
        
        return self._to_user(user_data)
    
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """
        根据用户名获取用户 / Get user by username
        """
        user_data = self._auth_service._find_user_by_username(username)
        
        if not user_data:
            return None
        
        return self._to_user(user_data)
    
    async def update_user(
        self,
        user_id: str,
        email: Optional[str] = None,
        password: Optional[str] = None
    ) -> User:
        """
        更新用户 / Update user
        """
        user_data = self._auth_service.get_user_data(user_id)
        
        if not user_data or user_data.get("deleted_at"):
            raise UserError(
                "User not found / 用户不存在",
                AuthErrorCode.USER_NOT_FOUND
            )
        
        if email:
            # 检查邮箱是否被其他用户使用 / Check if email is used by other user
            for uid, data in self._auth_service._users.items():
                if uid != user_id and data.get("email") == email and not data.get("deleted_at"):
                    raise UserError(
                        "Email already exists / 邮箱已存在",
                        AuthErrorCode.USER_EXISTS
                    )
            user_data["email"] = email
        
        if password:
            user_data["password_hash"] = self._password_hasher.hash_password(password)
        
        user_data["updated_at"] = datetime.now(timezone.utc)
        
        return self._to_user(user_data)
    
    async def disable_user(self, user_id: str) -> bool:
        """
        禁用用户 / Disable user
        """
        user_data = self._auth_service.get_user_data(user_id)
        
        if not user_data or user_data.get("deleted_at"):
            raise UserError(
                "User not found / 用户不存在",
                AuthErrorCode.USER_NOT_FOUND
            )
        
        user_data["status"] = UserStatus.DISABLED.value
        user_data["updated_at"] = datetime.now(timezone.utc)
        
        # 使所有会话失效 / Invalidate all sessions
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
        user_data = self._auth_service.get_user_data(user_id)
        
        if not user_data or user_data.get("deleted_at"):
            raise UserError(
                "User not found / 用户不存在",
                AuthErrorCode.USER_NOT_FOUND
            )
        
        user_data["status"] = UserStatus.ACTIVE.value
        user_data["failed_login_attempts"] = 0
        user_data["locked_until"] = None
        user_data["updated_at"] = datetime.now(timezone.utc)
        
        return True
    
    async def delete_user(self, user_id: str) -> bool:
        """
        删除用户(软删除) / Delete user (soft delete)
        """
        user_data = self._auth_service.get_user_data(user_id)
        
        if not user_data or user_data.get("deleted_at"):
            raise UserError(
                "User not found / 用户不存在",
                AuthErrorCode.USER_NOT_FOUND
            )
        
        user_data["deleted_at"] = datetime.now(timezone.utc)
        user_data["updated_at"] = datetime.now(timezone.utc)
        
        # 使所有会话失效 / Invalidate all sessions
        await self._auth_service.revoke_all_user_tokens(user_id)
        
        return True
    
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
        # 过滤用户 / Filter users
        filtered_users = []
        for user_data in self._auth_service._users.values():
            # 排除已删除的用户 / Exclude deleted users
            if user_data.get("deleted_at"):
                continue
            
            # 按角色过滤 / Filter by role
            if role and user_data.get("role") != role.value:
                continue
            
            # 按状态过滤 / Filter by status
            if status and user_data.get("status") != status:
                continue
            
            filtered_users.append(self._to_user(user_data))
        
        # 分页 / Pagination
        total = len(filtered_users)
        start = (page - 1) * page_size
        end = start + page_size
        items = filtered_users[start:end]
        
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "has_next": end < total,
            "has_prev": page > 1
        }
    
    async def assign_role(self, user_id: str, role: Role) -> User:
        """
        分配角色 / Assign role
        """
        user_data = self._auth_service.get_user_data(user_id)
        
        if not user_data or user_data.get("deleted_at"):
            raise UserError(
                "User not found / 用户不存在",
                AuthErrorCode.USER_NOT_FOUND
            )
        
        user_data["role"] = role.value
        user_data["updated_at"] = datetime.now(timezone.utc)
        
        return self._to_user(user_data)
    
    def _to_user(self, user_data: Dict[str, Any]) -> User:
        """
        转换为User对象 / Convert to User object
        """
        return User(
            id=user_data["id"],
            username=user_data["username"],
            email=user_data["email"],
            role=Role(user_data["role"]),
            status=UserStatus(user_data["status"]),
            created_at=user_data["created_at"],
            updated_at=user_data["updated_at"],
            last_login=user_data.get("last_login"),
            failed_login_attempts=user_data.get("failed_login_attempts", 0),
            locked_until=user_data.get("locked_until"),
            deleted_at=user_data.get("deleted_at")
        )


class PermissionService(IPermissionService):
    """
    权限服务实现 / Permission Service Implementation
    
    处理权限检查和角色权限管理
    Handles permission checking and role permission management
    """
    
    def __init__(self, auth_service: AuthService):
        """
        初始化权限服务 / Initialize permission service
        
        Args:
            auth_service: 认证服务实例 / Auth service instance
        """
        self._auth_service = auth_service
        # 动态权限存储 (可覆盖默认权限)
        # Dynamic permission storage (can override default permissions)
        self._custom_permissions: Dict[Role, List[Permission]] = {}
    
    async def check_permission(
        self,
        user_id: str,
        resource: str,
        action: str,
        resource_owner_id: Optional[str] = None
    ) -> bool:
        """
        检查权限 / Check permission
        """
        user_data = self._auth_service.get_user_data(user_id)
        
        if not user_data or user_data.get("deleted_at"):
            return False
        
        if user_data.get("status") != UserStatus.ACTIVE.value:
            return False
        
        role = Role(user_data["role"])
        permissions = await self.get_role_permissions(role)
        
        action_enum = Action(action) if action in [a.value for a in Action] else None
        if not action_enum:
            return False
        
        for perm in permissions:
            # 检查通配符权限 / Check wildcard permission
            if perm.resource == "*" and perm.action == action_enum:
                return True
            
            # 检查具体资源权限 / Check specific resource permission
            if perm.resource == resource and perm.action == action_enum:
                # 检查范围 / Check scope
                if perm.scope == "all":
                    return True
                elif perm.scope == "own":
                    # 如果是自己的资源或未指定所有者 / If own resource or no owner specified
                    if resource_owner_id is None or resource_owner_id == user_id:
                        return True
        
        return False
    
    async def get_role_permissions(self, role: Role) -> List[Permission]:
        """
        获取角色权限 / Get role permissions
        """
        # 优先返回自定义权限 / Return custom permissions first
        if role in self._custom_permissions:
            return self._custom_permissions[role].copy()
        
        # 返回默认权限 / Return default permissions
        return ROLE_PERMISSIONS.get(role, []).copy()
    
    async def assign_permission(self, role: Role, permission: Permission) -> bool:
        """
        分配权限 / Assign permission
        """
        if role not in self._custom_permissions:
            # 复制默认权限 / Copy default permissions
            self._custom_permissions[role] = ROLE_PERMISSIONS.get(role, []).copy()
        
        # 检查是否已存在 / Check if already exists
        if permission not in self._custom_permissions[role]:
            self._custom_permissions[role].append(permission)
        
        return True
    
    async def revoke_permission(self, role: Role, permission: Permission) -> bool:
        """
        撤销权限 / Revoke permission
        """
        if role not in self._custom_permissions:
            # 复制默认权限 / Copy default permissions
            self._custom_permissions[role] = ROLE_PERMISSIONS.get(role, []).copy()
        
        # 移除权限 / Remove permission
        if permission in self._custom_permissions[role]:
            self._custom_permissions[role].remove(permission)
            return True
        
        return False
    
    async def initialize_default_roles(self) -> bool:
        """
        初始化默认角色 / Initialize default roles
        """
        # 默认角色已在ROLE_PERMISSIONS中定义
        # Default roles are already defined in ROLE_PERMISSIONS
        return True


class AuditService(IAuditService):
    """
    审计服务实现 / Audit Service Implementation
    
    处理审计日志的记录、查询和导出
    Handles audit log recording, querying, and exporting
    """
    
    def __init__(self):
        """
        初始化审计服务 / Initialize audit service
        """
        # 内存存储 (生产环境应使用数据库)
        # In-memory storage (use database in production)
        self._logs: List[AuditEntry] = []
    
    async def log_action(self, audit_entry: AuditEntry) -> str:
        """
        记录操作 / Log action
        """
        self._logs.append(audit_entry)
        return audit_entry.id
    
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
        """
        # 过滤日志 / Filter logs
        filtered_logs = []
        for log in self._logs:
            # 按用户过滤 / Filter by user
            if user_id and log.user_id != user_id:
                continue
            
            # 按操作过滤 / Filter by action
            if action and log.action != action:
                continue
            
            # 按资源过滤 / Filter by resource
            if resource and log.resource != resource:
                continue
            
            # 按时间范围过滤 / Filter by time range
            if start_time and log.timestamp < start_time:
                continue
            if end_time and log.timestamp > end_time:
                continue
            
            filtered_logs.append(log)
        
        # 按时间倒序排序 / Sort by time descending
        filtered_logs.sort(key=lambda x: x.timestamp, reverse=True)
        
        # 分页 / Pagination
        total = len(filtered_logs)
        start = (page - 1) * page_size
        end = start + page_size
        items = filtered_logs[start:end]
        
        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "has_next": end < total,
            "has_prev": page > 1
        }
    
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
        """
        import csv
        import io
        import json
        
        # 获取所有匹配的日志 / Get all matching logs
        result = await self.query_logs(
            page=1,
            page_size=100000,  # 获取所有 / Get all
            user_id=user_id,
            action=action,
            resource=resource,
            start_time=start_time,
            end_time=end_time
        )
        
        logs = result["items"]
        
        if format.lower() == "json":
            # 导出为JSON / Export as JSON
            data = []
            for log in logs:
                data.append({
                    "id": log.id,
                    "user_id": log.user_id,
                    "username": log.username,
                    "action": log.action,
                    "resource": log.resource,
                    "resource_id": log.resource_id,
                    "request_method": log.request_method,
                    "request_path": log.request_path,
                    "response_status": log.response_status,
                    "ip_address": log.ip_address,
                    "timestamp": log.timestamp.isoformat(),
                    "duration_ms": log.duration_ms
                })
            return json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8')
        
        elif format.lower() == "csv":
            # 导出为CSV / Export as CSV
            output = io.StringIO()
            writer = csv.writer(output)
            
            # 写入表头 / Write header
            writer.writerow([
                "id", "user_id", "username", "action", "resource",
                "resource_id", "request_method", "request_path",
                "response_status", "ip_address", "timestamp", "duration_ms"
            ])
            
            # 写入数据 / Write data
            for log in logs:
                writer.writerow([
                    log.id,
                    log.user_id,
                    log.username,
                    log.action,
                    log.resource,
                    log.resource_id,
                    log.request_method,
                    log.request_path,
                    log.response_status,
                    log.ip_address,
                    log.timestamp.isoformat(),
                    log.duration_ms
                ])
            
            return output.getvalue().encode('utf-8')
        
        else:
            raise ValueError(f"Unsupported format: {format}")
