"""
链路追踪上下文测试 / Trace Context Tests

测试链路追踪上下文的功能
Tests trace context functionality
"""
import pytest
from uuid import UUID

from hypothesis import given, strategies as st, settings

from src.core.audit.trace import TraceContext


class TestTraceContext:
    """
    链路追踪上下文测试 / Trace context tests
    """
    
    def setup_method(self):
        """
        每个测试前清理上下文 / Clear context before each test
        """
        TraceContext.clear()
    
    def teardown_method(self):
        """
        每个测试后清理上下文 / Clear context after each test
        """
        TraceContext.clear()
    
    @given(st.integers(min_value=1, max_value=100))
    @settings(max_examples=50)
    def test_trace_id_uniqueness(self, num_requests: int):
        """
        **Feature: audit-log, Property 16: Trace ID Uniqueness**
        **Validates: Requirements 6.1**
        
        对于任意数量的请求，所有trace_id必须唯一
        For any number of requests, all trace_ids must be unique
        """
        trace_ids = set()
        
        for _ in range(num_requests):
            # 清理上下文以模拟新请求 / Clear context to simulate new request
            TraceContext.clear()
            
            # 获取新的trace_id / Get new trace_id
            trace_id = TraceContext.get_trace_id()
            
            # 验证唯一性 / Verify uniqueness
            assert trace_id not in trace_ids, f"Duplicate trace_id found: {trace_id}"
            trace_ids.add(trace_id)
        
        # 验证生成了正确数量的唯一ID / Verify correct number of unique IDs generated
        assert len(trace_ids) == num_requests
    
    def test_trace_context_presence(self):
        """
        **Feature: audit-log, Property 17: Trace Context Presence**
        **Validates: Requirements 6.2**
        
        审计日志必须包含trace_id和request_id字段
        Audit log must contain trace_id and request_id fields
        """
        # 获取上下文 / Get context
        context = TraceContext.get_context()
        
        # 验证trace_id和request_id存在 / Verify trace_id and request_id exist
        assert "trace_id" in context
        assert "request_id" in context
        assert context["trace_id"] is not None
        assert context["request_id"] is not None
        
        # 验证格式正确 / Verify format is correct
        assert len(context["trace_id"]) == 36  # UUID format
        assert len(context["request_id"]) == 36  # UUID format
    
    def test_set_and_get_trace_id(self):
        """
        测试设置和获取trace_id / Test set and get trace_id
        """
        test_trace_id = "test-trace-id-123"
        TraceContext.set_trace_id(test_trace_id)
        
        assert TraceContext.get_trace_id() == test_trace_id
    
    def test_set_and_get_request_id(self):
        """
        测试设置和获取request_id / Test set and get request_id
        """
        test_request_id = "test-request-id-456"
        TraceContext.set_request_id(test_request_id)
        
        assert TraceContext.get_request_id() == test_request_id
    
    def test_set_and_get_user_id(self):
        """
        测试设置和获取user_id / Test set and get user_id
        """
        test_user_id = "user-789"
        TraceContext.set_user_id(test_user_id)
        
        assert TraceContext.get_user_id() == test_user_id
    
    def test_set_and_get_ip_address(self):
        """
        测试设置和获取IP地址 / Test set and get IP address
        """
        test_ip = "192.168.1.100"
        TraceContext.set_ip_address(test_ip)
        
        assert TraceContext.get_ip_address() == test_ip
    
    def test_set_and_get_user_agent(self):
        """
        测试设置和获取User-Agent / Test set and get User-Agent
        """
        test_ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        TraceContext.set_user_agent(test_ua)
        
        assert TraceContext.get_user_agent() == test_ua
    
    def test_clear_context(self):
        """
        测试清理上下文 / Test clear context
        """
        # 设置所有上下文 / Set all context
        TraceContext.set_trace_id("trace-123")
        TraceContext.set_request_id("request-456")
        TraceContext.set_user_id("user-789")
        TraceContext.set_ip_address("192.168.1.1")
        TraceContext.set_user_agent("TestAgent")
        
        # 清理上下文 / Clear context
        TraceContext.clear()
        
        # 验证user_id和ip_address被清理 / Verify user_id and ip_address are cleared
        assert TraceContext.get_user_id() is None
        assert TraceContext.get_ip_address() is None
        assert TraceContext.get_user_agent() is None
    
    def test_auto_generate_trace_id_when_not_set(self):
        """
        测试未设置时自动生成trace_id / Test auto-generate trace_id when not set
        """
        TraceContext.clear()
        
        # 第一次获取应该自动生成 / First get should auto-generate
        trace_id = TraceContext.get_trace_id()
        assert trace_id is not None
        assert len(trace_id) == 36  # UUID format
        
        # 再次获取应该返回相同的值 / Second get should return same value
        assert TraceContext.get_trace_id() == trace_id
    
    def test_auto_generate_request_id_when_not_set(self):
        """
        测试未设置时自动生成request_id / Test auto-generate request_id when not set
        """
        TraceContext.clear()
        
        # 第一次获取应该自动生成 / First get should auto-generate
        request_id = TraceContext.get_request_id()
        assert request_id is not None
        assert len(request_id) == 36  # UUID format
        
        # 再次获取应该返回相同的值 / Second get should return same value
        assert TraceContext.get_request_id() == request_id
    
    def test_get_full_context(self):
        """
        测试获取完整上下文 / Test get full context
        """
        TraceContext.set_trace_id("trace-123")
        TraceContext.set_request_id("request-456")
        TraceContext.set_user_id("user-789")
        TraceContext.set_ip_address("192.168.1.1")
        TraceContext.set_user_agent("TestAgent")
        
        context = TraceContext.get_context()
        
        assert context["trace_id"] == "trace-123"
        assert context["request_id"] == "request-456"
        assert context["user_id"] == "user-789"
        assert context["ip_address"] == "192.168.1.1"
        assert context["user_agent"] == "TestAgent"
