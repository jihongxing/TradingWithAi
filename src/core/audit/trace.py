"""
链路追踪上下文 / Trace Context

提供分布式链路追踪的上下文管理
Provides context management for distributed tracing
"""
from contextvars import ContextVar
from typing import Optional
from uuid import uuid4


# 上下文变量 / Context variables
_trace_id: ContextVar[Optional[str]] = ContextVar('trace_id', default=None)
_request_id: ContextVar[Optional[str]] = ContextVar('request_id', default=None)
_user_id: ContextVar[Optional[str]] = ContextVar('user_id', default=None)
_ip_address: ContextVar[Optional[str]] = ContextVar('ip_address', default=None)
_user_agent: ContextVar[Optional[str]] = ContextVar('user_agent', default=None)


class TraceContext:
    """
    链路追踪上下文管理器 / Trace context manager
    
    管理请求链路中的上下文信息，包括trace_id、request_id、user_id等
    Manages context information in request chain including trace_id, request_id, user_id, etc.
    
    Example:
        # 设置上下文 / Set context
        TraceContext.set_trace_id("abc-123")
        TraceContext.set_user_id("user-456")
        
        # 获取上下文 / Get context
        trace_id = TraceContext.get_trace_id()
        user_id = TraceContext.get_user_id()
    """
    
    @staticmethod
    def generate_id() -> str:
        """
        生成唯一ID / Generate unique ID
        
        Returns:
            str: 唯一标识符 / Unique identifier
        """
        return str(uuid4())
    
    @staticmethod
    def get_trace_id() -> str:
        """
        获取当前trace_id / Get current trace_id
        
        如果不存在则自动生成新的trace_id
        Auto-generates new trace_id if not exists
        
        Returns:
            str: 链路追踪ID / Trace ID
        """
        trace_id = _trace_id.get()
        if trace_id is None:
            trace_id = TraceContext.generate_id()
            _trace_id.set(trace_id)
        return trace_id
    
    @staticmethod
    def set_trace_id(trace_id: str) -> None:
        """
        设置trace_id / Set trace_id
        
        Args:
            trace_id: 链路追踪ID / Trace ID
        """
        _trace_id.set(trace_id)
    
    @staticmethod
    def get_request_id() -> str:
        """
        获取当前request_id / Get current request_id
        
        如果不存在则自动生成新的request_id
        Auto-generates new request_id if not exists
        
        Returns:
            str: 请求ID / Request ID
        """
        request_id = _request_id.get()
        if request_id is None:
            request_id = TraceContext.generate_id()
            _request_id.set(request_id)
        return request_id
    
    @staticmethod
    def set_request_id(request_id: str) -> None:
        """
        设置request_id / Set request_id
        
        Args:
            request_id: 请求ID / Request ID
        """
        _request_id.set(request_id)
    
    @staticmethod
    def get_user_id() -> Optional[str]:
        """
        获取当前user_id / Get current user_id
        
        Returns:
            Optional[str]: 用户ID / User ID
        """
        return _user_id.get()
    
    @staticmethod
    def set_user_id(user_id: str) -> None:
        """
        设置user_id / Set user_id
        
        Args:
            user_id: 用户ID / User ID
        """
        _user_id.set(user_id)
    
    @staticmethod
    def get_ip_address() -> Optional[str]:
        """
        获取当前IP地址 / Get current IP address
        
        Returns:
            Optional[str]: IP地址 / IP address
        """
        return _ip_address.get()
    
    @staticmethod
    def set_ip_address(ip: str) -> None:
        """
        设置IP地址 / Set IP address
        
        Args:
            ip: IP地址 / IP address
        """
        _ip_address.set(ip)
    
    @staticmethod
    def get_user_agent() -> Optional[str]:
        """
        获取当前User-Agent / Get current User-Agent
        
        Returns:
            Optional[str]: User-Agent
        """
        return _user_agent.get()
    
    @staticmethod
    def set_user_agent(user_agent: str) -> None:
        """
        设置User-Agent / Set User-Agent
        
        Args:
            user_agent: User-Agent字符串 / User-Agent string
        """
        _user_agent.set(user_agent)
    
    @staticmethod
    def clear() -> None:
        """
        清除所有上下文 / Clear all context
        
        在请求结束时调用以清理上下文
        Called at end of request to clean up context
        """
        _trace_id.set(None)
        _request_id.set(None)
        _user_id.set(None)
        _ip_address.set(None)
        _user_agent.set(None)
    
    @staticmethod
    def get_context() -> dict:
        """
        获取完整上下文 / Get full context
        
        Returns:
            dict: 包含所有上下文信息的字典 / Dictionary with all context info
        """
        return {
            "trace_id": TraceContext.get_trace_id(),
            "request_id": TraceContext.get_request_id(),
            "user_id": TraceContext.get_user_id(),
            "ip_address": TraceContext.get_ip_address(),
            "user_agent": TraceContext.get_user_agent(),
        }
