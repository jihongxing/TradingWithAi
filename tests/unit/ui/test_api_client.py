# -*- coding: utf-8 -*-
"""
API客户端测试
API client tests

**Feature: Phase 1.5research-workbench, Property 16: API Request Authentication**
**Feature: Phase 1.5research-workbench, Property 2: Error Message Transformation**
测试API客户端的认证和错误处理
Tests API client authentication and error handling
"""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from hypothesis import given, settings, strategies as st

from src.ui.streamlit.api.base_client import (
    APIError,
    APIResponse,
    APITimeoutError,
    BaseAPIClient,
)


class TestBaseAPIClient:
    """基础API客户端测试 / Base API client tests"""
    
    def test_init_with_token(self):
        """测试带令牌初始化 / Test initialization with token"""
        client = BaseAPIClient(
            base_url="http://localhost:8000",
            token="test_token"
        )
        
        assert client.base_url == "http://localhost:8000"
        assert client.token == "test_token"
    
    def test_init_without_token(self):
        """测试不带令牌初始化 / Test initialization without token"""
        client = BaseAPIClient(base_url="http://localhost:8000/")
        
        assert client.base_url == "http://localhost:8000"
        assert client.token is None
    
    def test_set_token(self):
        """测试设置令牌 / Test set token"""
        client = BaseAPIClient(base_url="http://localhost:8000")
        client.set_token("new_token")
        
        assert client.token == "new_token"
    
    @given(token=st.text(min_size=1, max_size=100))
    @settings(max_examples=30)
    def test_build_headers_with_token(self, token: str):
        """
        **Property 16: API Request Authentication**
        测试带令牌时请求头包含Authorization
        Test that headers include Authorization when token is set
        """
        client = BaseAPIClient(
            base_url="http://localhost:8000",
            token=token
        )
        
        headers = client._build_headers()
        
        assert "Authorization" in headers
        assert headers["Authorization"].startswith("Bearer ")
        assert headers["Authorization"] == f"Bearer {token}"
    
    def test_build_headers_without_token(self):
        """测试不带令牌时请求头 / Test headers without token"""
        client = BaseAPIClient(base_url="http://localhost:8000")
        
        headers = client._build_headers()
        
        assert "Authorization" not in headers
        assert headers["Content-Type"] == "application/json"
        assert headers["Accept"] == "application/json"


class TestAPIError:
    """API错误测试 / API error tests"""
    
    def test_api_error_creation(self):
        """测试API错误创建 / Test API error creation"""
        error = APIError(
            status_code=400,
            message="Bad request",
            detail="Invalid parameter"
        )
        
        assert error.status_code == 400
        assert error.message == "Bad request"
        assert error.detail == "Invalid parameter"
    
    def test_api_timeout_error(self):
        """测试API超时错误 / Test API timeout error"""
        error = APITimeoutError(timeout=10.0)
        
        assert error.status_code == 408
        assert error.timeout == 10.0
        assert "10" in error.message


class TestErrorMessageTransformation:
    """错误消息转换测试 / Error message transformation tests"""
    
    @given(status_code=st.sampled_from([400, 401, 403, 404, 500]))
    @settings(max_examples=20)
    def test_error_has_message(self, status_code: int):
        """
        **Property 2: Error Message Transformation**
        测试API错误返回非空用户友好消息
        Test that API errors return non-empty user-friendly messages
        """
        from src.ui.streamlit.utils.error_handler import ErrorHandler
        
        error = APIError(
            status_code=status_code,
            message="Internal error details"
        )
        
        message = ErrorHandler.handle_api_error(error)
        
        # 消息非空 / Message is not empty
        assert len(message) > 0
        
        # 不暴露内部实现细节 / Does not expose internal implementation details
        assert "Traceback" not in message
        assert "File \"" not in message
