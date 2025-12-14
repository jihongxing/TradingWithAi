"""
保留策略服务测试 / Retention Policy Service Tests

测试保留策略功能
Tests retention policy functionality
"""
import pytest
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from hypothesis import given, strategies as st, settings

from src.core.audit.constants import AuditEventType, OperationType
from src.core.audit.models import OperationAuditEvent
from src.core.audit.repository import InMemoryAuditRepository
from src.core.audit.retention import RetentionPolicyService, RetentionPolicy
from src.core.audit.exceptions import RetentionPolicyError


class TestRetentionPolicyService:
    """
    保留策略服务测试 / Retention policy service tests
    """
    
    @pytest.fixture
    def repository(self):
        """创建仓库实例 / Create repository instance"""
        return InMemoryAuditRepository()
    
    @pytest.fixture
    def retention_service(self, repository):
        """创建保留策略服务实例 / Create retention policy service instance"""
        return RetentionPolicyService(repository=repository)
    
    def test_default_policies_loaded(self, retention_service):
        """
        测试默认策略已加载 / Test default policies are loaded
        """
        policies = retention_service.get_all_policies()
        
        assert len(policies) > 0
        
        # 验证所有事件类型都有策略 / Verify all event types have policies
        event_types = [p.event_type for p in policies]
        assert "operation" in event_types
        assert "login" in event_types
        assert "trade" in event_types
        assert "system" in event_types
    
    def test_get_policy(self, retention_service):
        """
        测试获取策略 / Test get policy
        """
        policy = retention_service.get_policy("operation")
        
        assert policy is not None
        assert policy.event_type == "operation"
        assert policy.retention_days > 0
    
    def test_update_policy(self, retention_service):
        """
        测试更新策略 / Test update policy
        """
        updated = retention_service.update_policy(
            event_type="operation",
            retention_days=365,
            archive_enabled=False,
        )
        
        assert updated.retention_days == 365
        assert updated.archive_enabled is False
        
        # 验证更新已保存 / Verify update is saved
        policy = retention_service.get_policy("operation")
        assert policy.retention_days == 365
    
    def test_update_policy_invalid_event_type(self, retention_service):
        """
        测试更新无效事件类型 / Test update invalid event type
        """
        with pytest.raises(RetentionPolicyError):
            retention_service.update_policy(
                event_type="invalid_type",
                retention_days=30,
            )
    
    def test_update_policy_invalid_retention_days(self, retention_service):
        """
        测试更新无效保留天数 / Test update invalid retention days
        """
        with pytest.raises(RetentionPolicyError):
            retention_service.update_policy(
                event_type="operation",
                retention_days=0,
            )
    
    def test_policy_cutoff_time(self):
        """
        测试策略截止时间计算 / Test policy cutoff time calculation
        """
        policy = RetentionPolicy(
            event_type="operation",
            retention_days=30,
        )
        
        cutoff = policy.get_cutoff_time()
        expected = datetime.now(timezone.utc) - timedelta(days=30)
        
        # 允许1秒误差 / Allow 1 second tolerance
        assert abs((cutoff - expected).total_seconds()) < 1
    
    @pytest.mark.asyncio
    @given(st.integers(min_value=1, max_value=30))
    @settings(max_examples=10)
    async def test_retention_policy_enforcement(self, retention_days: int):
        """
        **Feature: audit-log, Property 21: Retention Policy Enforcement**
        **Validates: Requirements 8.2**
        
        超过保留期限的日志必须被删除或归档
        Logs older than retention period must be deleted or archived
        """
        repository = InMemoryAuditRepository()
        retention_service = RetentionPolicyService(repository=repository)
        
        # 设置保留策略 / Set retention policy
        retention_service.update_policy(
            event_type="operation",
            retention_days=retention_days,
        )
        
        base_time = datetime.now(timezone.utc)
        
        # 创建超过保留期限的日志 / Create logs older than retention period
        old_time = base_time - timedelta(days=retention_days + 5)
        for i in range(3):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"old-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
                timestamp=old_time,
            )
            await repository.create(event)
        
        # 创建未过期的日志 / Create non-expired logs
        for i in range(2):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"new-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
                timestamp=base_time,
            )
            await repository.create(event)
        
        # 执行保留策略 / Enforce retention policy
        results = await retention_service.enforce_retention(event_type="operation")
        
        # 验证过期日志被删除 / Verify expired logs are deleted
        assert results["operation"] == 3
        
        # 验证未过期日志仍存在 / Verify non-expired logs still exist
        from src.core.audit.repository import QueryParams
        logs, total = await repository.query(QueryParams(page_size=100))
        assert total == 2
    
    @pytest.mark.asyncio
    async def test_enforce_all_policies(self, repository, retention_service):
        """
        测试执行所有保留策略 / Test enforce all retention policies
        """
        # 设置短保留期限 / Set short retention period
        retention_service.update_policy("operation", retention_days=1)
        retention_service.update_policy("login", retention_days=1)
        
        base_time = datetime.now(timezone.utc)
        old_time = base_time - timedelta(days=5)
        
        # 创建过期日志 / Create expired logs
        event = OperationAuditEvent(
            user_id=uuid4(),
            operation_type=OperationType.CREATE,
            resource_type="strategy",
            resource_id="old-1",
            trace_id=str(uuid4()),
            request_id=str(uuid4()),
            ip_address="192.168.1.1",
            timestamp=old_time,
        )
        await repository.create(event)
        
        # 执行所有保留策略 / Enforce all retention policies
        results = await retention_service.enforce_retention()
        
        # 验证结果包含所有事件类型 / Verify results contain all event types
        assert "operation" in results
