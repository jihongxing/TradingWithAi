# -*- coding: utf-8 -*-
"""
分页工具
Pagination utility

提供列表分页功能
Provides list pagination functionality
"""
from typing import Generic, List, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class PaginatedResult(BaseModel, Generic[T]):
    """
    分页结果
    Paginated result
    """
    items: List[T]
    total: int
    page: int
    page_size: int
    has_next: bool
    has_prev: bool
    total_pages: int
    
    model_config = {"arbitrary_types_allowed": True}


def paginate_list(
    items: List[T],
    page: int = 1,
    page_size: int = 20
) -> PaginatedResult[T]:
    """
    对列表进行分页
    Paginate a list
    
    Args:
        items: 原始列表 / Original list
        page: 页码(从1开始) / Page number (starts from 1)
        page_size: 每页数量 / Page size
        
    Returns:
        PaginatedResult: 分页结果 / Paginated result
    """
    total = len(items)
    total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
    
    # 确保页码有效 / Ensure page number is valid
    page = max(1, min(page, total_pages)) if total_pages > 0 else 1
    
    # 计算起止索引 / Calculate start and end indices
    start_idx = (page - 1) * page_size
    end_idx = min(start_idx + page_size, total)
    
    # 获取当前页数据 / Get current page data
    page_items = items[start_idx:end_idx]
    
    return PaginatedResult(
        items=page_items,
        total=total,
        page=page,
        page_size=page_size,
        has_next=page < total_pages,
        has_prev=page > 1,
        total_pages=total_pages
    )


def get_page_range(
    current_page: int,
    total_pages: int,
    window_size: int = 5
) -> List[int]:
    """
    获取分页导航的页码范围
    Get page number range for pagination navigation
    
    Args:
        current_page: 当前页码 / Current page number
        total_pages: 总页数 / Total pages
        window_size: 显示的页码数量 / Number of page numbers to display
        
    Returns:
        List[int]: 页码列表 / Page number list
    """
    if total_pages <= window_size:
        return list(range(1, total_pages + 1))
    
    half_window = window_size // 2
    
    if current_page <= half_window:
        return list(range(1, window_size + 1))
    elif current_page >= total_pages - half_window:
        return list(range(total_pages - window_size + 1, total_pages + 1))
    else:
        return list(range(current_page - half_window, current_page + half_window + 1))
