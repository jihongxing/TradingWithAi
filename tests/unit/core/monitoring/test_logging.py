"""
日志模块属性测试 / Logging Module Property Tests

使用Hypothesis进行属性测试，验证日志模块的核心行为
Uses Hypothesis for property-based testing to verify logging module core behaviors

测试属性 / Test Properties:
10. 结构化日志格式有效性 / Structured log format validity
11. 请求日志上下文字段 / Request log context fields
12. 业务事件日志字段 / Business event log fields
13. 错误日志字段 / Error log fields
"""

import json
from datetime import datetime, timezone

import pytest
from hypothesis import given, settings, strategies as st

from src.core.monitoring.logging import (
    StructuredLogger,
    JSONFormatter,
    configure_logging,
    get_logger,
)
from src.core.monitoring.log_models import (
    BaseLogEntry,
    RequestLogEntry,
    ErrorLogEntry,
    BusinessEventLog,
    BusinessEventType,
    LogLevel,
)


# ============================================================================
# Property 10: 结构化日志格式有效性 / Structured Log Format Validity
# Validates: Requirements 7.1
# ============================================================================

class TestStructuredLogFormatValidity:
    """
    测试结构化日志格式有效性 / Test Structured Log Format Validity
    
    验证所有日志输出都是有效的JSON格式
    Verifies all log outputs are valid JSON format
    """
    
    @given(
        message=st.text(min_size=1, max_size=200),
        level=st.sampled_from(["DEBUG", "INFO", "WARNING", "ERROR"])
    )
    @settings(max_examples=30)
    def test_base_log_entry_produces_valid_json(self, message: str, level: str):
        """
        测试基础日志条目产生有效JSON / Test base log entry produces valid JSON
        
        Property: BaseLogEntry.to_dict()必须产生可序列化为JSON的字典
        Property: BaseLogEntry.to_dict() must produce JSON-serializable dict
        """
        entry = BaseLogEntry(
            message=message,
            level=LogLevel(level)
        )
        
        result = entry.to_dict()
        
        # 验证可以序列化为JSON / Verify can serialize to JSON
        json_str = json.dumps(result)
        assert json_str is not None
        
        # 验证可以反序列化 / Verify can deserialize
        parsed = json.loads(json_str)
        assert parsed["message"] == message
        assert parsed["level"] == level
    
    @given(
        message=st.text(min_size=1, max_size=100),
        trace_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N')))
    )
    @settings(max_examples=30)
    def test_log_entry_includes_timestamp(self, message: str, trace_id: str):
        """
        测试日志条目包含时间戳 / Test log entry includes timestamp
        
        Property: 所有日志条目必须包含ISO格式的时间戳
        Property: All log entries must include ISO format timestamp
        """
        entry = BaseLogEntry(
            message=message,
            trace_id=trace_id
        )
        
        result = entry.to_dict()
        
        # 验证时间戳存在且格式正确 / Verify timestamp exists and format is correct
        assert "timestamp" in result
        # 验证可以解析为datetime / Verify can parse as datetime
        parsed_time = datetime.fromisoformat(result["timestamp"].replace("Z", "+00:00"))
        assert parsed_time is not None
    
    def test_structured_logger_context_binding(self):
        """
        测试结构化日志器上下文绑定 / Test structured logger context binding
        
        Property: bind()必须返回包含绑定上下文的新日志器
        Property: bind() must return new logger with bound context
        """
        logger = StructuredLogger(name="test")
        
        bound_logger = logger.bind(request_id="req-123", user_id="user-456")
        
        assert bound_logger.context["request_id"] == "req-123"
        assert bound_logger.context["user_id"] == "user-456"
        
        # 原日志器不受影响 / Original logger unaffected
        assert "request_id" not in logger.context
    
    def test_structured_logger_unbind(self):
        """
        测试结构化日志器解绑 / Test structured logger unbind
        
        Property: unbind()必须移除指定的上下文字段
        Property: unbind() must remove specified context fields
        """
        logger = StructuredLogger(name="test")
        bound_logger = logger.bind(request_id="req-123", user_id="user-456")
        
        unbound_logger = bound_logger.unbind("request_id")
        
        assert "request_id" not in unbound_logger.context
        assert unbound_logger.context["user_id"] == "user-456"


