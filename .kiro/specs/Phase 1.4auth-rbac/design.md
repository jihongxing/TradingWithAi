# Design Document: User Authentication & RBAC

## Overview

用户认证与RBAC模块是AI量化投资平台的安全基础，实现JWT认证、五角色权限模型和操作审计。该模块确保系统安全性、访问控制和操作可追溯性。

User Authentication and RBAC module is the security foundation of the AI Quantitative Investment Platform, implementing JWT authentication, five-role permission model, and operation auditing. This module ensures system security, access control, and operation traceability.

### Key Design Goals

1. **安全认证** - JWT + bcrypt密码哈希，防止凭证泄露
2. **细粒度权限** - 基于角色的资源级访问控制
3. **完整审计** - 所有敏感操作可追溯，保留180天
4. **即时生效** - 权限变更立即生效，无需重新登录
5. **防暴力破解** - 账户锁定机制

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Auth & RBAC Module                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      API Layer (FastAPI)                             │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │   │
│  │  │ Auth API     │  │ User API     │  │ Audit API    │               │   │
│  │  │ /auth/*      │  │ /users/*     │  │ /audit/*     │               │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘               │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────▼───────────────────────────────────┐   │
│  │                      Middleware Layer                                │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │   │
│  │  │ Auth         │  │ Permission   │  │ Audit        │               │   │
│  │  │ Middleware   │  │ Middleware   │  │ Middleware   │               │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘               │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────▼───────────────────────────────────┐   │
│  │                      Service Layer                                   │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │   │
│  │  │ Auth         │  │ User         │  │ Audit        │               │   │
│  │  │ Service      │  │ Service      │  │ Service      │               │   │
│  │  │ • 登录/登出   │  │ • 用户CRUD   │  │ • 日志记录   │               │   │
│  │  │ • Token管理  │  │ • 角色分配   │  │ • 日志查询   │               │   │
│  │  │ • 密码验证   │  │ • 权限检查   │  │ • 日志导出   │               │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘               │   │
│  │  ┌──────────────┐  ┌──────────────┐                                 │   │
│  │  │ Token        │  │ Permission   │                                 │   │
│  │  │ Service      │  │ Service      │                                 │   │
│  │  │ • JWT生成    │  │ • 权限矩阵   │                                 │   │
│  │  │ • Token刷新  │  │ • 角色管理   │                                 │   │
│  │  │ • 黑名单管理 │  │ • 资源映射   │                                 │   │
│  │  └──────────────┘  └──────────────┘                                 │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────▼───────────────────────────────────┐   │
│  │                      Infrastructure Layer                            │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │   │
│  │  │ PostgreSQL   │  │ Redis        │  │ Vault        │               │   │
│  │  │ Users/Roles  │  │ Sessions     │  │ Secrets      │               │   │
│  │  │ Audit Logs   │  │ Token黑名单  │  │ (Optional)   │               │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘               │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Components and Interfaces

### 1. Auth Service

```python
class IAuthService(ABC):
    @abstractmethod
    async def login(self, username: str, password: str) -> TokenPair:
        """用户登录 / User login"""
        pass
    
    @abstractmethod
    async def logout(self, refresh_token: str) -> bool:
        """用户登出 / User logout"""
        pass
    
    @abstractmethod
    async def refresh_token(self, refresh_token: str) -> TokenPair:
        """刷新令牌 / Refresh token"""
        pass
    
    @abstractmethod
    async def validate_token(self, token: str) -> TokenPayload:
        """验证令牌 / Validate token"""
        pass
    
    @abstractmethod
    async def revoke_token(self, token: str) -> bool:
        """撤销令牌 / Revoke token"""
        pass
```

### 2. User Service

```python
class IUserService(ABC):
    @abstractmethod
    async def create_user(self, user_data: UserCreate) -> User:
        """创建用户 / Create user"""
        pass
    
    @abstractmethod
    async def update_user(self, user_id: str, user_data: UserUpdate) -> User:
        """更新用户 / Update user"""
        pass
    
    @abstractmethod
    async def disable_user(self, user_id: str) -> bool:
        """禁用用户 / Disable user"""
        pass
    
    @abstractmethod
    async def delete_user(self, user_id: str) -> bool:
        """删除用户(软删除) / Delete user (soft delete)"""
        pass
    
    @abstractmethod
    async def list_users(self, filters: UserFilters, pagination: Pagination) -> PaginatedUsers:
        """列出用户 / List users"""
        pass
    
    @abstractmethod
    async def assign_role(self, user_id: str, role: Role) -> User:
        """分配角色 / Assign role"""
        pass
```

### 3. Permission Service

```python
class IPermissionService(ABC):
    @abstractmethod
    async def check_permission(self, user_id: str, resource: str, action: str) -> bool:
        """检查权限 / Check permission"""
        pass
    
    @abstractmethod
    async def get_role_permissions(self, role: Role) -> List[Permission]:
        """获取角色权限 / Get role permissions"""
        pass
    
    @abstractmethod
    async def assign_permission(self, role: Role, permission: Permission) -> bool:
        """分配权限 / Assign permission"""
        pass
    
    @abstractmethod
    async def revoke_permission(self, role: Role, permission: Permission) -> bool:
        """撤销权限 / Revoke permission"""
        pass
```

### 4. Audit Service

```python
class IAuditService(ABC):
    @abstractmethod
    async def log_action(self, audit_entry: AuditEntry) -> str:
        """记录操作 / Log action"""
        pass
    
    @abstractmethod
    async def query_logs(self, filters: AuditFilters, pagination: Pagination) -> PaginatedAuditLogs:
        """查询日志 / Query logs"""
        pass
    
    @abstractmethod
    async def export_logs(self, filters: AuditFilters, format: ExportFormat) -> bytes:
        """导出日志 / Export logs"""
        pass
```


## Data Models

```python
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum

class Role(str, Enum):
    """角色枚举 / Role Enum"""
    RESEARCHER = "researcher"    # 研究员
    TRADER = "trader"            # 交易员
    RISK_MANAGER = "risk_manager"  # 风控员
    AUDITOR = "auditor"          # 审计员
    ADMIN = "admin"              # 管理员

class UserStatus(str, Enum):
    """用户状态 / User Status"""
    ACTIVE = "active"
    DISABLED = "disabled"
    LOCKED = "locked"

class Action(str, Enum):
    """操作类型 / Action Type"""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    EXECUTE = "execute"

@dataclass
class Permission:
    """权限 / Permission"""
    resource: str      # 资源: strategies, backtests, models, trading, admin
    action: Action     # 操作
    scope: str = "*"   # 范围: own, all

@dataclass
class User:
    """用户 / User"""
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

@dataclass
class TokenPair:
    """令牌对 / Token Pair"""
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int = 900  # 15 minutes

@dataclass
class TokenPayload:
    """令牌载荷 / Token Payload"""
    sub: str           # user_id
    username: str
    role: Role
    exp: datetime
    iat: datetime
    jti: str           # token id

@dataclass
class AuditEntry:
    """审计条目 / Audit Entry"""
    id: str
    user_id: str
    username: str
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
ROLE_PERMISSIONS = {
    Role.RESEARCHER: [
        Permission("strategies", Action.CREATE, "own"),
        Permission("strategies", Action.READ, "own"),
        Permission("strategies", Action.UPDATE, "own"),
        Permission("strategies", Action.DELETE, "own"),
        Permission("backtests", Action.CREATE, "own"),
        Permission("backtests", Action.READ, "own"),
        Permission("backtests", Action.DELETE, "own"),
        Permission("models", Action.READ, "all"),
        Permission("data", Action.READ, "all"),
    ],
    Role.TRADER: [
        Permission("strategies", Action.READ, "all"),
        Permission("trading", Action.CREATE, "own"),
        Permission("trading", Action.READ, "own"),
        Permission("trading", Action.UPDATE, "own"),
        Permission("positions", Action.READ, "own"),
        Permission("orders", Action.CREATE, "own"),
        Permission("orders", Action.READ, "own"),
    ],
    Role.RISK_MANAGER: [
        Permission("risk_rules", Action.CREATE, "all"),
        Permission("risk_rules", Action.READ, "all"),
        Permission("risk_rules", Action.UPDATE, "all"),
        Permission("risk_events", Action.READ, "all"),
        Permission("positions", Action.READ, "all"),
        Permission("trading", Action.READ, "all"),
    ],
    Role.AUDITOR: [
        Permission("audit_logs", Action.READ, "all"),
        Permission("strategies", Action.READ, "all"),
        Permission("backtests", Action.READ, "all"),
        Permission("trading", Action.READ, "all"),
    ],
    Role.ADMIN: [
        Permission("*", Action.CREATE, "all"),
        Permission("*", Action.READ, "all"),
        Permission("*", Action.UPDATE, "all"),
        Permission("*", Action.DELETE, "all"),
        Permission("users", Action.CREATE, "all"),
        Permission("users", Action.UPDATE, "all"),
        Permission("users", Action.DELETE, "all"),
    ],
}
```

## Database Schema

```sql
-- 用户表 / Users Table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'researcher',
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    failed_login_attempts INTEGER DEFAULT 0,
    locked_until TIMESTAMPTZ,
    last_login TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ,
    CONSTRAINT chk_user_role CHECK (role IN ('researcher', 'trader', 'risk_manager', 'auditor', 'admin')),
    CONSTRAINT chk_user_status CHECK (status IN ('active', 'disabled', 'locked'))
);

CREATE INDEX idx_users_username ON users(username) WHERE deleted_at IS NULL;
CREATE INDEX idx_users_email ON users(email) WHERE deleted_at IS NULL;
CREATE INDEX idx_users_role ON users(role) WHERE deleted_at IS NULL;

-- 刷新令牌表 / Refresh Tokens Table
CREATE TABLE refresh_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    token_hash VARCHAR(255) NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_refresh_tokens_user ON refresh_tokens(user_id);
CREATE INDEX idx_refresh_tokens_expires ON refresh_tokens(expires_at);

-- 令牌黑名单表 / Token Blacklist Table
CREATE TABLE token_blacklist (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    jti VARCHAR(255) NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_token_blacklist_jti ON token_blacklist(jti);
CREATE INDEX idx_token_blacklist_expires ON token_blacklist(expires_at);

-- 审计日志表 / Audit Logs Table
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    username VARCHAR(50),
    action VARCHAR(50) NOT NULL,
    resource VARCHAR(100) NOT NULL,
    resource_id VARCHAR(100),
    request_method VARCHAR(10),
    request_path TEXT,
    request_body JSONB,
    response_status INTEGER,
    ip_address VARCHAR(45),
    user_agent TEXT,
    duration_ms FLOAT,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_audit_logs_user ON audit_logs(user_id);
CREATE INDEX idx_audit_logs_action ON audit_logs(action);
CREATE INDEX idx_audit_logs_resource ON audit_logs(resource);
CREATE INDEX idx_audit_logs_timestamp ON audit_logs(timestamp DESC);
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Password Hashing
*For any* stored user, the password_hash field SHALL be a valid bcrypt hash, never plaintext.
**Validates: Requirements 1.1, 6.1**

### Property 2: Valid Token Generation
*For any* successful login, the returned tokens SHALL be valid JWT with correct claims (sub, exp, iat, jti).
**Validates: Requirements 2.1**

### Property 3: Token Expiration Enforcement
*For any* JWT token, validation SHALL fail after the expiration time has passed.
**Validates: Requirements 6.3, 7.3**

### Property 4: Account Lockout
*For any* user with 5 consecutive failed login attempts, subsequent login attempts SHALL be rejected until lockout expires.
**Validates: Requirements 2.5**

### Property 5: Session Invalidation on Disable
*For any* disabled user, all existing tokens SHALL be rejected immediately.
**Validates: Requirements 1.3**

### Property 6: Role Permission Matrix
*For any* user with a given role, permission checks SHALL return true only for permissions defined in the role's permission set.
**Validates: Requirements 3.3, 4.1-4.5**

### Property 7: Permission Revocation Immediacy
*For any* permission revoked from a role, subsequent permission checks SHALL deny access immediately.
**Validates: Requirements 3.4**

### Property 8: Audit Log Completeness
*For any* sensitive operation, an audit log entry SHALL be created with all required fields (user_id, action, resource, timestamp).
**Validates: Requirements 5.1, 5.2**

### Property 9: Audit Query Filter Accuracy
*For any* audit log query with filters, all returned entries SHALL match the specified filter criteria.
**Validates: Requirements 5.3**

### Property 10: Token Blacklist Enforcement
*For any* token added to the blacklist, validation SHALL fail immediately.
**Validates: Requirements 6.5**

### Property 11: Refresh Token Invalidation on Logout
*For any* logout operation, the refresh token SHALL be invalidated and cannot be used for token refresh.
**Validates: Requirements 2.4**

### Property 12: Credential Error Opacity
*For any* failed login attempt, the error message SHALL not reveal whether username or password was incorrect.
**Validates: Requirements 2.2**

### Property 13: Soft Delete Preservation
*For any* soft-deleted user, the data SHALL remain in database but not appear in normal queries.
**Validates: Requirements 1.5**

## Error Handling

```python
class AuthErrorCode(str, Enum):
    INVALID_CREDENTIALS = "40101"
    TOKEN_EXPIRED = "40102"
    TOKEN_INVALID = "40103"
    TOKEN_REVOKED = "40104"
    ACCOUNT_LOCKED = "40105"
    ACCOUNT_DISABLED = "40106"
    PERMISSION_DENIED = "40301"
    USER_NOT_FOUND = "40401"
    USER_EXISTS = "40901"
```

## Testing Strategy

使用 **Hypothesis** 进行属性测试。

| Category | Type | Coverage Target |
|----------|------|-----------------|
| Authentication | Unit + Property | 90% |
| Authorization | Property | 85% |
| Audit Logging | Property | 80% |
| Token Management | Property | 90% |
