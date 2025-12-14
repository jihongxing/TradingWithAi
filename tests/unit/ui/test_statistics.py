# -*- coding: utf-8 -*-
"""
数据统计测试
Data statistics tests

**Feature: Phase 1.5research-workbench, Property 1: Data Statistics Accuracy**
测试数据统计计算的准确性
Tests accuracy of data statistics calculation
"""
from datetime import datetime

import pandas as pd
import pytest
from hypothesis import given, settings, strategies as st

from src.ui.streamlit.utils.statistics import (
    calculate_data_statistics,
    calculate_ohlcv_statistics,
)


class TestDataStatistics:
    """数据统计测试 / Data statistics tests"""
    
    def test_calculate_statistics_basic(self):
        """测试基本统计计算 / Test basic statistics calculation"""
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=100, freq="D"),
            "open": [100.0] * 100,
            "high": [105.0] * 100,
            "low": [95.0] * 100,
            "close": [102.0] * 100,
            "volume": [1000000] * 100,
            "symbol": ["600000.SH"] * 100,
        })
        
        stats = calculate_data_statistics(df)
        
        assert stats.record_count == 100
        assert stats.missing_ratio == 0.0
        assert "600000.SH" in stats.symbols
    
    def test_calculate_statistics_empty_dataframe(self):
        """测试空DataFrame / Test empty DataFrame"""
        df = pd.DataFrame()
        
        stats = calculate_data_statistics(df)
        
        assert stats.record_count == 0
        assert stats.missing_ratio == 0.0
        assert stats.symbols == []
    
    def test_calculate_statistics_with_missing_values(self):
        """测试带缺失值的数据 / Test data with missing values"""
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=10, freq="D"),
            "close": [100, None, 102, None, 104, 105, None, 107, 108, 109],
            "symbol": ["TEST"] * 10,
        })
        
        stats = calculate_data_statistics(df)
        
        assert stats.record_count == 10
        assert stats.missing_ratio > 0
    
    @given(n=st.integers(min_value=1, max_value=1000))
    @settings(max_examples=30)
    def test_record_count_accuracy_property(self, n: int):
        """
        **Property 1: Data Statistics Accuracy**
        测试记录数等于DataFrame长度
        Test that record count equals DataFrame length
        """
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=n, freq="D"),
            "close": [100.0] * n,
        })
        
        stats = calculate_data_statistics(df)
        
        assert stats.record_count == n
        assert stats.record_count == len(df)
    
    @given(n=st.integers(min_value=2, max_value=100))
    @settings(max_examples=30)
    def test_time_span_accuracy_property(self, n: int):
        """
        **Property 1: Data Statistics Accuracy**
        测试时间跨度匹配首尾时间戳
        Test that time span matches first and last timestamps
        """
        timestamps = pd.date_range("2023-01-01", periods=n, freq="D")
        df = pd.DataFrame({
            "timestamp": timestamps,
            "close": [100.0] * n,
        })
        
        stats = calculate_data_statistics(df)
        
        assert stats.start_date == timestamps[0].to_pydatetime()
        assert stats.end_date == timestamps[-1].to_pydatetime()
    
    @given(
        n=st.integers(min_value=10, max_value=100),
        missing_count=st.integers(min_value=0, max_value=9),
    )
    @settings(max_examples=30)
    def test_missing_ratio_accuracy_property(self, n: int, missing_count: int):
        """
        **Property 1: Data Statistics Accuracy**
        测试缺失值比例等于实际空值比例
        Test that missing ratio equals actual null value proportion
        """
        # 创建带缺失值的数据 / Create data with missing values
        values = [100.0] * n
        for i in range(min(missing_count, n)):
            values[i] = None
        
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=n, freq="D"),
            "close": values,
        })
        
        stats = calculate_data_statistics(df)
        
        # 计算预期缺失比例 / Calculate expected missing ratio
        total_cells = df.size
        actual_missing = df.isna().sum().sum()
        expected_ratio = actual_missing / total_cells
        
        assert abs(stats.missing_ratio - expected_ratio) < 1e-10


class TestOHLCVStatistics:
    """OHLCV统计测试 / OHLCV statistics tests"""
    
    def test_calculate_ohlcv_statistics(self):
        """测试OHLCV统计计算 / Test OHLCV statistics calculation"""
        df = pd.DataFrame({
            "open": [100, 101, 102],
            "high": [105, 106, 107],
            "low": [95, 96, 97],
            "close": [102, 103, 104],
            "volume": [1000, 2000, 3000],
        })
        
        stats = calculate_ohlcv_statistics(df)
        
        assert "price_mean" in stats
        assert "volume_total" in stats
        assert stats["volume_total"] == 6000
    
    def test_calculate_ohlcv_statistics_empty(self):
        """测试空数据OHLCV统计 / Test empty data OHLCV statistics"""
        df = pd.DataFrame()
        
        stats = calculate_ohlcv_statistics(df)
        
        assert stats == {}
