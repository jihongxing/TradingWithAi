# -*- coding: utf-8 -*-
"""
错误处理器
Error handler

处理API错误和验证错误，转换为用户友好的消息
Handles API errors and validation errors, converts to user-friendly messages
"""
from typing import Dict, Optional

from src.ui.streamlit.api.base_client import APIError
from src.ui.streamlit.models import BacktestResult, ValidationResult


class ErrorHandler:
    """
    错误处理器
    Error handler
    """
    
    # HTTP状态码到用户友好消息的映射
    # HTTP status code to user-friendly message mapping
    ERROR_MESSAGES: Dict[int, str] = {
        400: "请求参数错误，请检查输入 / Invalid request parameters, please check input",
        401: "登录已过期，请重新登录 / Session expired, please login again",
        403: "您没有权限执行此操作 / You don't have permission for this operation",
        404: "请求的资源不存在 / Requested resource not found",
        408: "请求超时，请检查网络连接后重试 / Request timeout, please check network and retry",
        422: "业务处理失败，请检查数据 / Business processing failed, please check data",
        500: "服务器内部错误，请稍后重试 / Server error, please retry later",
        502: "网关错误，服务暂时不可用 / Gateway error, service temporarily unavailable",
        503: "服务暂时不可用，请稍后重试 / Service temporarily unavailable, please retry later",
        504: "网关超时，请稍后重试 / Gateway timeout, please retry later",
    }
    
    # 错误代码到用户友好消息的映射
    # Error code to user-friendly message mapping
    ERROR_CODE_MESSAGES: Dict[str, str] = {
        "REQUIRED": "此字段为必填项 / This field is required",
        "INVALID_FORMAT": "格式不正确 / Invalid format",
        "OUT_OF_RANGE": "数值超出有效范围 / Value out of valid range",
        "NOT_FOUND": "资源不存在 / Resource not found",
        "DUPLICATE": "数据已存在 / Data already exists",
        "UNAUTHORIZED": "未授权访问 / Unauthorized access",
        "SYNTAX_ERROR": "代码语法错误 / Code syntax error",
        "MISSING_FUNCTION": "缺少必要函数 / Missing required function",
    }
    
    @classmethod
    def handle_api_error(cls, error: APIError) -> str:
        """
        处理API错误，返回用户友好消息
        Handle API error, return user-friendly message
        
        Args:
            error: API错误 / API error
            
        Returns:
            str: 用户友好的错误消息 / User-friendly error message
        """
        # 获取基础消息 / Get base message
        base_message = cls.ERROR_MESSAGES.get(
            error.status_code,
            "未知错误，请稍后重试 / Unknown error, please retry later"
        )
        
        # 如果有详细错误信息，添加到消息中 / Add detail if available
        if error.message and error.message != base_message:
            # 过滤掉可能暴露内部实现的信息
            # Filter out information that might expose internal implementation
            if not cls._contains_internal_details(error.message):
                return f"{base_message}\n详情 / Detail: {error.message}"
        
        return base_message
    
    @classmethod
    def handle_validation_error(cls, result: ValidationResult) -> str:
        """
        处理验证错误，返回用户友好消息
        Handle validation error, return user-friendly message
        
        Args:
            result: 验证结果 / Validation result
            
        Returns:
            str: 用户友好的错误消息 / User-friendly error message
        """
        if result.is_valid:
            return ""
        
        messages = []
        for error in result.errors:
            # 构建错误消息 / Build error message
            msg_parts = []
            
            if error.line is not None:
                msg_parts.append(f"第{error.line}行 / Line {error.line}")
            
            if error.code and error.code in cls.ERROR_CODE_MESSAGES:
                msg_parts.append(cls.ERROR_CODE_MESSAGES[error.code])
            else:
                msg_parts.append(error.message)
            
            messages.append(": ".join(msg_parts))
        
        return "\n".join(messages)
    
    @classmethod
    def format_backtest_error(cls, result: BacktestResult) -> str:
        """
        格式化回测错误信息
        Format backtest error information
        
        包含错误原因和堆栈信息
        Includes error reason and stack trace
        
        Args:
            result: 回测结果 / Backtest result
            
        Returns:
            str: 格式化的错误信息 / Formatted error information
        """
        if not result.error_message:
            return "未知错误 / Unknown error"
        
        parts = [f"错误原因 / Error reason: {result.error_message}"]
        
        if result.error_stack_trace:
            parts.append(f"\n堆栈信息 / Stack trace:\n{result.error_stack_trace}")
        
        return "\n".join(parts)
    
    @staticmethod
    def _contains_internal_details(message: str) -> bool:
        """
        检查消息是否包含内部实现细节
        Check if message contains internal implementation details
        
        Args:
            message: 错误消息 / Error message
            
        Returns:
            bool: 是否包含内部细节 / Whether contains internal details
        """
        # 检查是否包含文件路径、类名等内部信息
        # Check for file paths, class names, etc.
        internal_patterns = [
            "Traceback",
            "File \"",
            "line ",
            "Exception:",
            "Error:",
            ".py",
            "at 0x",
        ]
        
        message_lower = message.lower()
        return any(pattern.lower() in message_lower for pattern in internal_patterns)
    
    @classmethod
    def get_retry_suggestion(cls, status_code: int) -> Optional[str]:
        """
        获取重试建议
        Get retry suggestion
        
        Args:
            status_code: HTTP状态码 / HTTP status code
            
        Returns:
            Optional[str]: 重试建议 / Retry suggestion
        """
        retry_codes = {408, 500, 502, 503, 504}
        
        if status_code in retry_codes:
            return "建议稍后重试 / Suggest retry later"
        elif status_code == 401:
            return "请重新登录 / Please login again"
        elif status_code == 403:
            return "请联系管理员获取权限 / Please contact admin for permission"
        
        return None
