"""
认证服务数据仓库 / Auth Service Repository

实现用户和令牌的数据库操作
Implements database operations for users and tokens
"""
import hashlib
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from uuid import UUID

from sqlalchemy import select, update, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_async_session
from src.services.auth_service.db_models import UserModel, RefreshTokenModel
from src.services.auth_service.models import Role, UserStatus, User


class UserRepository:
    """
    用户数据仓库 / User Repository
    
    处理用户相关的数据库操作
    Handles database operations for users
    """
    
    def __init__(self, session: Optional[AsyncSession] = None):
        """
        初始化用户仓库 / Initialize user repository
        
        Args:
            session: 可选的数据库会话 / Optional database session
        """
        self._session = session
    
    async def _get_session(self) -> AsyncSession:
        """
        获取数据库会话 / Get database session
        """
        if self._session:
            return self._session
        # 创建新会话 / Create new session
        async with get_async_session() as session:
            return session
    
    async def create(
        self,
        username: str,
        email: str,
        password_hash: str,
        role: Role = Role.RESEARCHER
    ) -> User:
        """
        创建用户 / Create user
        
        Args:
            username: 用户名 / Username
            email: 邮箱 / Email
            password_hash: 密码哈希 / Password hash
            role: 角色 / Role
            
        Returns:
            User: 创建的用户 / Created user
        """
        async with get_async_session() as session:
            user_model = UserModel(
                username=username,
                email=email,
                password_hash=password_hash,
                role=role.value,
                status=UserStatus.ACTIVE.value,
            )
            session.add(user_model)
            await session.commit()
            await session.refresh(user_model)
            
            return self._to_user(user_model)
    
    async def get_by_id(self, user_id: str) -> Optional[User]:
        """
        根据ID获取用户 / Get user by ID
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            Optional[User]: 用户或None / User or None
        """
        async with get_async_session() as session:
            result = await session.execute(
                select(UserModel).where(
                    and_(
                        UserModel.id == UUID(user_id),
                        UserModel.deleted_at.is_(None)
                    )
                )
            )
            user_model = result.scalar_one_or_none()
            
            if user_model:
                return self._to_user(user_model)
            return None
    
    async def get_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """
        根据用户名获取用户数据 / Get user data by username
        
        返回原始字典用于密码验证
        Returns raw dict for password verification
        
        Args:
            username: 用户名 / Username
            
        Returns:
            Optional[Dict]: 用户数据或None / User data or None
        """
        async with get_async_session() as session:
            result = await session.execute(
                select(UserModel).where(
                    and_(
                        UserModel.username == username,
                        UserModel.deleted_at.is_(None)
                    )
                )
            )
            user_model = result.scalar_one_or_none()
            
            if user_model:
                return self._to_dict(user_model)
            return None
    
    async def get_by_email(self, email: str) -> Optional[User]:
        """
        根据邮箱获取用户 / Get user by email
        
        Args:
            email: 邮箱 / Email
            
        Returns:
            Optional[User]: 用户或None / User or None
        """
        async with get_async_session() as session:
            result = await session.execute(
                select(UserModel).where(
                    and_(
                        UserModel.email == email,
                        UserModel.deleted_at.is_(None)
                    )
                )
            )
            user_model = result.scalar_one_or_none()
            
            if user_model:
                return self._to_user(user_model)
            return None
    
    async def update(
        self,
        user_id: str,
        **kwargs
    ) -> Optional[User]:
        """
        更新用户 / Update user
        
        Args:
            user_id: 用户ID / User ID
            **kwargs: 要更新的字段 / Fields to update
            
        Returns:
            Optional[User]: 更新后的用户或None / Updated user or None
        """
        async with get_async_session() as session:
            # 更新时间 / Update timestamp
            kwargs["updated_at"] = datetime.now(timezone.utc)
            
            await session.execute(
                update(UserModel)
                .where(UserModel.id == UUID(user_id))
                .values(**kwargs)
            )
            await session.commit()
            
            # 获取更新后的用户 / Get updated user
            return await self.get_by_id(user_id)
    
    async def update_login_status(
        self,
        user_id: str,
        failed_attempts: int = 0,
        locked_until: Optional[datetime] = None,
        last_login: Optional[datetime] = None,
        status: Optional[str] = None
    ) -> None:
        """
        更新登录状态 / Update login status
        
        Args:
            user_id: 用户ID / User ID
            failed_attempts: 失败次数 / Failed attempts
            locked_until: 锁定截止时间 / Locked until
            last_login: 最后登录时间 / Last login
            status: 状态 / Status
        """
        async with get_async_session() as session:
            values = {
                "failed_login_attempts": failed_attempts,
                "locked_until": locked_until,
                "updated_at": datetime.now(timezone.utc),
            }
            if last_login:
                values["last_login"] = last_login
            if status:
                values["status"] = status
            
            await session.execute(
                update(UserModel)
                .where(UserModel.id == UUID(user_id))
                .values(**values)
            )
            await session.commit()
    
    async def soft_delete(self, user_id: str) -> bool:
        """
        软删除用户 / Soft delete user
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        async with get_async_session() as session:
            result = await session.execute(
                update(UserModel)
                .where(
                    and_(
                        UserModel.id == UUID(user_id),
                        UserModel.deleted_at.is_(None)
                    )
                )
                .values(
                    deleted_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc)
                )
            )
            await session.commit()
            return result.rowcount > 0
    
    async def list_users(
        self,
        page: int = 1,
        page_size: int = 20,
        role: Optional[Role] = None,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        分页获取用户列表 / Get paginated user list
        
        Args:
            page: 页码 / Page number
            page_size: 每页大小 / Page size
            role: 角色过滤 / Role filter
            status: 状态过滤 / Status filter
            
        Returns:
            Dict: 分页结果 / Paginated result
        """
        async with get_async_session() as session:
            # 构建查询条件 / Build query conditions
            conditions = [UserModel.deleted_at.is_(None)]
            if role:
                conditions.append(UserModel.role == role.value)
            if status:
                conditions.append(UserModel.status == status)
            
            # 获取总数 / Get total count
            count_result = await session.execute(
                select(func.count(UserModel.id)).where(and_(*conditions))
            )
            total = count_result.scalar()
            
            # 获取分页数据 / Get paginated data
            offset = (page - 1) * page_size
            result = await session.execute(
                select(UserModel)
                .where(and_(*conditions))
                .order_by(UserModel.created_at.desc())
                .offset(offset)
                .limit(page_size)
            )
            users = [self._to_user(u) for u in result.scalars().all()]
            
            return {
                "items": users,
                "total": total,
                "page": page,
                "page_size": page_size,
            }
    
    async def username_exists(self, username: str) -> bool:
        """
        检查用户名是否存在 / Check if username exists
        
        Args:
            username: 用户名 / Username
            
        Returns:
            bool: 是否存在 / Whether exists
        """
        async with get_async_session() as session:
            result = await session.execute(
                select(func.count(UserModel.id)).where(
                    and_(
                        UserModel.username == username,
                        UserModel.deleted_at.is_(None)
                    )
                )
            )
            return result.scalar() > 0
    
    async def email_exists(self, email: str) -> bool:
        """
        检查邮箱是否存在 / Check if email exists
        
        Args:
            email: 邮箱 / Email
            
        Returns:
            bool: 是否存在 / Whether exists
        """
        async with get_async_session() as session:
            result = await session.execute(
                select(func.count(UserModel.id)).where(
                    and_(
                        UserModel.email == email,
                        UserModel.deleted_at.is_(None)
                    )
                )
            )
            return result.scalar() > 0
    
    def _to_user(self, model: UserModel) -> User:
        """
        转换ORM模型为领域模型 / Convert ORM model to domain model
        """
        return User(
            id=str(model.id),
            username=model.username,
            email=model.email,
            role=Role(model.role),
            status=UserStatus(model.status),
            created_at=model.created_at,
            updated_at=model.updated_at,
            last_login=model.last_login,
        )
    
    def _to_dict(self, model: UserModel) -> Dict[str, Any]:
        """
        转换ORM模型为字典 / Convert ORM model to dict
        """
        return {
            "id": str(model.id),
            "username": model.username,
            "email": model.email,
            "password_hash": model.password_hash,
            "role": model.role,
            "status": model.status,
            "failed_login_attempts": model.failed_login_attempts,
            "locked_until": model.locked_until,
            "last_login": model.last_login,
            "created_at": model.created_at,
            "updated_at": model.updated_at,
        }


