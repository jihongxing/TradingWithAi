"""
Vault客户端属性测试 / Vault Client Property Tests

使用Hypothesis验证Vault客户端的正确性属性
Uses Hypothesis to verify correctness properties of Vault client
"""
import pytest
from datetime import datetime
import tempfile
from hypothesis import given, settings, assume, HealthCheck
from hypothesis import strategies as st

from src.core.security.vault_client import (
    VaultClient, VaultClientConfig, VaultAccessDeniedError
)


# ============================================================================
# Hypothesis Strategies / 测试策略
# ============================================================================

@st.composite
def secret_path(draw):
    """生成有效的密钥路径 / Generate valid secret path"""
    segments = draw(st.lists(
        st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        min_size=1,
        max_size=3
    ))
    return "/".join(segments)


@st.composite
def secret_data(draw):
    """生成有效的密钥数据 / Generate valid secret data"""
    return draw(st.dictionaries(
        keys=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        values=st.text(min_size=1, max_size=100),
        min_size=1,
        max_size=5
    ))


# ============================================================================
# Property 7: Secret Storage and Retrieval Round-Trip
# **Feature: core-components-integration, Property 7: Secret Storage and Retrieval Round-Trip**
# **Validates: Requirements 5.1, 5.2**
# ============================================================================

class TestSecretRoundTrip:
    """
    密钥存储和检索往返测试 / Secret Storage and Retrieval Round-Trip Tests
    """
    
    @pytest.fixture
    def mock_vault_client(self, tmp_path):
        """创建Mock Vault客户端 / Create mock Vault client"""
        config = VaultClientConfig(
            mock_mode=True,
            mock_storage_path=str(tmp_path / ".vault_mock")
        )
        return VaultClient(config)
    
    @pytest.mark.asyncio
    @given(path=secret_path(), data=secret_data())
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    async def test_secret_round_trip(self, path, data):
        """
        测试密钥存储和检索往返 / Test secret storage and retrieval round-trip
        
        Property: 存储的密钥应该能够完整检索
        Stored secrets should be fully retrievable
        """
        assume(len(path) > 0 and len(data) > 0)
        
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = VaultClientConfig(
                mock_mode=True,
                mock_storage_path=f"{tmp_dir}/.vault_mock"
            )
            client = VaultClient(config)
            client.set_user_role("test_user", "admin")
            
            await client.initialize()
            
            # 存储密钥 / Store secret
            await client.put_secret(path, data, user_id="test_user")
            
            # 检索密钥 / Retrieve secret
            retrieved = await client.get_secret(path, user_id="test_user")
            
            # 验证数据一致性 / Verify data consistency
            assert retrieved == data, f"Retrieved data should match stored data"


# ============================================================================
# Property 8: Secret Access Audit Completeness
# **Feature: core-components-integration, Property 8: Secret Access Audit Completeness**
# **Validates: Requirements 5.3, 10.1**
# ============================================================================

class TestAuditCompleteness:
    """
    审计完整性测试 / Audit Completeness Tests
    """
    
    @pytest.mark.asyncio
    @given(
        path=secret_path(),
        data=secret_data(),
        operations=st.lists(st.sampled_from(["read", "write"]), min_size=1, max_size=5)
    )
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    async def test_audit_log_completeness(self, path, data, operations):
        """
        测试审计日志完整性 / Test audit log completeness
        
        Property: 每个密钥访问操作都应该有对应的审计日志
        Every secret access operation should have a corresponding audit log
        """
        assume(len(path) > 0 and len(data) > 0)
        
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = VaultClientConfig(
                mock_mode=True,
                mock_storage_path=f"{tmp_dir}/.vault_mock"
            )
            client = VaultClient(config)
            client.set_user_role("audit_user", "admin")
            
            await client.initialize()
            
            # 先存储一个密钥 / First store a secret
            await client.put_secret(path, data, user_id="audit_user")
            
            initial_log_count = len(client.get_audit_logs())
            
            # 执行操作 / Execute operations
            operation_count = 0
            for op in operations:
                try:
                    if op == "read":
                        await client.get_secret(path, user_id="audit_user")
                    elif op == "write":
                        await client.put_secret(path, data, user_id="audit_user")
                    operation_count += 1
                except Exception:
                    pass
            
            # 验证审计日志数量 / Verify audit log count
            final_log_count = len(client.get_audit_logs())
            assert final_log_count >= initial_log_count + operation_count, \
                "Each operation should generate an audit log entry"


