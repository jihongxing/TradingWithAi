# -*- coding: utf-8 -*-
"""
错误处理器测试
Error handler tests

**Feature: Phase 1.5research-workbench, Property 6: Backtest Error Display Completeness**
测试错误处理和显示的完整性
Tests completeness of error handling and display
"""
from datetime import datetime

import pytest
from hypothesis import given, settings, strategies as st

from src.ui.streamlit.api.base_client import APIError
from src.ui.streamlit.models import (
    BacktestConfig,
    BacktestResult,
    BacktestStatus,
    StrategyConfig,
    ValidationError,
    ValidationResult,
)
from src.ui.streamlit.utils.error_handler import ErrorHandler


class TestErrorHandler:
    """错误处理器测试 / Error handler tests"""
    
    def test_handle_api_error_400(self):
        """测试处理400错误 / Test handling 400 error"""
        error = APIError(status_code=400, message="Bad request")
        
        message = ErrorHandler.handle_api_error(error)
        
        assert len(message) > 0
        assert "参数" in message or "parameter" in message.lower()
    
    def test_handle_api_error_401(self):
        """测试处理401错误 / Test handling 401 error"""
        error = APIError(status_code=401, message="Unauthorized")
        
        message = ErrorHandler.handle_api_error(error)
        
        assert len(message) > 0
        assert "登录" in message or "login" in message.lower()
    
    def test_handle_api_error_500(self):
        """测试处理500错误 / Test handling 500 error"""
        error = APIError(status_code=500, message="Internal server error")
        
        message = ErrorHandler.handle_api_error(error)
        
        assert len(message) > 0
        assert "服务器" in message or "server" in message.lower()
    
    def test_handle_api_error_unknown(self):
        """测试处理未知错误 / Test handling unknown error"""
        error = APIError(status_code=999, message="Unknown error")
        
        message = ErrorHandler.handle_api_error(error)
        
        assert len(message) > 0
    
    def test_handle_validation_error_valid(self):
        """测试处理有效验证结果 / Test handling valid validation result"""
        result = ValidationResult(is_valid=True, errors=[])
        
        message = ErrorHandler.handle_validation_error(result)
        
        assert message == ""
    
    def test_handle_validation_error_with_errors(self):
        """测试处理带错误的验证结果 / Test handling validation result with errors"""
        result = ValidationResult(
            is_valid=False,
            errors=[
                ValidationError(line=10, message="Syntax error", code="SYNTAX_ERROR"),
            ]
        )
        
        message = ErrorHandler.handle_validation_error(result)
        
        assert len(message) > 0
        assert "10" in message  # 行号 / Line number
    
    def test_format_backtest_error_with_message(self):
        """
        **Property 6: Backtest Error Display Completeness**
        测试回测错误显示包含错误原因
        Test that backtest error display includes error reason
        """
        result = BacktestResult(
            backtest_id="test-001",
            strategy_id="strategy-001",
            status=BacktestStatus.FAILED,
            config=BacktestConfig(
                strategy_id="strategy-001",
                strategy_config=StrategyConfig(
                    start_date=datetime(2023, 1, 1),
                    end_date=datetime(2023, 12, 31),
                ),
            ),
            error_message="Division by zero in strategy code",
            created_at=datetime.now(),
        )
        
        message = ErrorHandler.format_backtest_error(result)
        
        assert "Division by zero" in message
        assert "错误原因" in message or "Error reason" in message
    
    def test_format_backtest_error_with_stack_trace(self):
        """
        **Property 6: Backtest Error Display Completeness**
        测试回测错误显示包含堆栈信息
        Test that backtest error display includes stack trace
        """
        result = BacktestResult(
            backtest_id="test-001",
            strategy_id="strategy-001",
            status=BacktestStatus.FAILED,
            config=BacktestConfig(
                strategy_id="strategy-001",
                strategy_config=StrategyConfig(
                    start_date=datetime(2023, 1, 1),
                    end_date=datetime(2023, 12, 31),
                ),
            ),
            error_message="Error occurred",
            error_stack_trace="Traceback (most recent call last):\n  File 'test.py', line 10\n    x = 1/0\nZeroDivisionError",
            created_at=datetime.now(),
        )
        
        message = ErrorHandler.format_backtest_error(result)
        
        assert "Traceback" in message
        assert "堆栈" in message or "Stack trace" in message
    
    def test_format_backtest_error_no_message(self):
        """测试无错误消息的回测错误 / Test backtest error without message"""
        result = BacktestResult(
            backtest_id="test-001",
            strategy_id="strategy-001",
            status=BacktestStatus.FAILED,
            config=BacktestConfig(
                strategy_id="strategy-001",
                strategy_config=StrategyConfig(
                    start_date=datetime(2023, 1, 1),
                    end_date=datetime(2023, 12, 31),
                ),
            ),
            error_message=None,
            created_at=datetime.now(),
        )
        
        message = ErrorHandler.format_backtest_error(result)
        
        assert "未知错误" in message or "Unknown error" in message
    
    def test_get_retry_suggestion_timeout(self):
        """测试超时重试建议 / Test timeout retry suggestion"""
        suggestion = ErrorHandler.get_retry_suggestion(408)
        
        assert suggestion is not None
        assert "重试" in suggestion or "retry" in suggestion.lower()
    
    def test_get_retry_suggestion_401(self):
        """测试401重试建议 / Test 401 retry suggestion"""
        suggestion = ErrorHandler.get_retry_suggestion(401)
        
        assert suggestion is not None
        assert "登录" in suggestion or "login" in suggestion.lower()
    
    def test_get_retry_suggestion_none(self):
        """测试无重试建议 / Test no retry suggestion"""
        suggestion = ErrorHandler.get_retry_suggestion(400)
        
        assert suggestion is None
    
    @given(status_code=st.sampled_from([400, 401, 403, 404, 408, 500, 502, 503]))
    @settings(max_examples=20)
    def test_api_error_message_not_empty_property(self, status_code: int):
        """测试API错误消息非空 / Test API error message is not empty"""
        error = APIError(status_code=status_code, message="Test error")
        
        message = ErrorHandler.handle_api_error(error)
        
        assert len(message) > 0
