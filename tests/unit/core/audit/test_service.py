"""
审计服务测试 / Audit Service Tests

测试审计服务的功能
Tests audit service functionality
"""
import pytest
from datetime import datetime, timezone
from uuid import uuid4, UUID

from hypothesis import given, strategies as st, settings

from src.core.audit.constants import AuditEventType, OperationType
from src.core.audit.service import AuditService, FAILED_LOGIN_THRESHOLD
from src.core.audit.repository import InMemoryAuditRepository, QueryParams
from src.core.audit.trace import TraceContext


class TestAuditService:
    """
    审计服务测试 / Audit service tests
    """
    
    @pytest.fixture
    def repository(self):
        """创建仓库实例 / Create repository instance"""
        return InMemoryAuditRepository()
    
    @pytest.fixture
    def service(self, repository):
        """创建服务实例 / Create service instance"""
        return AuditService(repository=repository)
    
    def setup_method(self):
        """每个测试前清理上下文 / Clear context before each test"""
        TraceContext.clear()
    
    def teardown_method(self):
        """每个测试后清理上下文 / Clear context after each test"""
        TraceContext.clear()
    
    @pytest.mark.asyncio
    async def test_record_operation_basic(self, service, repository):
        """
        测试基本操作记录 / Test basic operation recording
        """
        user_id = uuid4()
        
        log_id = await service.record_operation(
            user_id=user_id,
            operation_type=OperationType.CREATE,
            resource_type="strategy",
            resource_id="strat-123",
            ip_address="192.168.1.1",
        )
        
        assert log_id is not None
        
        # 验证日志已创建 / Verify log was created
        record = await repository.get_by_id(UUID(log_id))
        assert record is not None
        assert record.user_id == user_id
        assert record.operation_type == OperationType.CREATE.value
    
    @given(
        old_value=st.dictionaries(
            st.text(min_size=1, max_size=20).filter(lambda x: x.strip()),
            st.text(min_size=1, max_size=100).filter(lambda x: x.strip()),
            min_size=1,
            max_size=5
        ),
        new_value=st.dictionaries(
            st.text(min_size=1, max_size=20).filter(lambda x: x.strip()),
            st.text(min_size=1, max_size=100).filter(lambda x: x.strip()),
            min_size=1,
            max_size=5
        )
    )
    @settings(max_examples=50)
    @pytest.mark.asyncio
    async def test_update_operation_snapshots(self, old_value, new_value):
        """
        **Feature: audit-log, Property 3: Update Operation Snapshots**
        **Validates: Requirements 1.3**
        
        对于任何UPDATE操作，必须捕获变更前后的值
        For any UPDATE operation, both old and new values must be captured
        """
        repository = InMemoryAuditRepository()
        service = AuditService(repository=repository)
        
        user_id = uuid4()
        
        log_id = await service.record_operation(
            user_id=user_id,
            operation_type=OperationType.UPDATE,
            resource_type="strategy",
            resource_id="strat-123",
            old_value=old_value,
            new_value=new_value,
            ip_address="192.168.1.1",
        )
        
        record = await repository.get_by_id(UUID(log_id))
        
        # 验证UPDATE操作包含新旧值 / Verify UPDATE operation contains old and new values
        assert record is not None
        assert record.operation_type == OperationType.UPDATE.value
        assert record.old_value == old_value
        assert record.new_value == new_value
    
    @pytest.mark.asyncio
    async def test_successful_login_required_fields(self, service, repository):
        """
        **Feature: audit-log, Property 6: Successful Login Required Fields**
        **Validates: Requirements 2.1**
        
        成功登录必须包含必填字段
        Successful login must contain required fields
        """
        user_id = uuid4()
        
        log_id = await service.record_login(
            username="testuser",
            success=True,
            login_method="password",
            ip_address="192.168.1.1",
            device_info={"browser": "Chrome", "os": "Windows"},
            user_id=user_id,
        )
        
        record = await repository.get_by_id(UUID(log_id))
        
        # 验证成功登录包含必填字段 / Verify successful login contains required fields
        assert record is not None
        assert record.user_id == user_id
        assert record.timestamp is not None
        assert record.ip_address == "192.168.1.1"
        assert record.device_info == {"browser": "Chrome", "os": "Windows"}
        assert record.login_method == "password"
        assert record.success is True
    
    @pytest.mark.asyncio
    async def test_failed_login_required_fields(self, service, repository):
        """
        **Feature: audit-log, Property 7: Failed Login Required Fields**
        **Validates: Requirements 2.2**
        
        失败登录必须包含必填字段
        Failed login must contain required fields
        """
        log_id = await service.record_login(
            username="testuser",
            success=False,
            login_method="password",
            ip_address="192.168.1.1",
            device_info={"browser": "Chrome", "os": "Windows"},
            failure_reason="Invalid password",
        )
        
        record = await repository.get_by_id(UUID(log_id))
        
        # 验证失败登录包含必填字段 / Verify failed login contains required fields
        assert record is not None
        assert record.failure_reason == "Invalid password"
        assert record.username == "testuser"
        assert record.ip_address == "192.168.1.1"
        assert record.device_info == {"browser": "Chrome", "os": "Windows"}
        assert record.success is False
    
    @pytest.mark.asyncio
    async def test_suspicious_login_detection(self, service, repository):
        """
        **Feature: audit-log, Property 8: Suspicious Login Detection**
        **Validates: Requirements 2.4**
        
        多次失败登录后应标记为可疑
        Should be marked as suspicious after multiple failed logins
        """
        ip_address = "192.168.1.100"
        
        # 模拟多次失败登录 / Simulate multiple failed logins
        for i in range(FAILED_LOGIN_THRESHOLD - 1):
            await service.record_login(
                username=f"user{i}",
                success=False,
                login_method="password",
                ip_address=ip_address,
                device_info={"browser": "Chrome"},
                failure_reason="Invalid password",
            )
        
        # 下一次登录应该被标记为可疑 / Next login should be marked as suspicious
        log_id = await service.record_login(
            username="attacker",
            success=False,
            login_method="password",
            ip_address=ip_address,
            device_info={"browser": "Chrome"},
            failure_reason="Invalid password",
        )
        
        record = await repository.get_by_id(UUID(log_id))
        
        # 验证被标记为可疑 / Verify marked as suspicious
        assert record is not None
        assert record.is_suspicious is True
    
    @pytest.mark.asyncio
    async def test_suspicious_login_different_ip_not_suspicious(self, service, repository):
        """
        测试不同IP不会被标记为可疑 / Test different IP is not marked as suspicious
        """
        # 从不同IP失败登录 / Failed logins from different IPs
        for i in range(FAILED_LOGIN_THRESHOLD + 1):
            log_id = await service.record_login(
                username=f"user{i}",
                success=False,
                login_method="password",
                ip_address=f"192.168.1.{i}",
                device_info={"browser": "Chrome"},
                failure_reason="Invalid password",
            )
        
        record = await repository.get_by_id(UUID(log_id))
        
        # 不同IP不应被标记为可疑 / Different IPs should not be marked as suspicious
        assert record is not None
        assert record.is_suspicious is False
    
    @pytest.mark.asyncio
    async def test_record_trade(self, service, repository):
        """
        测试交易日志记录 / Test trade log recording
        """
        user_id = uuid4()
        
        log_id = await service.record_trade(
            user_id=user_id,
            trade_type="signal_generated",
            details={"direction": "BUY", "strength": 0.8},
            signal_id="sig-123",
            strategy_id="strat-456",
            symbol="AAPL",
        )
        
        record = await repository.get_by_id(UUID(log_id))
        
        assert record is not None
        assert record.user_id == user_id
        assert record.trade_type == "signal_generated"
        assert record.signal_id == "sig-123"
        assert record.strategy_id == "strat-456"
        assert record.symbol == "AAPL"
    
    @pytest.mark.asyncio
    async def test_record_system(self, service, repository):
        """
        测试系统日志记录 / Test system log recording
        """
        log_id = await service.record_system(
            system_event_type="config_changed",
            operator="admin",
            config_key="max_position_size",
            old_value={"value": 100},
            new_value={"value": 200},
        )
        
        record = await repository.get_by_id(UUID(log_id))
        
        assert record is not None
        assert record.system_event_type == "config_changed"
        assert record.operator == "admin"
        assert record.config_key == "max_position_size"
    
    @pytest.mark.asyncio
    async def test_record_logout(self, service, repository):
        """
        测试登出日志记录 / Test logout log recording
        """
        user_id = uuid4()
        
        log_id = await service.record_logout(
            user_id=user_id,
            username="testuser",
            ip_address="192.168.1.1",
            session_duration=3600.5,
        )
        
        record = await repository.get_by_id(UUID(log_id))
        
        assert record is not None
        assert record.user_id == user_id
        assert record.username == "testuser"
        assert record.session_duration == 3600.5
    
    @pytest.mark.asyncio
    async def test_trace_context_integration(self, service, repository):
        """
        测试与链路上下文的集成 / Test integration with trace context
        """
        # 设置上下文 / Set context
        trace_id = "test-trace-123"
        request_id = "test-request-456"
        TraceContext.set_trace_id(trace_id)
        TraceContext.set_request_id(request_id)
        TraceContext.set_ip_address("10.0.0.1")
        TraceContext.set_user_agent("TestAgent/1.0")
        
        log_id = await service.record_operation(
            user_id=uuid4(),
            operation_type=OperationType.CREATE,
            resource_type="strategy",
            resource_id="strat-123",
        )
        
        record = await repository.get_by_id(UUID(log_id))
        
        # 验证上下文信息被正确记录 / Verify context info was recorded correctly
        assert record is not None
        assert record.trace_id == trace_id
        assert record.request_id == request_id
        assert record.ip_address == "10.0.0.1"
        assert record.user_agent == "TestAgent/1.0"