class RefreshTokenRepository:
    """
    刷新令牌数据仓库 / Refresh Token Repository
    
    处理刷新令牌相关的数据库操作
    Handles database operations for refresh tokens
    """
    
    async def create(
        self,
        user_id: str,
        token_hash: str,
        expires_at: datetime
    ) -> str:
        """
        创建刷新令牌 / Create refresh token
        
        Args:
            user_id: 用户ID / User ID
            token_hash: 令牌哈希 / Token hash
            expires_at: 过期时间 / Expires at
            
        Returns:
            str: 令牌ID / Token ID
        """
        async with get_async_session() as session:
            token_model = RefreshTokenModel(
                user_id=UUID(user_id),
                token_hash=token_hash,
                expires_at=expires_at,
            )
            session.add(token_model)
            await session.commit()
            await session.refresh(token_model)
            
            return str(token_model.id)
    
    async def get_by_hash(self, token_hash: str) -> Optional[Dict[str, Any]]:
        """
        根据哈希获取令牌 / Get token by hash
        
        Args:
            token_hash: 令牌哈希 / Token hash
            
        Returns:
            Optional[Dict]: 令牌数据或None / Token data or None
        """
        async with get_async_session() as session:
            result = await session.execute(
                select(RefreshTokenModel).where(
                    RefreshTokenModel.token_hash == token_hash
                )
            )
            token_model = result.scalar_one_or_none()
            
            if token_model:
                return {
                    "id": str(token_model.id),
                    "user_id": str(token_model.user_id),
                    "token_hash": token_model.token_hash,
                    "expires_at": token_model.expires_at,
                    "revoked": token_model.revoked_at is not None,  # Use revoked_at to determine revoked status
                    "revoked_at": token_model.revoked_at,
                }
            return None
    
    async def revoke(self, token_hash: str) -> bool:
        """
        撤销令牌 / Revoke token
        
        Args:
            token_hash: 令牌哈希 / Token hash
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        async with get_async_session() as session:
            result = await session.execute(
                update(RefreshTokenModel)
                .where(RefreshTokenModel.token_hash == token_hash)
                .values(
                    revoked=True,
                    revoked_at=datetime.now(timezone.utc)
                )
            )
            await session.commit()
            return result.rowcount > 0
    
    async def revoke_all_for_user(self, user_id: str) -> int:
        """
        撤销用户所有令牌 / Revoke all tokens for user
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            int: 撤销数量 / Revoked count
        """
        async with get_async_session() as session:
            result = await session.execute(
                update(RefreshTokenModel)
                .where(
                    and_(
                        RefreshTokenModel.user_id == UUID(user_id),
                        RefreshTokenModel.revoked_at.is_(None)  # Not yet revoked
                    )
                )
                .values(
                    revoked_at=datetime.now(timezone.utc)
                )
            )
            await session.commit()
            return result.rowcount
    
    async def cleanup_expired(self) -> int:
        """
        清理过期令牌 / Cleanup expired tokens
        
        Returns:
            int: 删除数量 / Deleted count
        """
        async with get_async_session() as session:
            # 删除过期超过7天的令牌 / Delete tokens expired more than 7 days
            from datetime import timedelta
            cutoff = datetime.now(timezone.utc) - timedelta(days=7)
            
            result = await session.execute(
                RefreshTokenModel.__table__.delete().where(
                    RefreshTokenModel.expires_at < cutoff
                )
            )
            await session.commit()
            return result.rowcount
