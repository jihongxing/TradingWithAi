"""
认证服务数据模型 / Auth Service Data Models

定义角色、权限、用户、令牌等核心数据结构
Defines core data structures for roles, permissions, users, tokens
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum


class Role(str, Enum):
    """
    角色枚举 / Role Enum
    
    定义系统中的五种角色
    Defines five roles in the system
    """
    RESEARCHER = "researcher"      # 研究员 / Researcher
    TRADER = "trader"              # 交易员 / Trader
    RISK_MANAGER = "risk_manager"  # 风控员 / Risk Manager
    AUDITOR = "auditor"            # 审计员 / Auditor
    ADMIN = "admin"                # 管理员 / Administrator


class UserStatus(str, Enum):
    """
    用户状态枚举 / User Status Enum
    
    定义用户账户的三种状态
    Defines three states of user account
    """
    ACTIVE = "active"      # 活跃 / Active
    DISABLED = "disabled"  # 禁用 / Disabled
    LOCKED = "locked"      # 锁定 / Locked


class Action(str, Enum):
    """
    操作类型枚举 / Action Type Enum
    
    定义资源上可执行的操作类型
    Defines action types that can be performed on resources
    """
    CREATE = "create"    # 创建 / Create
    READ = "read"        # 读取 / Read
    UPDATE = "update"    # 更新 / Update
    DELETE = "delete"    # 删除 / Delete
    EXECUTE = "execute"  # 执行 / Execute


@dataclass
class Permission:
    """
    权限定义 / Permission Definition
    
    描述对特定资源的操作权限
    Describes permission to perform action on specific resource
    
    Attributes:
        resource: 资源名称 / Resource name (e.g., strategies, backtests)
        action: 操作类型 / Action type
        scope: 权限范围 / Permission scope (own, all)
    """
    resource: str
    action: Action
    scope: str = "*"  # "own" = 仅自己的资源, "all" = 所有资源
    
    def __hash__(self) -> int:
        return hash((self.resource, self.action, self.scope))
    
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Permission):
            return False
        return (
            self.resource == other.resource
            and self.action == other.action
            and self.scope == other.scope
        )


@dataclass
class User:
    """
    用户实体 / User Entity
    
    表示系统中的用户
    Represents a user in the system
    
    Attributes:
        id: 用户唯一标识 / User unique identifier
        username: 用户名 / Username
        email: 邮箱 / Email
        role: 角色 / Role
        status: 状态 / Status
        created_at: 创建时间 / Creation time
        updated_at: 更新时间 / Update time
        last_login: 最后登录时间 / Last login time
        failed_login_attempts: 失败登录次数 / Failed login attempts
        locked_until: 锁定截止时间 / Locked until time
    """
    id: str
    username: str
    email: str
    role: Role
    status: UserStatus
    created_at: datetime
    updated_at: datetime
    last_login: Optional[datetime] = None
    failed_login_attempts: int = 0
    locked_until: Optional[datetime] = None
    deleted_at: Optional[datetime] = None


@dataclass
class TokenPair:
    """
    令牌对 / Token Pair
    
    包含访问令牌和刷新令牌
    Contains access token and refresh token
    
    Attributes:
        access_token: 访问令牌 / Access token
        refresh_token: 刷新令牌 / Refresh token
        token_type: 令牌类型 / Token type
        expires_in: 过期时间(秒) / Expiration time in seconds
    """
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int = 900  # 15 minutes


@dataclass
class TokenPayload:
    """
    令牌载荷 / Token Payload
    
    JWT令牌中包含的声明信息
    Claims contained in JWT token
    
    Attributes:
        sub: 用户ID / User ID
        username: 用户名 / Username
        role: 角色 / Role
        exp: 过期时间 / Expiration time
        iat: 签发时间 / Issued at time
        jti: 令牌唯一标识 / Token unique identifier
    """
    sub: str           # user_id
    username: str
    role: Role
    exp: datetime
    iat: datetime
    jti: str           # token id


@dataclass
class AuditEntry:
    """
    审计条目 / Audit Entry
    
    记录用户操作的审计日志
    Records audit log of user operations
    
    Attributes:
        id: 条目ID / Entry ID
        user_id: 用户ID / User ID
        username: 用户名 / Username
        action: 操作类型 / Action type
        resource: 资源类型 / Resource type
        resource_id: 资源ID / Resource ID
        request_method: HTTP方法 / HTTP method
        request_path: 请求路径 / Request path
        request_body: 请求体 / Request body
        response_status: 响应状态码 / Response status code
        ip_address: IP地址 / IP address
        user_agent: 用户代理 / User agent
        timestamp: 时间戳 / Timestamp
        duration_ms: 耗时(毫秒) / Duration in milliseconds
    """
    id: str
    user_id: Optional[str]
    username: Optional[str]
    action: str
    resource: str
    resource_id: Optional[str]
    request_method: str
    request_path: str
    request_body: Optional[Dict[str, Any]]
    response_status: int
    ip_address: str
    user_agent: str
    timestamp: datetime
    duration_ms: float


# 角色权限矩阵 / Role Permission Matrix
# 定义每个角色拥有的权限列表
# Defines the list of permissions for each role
ROLE_PERMISSIONS: Dict[Role, List[Permission]] = {
    Role.RESEARCHER: [
        # 策略管理 - 仅自己的 / Strategy management - own only
        Permission("strategies", Action.CREATE, "own"),
        Permission("strategies", Action.READ, "own"),
        Permission("strategies", Action.UPDATE, "own"),
        Permission("strategies", Action.DELETE, "own"),
        # 回测管理 - 仅自己的 / Backtest management - own only
        Permission("backtests", Action.CREATE, "own"),
        Permission("backtests", Action.READ, "own"),
        Permission("backtests", Action.DELETE, "own"),
        # 模型和数据 - 只读 / Models and data - read only
        Permission("models", Action.READ, "all"),
        Permission("data", Action.READ, "all"),
    ],
    Role.TRADER: [
        # 策略 - 只读所有 / Strategies - read all
        Permission("strategies", Action.READ, "all"),
        # 交易管理 - 仅自己的 / Trading management - own only
        Permission("trading", Action.CREATE, "own"),
        Permission("trading", Action.READ, "own"),
        Permission("trading", Action.UPDATE, "own"),
        # 持仓和订单 / Positions and orders
        Permission("positions", Action.READ, "own"),
        Permission("orders", Action.CREATE, "own"),
        Permission("orders", Action.READ, "own"),
    ],
    Role.RISK_MANAGER: [
        # 风控规则管理 / Risk rules management
        Permission("risk_rules", Action.CREATE, "all"),
        Permission("risk_rules", Action.READ, "all"),
        Permission("risk_rules", Action.UPDATE, "all"),
        # 风险事件和持仓 - 只读 / Risk events and positions - read only
        Permission("risk_events", Action.READ, "all"),
        Permission("positions", Action.READ, "all"),
        Permission("trading", Action.READ, "all"),
    ],
    Role.AUDITOR: [
        # 审计日志 - 只读 / Audit logs - read only
        Permission("audit_logs", Action.READ, "all"),
        # 其他资源 - 只读 / Other resources - read only
        Permission("strategies", Action.READ, "all"),
        Permission("backtests", Action.READ, "all"),
        Permission("trading", Action.READ, "all"),
    ],
    Role.ADMIN: [
        # 管理员拥有所有权限 / Admin has all permissions
        Permission("*", Action.CREATE, "all"),
        Permission("*", Action.READ, "all"),
        Permission("*", Action.UPDATE, "all"),
        Permission("*", Action.DELETE, "all"),
        Permission("*", Action.EXECUTE, "all"),
        # 用户管理 / User management
        Permission("users", Action.CREATE, "all"),
        Permission("users", Action.READ, "all"),
        Permission("users", Action.UPDATE, "all"),
        Permission("users", Action.DELETE, "all"),
    ],
}