# ============================================================================
# Property 11: 请求日志上下文字段 / Request Log Context Fields
# Validates: Requirements 7.2
# ============================================================================

class TestRequestLogContextFields:
    """
    测试请求日志上下文字段 / Test Request Log Context Fields
    
    验证请求日志包含所有必需的上下文字段
    Verifies request logs contain all required context fields
    """
    
    @given(
        request_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        method=st.sampled_from(["GET", "POST", "PUT", "DELETE", "PATCH"]),
        path=st.text(min_size=1, max_size=100).map(lambda x: "/" + x.replace(" ", "_")),
        status_code=st.integers(min_value=100, max_value=599),
        duration_ms=st.floats(min_value=0.1, max_value=10000.0)
    )
    @settings(max_examples=30)
    def test_request_log_contains_required_fields(
        self,
        request_id: str,
        method: str,
        path: str,
        status_code: int,
        duration_ms: float
    ):
        """
        测试请求日志包含必需字段 / Test request log contains required fields
        
        Property: RequestLogEntry必须包含request_id, method, path, status_code, duration_ms
        Property: RequestLogEntry must contain request_id, method, path, status_code, duration_ms
        """
        entry = RequestLogEntry(
            message="HTTP Request",
            request_id=request_id,
            method=method,
            path=path,
            status_code=status_code,
            duration_ms=duration_ms
        )
        
        assert entry.request_id == request_id
        assert entry.method == method
        assert entry.path == path
        assert entry.status_code == status_code
        assert entry.duration_ms == duration_ms
    
    @given(
        trace_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        user_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N')))
    )
    @settings(max_examples=20)
    def test_request_log_supports_optional_context(
        self,
        trace_id: str,
        user_id: str
    ):
        """
        测试请求日志支持可选上下文 / Test request log supports optional context
        
        Property: RequestLogEntry必须支持trace_id, user_id等可选字段
        Property: RequestLogEntry must support optional fields like trace_id, user_id
        """
        entry = RequestLogEntry(
            message="HTTP Request",
            request_id="req-123",
            method="GET",
            path="/api/test",
            status_code=200,
            duration_ms=10.0,
            trace_id=trace_id,
            user_id=user_id
        )
        
        assert entry.trace_id == trace_id
        assert entry.user_id == user_id


# ============================================================================
# Property 12: 业务事件日志字段 / Business Event Log Fields
# Validates: Requirements 7.3
# ============================================================================

class TestBusinessEventLogFields:
    """
    测试业务事件日志字段 / Test Business Event Log Fields
    
    验证业务事件日志包含所有必需字段
    Verifies business event logs contain all required fields
    """
    
    @given(
        event_type=st.sampled_from(list(BusinessEventType)),
        entity_type=st.sampled_from(["strategy", "backtest", "order", "model"]),
        entity_id=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N')))
    )
    @settings(max_examples=30)
    def test_business_event_contains_required_fields(
        self,
        event_type: BusinessEventType,
        entity_type: str,
        entity_id: str
    ):
        """
        测试业务事件包含必需字段 / Test business event contains required fields
        
        Property: BusinessEventLog必须包含event_type, entity_type, entity_id
        Property: BusinessEventLog must contain event_type, entity_type, entity_id
        """
        entry = BusinessEventLog(
            message="Business event",
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id
        )
        
        assert entry.event_type == event_type
        assert entry.entity_type == entity_type
        assert entry.entity_id == entity_id
    
    @given(
        previous_state=st.sampled_from(["pending", "running", "completed", None]),
        current_state=st.sampled_from(["pending", "running", "completed", "failed"])
    )
    @settings(max_examples=20)
    def test_business_event_supports_state_transition(
        self,
        previous_state: str,
        current_state: str
    ):
        """
        测试业务事件支持状态转换 / Test business event supports state transition
        
        Property: BusinessEventLog必须支持previous_state和current_state
        Property: BusinessEventLog must support previous_state and current_state
        """
        entry = BusinessEventLog(
            message="State changed",
            event_type=BusinessEventType.BACKTEST_COMPLETED,
            entity_type="backtest",
            entity_id="bt-123",
            previous_state=previous_state,
            current_state=current_state
        )
        
        assert entry.previous_state == previous_state
        assert entry.current_state == current_state
    
    def test_business_event_metadata(self):
        """
        测试业务事件元数据 / Test business event metadata
        
        Property: BusinessEventLog必须支持任意元数据
        Property: BusinessEventLog must support arbitrary metadata
        """
        metadata = {
            "duration_seconds": 120.5,
            "total_trades": 50,
            "sharpe_ratio": 1.5
        }
        
        entry = BusinessEventLog(
            message="Backtest completed",
            event_type=BusinessEventType.BACKTEST_COMPLETED,
            entity_type="backtest",
            entity_id="bt-123",
            metadata=metadata
        )
        
        assert entry.metadata == metadata


