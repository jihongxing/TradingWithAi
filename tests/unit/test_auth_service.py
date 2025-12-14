"""
认证服务属性测试 / Auth Service Property Tests

使用Hypothesis进行属性测试，验证认证服务的正确性
Uses Hypothesis for property testing to verify auth service correctness
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from hypothesis import given, strategies as st, settings, assume

from src.services.auth_service.models import (
    Role,
    UserStatus,
    Action,
    Permission,
    ROLE_PERMISSIONS,
)
from src.services.auth_service.service import (
    PasswordHasher,
    TokenManager,
    AuthService,
    UserService,
    PermissionService,
    AuditService,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    MAX_FAILED_LOGIN_ATTEMPTS,
)
from src.services.auth_service.exceptions import (
    AuthenticationError,
    TokenError,
    AccountLockedError,
    AuthErrorCode,
)


# ============ 测试策略 / Test Strategies ============

# 有效密码策略 / Valid password strategy
valid_password = st.text(
    alphabet=st.characters(whitelist_categories=('L', 'N', 'P')),
    min_size=8,
    max_size=64
).filter(lambda x: len(x) >= 8)

# 有效用户名策略 / Valid username strategy
valid_username = st.text(
    alphabet=st.characters(whitelist_categories=('L', 'N')),
    min_size=3,
    max_size=50
).filter(lambda x: len(x) >= 3 and x.isalnum())

# 有效邮箱策略 / Valid email strategy
valid_email = st.emails()

# 角色策略 / Role strategy
role_strategy = st.sampled_from(list(Role))


# ============ Property 1: Password Hashing ============

class TestPasswordHashing:
    """
    属性1: 密码哈希 / Property 1: Password Hashing
    
    验证: 对于任何存储的用户，password_hash字段必须是有效的bcrypt哈希，而非明文
    Validates: For any stored user, password_hash SHALL be valid bcrypt hash, never plaintext
    """
    
    @given(password=valid_password)
    @settings(max_examples=50)
    def test_password_is_hashed_not_plaintext(self, password: str):
        """
        测试密码被哈希而非明文存储 / Test password is hashed not stored as plaintext
        """
        hasher = PasswordHasher()
        hashed = hasher.hash_password(password)
        
        # 哈希值不应等于原密码 / Hash should not equal original password
        assert hashed != password
        
        # 应该是有效的bcrypt哈希 / Should be valid bcrypt hash
        assert hasher.is_bcrypt_hash(hashed)
    
    @given(password=valid_password)
    @settings(max_examples=50)
    def test_password_verification_works(self, password: str):
        """
        测试密码验证正确工作 / Test password verification works correctly
        """
        hasher = PasswordHasher()
        hashed = hasher.hash_password(password)
        
        # 正确密码应该验证通过 / Correct password should verify
        assert hasher.verify_password(password, hashed)
    
    @given(password=valid_password, wrong_password=valid_password)
    @settings(max_examples=50)
    def test_wrong_password_fails_verification(self, password: str, wrong_password: str):
        """
        测试错误密码验证失败 / Test wrong password fails verification
        """
        assume(password != wrong_password)
        
        hasher = PasswordHasher()
        hashed = hasher.hash_password(password)
        
        # 错误密码应该验证失败 / Wrong password should fail
        assert not hasher.verify_password(wrong_password, hashed)
    
    @given(password=valid_password)
    @settings(max_examples=20)
    def test_bcrypt_hash_format(self, password: str):
        """
        测试bcrypt哈希格式 / Test bcrypt hash format
        """
        hasher = PasswordHasher()
        hashed = hasher.hash_password(password)
        
        # bcrypt哈希应该以$2a$, $2b$, 或 $2y$开头
        # bcrypt hash should start with $2a$, $2b$, or $2y$
        assert hashed.startswith(('$2a$', '$2b$', '$2y$'))
        
        # bcrypt哈希长度应该是60 / bcrypt hash length should be 60
        assert len(hashed) == 60


# ============ Property 2: Valid Token Generation ============

class TestValidTokenGeneration:
    """
    属性2: 有效令牌生成 / Property 2: Valid Token Generation
    
    验证: 对于任何成功登录，返回的令牌必须是有效的JWT，包含正确的声明
    Validates: For any successful login, returned tokens SHALL be valid JWT with correct claims
    """
    
    @given(
        user_id=st.uuids().map(str),
        username=valid_username,
        role=role_strategy
    )
    @settings(max_examples=50)
    def test_access_token_contains_required_claims(
        self,
        user_id: str,
        username: str,
        role: Role
    ):
        """
        测试访问令牌包含必需的声明 / Test access token contains required claims
        """
        manager = TokenManager(secret_key="test-secret-key")
        token, jti, exp = manager.generate_access_token(user_id, username, role)
        
        # 验证令牌 / Validate token
        payload = manager.validate_access_token(token)
        
        # 检查必需声明 / Check required claims
        assert payload.sub == user_id
        assert payload.username == username
        assert payload.role == role
        assert payload.jti == jti
        assert payload.exp is not None
        assert payload.iat is not None
    
    @given(user_id=st.uuids().map(str))
    @settings(max_examples=30)
    def test_refresh_token_is_generated(self, user_id: str):
        """
        测试刷新令牌被生成 / Test refresh token is generated
        """
        manager = TokenManager(secret_key="test-secret-key")
        token, token_hash, exp = manager.generate_refresh_token(user_id)
        
        # 令牌应该是非空字符串 / Token should be non-empty string
        assert token and len(token) > 0
        
        # 哈希应该是非空字符串 / Hash should be non-empty string
        assert token_hash and len(token_hash) > 0
        
        # 过期时间应该在未来 / Expiration should be in future
        assert exp > datetime.now(timezone.utc)


# ============ Property 3: Token Expiration Enforcement ============

class TestTokenExpirationEnforcement:
    """
    属性3: 令牌过期强制执行 / Property 3: Token Expiration Enforcement
    
    验证: 对于任何JWT令牌，过期时间后验证必须失败
    Validates: For any JWT token, validation SHALL fail after expiration time
    """
    
    def test_expired_token_is_rejected(self):
        """
        测试过期令牌被拒绝 / Test expired token is rejected
        """
        import jwt
        
        manager = TokenManager(secret_key="test-secret-key")
        
        # 创建一个已过期的令牌 / Create an expired token
        now = datetime.now(timezone.utc)
        expired_time = now - timedelta(minutes=1)
        
        payload = {
            "sub": "test-user-id",
            "username": "testuser",
            "role": "researcher",
            "exp": expired_time,
            "iat": now - timedelta(minutes=20),
            "jti": str(uuid.uuid4()),
            "iss": "quant-platform",
            "type": "access"
        }
        
        token = jwt.encode(payload, "test-secret-key", algorithm="HS256")
        
        # 验证应该失败 / Validation should fail
        with pytest.raises(TokenError) as exc_info:
            manager.validate_access_token(token)
        
        assert exc_info.value.auth_error_code == AuthErrorCode.TOKEN_EXPIRED


# ============ Property 4: Account Lockout ============

class TestAccountLockout:
    """
    属性4: 账户锁定 / Property 4: Account Lockout
    
    验证: 对于任何连续5次登录失败的用户，后续登录尝试必须被拒绝直到锁定过期
    Validates: For any user with 5 consecutive failed attempts, subsequent attempts SHALL be rejected
    """
    
    @pytest.mark.asyncio
    async def test_account_locks_after_max_failed_attempts(self):
        """
        测试账户在最大失败次数后锁定 / Test account locks after max failed attempts
        """
        auth_service = AuthService(secret_key="test-secret-key")
        
        # 创建测试用户 / Create test user
        user_id = str(uuid.uuid4())
        hasher = PasswordHasher()
        auth_service.register_user({
            "id": user_id,
            "username": "testuser",
            "email": "test@example.com",
            "password_hash": hasher.hash_password("correct_password"),
            "role": Role.RESEARCHER.value,
            "status": UserStatus.ACTIVE.value,
            "failed_login_attempts": 0,
            "locked_until": None,
            "last_login": None,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
            "deleted_at": None
        })
        
        # 尝试5次错误登录 / Try 5 failed logins
        for i in range(MAX_FAILED_LOGIN_ATTEMPTS):
            with pytest.raises(AuthenticationError):
                await auth_service.login("testuser", "wrong_password")
        
        # 第6次应该因为锁定而失败 / 6th attempt should fail due to lock
        with pytest.raises(AccountLockedError):
            await auth_service.login("testuser", "correct_password")


# ============ Property 5: Session Invalidation on Disable ============

class TestSessionInvalidationOnDisable:
    """
    属性5: 禁用时会话失效 / Property 5: Session Invalidation on Disable
    
    验证: 对于任何被禁用的用户，所有现有令牌必须立即被拒绝
    Validates: For any disabled user, all existing tokens SHALL be rejected immediately
    """
    
    @pytest.mark.asyncio
    async def test_tokens_invalidated_on_user_disable(self):
        """
        测试用户禁用时令牌失效 / Test tokens invalidated when user is disabled
        """
        auth_service = AuthService(secret_key="test-secret-key")
        user_service = UserService(auth_service)
        
        # 创建用户并登录 / Create user and login
        user = await user_service.create_user(
            username="testuser",
            email="test@example.com",
            password="test_password_123",
            role=Role.RESEARCHER
        )
        
        token_pair = await auth_service.login("testuser", "test_password_123")
        
        # 验证令牌有效 / Verify token is valid
        payload = await auth_service.validate_token(token_pair.access_token)
        assert payload.sub == user.id
        
        # 禁用用户 / Disable user
        await user_service.disable_user(user.id)
        
        # 令牌应该失效 / Token should be invalid
        with pytest.raises(TokenError):
            await auth_service.validate_token(token_pair.access_token)


# ============ Property 6: Role Permission Matrix ============

class TestRolePermissionMatrix:
    """
    属性6: 角色权限矩阵 / Property 6: Role Permission Matrix
    
    验证: 对于任何具有给定角色的用户，权限检查只对角色权限集中定义的权限返回true
    Validates: For any user with given role, permission checks SHALL return true only for defined permissions
    """
    
    @pytest.mark.asyncio
    @given(role=role_strategy)
    @settings(max_examples=10)
    async def test_role_has_defined_permissions(self, role: Role):
        """
        测试角色拥有定义的权限 / Test role has defined permissions
        """
        auth_service = AuthService(secret_key="test-secret-key")
        permission_service = PermissionService(auth_service)
        
        # 获取角色权限 / Get role permissions
        permissions = await permission_service.get_role_permissions(role)
        
        # 应该与ROLE_PERMISSIONS中定义的一致
        # Should match what's defined in ROLE_PERMISSIONS
        expected = ROLE_PERMISSIONS.get(role, [])
        assert len(permissions) == len(expected)
    
    @pytest.mark.asyncio
    async def test_researcher_cannot_access_trading(self):
        """
        测试研究员不能访问交易 / Test researcher cannot access trading
        """
        auth_service = AuthService(secret_key="test-secret-key")
        user_service = UserService(auth_service)
        permission_service = PermissionService(auth_service)
        
        # 创建研究员用户 / Create researcher user
        user = await user_service.create_user(
            username="researcher",
            email="researcher@example.com",
            password="test_password_123",
            role=Role.RESEARCHER
        )
        
        # 研究员不应该有交易权限 / Researcher should not have trading permission
        has_permission = await permission_service.check_permission(
            user.id, "trading", "create"
        )
        assert not has_permission
    
    @pytest.mark.asyncio
    async def test_admin_has_all_permissions(self):
        """
        测试管理员拥有所有权限 / Test admin has all permissions
        """
        auth_service = AuthService(secret_key="test-secret-key")
        user_service = UserService(auth_service)
        permission_service = PermissionService(auth_service)
        
        # 创建管理员用户 / Create admin user
        user = await user_service.create_user(
            username="admin",
            email="admin@example.com",
            password="test_password_123",
            role=Role.ADMIN
        )
        
        # 管理员应该有所有权限 / Admin should have all permissions
        for action in ["create", "read", "update", "delete"]:
            has_permission = await permission_service.check_permission(
                user.id, "strategies", action
            )
            assert has_permission


# ============ Property 7: Permission Revocation Immediacy ============

class TestPermissionRevocationImmediacy:
    """
    属性7: 权限撤销即时性 / Property 7: Permission Revocation Immediacy
    
    验证: 对于任何从角色撤销的权限，后续权限检查必须立即拒绝访问
    Validates: For any permission revoked from role, subsequent checks SHALL deny access immediately
    """
    
    @pytest.mark.asyncio
    async def test_revoked_permission_denied_immediately(self):
        """
        测试撤销的权限立即被拒绝 / Test revoked permission is denied immediately
        """
        auth_service = AuthService(secret_key="test-secret-key")
        user_service = UserService(auth_service)
        permission_service = PermissionService(auth_service)
        
        # 创建研究员用户 / Create researcher user
        user = await user_service.create_user(
            username="researcher",
            email="researcher@example.com",
            password="test_password_123",
            role=Role.RESEARCHER
        )
        
        # 验证初始有策略读取权限 / Verify initial strategy read permission
        has_permission = await permission_service.check_permission(
            user.id, "strategies", "read"
        )
        assert has_permission
        
        # 撤销权限 / Revoke permission
        await permission_service.revoke_permission(
            Role.RESEARCHER,
            Permission("strategies", Action.READ, "own")
        )
        
        # 权限应该立即被拒绝 / Permission should be denied immediately
        has_permission = await permission_service.check_permission(
            user.id, "strategies", "read"
        )
        assert not has_permission


# ============ Property 8: Audit Log Completeness ============

class TestAuditLogCompleteness:
    """
    属性8: 审计日志完整性 / Property 8: Audit Log Completeness
    
    验证: 对于任何敏感操作，必须创建包含所有必需字段的审计日志条目
    Validates: For any sensitive operation, audit log entry SHALL be created with all required fields
    """
    
    @pytest.mark.asyncio
    @given(
        user_id=st.uuids().map(str),
        username=valid_username,
        action=st.sampled_from(["create", "read", "update", "delete"]),
        resource=st.sampled_from(["strategies", "backtests", "trading", "users"])
    )
    @settings(max_examples=30)
    async def test_audit_log_contains_required_fields(
        self,
        user_id: str,
        username: str,
        action: str,
        resource: str
    ):
        """
        测试审计日志包含必需字段 / Test audit log contains required fields
        """
        from src.services.auth_service.models import AuditEntry
        
        audit_service = AuditService()
        
        # 创建审计条目 / Create audit entry
        entry = AuditEntry(
            id=str(uuid.uuid4()),
            user_id=user_id,
            username=username,
            action=action,
            resource=resource,
            resource_id=str(uuid.uuid4()),
            request_method="POST",
            request_path=f"/api/v1/{resource}",
            request_body=None,
            response_status=200,
            ip_address="192.168.1.1",
            user_agent="TestAgent/1.0",
            timestamp=datetime.now(timezone.utc),
            duration_ms=100.5
        )
        
        # 记录日志 / Log action
        log_id = await audit_service.log_action(entry)
        
        # 查询日志 / Query logs
        result = await audit_service.query_logs(user_id=user_id)
        
        # 验证日志存在且包含必需字段 / Verify log exists with required fields
        assert result["total"] >= 1
        
        logged_entry = result["items"][0]
        assert logged_entry.user_id == user_id
        assert logged_entry.action == action
        assert logged_entry.resource == resource
        assert logged_entry.timestamp is not None


# ============ Property 9: Audit Query Filter Accuracy ============

class TestAuditQueryFilterAccuracy:
    """
    属性9: 审计查询过滤准确性 / Property 9: Audit Query Filter Accuracy
    
    验证: 对于任何带过滤条件的审计日志查询，所有返回的条目必须匹配指定的过滤条件
    Validates: For any audit log query with filters, all returned entries SHALL match filter criteria
    """
    
    @pytest.mark.asyncio
    async def test_query_filters_by_user_id(self):
        """
        测试按用户ID过滤 / Test filter by user ID
        """
        from src.services.auth_service.models import AuditEntry
        
        audit_service = AuditService()
        
        user1_id = str(uuid.uuid4())
        user2_id = str(uuid.uuid4())
        
        # 创建多个用户的日志 / Create logs for multiple users
        for user_id in [user1_id, user2_id, user1_id]:
            entry = AuditEntry(
                id=str(uuid.uuid4()),
                user_id=user_id,
                username=f"user_{user_id[:8]}",
                action="read",
                resource="strategies",
                resource_id=None,
                request_method="GET",
                request_path="/api/v1/strategies",
                request_body=None,
                response_status=200,
                ip_address="192.168.1.1",
                user_agent="TestAgent/1.0",
                timestamp=datetime.now(timezone.utc),
                duration_ms=50.0
            )
            await audit_service.log_action(entry)
        
        # 按user1过滤 / Filter by user1
        result = await audit_service.query_logs(user_id=user1_id)
        
        # 所有结果应该属于user1 / All results should belong to user1
        for entry in result["items"]:
            assert entry.user_id == user1_id
    
    @pytest.mark.asyncio
    async def test_query_filters_by_action(self):
        """
        测试按操作类型过滤 / Test filter by action type
        """
        from src.services.auth_service.models import AuditEntry
        
        audit_service = AuditService()
        
        # 创建不同操作的日志 / Create logs with different actions
        for action in ["create", "read", "update", "delete"]:
            entry = AuditEntry(
                id=str(uuid.uuid4()),
                user_id=str(uuid.uuid4()),
                username="testuser",
                action=action,
                resource="strategies",
                resource_id=None,
                request_method="POST",
                request_path="/api/v1/strategies",
                request_body=None,
                response_status=200,
                ip_address="192.168.1.1",
                user_agent="TestAgent/1.0",
                timestamp=datetime.now(timezone.utc),
                duration_ms=50.0
            )
            await audit_service.log_action(entry)
        
        # 按create过滤 / Filter by create
        result = await audit_service.query_logs(action="create")
        
        # 所有结果应该是create操作 / All results should be create action
        for entry in result["items"]:
            assert entry.action == "create"
    
    @pytest.mark.asyncio
    async def test_query_filters_by_time_range(self):
        """
        测试按时间范围过滤 / Test filter by time range
        """
        from src.services.auth_service.models import AuditEntry
        
        audit_service = AuditService()
        
        now = datetime.now(timezone.utc)
        
        # 创建不同时间的日志 / Create logs at different times
        timestamps = [
            now - timedelta(hours=2),
            now - timedelta(hours=1),
            now,
        ]
        
        for ts in timestamps:
            entry = AuditEntry(
                id=str(uuid.uuid4()),
                user_id=str(uuid.uuid4()),
                username="testuser",
                action="read",
                resource="strategies",
                resource_id=None,
                request_method="GET",
                request_path="/api/v1/strategies",
                request_body=None,
                response_status=200,
                ip_address="192.168.1.1",
                user_agent="TestAgent/1.0",
                timestamp=ts,
                duration_ms=50.0
            )
            await audit_service.log_action(entry)
        
        # 按时间范围过滤 / Filter by time range
        start_time = now - timedelta(hours=1, minutes=30)
        end_time = now + timedelta(minutes=1)
        
        result = await audit_service.query_logs(
            start_time=start_time,
            end_time=end_time
        )
        
        # 所有结果应该在时间范围内 / All results should be within time range
        for entry in result["items"]:
            assert entry.timestamp >= start_time
            assert entry.timestamp <= end_time


# ============ Property 10: Token Blacklist Enforcement ============

class TestTokenBlacklistEnforcement:
    """
    属性10: 令牌黑名单强制执行 / Property 10: Token Blacklist Enforcement
    
    验证: 对于任何加入黑名单的令牌，验证必须立即失败
    Validates: For any token added to blacklist, validation SHALL fail immediately
    """
    
    @pytest.mark.asyncio
    async def test_blacklisted_token_is_rejected(self):
        """
        测试黑名单令牌被拒绝 / Test blacklisted token is rejected
        """
        auth_service = AuthService(secret_key="test-secret-key")
        user_service = UserService(auth_service)
        
        # 创建用户并登录 / Create user and login
        user = await user_service.create_user(
            username="testuser",
            email="test@example.com",
            password="test_password_123",
            role=Role.RESEARCHER
        )
        
        token_pair = await auth_service.login("testuser", "test_password_123")
        
        # 验证令牌有效 / Verify token is valid
        payload = await auth_service.validate_token(token_pair.access_token)
        assert payload.sub == user.id
        
        # 撤销令牌 / Revoke token
        await auth_service.revoke_token(token_pair.access_token)
        
        # 令牌应该立即失效 / Token should be invalid immediately
        with pytest.raises(TokenError) as exc_info:
            await auth_service.validate_token(token_pair.access_token)
        
        assert exc_info.value.auth_error_code == AuthErrorCode.TOKEN_REVOKED


# ============ Property 11: Refresh Token Invalidation on Logout ============

class TestRefreshTokenInvalidationOnLogout:
    """
    属性11: 登出时刷新令牌失效 / Property 11: Refresh Token Invalidation on Logout
    
    验证: 对于任何登出操作，刷新令牌必须失效且不能用于令牌刷新
    Validates: For any logout, refresh token SHALL be invalidated and cannot be used for refresh
    """
    
    @pytest.mark.asyncio
    async def test_refresh_token_invalid_after_logout(self):
        """
        测试登出后刷新令牌失效 / Test refresh token invalid after logout
        """
        auth_service = AuthService(secret_key="test-secret-key")
        user_service = UserService(auth_service)
        
        # 创建用户并登录 / Create user and login
        await user_service.create_user(
            username="testuser",
            email="test@example.com",
            password="test_password_123",
            role=Role.RESEARCHER
        )
        
        token_pair = await auth_service.login("testuser", "test_password_123")
        
        # 登出 / Logout
        await auth_service.logout(token_pair.refresh_token)
        
        # 尝试使用刷新令牌应该失败 / Trying to use refresh token should fail
        with pytest.raises(TokenError) as exc_info:
            await auth_service.refresh_token(token_pair.refresh_token)
        
        assert exc_info.value.auth_error_code == AuthErrorCode.REFRESH_TOKEN_INVALID


# ============ Property 12: Credential Error Opacity ============

class TestCredentialErrorOpacity:
    """
    属性12: 凭证错误不透明性 / Property 12: Credential Error Opacity
    
    验证: 对于任何失败的登录尝试，错误消息不应透露是用户名还是密码错误
    Validates: For any failed login, error message SHALL not reveal whether username or password was wrong
    """
    
    @pytest.mark.asyncio
    async def test_wrong_username_gives_generic_error(self):
        """
        测试错误用户名返回通用错误 / Test wrong username gives generic error
        """
        auth_service = AuthService(secret_key="test-secret-key")
        
        # 尝试使用不存在的用户名登录 / Try login with non-existent username
        with pytest.raises(AuthenticationError) as exc_info:
            await auth_service.login("nonexistent_user", "any_password")
        
        # 错误消息应该是通用的 / Error message should be generic
        error_msg = str(exc_info.value.message).lower()
        assert "username" not in error_msg or "password" not in error_msg
        assert "invalid" in error_msg or "错误" in error_msg
    
    @pytest.mark.asyncio
    async def test_wrong_password_gives_generic_error(self):
        """
        测试错误密码返回通用错误 / Test wrong password gives generic error
        """
        auth_service = AuthService(secret_key="test-secret-key")
        user_service = UserService(auth_service)
        
        # 创建用户 / Create user
        await user_service.create_user(
            username="testuser",
            email="test@example.com",
            password="correct_password",
            role=Role.RESEARCHER
        )
        
        # 尝试使用错误密码登录 / Try login with wrong password
        with pytest.raises(AuthenticationError) as exc_info:
            await auth_service.login("testuser", "wrong_password")
        
        # 错误消息应该是通用的 / Error message should be generic
        error_msg = str(exc_info.value.message).lower()
        assert "username" not in error_msg or "password" not in error_msg
        assert "invalid" in error_msg or "错误" in error_msg
    
    @pytest.mark.asyncio
    async def test_same_error_for_wrong_username_and_password(self):
        """
        测试错误用户名和密码返回相同错误 / Test same error for wrong username and password
        """
        auth_service = AuthService(secret_key="test-secret-key")
        user_service = UserService(auth_service)
        
        # 创建用户 / Create user
        await user_service.create_user(
            username="testuser",
            email="test@example.com",
            password="correct_password",
            role=Role.RESEARCHER
        )
        
        # 错误用户名 / Wrong username
        try:
            await auth_service.login("wrong_user", "any_password")
        except AuthenticationError as e1:
            error1 = str(e1.message)
        
        # 错误密码 / Wrong password
        try:
            await auth_service.login("testuser", "wrong_password")
        except AuthenticationError as e2:
            error2 = str(e2.message)
        
        # 两个错误消息应该相同 / Both error messages should be the same
        assert error1 == error2


# ============ Property 13: Soft Delete Preservation ============

class TestSoftDeletePreservation:
    """
    属性13: 软删除保留 / Property 13: Soft Delete Preservation
    
    验证: 对于任何软删除的用户，数据必须保留在数据库中但不出现在正常查询中
    Validates: For any soft-deleted user, data SHALL remain in database but not appear in normal queries
    """
    
    @pytest.mark.asyncio
    async def test_soft_deleted_user_not_in_list(self):
        """
        测试软删除用户不在列表中 / Test soft deleted user not in list
        """
        auth_service = AuthService(secret_key="test-secret-key")
        user_service = UserService(auth_service)
        
        # 创建用户 / Create user
        user = await user_service.create_user(
            username="testuser",
            email="test@example.com",
            password="test_password_123",
            role=Role.RESEARCHER
        )
        
        # 验证用户在列表中 / Verify user is in list
        result = await user_service.list_users()
        user_ids = [u.id for u in result["items"]]
        assert user.id in user_ids
        
        # 软删除用户 / Soft delete user
        await user_service.delete_user(user.id)
        
        # 用户不应该在列表中 / User should not be in list
        result = await user_service.list_users()
        user_ids = [u.id for u in result["items"]]
        assert user.id not in user_ids
    
    @pytest.mark.asyncio
    async def test_soft_deleted_user_data_preserved(self):
        """
        测试软删除用户数据被保留 / Test soft deleted user data is preserved
        """
        auth_service = AuthService(secret_key="test-secret-key")
        user_service = UserService(auth_service)
        
        # 创建用户 / Create user
        user = await user_service.create_user(
            username="testuser",
            email="test@example.com",
            password="test_password_123",
            role=Role.RESEARCHER
        )
        
        # 软删除用户 / Soft delete user
        await user_service.delete_user(user.id)
        
        # 数据应该仍然存在于内部存储中 / Data should still exist in internal storage
        user_data = auth_service.get_user_data(user.id)
        assert user_data is not None
        assert user_data["deleted_at"] is not None
        assert user_data["username"] == "testuser"
    
    @pytest.mark.asyncio
    async def test_soft_deleted_user_cannot_login(self):
        """
        测试软删除用户不能登录 / Test soft deleted user cannot login
        """
        auth_service = AuthService(secret_key="test-secret-key")
        user_service = UserService(auth_service)
        
        # 创建用户 / Create user
        user = await user_service.create_user(
            username="testuser",
            email="test@example.com",
            password="test_password_123",
            role=Role.RESEARCHER
        )
        
        # 软删除用户 / Soft delete user
        await user_service.delete_user(user.id)
        
        # 尝试登录应该失败 / Login attempt should fail
        with pytest.raises(AuthenticationError):
            await auth_service.login("testuser", "test_password_123")
