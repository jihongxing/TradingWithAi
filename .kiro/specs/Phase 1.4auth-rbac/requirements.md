# Requirements Document

## Introduction

用户认证与RBAC模块是AI量化投资平台的安全基础，负责用户身份验证、基于角色的访问控制和操作审计。该模块实现JWT认证、五角色权限模型，确保系统安全性和操作可追溯性。

User Authentication and RBAC module is the security foundation of the AI Quantitative Investment Platform, responsible for user identity verification, role-based access control, and operation auditing. This module implements JWT authentication and a five-role permission model, ensuring system security and operation traceability.

## Glossary

- **JWT (JSON Web Token)**: JSON Web令牌，用于安全传输用户身份信息
- **RBAC (Role-Based Access Control)**: 基于角色的访问控制
- **Authentication**: 认证，验证用户身份
- **Authorization**: 授权，验证用户权限
- **Audit Log**: 审计日志，记录用户操作历史
- **Role**: 角色，定义一组权限的集合
- **Permission**: 权限，执行特定操作的能力

## Requirements

### Requirement 1

**User Story:** As a 系统管理员, I want to 管理用户账户, so that 我可以控制谁能访问系统.

#### Acceptance Criteria

1. WHEN an admin creates a user THEN the Auth System SHALL store user with hashed password and assigned role
2. WHEN an admin updates user role THEN the Auth System SHALL immediately apply new permissions
3. WHEN an admin disables a user THEN the Auth System SHALL invalidate all active sessions for that user
4. WHEN listing users THEN the API SHALL return users with pagination and filter by role or status
5. IF a user is deleted THEN the Auth System SHALL soft-delete preserving audit trail

### Requirement 2

**User Story:** As a 用户, I want to 安全登录系统, so that 我的账户和数据受到保护.

#### Acceptance Criteria

1. WHEN a user submits valid credentials THEN the Auth System SHALL return JWT access token and refresh token
2. WHEN a user submits invalid credentials THEN the Auth System SHALL return authentication error without revealing which field is wrong
3. WHEN access token expires THEN the Auth System SHALL allow refresh using valid refresh token
4. WHEN a user logs out THEN the Auth System SHALL invalidate the refresh token
5. IF login fails 5 times consecutively THEN the Auth System SHALL lock account for 15 minutes

### Requirement 3

**User Story:** As a 系统管理员, I want to 配置角色权限, so that 不同用户只能访问其职责范围内的功能.

#### Acceptance Criteria

1. WHEN the system initializes THEN the Auth System SHALL create five default roles (研究员/交易员/风控员/审计员/管理员)
2. WHEN a role is assigned permissions THEN the Auth System SHALL store permission list for that role
3. WHEN checking authorization THEN the Auth System SHALL verify user's role has required permission
4. WHEN a permission is revoked from role THEN the Auth System SHALL immediately deny access for all users with that role
5. WHEN listing role permissions THEN the API SHALL return all permissions grouped by resource

### Requirement 4

**User Story:** As a 研究员, I want to 访问策略和回测功能, so that 我可以进行量化研究工作.

#### Acceptance Criteria

1. WHEN a researcher accesses strategy endpoints THEN the Auth System SHALL allow read/write access
2. WHEN a researcher accesses backtest endpoints THEN the Auth System SHALL allow full access
3. WHEN a researcher accesses trading endpoints THEN the Auth System SHALL deny access
4. WHEN a researcher accesses admin endpoints THEN the Auth System SHALL deny access
5. WHEN a researcher accesses their own data THEN the Auth System SHALL allow access but deny access to other users' data

### Requirement 5

**User Story:** As a 合规人员, I want to 查询操作审计日志, so that 我可以追溯任何操作的完整历史.

#### Acceptance Criteria

1. WHEN any user performs a sensitive operation THEN the Auth System SHALL record audit log entry
2. WHEN recording audit log THEN the Auth System SHALL capture user_id, action, resource, timestamp, and request details
3. WHEN querying audit logs THEN the API SHALL support filter by user, action, resource, and time range
4. WHEN exporting audit logs THEN the API SHALL support CSV and JSON formats
5. WHEN audit logs are stored THEN the Auth System SHALL retain logs for at least 180 days

### Requirement 6

**User Story:** As a 安全管理员, I want to 保护敏感信息, so that 用户凭证和密钥不会泄露.

#### Acceptance Criteria

1. WHEN storing passwords THEN the Auth System SHALL use bcrypt with cost factor >= 12
2. WHEN transmitting tokens THEN the Auth System SHALL use HTTPS only
3. WHEN JWT is created THEN the Auth System SHALL set appropriate expiration (access: 15min, refresh: 7days)
4. WHEN sensitive data is logged THEN the Auth System SHALL mask or exclude credentials and tokens
5. IF token is compromised THEN the Auth System SHALL support immediate revocation via blacklist

### Requirement 7

**User Story:** As a API调用者, I want to 在请求中携带认证信息, so that 系统能识别我的身份.

#### Acceptance Criteria

1. WHEN a request includes valid Bearer token THEN the Auth System SHALL extract and validate user identity
2. WHEN a request lacks authentication THEN the Auth System SHALL return 401 Unauthorized
3. WHEN a request has expired token THEN the Auth System SHALL return 401 with token_expired error code
4. WHEN a request has insufficient permissions THEN the Auth System SHALL return 403 Forbidden
5. WHEN validating token THEN the Auth System SHALL verify signature, expiration, and issuer claims

