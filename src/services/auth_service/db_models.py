"""
认证服务数据库模型 / Auth Service Database Models

定义用户和刷新令牌的ORM模型
Defines ORM models for users and refresh tokens
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Boolean, Integer, DateTime, Text,
    Index, CheckConstraint
)
from sqlalchemy.dialects.postgresql import UUID

from src.core.database import Base


class UserModel(Base):
    """
    用户表ORM模型 / User Table ORM Model
    
    存储用户认证和基本信息
    Stores user authentication and basic information
    """
    __tablename__ = "users"
    
    # 主键 / Primary key
    id = Column(
        UUID(as_uuid=True), 
        primary_key=True, 
        default=uuid.uuid4,
        comment="用户ID / User ID"
    )
    
    # 基本信息 / Basic information
    username = Column(
        String(50), 
        unique=True, 
        nullable=False, 
        index=True,
        comment="用户名 / Username"
    )
    email = Column(
        String(255), 
        unique=True, 
        nullable=False,
        comment="邮箱 / Email"
    )
    password_hash = Column(
        String(255), 
        nullable=False,
        comment="密码哈希 / Password hash"
    )
    
    # 角色和状态 / Role and status
    role = Column(
        String(20), 
        nullable=False, 
        default="researcher",
        comment="角色 / Role"
    )
    status = Column(
        String(20), 
        nullable=False, 
        default="active",
        comment="状态 / Status"
    )
    
    # 登录安全 / Login security
    failed_login_attempts = Column(
        Integer, 
        nullable=False, 
        default=0,
        comment="失败登录次数 / Failed login attempts"
    )
    locked_until = Column(
        DateTime(timezone=True), 
        nullable=True,
        comment="锁定截止时间 / Locked until"
    )
    last_login = Column(
        DateTime(timezone=True), 
        nullable=True,
        comment="最后登录时间 / Last login time"
    )
    
    # 时间戳 / Timestamps
    created_at = Column(
        DateTime(timezone=True), 
        nullable=False, 
        default=lambda: datetime.now(timezone.utc),
        comment="创建时间 / Created at"
    )
    updated_at = Column(
        DateTime(timezone=True), 
        nullable=False, 
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        comment="更新时间 / Updated at"
    )
    deleted_at = Column(
        DateTime(timezone=True), 
        nullable=True,
        comment="删除时间(软删除) / Deleted at (soft delete)"
    )
    
    # 乐观锁 / Optimistic lock
    version = Column(
        Integer, 
        nullable=False, 
        default=1,
        comment="版本号 / Version"
    )
    
    # 约束 / Constraints
    # Note: Constraints match existing migration 002_create_auth_tables.py
    # 注意：约束与现有迁移 002_create_auth_tables.py 匹配
    __table_args__ = (
        CheckConstraint(
            "role IN ('researcher', 'trader', 'risk_manager', 'auditor', 'admin')",
            name="chk_users_role"
        ),
        CheckConstraint(
            "status IN ('active', 'disabled', 'locked')",
            name="chk_users_status"
        ),
        {"comment": "用户表 / Users table"}
    )
    
    def __repr__(self) -> str:
        return f"<User(id={self.id}, username={self.username}, role={self.role})>"


class RefreshTokenModel(Base):
    """
    刷新令牌表ORM模型 / Refresh Token Table ORM Model
    
    存储用户的刷新令牌
    Stores user refresh tokens
    
    Note: Matches existing migration 002_create_auth_tables.py
    注意：与现有迁移 002_create_auth_tables.py 匹配
    """
    __tablename__ = "refresh_tokens"
    
    # 主键 / Primary key
    id = Column(
        UUID(as_uuid=True), 
        primary_key=True, 
        default=uuid.uuid4,
        comment="令牌ID / Token ID"
    )
    
    # 关联用户 / Associated user
    user_id = Column(
        UUID(as_uuid=True), 
        nullable=False, 
        index=True,
        comment="用户ID / User ID"
    )
    
    # 令牌信息 / Token information
    token_hash = Column(
        String(255), 
        unique=True, 
        nullable=False,
        comment="令牌哈希 / Token hash"
    )
    expires_at = Column(
        DateTime(timezone=True), 
        nullable=False,
        comment="过期时间 / Expires at"
    )
    
    # 撤销时间 (NULL表示未撤销) / Revoked at (NULL means not revoked)
    revoked_at = Column(
        DateTime(timezone=True), 
        nullable=True,
        comment="撤销时间 / Revoked at"
    )
    
    # 时间戳 / Timestamps
    created_at = Column(
        DateTime(timezone=True), 
        nullable=False, 
        default=lambda: datetime.now(timezone.utc),
        comment="创建时间 / Created at"
    )
    
    __table_args__ = (
        {"comment": "刷新令牌表 / Refresh tokens table"}
    )
    
    def __repr__(self) -> str:
        return f"<RefreshToken(id={self.id}, user_id={self.user_id}, revoked={self.revoked})>"
