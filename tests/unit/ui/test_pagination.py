# -*- coding: utf-8 -*-
"""
分页工具测试
Pagination utility tests

**Feature: Phase 1.5research-workbench, Property 9: Trade Table Pagination**
测试分页功能的正确性
Tests correctness of pagination functionality
"""
import pytest
from hypothesis import given, settings, strategies as st

from src.ui.streamlit.utils.pagination import paginate_list, get_page_range


class TestPagination:
    """分页测试 / Pagination tests"""
    
    def test_paginate_list_basic(self):
        """测试基本分页 / Test basic pagination"""
        items = list(range(100))
        
        result = paginate_list(items, page=1, page_size=20)
        
        assert len(result.items) == 20
        assert result.total == 100
        assert result.page == 1
        assert result.page_size == 20
        assert result.has_next == True
        assert result.has_prev == False
        assert result.total_pages == 5
    
    def test_paginate_list_last_page(self):
        """测试最后一页 / Test last page"""
        items = list(range(100))
        
        result = paginate_list(items, page=5, page_size=20)
        
        assert len(result.items) == 20
        assert result.has_next == False
        assert result.has_prev == True
    
    def test_paginate_list_partial_page(self):
        """测试不完整页 / Test partial page"""
        items = list(range(45))
        
        result = paginate_list(items, page=3, page_size=20)
        
        assert len(result.items) == 5  # 45 - 40 = 5
        assert result.total_pages == 3
    
    def test_paginate_list_empty(self):
        """测试空列表 / Test empty list"""
        items = []
        
        result = paginate_list(items, page=1, page_size=20)
        
        assert len(result.items) == 0
        assert result.total == 0
        assert result.total_pages == 0
    
    def test_paginate_list_invalid_page(self):
        """测试无效页码 / Test invalid page number"""
        items = list(range(100))
        
        # 页码过大 / Page too large
        result = paginate_list(items, page=100, page_size=20)
        assert result.page == 5  # 应该调整到最后一页 / Should adjust to last page
        
        # 页码过小 / Page too small
        result = paginate_list(items, page=0, page_size=20)
        assert result.page == 1  # 应该调整到第一页 / Should adjust to first page
    
    @given(
        n=st.integers(min_value=1, max_value=200),
        page_size=st.integers(min_value=1, max_value=50),
    )
    @settings(max_examples=50)
    def test_pagination_subset_size_property(self, n: int, page_size: int):
        """
        **Property 9: Trade Table Pagination**
        测试分页返回的子集大小不超过page_size
        Test that pagination returns subset with size <= page_size
        """
        items = list(range(n))
        
        result = paginate_list(items, page=1, page_size=page_size)
        
        assert len(result.items) <= page_size
    
    @given(
        n=st.integers(min_value=1, max_value=100),
        page_size=st.integers(min_value=1, max_value=20),
    )
    @settings(max_examples=50)
    def test_pagination_union_equals_original_property(self, n: int, page_size: int):
        """
        **Property 9: Trade Table Pagination**
        测试所有页的并集等于原始列表
        Test that union of all pages equals original list
        """
        items = list(range(n))
        
        # 收集所有页的数据 / Collect data from all pages
        all_items = []
        total_pages = (n + page_size - 1) // page_size
        
        for page in range(1, total_pages + 1):
            result = paginate_list(items, page=page, page_size=page_size)
            all_items.extend(result.items)
        
        # 验证并集等于原始列表 / Verify union equals original list
        assert sorted(all_items) == sorted(items)
        assert len(all_items) == len(items)


class TestPageRange:
    """页码范围测试 / Page range tests"""
    
    def test_get_page_range_small_total(self):
        """测试小总页数 / Test small total pages"""
        result = get_page_range(current_page=2, total_pages=3, window_size=5)
        
        assert result == [1, 2, 3]
    
    def test_get_page_range_at_start(self):
        """测试在开头 / Test at start"""
        result = get_page_range(current_page=1, total_pages=10, window_size=5)
        
        assert result == [1, 2, 3, 4, 5]
    
    def test_get_page_range_at_end(self):
        """测试在结尾 / Test at end"""
        result = get_page_range(current_page=10, total_pages=10, window_size=5)
        
        assert result == [6, 7, 8, 9, 10]
    
    def test_get_page_range_in_middle(self):
        """测试在中间 / Test in middle"""
        result = get_page_range(current_page=5, total_pages=10, window_size=5)
        
        assert 5 in result
        assert len(result) == 5
