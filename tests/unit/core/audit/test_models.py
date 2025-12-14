"""
审计事件模型测试 / Audit Event Model Tests

测试审计事件模型的验证和属性
Tests audit event model validation and properties
"""
import pytest
from datetime import datetime
from uuid import UUID, uuid4

from hypothesis import given, strategies as st, settings

from src.core.audit.constants import AuditEventType, OperationType
from src.core.audit.models import (
    AuditEvent,
    OperationAuditEvent,
    LoginAuditEvent,
    TradeAuditEvent,
    SystemAuditEvent,
)


class TestOperationAuditEvent:
    """
    操作审计事件测试 / Operation audit event tests
    """
    
    @given(
        operation_type=st.sampled_from([OperationType.CREATE, OperationType.UPDATE, OperationType.DELETE]),
        resource_type=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        resource_id=st.text(min_size=1, max_size=100).filter(lambda x: x.strip()),
    )
    @settings(max_examples=100)
    def test_operation_log_required_fields(
        self,
        operation_type: OperationType,
        resource_type: str,
        resource_id: str,
    ):
        """
        **Feature: audit-log, Property 1: Operation Log Required Fields**
        **Validates: Requirements 1.1**
        
        对于任何操作事件，日志必须包含必填字段
        For any operation event, log must contain required fields
        """
        user_id = uuid4()
        trace_id = str(uuid4())
        request_id = str(uuid4())
        ip_address = "192.168.1.1"
        
        event = OperationAuditEvent(
            user_id=user_id,
            operation_type=operation_type,
            resource_type=resource_type,
            resource_id=resource_id,
            trace_id=trace_id,
            request_id=request_id,
            ip_address=ip_address,
        )
        
        # 验证必填字段存在 / Verify required fields exist
        assert event.user_id == user_id
        assert event.operation_type == operation_type
        assert event.resource_type == resource_type
        assert event.resource_id == resource_id
        assert event.timestamp is not None
        assert isinstance(event.timestamp, datetime)
        assert event.trace_id == trace_id
        assert event.request_id == request_id
    
    @given(
        error_code=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        error_message=st.text(min_size=1, max_size=200).filter(lambda x: x.strip()),
    )
    @settings(max_examples=100)
    def test_failed_operation_error_fields(
        self,
        error_code: str,
        error_message: str,
    ):
        """
        **Feature: audit-log, Property 4: Failed Operation Error Fields**
        **Validates: Requirements 1.4**
        
        对于任何失败的操作，日志必须包含错误字段
        For any failed operation, log must contain error fields
        """
        event = OperationAuditEvent(
            user_id=uuid4(),
            operation_type=OperationType.CREATE,
            resource_type="strategy",
            resource_id="test-123",
            trace_id=str(uuid4()),
            request_id=str(uuid4()),
            ip_address="192.168.1.1",
            success=False,
            error_code=error_code,
            error_message=error_message,
        )
        
        # 验证失败操作包含错误字段 / Verify failed operation contains error fields
        assert event.success is False
        assert event.error_code == error_code
        assert event.error_message == error_message
    
    def test_operation_event_default_values(self):
        """
        测试操作事件默认值 / Test operation event default values
        """
        event = OperationAuditEvent(
            user_id=uuid4(),
            operation_type=OperationType.CREATE,
            resource_type="strategy",
            resource_id="test-123",
            trace_id=str(uuid4()),
            request_id=str(uuid4()),
            ip_address="192.168.1.1",
        )
        
        assert event.event_type == AuditEventType.OPERATION
        assert event.success is True
        assert event.error_code is None
        assert event.error_message is None
        assert event.old_value is None
        assert event.new_value is None


class TestLoginAuditEvent:
    """
    登录审计事件测试 / Login audit event tests
    """
    
    def test_successful_login_required_fields(self):
        """
        测试成功登录必填字段 / Test successful login required fields
        """
        user_id = uuid4()
        event = LoginAuditEvent(
            user_id=user_id,
            username="testuser",
            login_method="password",
            success=True,
            ip_address="192.168.1.1",
            device_info={"browser": "Chrome", "os": "Windows"},
            trace_id=str(uuid4()),
            request_id=str(uuid4()),
        )
        
        assert event.user_id == user_id
        assert event.username == "testuser"
        assert event.login_method == "password"
        assert event.success is True
        assert event.ip_address == "192.168.1.1"
        assert event.device_info == {"browser": "Chrome", "os": "Windows"}
        assert event.timestamp is not None
    
    def test_failed_login_required_fields(self):
        """
        测试失败登录必填字段 / Test failed login required fields
        """
        event = LoginAuditEvent(
            username="testuser",
            login_method="password",
            success=False,
            failure_reason="Invalid password",
            ip_address="192.168.1.1",
            device_info={"browser": "Chrome", "os": "Windows"},
            trace_id=str(uuid4()),
            request_id=str(uuid4()),
        )
        
        assert event.success is False
        assert event.failure_reason == "Invalid password"
        assert event.username == "testuser"
        assert event.ip_address == "192.168.1.1"
        assert event.device_info is not None


class TestTradeAuditEvent:
    """
    交易审计事件测试 / Trade audit event tests
    """
    
    def test_trade_event_creation(self):
        """
        测试交易事件创建 / Test trade event creation
        """
        user_id = uuid4()
        event = TradeAuditEvent(
            user_id=user_id,
            trade_type="signal_generated",
            signal_id="sig-123",
            strategy_id="strat-456",
            symbol="AAPL",
            details={"direction": "BUY", "strength": 0.8},
            trace_id=str(uuid4()),
            request_id=str(uuid4()),
        )
        
        assert event.user_id == user_id
        assert event.trade_type == "signal_generated"
        assert event.signal_id == "sig-123"
        assert event.strategy_id == "strat-456"
        assert event.symbol == "AAPL"
        assert event.event_type == AuditEventType.TRADE


class TestSystemAuditEvent:
    """
    系统审计事件测试 / System audit event tests
    """
    
    def test_system_event_creation(self):
        """
        测试系统事件创建 / Test system event creation
        """
        event = SystemAuditEvent(
            system_event_type="config_changed",
            operator="admin",
            config_key="max_position_size",
            old_value={"value": 100},
            new_value={"value": 200},
            trace_id=str(uuid4()),
            request_id=str(uuid4()),
        )
        
        assert event.system_event_type == "config_changed"
        assert event.operator == "admin"
        assert event.config_key == "max_position_size"
        assert event.event_type == AuditEventType.SYSTEM