# ============================================================================
# Property 13: 错误日志字段 / Error Log Fields
# Validates: Requirements 7.4
# ============================================================================

class TestErrorLogFields:
    """
    测试错误日志字段 / Test Error Log Fields
    
    验证错误日志包含所有必需字段
    Verifies error logs contain all required fields
    """
    
    @given(
        error_code=st.text(min_size=1, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'P'))),
        error_type=st.sampled_from([
            "ValueError", "TypeError", "ConnectionError",
            "TimeoutError", "ValidationError"
        ])
    )
    @settings(max_examples=30)
    def test_error_log_contains_required_fields(
        self,
        error_code: str,
        error_type: str
    ):
        """
        测试错误日志包含必需字段 / Test error log contains required fields
        
        Property: ErrorLogEntry必须包含error_code和error_type
        Property: ErrorLogEntry must contain error_code and error_type
        """
        entry = ErrorLogEntry(
            message="An error occurred",
            level=LogLevel.ERROR,
            error_code=error_code,
            error_type=error_type
        )
        
        assert entry.error_code == error_code
        assert entry.error_type == error_type
        assert entry.level == LogLevel.ERROR
    
    @given(
        stack_trace=st.text(min_size=10, max_size=500)
    )
    @settings(max_examples=20)
    def test_error_log_supports_stack_trace(self, stack_trace: str):
        """
        测试错误日志支持堆栈跟踪 / Test error log supports stack trace
        
        Property: ErrorLogEntry必须支持stack_trace字段
        Property: ErrorLogEntry must support stack_trace field
        """
        entry = ErrorLogEntry(
            message="Exception occurred",
            error_code="INTERNAL_ERROR",
            error_type="RuntimeError",
            stack_trace=stack_trace
        )
        
        assert entry.stack_trace == stack_trace
    
    def test_error_log_context(self):
        """
        测试错误日志上下文 / Test error log context
        
        Property: ErrorLogEntry必须支持context字段
        Property: ErrorLogEntry must support context field
        """
        context = {
            "host": "localhost",
            "port": 5432,
            "database": "quant_db"
        }
        
        entry = ErrorLogEntry(
            message="Database connection failed",
            error_code="DB_CONNECTION_ERROR",
            error_type="ConnectionError",
            context=context
        )
        
        assert entry.context == context
    
    def test_error_log_handled_flag(self):
        """
        测试错误日志处理标志 / Test error log handled flag
        
        Property: ErrorLogEntry必须支持handled标志
        Property: ErrorLogEntry must support handled flag
        """
        entry = ErrorLogEntry(
            message="Error handled",
            error_code="HANDLED_ERROR",
            error_type="ValueError",
            handled=True
        )
        
        assert entry.handled is True


# ============================================================================
# 日志器功能测试 / Logger Functionality Tests
# ============================================================================

class TestStructuredLogger:
    """
    测试结构化日志器 / Test Structured Logger
    """
    
    def test_logger_creation(self):
        """
        测试日志器创建 / Test logger creation
        """
        logger = StructuredLogger(name="test_service")
        
        assert logger._name == "test_service"
        assert logger.context == {}
    
    def test_logger_with_initial_context(self):
        """
        测试带初始上下文的日志器 / Test logger with initial context
        """
        context = {"service": "api", "version": "1.0.0"}
        logger = StructuredLogger(name="test", context=context)
        
        assert logger.context == context
    
    def test_get_logger_returns_instance(self):
        """
        测试get_logger返回实例 / Test get_logger returns instance
        """
        logger = get_logger("my_service")
        
        assert isinstance(logger, StructuredLogger)
        assert logger._name == "my_service"
    
    def test_get_logger_default_name(self):
        """
        测试get_logger默认名称 / Test get_logger default name
        """
        logger = get_logger()
        
        assert isinstance(logger, StructuredLogger)
