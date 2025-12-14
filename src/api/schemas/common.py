"""
通用API响应模型 / Common API Response Models

定义统一的API响应格式
Defines unified API response format
"""

from datetime import datetime
from typing import Any, Generic, List, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field

# 泛型类型变量 / Generic type variable
T = TypeVar("T")


class ErrorDetail(BaseModel):
    """
    错误详情 / Error Detail
    
    描述单个字段或业务逻辑的错误信息
    Describes error information for a single field or business logic
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "field": "symbol",
                "message": "标的代码不能为空",
                "code": "REQUIRED"
            }
        }
    )
    
    # 错误字段 / Error field
    field: Optional[str] = Field(
        default=None,
        description="错误字段名 / Error field name"
    )
    
    # 错误消息 / Error message
    message: str = Field(
        ...,
        description="错误消息 / Error message"
    )
    
    # 错误代码 / Error code
    code: str = Field(
        default="ERROR",
        description="错误代码 / Error code"
    )


class ApiResponse(BaseModel, Generic[T]):
    """
    统一API响应格式 / Unified API Response Format
    
    所有API响应都使用此格式
    All API responses use this format
    
    使用示例 / Usage Example:
        # 成功响应 / Success response
        response = ApiResponse(
            success=True,
            code=200,
            message="获取成功",
            data={"items": [...]}
        )
        
        # 错误响应 / Error response
        response = ApiResponse(
            success=False,
            code=400,
            message="参数错误",
            errors=[ErrorDetail(field="symbol", message="不能为空", code="REQUIRED")]
        )
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "success": True,
                "code": 200,
                "message": "获取成功",
                "data": {},
                "timestamp": "2023-10-27T10:30:00Z",
                "request_id": "550e8400-e29b-41d4-a716-446655440000"
            }
        }
    )
    
    # 是否成功 / Whether successful
    success: bool = Field(
        ...,
        description="请求是否成功 / Whether request is successful"
    )
    
    # 状态码 / Status code
    code: int = Field(
        ...,
        description="HTTP状态码 / HTTP status code"
    )
    
    # 消息 / Message
    message: str = Field(
        ...,
        description="响应消息 / Response message"
    )
    
    # 数据 / Data
    data: Optional[T] = Field(
        default=None,
        description="响应数据 / Response data"
    )
    
    # 错误列表 / Error list
    errors: Optional[List[ErrorDetail]] = Field(
        default=None,
        description="错误详情列表 / List of error details"
    )
    
    # 时间戳 / Timestamp
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="响应时间戳(UTC) / Response timestamp (UTC)"
    )
    
    # 请求ID / Request ID
    request_id: Optional[str] = Field(
        default=None,
        description="请求ID / Request ID"
    )
    
    @classmethod
    def success_response(
        cls,
        data: T,
        message: str = "操作成功 / Operation successful",
        code: int = 200,
        request_id: Optional[str] = None
    ) -> "ApiResponse[T]":
        """
        创建成功响应 / Create success response
        
        Args:
            data: 响应数据 / Response data
            message: 响应消息 / Response message
            code: 状态码 / Status code
            request_id: 请求ID / Request ID
        
        Returns:
            ApiResponse: 成功响应 / Success response
        """
        return cls(
            success=True,
            code=code,
            message=message,
            data=data,
            request_id=request_id
        )
    
    @classmethod
    def error_response(
        cls,
        message: str,
        code: int = 400,
        errors: Optional[List[ErrorDetail]] = None,
        request_id: Optional[str] = None
    ) -> "ApiResponse[None]":
        """
        创建错误响应 / Create error response
        
        Args:
            message: 错误消息 / Error message
            code: 状态码 / Status code
            errors: 错误详情列表 / List of error details
            request_id: 请求ID / Request ID
        
        Returns:
            ApiResponse: 错误响应 / Error response
        """
        return cls(
            success=False,
            code=code,
            message=message,
            errors=errors,
            request_id=request_id
        )


class PaginatedResponse(BaseModel, Generic[T]):
    """
    分页响应格式 / Paginated Response Format
    
    用于返回分页数据
    Used for returning paginated data
    
    使用示例 / Usage Example:
        response = PaginatedResponse(
            items=[...],
            total=100,
            page=1,
            page_size=20
        )
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [],
                "total": 100,
                "page": 1,
                "page_size": 20,
                "has_next": True,
                "has_prev": False
            }
        }
    )
    
    # 数据列表 / Data list
    items: List[T] = Field(
        ...,
        description="数据列表 / Data list"
    )
    
    # 总数 / Total count
    total: int = Field(
        ...,
        ge=0,
        description="总记录数 / Total record count"
    )
    
    # 当前页 / Current page
    page: int = Field(
        ...,
        ge=1,
        description="当前页码 / Current page number"
    )
    
    # 每页大小 / Page size
    page_size: int = Field(
        ...,
        ge=1,
        le=1000,
        description="每页记录数 / Records per page"
    )
    
    # 是否有下一页 / Whether has next page
    has_next: bool = Field(
        ...,
        description="是否有下一页 / Whether has next page"
    )
    
    # 是否有上一页 / Whether has previous page
    has_prev: bool = Field(
        ...,
        description="是否有上一页 / Whether has previous page"
    )
    
    @classmethod
    def create(
        cls,
        items: List[T],
        total: int,
        page: int,
        page_size: int
    ) -> "PaginatedResponse[T]":
        """
        创建分页响应 / Create paginated response
        
        Args:
            items: 数据列表 / Data list
            total: 总记录数 / Total record count
            page: 当前页码 / Current page number
            page_size: 每页记录数 / Records per page
        
        Returns:
            PaginatedResponse: 分页响应 / Paginated response
        """
        total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
        
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            has_next=page < total_pages,
            has_prev=page > 1
        )


# =============================================================================
# 类型别名 / Type Aliases
# =============================================================================
# 为了兼容性，提供简化的响应类型别名
# For compatibility, provide simplified response type aliases

SuccessResponse = ApiResponse
ErrorResponse = ApiResponse
