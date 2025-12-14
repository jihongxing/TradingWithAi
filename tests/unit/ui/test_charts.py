# -*- coding: utf-8 -*-
"""
图表生成器测试
Chart generator tests

**Feature: Phase 1.5research-workbench, Property 7: Equity Curve Chart Generation**
测试图表生成的正确性
Tests correctness of chart generation
"""
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import pytest
from hypothesis import given, settings, strategies as st

from src.ui.streamlit.utils.charts import ChartGenerator


class TestChartGenerator:
    """图表生成器测试 / Chart generator tests"""
    
    def test_create_candlestick_chart(self):
        """测试K线图创建 / Test candlestick chart creation"""
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=10, freq="D"),
            "open": [100, 101, 102, 103, 104, 105, 106, 107, 108, 109],
            "high": [105, 106, 107, 108, 109, 110, 111, 112, 113, 114],
            "low": [95, 96, 97, 98, 99, 100, 101, 102, 103, 104],
            "close": [102, 103, 104, 105, 106, 107, 108, 109, 110, 111],
            "volume": [1000] * 10,
        })
        
        fig = ChartGenerator.create_candlestick_chart(df)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) >= 1  # 至少有K线 / At least candlestick
    
    def test_create_equity_curve_without_benchmark(self):
        """测试不带基准的资金曲线 / Test equity curve without benchmark"""
        equity = pd.Series(
            [100, 102, 105, 103, 108, 110],
            index=pd.date_range("2023-01-01", periods=6, freq="D")
        )
        
        fig = ChartGenerator.create_equity_curve(equity)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) == 1  # 只有策略曲线 / Only strategy curve
    
    def test_create_equity_curve_with_benchmark(self):
        """
        **Property 7: Equity Curve Chart Generation**
        测试带基准的资金曲线包含两条曲线
        Test equity curve with benchmark contains two traces
        """
        equity = pd.Series(
            [100, 102, 105, 103, 108, 110],
            index=pd.date_range("2023-01-01", periods=6, freq="D")
        )
        benchmark = pd.Series(
            [100, 101, 102, 101, 103, 104],
            index=pd.date_range("2023-01-01", periods=6, freq="D")
        )
        
        fig = ChartGenerator.create_equity_curve(equity, benchmark)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) == 2  # 策略 + 基准 / Strategy + benchmark
    
    def test_create_drawdown_chart(self):
        """测试回撤图创建 / Test drawdown chart creation"""
        drawdown = pd.Series(
            [0, -0.02, -0.05, -0.03, -0.08, -0.04],
            index=pd.date_range("2023-01-01", periods=6, freq="D")
        )
        
        fig = ChartGenerator.create_drawdown_chart(drawdown)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) >= 1
    
    def test_calculate_drawdown_series(self):
        """测试回撤序列计算 / Test drawdown series calculation"""
        equity = pd.Series([100, 110, 105, 115, 100])
        
        drawdown = ChartGenerator.calculate_drawdown_series(equity)
        
        assert len(drawdown) == len(equity)
        assert drawdown.iloc[0] == 0  # 第一个点无回撤 / First point no drawdown
        assert drawdown.min() < 0  # 有回撤 / Has drawdown
    
    @given(n=st.integers(min_value=5, max_value=100))
    @settings(max_examples=20)
    def test_equity_curve_has_strategy_trace_property(self, n: int):
        """
        **Property 7: Equity Curve Chart Generation**
        测试资金曲线图至少包含策略曲线
        Test that equity curve chart contains at least strategy trace
        """
        equity = pd.Series(
            [100 + i for i in range(n)],
            index=pd.date_range("2023-01-01", periods=n, freq="D")
        )
        
        fig = ChartGenerator.create_equity_curve(equity)
        
        assert isinstance(fig, go.Figure)
        assert len(fig.data) >= 1
        # 检查有数据 / Check has data
        assert len(fig.data[0].y) == n
