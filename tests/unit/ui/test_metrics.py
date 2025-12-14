# -*- coding: utf-8 -*-
"""
绩效指标计算器测试
Performance metrics calculator tests

**Feature: Phase 1.5research-workbench, Property 8: Performance Metrics Calculation**
测试绩效指标计算的正确性
Tests correctness of performance metrics calculation
"""
from datetime import datetime

import pandas as pd
import pytest
from hypothesis import given, settings, strategies as st

from src.ui.streamlit.models import Trade, TradeDirection
from src.ui.streamlit.utils.metrics import MetricsCalculator


class TestMetricsCalculator:
    """绩效指标计算器测试 / Performance metrics calculator tests"""
    
    def test_calculate_annual_return_positive(self):
        """测试正收益年化收益率 / Test positive annual return"""
        # 一年内从100涨到120 / From 100 to 120 in one year
        equity = pd.Series([100.0] + [100.0 + i * 0.08 for i in range(1, 252)])
        
        annual_return = MetricsCalculator.calculate_annual_return(equity)
        
        assert annual_return > 0
    
    def test_calculate_annual_return_negative(self):
        """测试负收益年化收益率 / Test negative annual return"""
        # 一年内从100跌到80 / From 100 to 80 in one year
        equity = pd.Series([100.0] + [100.0 - i * 0.08 for i in range(1, 252)])
        
        annual_return = MetricsCalculator.calculate_annual_return(equity)
        
        assert annual_return < 0
    
    def test_calculate_annual_return_empty(self):
        """测试空数据 / Test empty data"""
        equity = pd.Series([])
        
        annual_return = MetricsCalculator.calculate_annual_return(equity)
        
        assert annual_return == 0.0
    
    def test_calculate_sharpe_ratio(self):
        """测试夏普比率计算 / Test Sharpe ratio calculation"""
        # 稳定正收益 / Stable positive returns
        returns = pd.Series([0.001] * 252)
        
        sharpe = MetricsCalculator.calculate_sharpe_ratio(returns)
        
        # 稳定收益应该有较高夏普 / Stable returns should have high Sharpe
        assert sharpe > 0
    
    def test_calculate_sharpe_ratio_with_risk_free(self):
        """测试带无风险利率的夏普比率 / Test Sharpe ratio with risk-free rate"""
        returns = pd.Series([0.001] * 252)
        
        sharpe = MetricsCalculator.calculate_sharpe_ratio(returns, risk_free_rate=0.03)
        
        assert isinstance(sharpe, float)
    
    def test_calculate_max_drawdown(self):
        """测试最大回撤计算 / Test max drawdown calculation"""
        # 从100涨到150再跌到120 / From 100 to 150 then down to 120
        equity = pd.Series([100, 120, 150, 140, 120, 130])
        
        max_dd = MetricsCalculator.calculate_max_drawdown(equity)
        
        # 最大回撤应该是 (150-120)/150 = -0.2
        assert max_dd < 0
        assert abs(max_dd - (-0.2)) < 0.01
    
    def test_calculate_max_drawdown_no_drawdown(self):
        """测试无回撤情况 / Test no drawdown case"""
        # 持续上涨 / Continuous rise
        equity = pd.Series([100, 110, 120, 130, 140])
        
        max_dd = MetricsCalculator.calculate_max_drawdown(equity)
        
        assert max_dd == 0.0
    
    def test_calculate_win_rate(self):
        """测试胜率计算 / Test win rate calculation"""
        trades = [
            Trade(timestamp=datetime.now(), symbol="TEST", direction=TradeDirection.BUY,
                  price=100, quantity=10, pnl=100),  # 盈利 / Profit
            Trade(timestamp=datetime.now(), symbol="TEST", direction=TradeDirection.SELL,
                  price=100, quantity=10, pnl=-50),  # 亏损 / Loss
            Trade(timestamp=datetime.now(), symbol="TEST", direction=TradeDirection.BUY,
                  price=100, quantity=10, pnl=200),  # 盈利 / Profit
        ]
        
        win_rate = MetricsCalculator.calculate_win_rate(trades)
        
        assert abs(win_rate - 2/3) < 0.01
    
    def test_calculate_win_rate_empty(self):
        """测试空交易列表 / Test empty trade list"""
        win_rate = MetricsCalculator.calculate_win_rate([])
        
        assert win_rate == 0.0
    
    def test_calculate_profit_factor(self):
        """测试盈亏比计算 / Test profit factor calculation"""
        trades = [
            Trade(timestamp=datetime.now(), symbol="TEST", direction=TradeDirection.BUY,
                  price=100, quantity=10, pnl=200),
            Trade(timestamp=datetime.now(), symbol="TEST", direction=TradeDirection.SELL,
                  price=100, quantity=10, pnl=-100),
        ]
        
        pf = MetricsCalculator.calculate_profit_factor(trades)
        
        assert pf == 2.0
    
    @given(
        n_trades=st.integers(min_value=1, max_value=100),
        win_ratio=st.floats(min_value=0.1, max_value=0.9),
    )
    @settings(max_examples=30)
    def test_win_rate_bounds_property(self, n_trades: int, win_ratio: float):
        """
        **Property 8: Performance Metrics Calculation**
        测试胜率在0-1之间
        Test that win rate is between 0 and 1
        """
        n_wins = int(n_trades * win_ratio)
        
        trades = []
        for i in range(n_trades):
            pnl = 100 if i < n_wins else -50
            trades.append(Trade(
                timestamp=datetime.now(),
                symbol="TEST",
                direction=TradeDirection.BUY,
                price=100,
                quantity=10,
                pnl=pnl
            ))
        
        win_rate = MetricsCalculator.calculate_win_rate(trades)
        
        assert 0 <= win_rate <= 1
    
    @given(n_trades=st.integers(min_value=1, max_value=50))
    @settings(max_examples=30)
    def test_total_trades_property(self, n_trades: int):
        """
        **Property 8: Performance Metrics Calculation**
        测试总交易次数等于输入交易数
        Test that total_trades equals input trade count
        """
        trades = [
            Trade(
                timestamp=datetime.now(),
                symbol="TEST",
                direction=TradeDirection.BUY,
                price=100,
                quantity=10,
                pnl=10
            )
            for _ in range(n_trades)
        ]
        
        equity = pd.Series([100 + i for i in range(252)])
        
        metrics = MetricsCalculator.calculate_all_metrics(equity, trades)
        
        assert metrics.total_trades == n_trades
    
    @given(
        values=st.lists(
            st.floats(min_value=50, max_value=200, allow_nan=False),
            min_size=10,
            max_size=100
        )
    )
    @settings(max_examples=30)
    def test_max_drawdown_non_positive_property(self, values: list):
        """
        **Property 8: Performance Metrics Calculation**
        测试最大回撤为非正值
        Test that max drawdown is non-positive
        """
        equity = pd.Series(values)
        
        max_dd = MetricsCalculator.calculate_max_drawdown(equity)
        
        assert max_dd <= 0