# ============================================================================
# Property 9: RBAC Policy Enforcement
# **Feature: core-components-integration, Property 9: RBAC Policy Enforcement**
# **Validates: Requirements 6.2, 6.3, 6.4**
# ============================================================================

class TestRBACEnforcement:
    """
    RBAC策略执行测试 / RBAC Policy Enforcement Tests
    """
    
    @pytest.mark.asyncio
    @given(
        user_id=st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        path=secret_path(),
        data=secret_data()
    )
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    async def test_user_can_only_access_own_secrets(self, user_id, path, data):
        """
        测试用户只能访问自己的密钥 / Test user can only access own secrets
        
        Property: 普通用户只能访问自己路径下的密钥
        Regular users can only access secrets under their own path
        """
        assume(len(user_id) > 0 and len(path) > 0 and len(data) > 0)
        
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = VaultClientConfig(
                mock_mode=True,
                mock_storage_path=f"{tmp_dir}/.vault_mock"
            )
            client = VaultClient(config)
            
            await client.initialize()
            
            # 设置用户角色为普通用户 / Set user role to regular user
            client.set_user_role(user_id, "user")
            
            # 用户应该能访问自己路径下的密钥 / User should access own path
            own_path = f"users/{user_id}/{path}"
            await client.put_secret(own_path, data, user_id=user_id)
            retrieved = await client.get_secret(own_path, user_id=user_id)
            assert retrieved == data
    
    @pytest.mark.asyncio
    @given(
        user_id=st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        other_user=st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        path=secret_path(),
        data=secret_data()
    )
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    async def test_user_cannot_access_other_user_secrets(self, user_id, other_user, path, data):
        """
        测试用户不能访问其他用户的密钥 / Test user cannot access other user's secrets
        
        Property: 普通用户不能访问其他用户的密钥
        Regular users cannot access other users' secrets
        """
        assume(len(user_id) > 0 and len(other_user) > 0 and user_id != other_user)
        assume(len(path) > 0 and len(data) > 0)
        
        with tempfile.TemporaryDirectory() as tmp_dir:
            config = VaultClientConfig(
                mock_mode=True,
                mock_storage_path=f"{tmp_dir}/.vault_mock"
            )
            client = VaultClient(config)
            
            await client.initialize()
            
            # 设置两个用户 / Set up two users
            client.set_user_role(user_id, "user")
            client.set_user_role(other_user, "admin")  # admin先创建密钥
            
            # 其他用户创建密钥 / Other user creates secret
            other_path = f"users/{other_user}/{path}"
            await client.put_secret(other_path, data, user_id=other_user)
            
            # 当前用户尝试访问应该失败 / Current user trying to access should fail
            with pytest.raises(VaultAccessDeniedError):
                await client.get_secret(other_path, user_id=user_id)
    
    @pytest.mark.asyncio
    async def test_revoked_user_cannot_access(self, tmp_path):
        """
        测试被撤销的用户不能访问 / Test revoked user cannot access
        
        Property: 被撤销访问的用户应该立即失去所有访问权限
        Users with revoked access should immediately lose all access
        """
        config = VaultClientConfig(
            mock_mode=True,
            mock_storage_path=str(tmp_path / ".vault_mock")
        )
        client = VaultClient(config)
        
        await client.initialize()
        
        user_id = "revoke_test_user"
        client.set_user_role(user_id, "admin")
        
        # 用户可以访问 / User can access
        path = "test/secret"
        await client.put_secret(path, {"key": "value"}, user_id=user_id)
        
        # 撤销访问 / Revoke access
        await client.revoke_access(user_id)
        
        # 用户不能再访问 / User can no longer access
        with pytest.raises(VaultAccessDeniedError):
            await client.get_secret(path, user_id=user_id)
