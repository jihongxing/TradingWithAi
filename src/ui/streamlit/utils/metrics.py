# -*- coding: utf-8 -*-
"""
绩效指标计算器
Performance metrics calculator

计算回测绩效指标
Calculates backtest performance metrics
"""
import math
from typing import List

import pandas as pd

from src.ui.streamlit.models import PerformanceMetrics, Trade


class MetricsCalculator:
    """
    绩效指标计算器
    Performance metrics calculator
    """
    
    TRADING_DAYS_PER_YEAR = 252
    
    @staticmethod
    def calculate_annual_return(equity_curve: pd.Series) -> float:
        """
        计算年化收益率
        Calculate annual return
        
        Args:
            equity_curve: 资金曲线 / Equity curve
            
        Returns:
            float: 年化收益率 / Annual return
        """
        if len(equity_curve) < 2:
            return 0.0
        
        total_return = equity_curve.iloc[-1] / equity_curve.iloc[0] - 1
        days = len(equity_curve)
        years = days / MetricsCalculator.TRADING_DAYS_PER_YEAR
        
        if years <= 0:
            return 0.0
        
        # 年化收益率 = (1 + 总收益率)^(1/年数) - 1
        # Annual return = (1 + total_return)^(1/years) - 1
        if total_return <= -1:
            return -1.0
        
        return math.pow(1 + total_return, 1 / years) - 1
    
    @staticmethod
    def calculate_sharpe_ratio(
        returns: pd.Series,
        risk_free_rate: float = 0.0
    ) -> float:
        """
        计算夏普比率
        Calculate Sharpe ratio
        
        Args:
            returns: 收益率序列 / Returns series
            risk_free_rate: 无风险利率(年化) / Risk-free rate (annualized)
            
        Returns:
            float: 夏普比率 / Sharpe ratio
        """
        if len(returns) < 2:
            return 0.0
        
        # 日无风险利率 / Daily risk-free rate
        daily_rf = risk_free_rate / MetricsCalculator.TRADING_DAYS_PER_YEAR
        
        excess_returns = returns - daily_rf
        mean_excess = excess_returns.mean()
        std_excess = excess_returns.std()
        
        if std_excess == 0 or math.isnan(std_excess):
            return 0.0
        
        # 年化夏普比率 / Annualized Sharpe ratio
        return (mean_excess / std_excess) * math.sqrt(MetricsCalculator.TRADING_DAYS_PER_YEAR)
    
    @staticmethod
    def calculate_max_drawdown(equity_curve: pd.Series) -> float:
        """
        计算最大回撤
        Calculate max drawdown
        
        Args:
            equity_curve: 资金曲线 / Equity curve
            
        Returns:
            float: 最大回撤(负值) / Max drawdown (negative value)
        """
        if len(equity_curve) < 2:
            return 0.0
        
        # 计算累计最大值 / Calculate cumulative maximum
        cummax = equity_curve.cummax()
        
        # 计算回撤 / Calculate drawdown
        drawdown = (equity_curve - cummax) / cummax
        
        # 返回最大回撤(负值) / Return max drawdown (negative)
        return float(drawdown.min())
    
    @staticmethod
    def calculate_win_rate(trades: List[Trade]) -> float:
        """
        计算胜率
        Calculate win rate
        
        Args:
            trades: 交易记录列表 / Trade record list
            
        Returns:
            float: 胜率(0-1) / Win rate (0-1)
        """
        if not trades:
            return 0.0
        
        winning_trades = sum(1 for t in trades if t.pnl > 0)
        return winning_trades / len(trades)
    
    @staticmethod
    def calculate_profit_factor(trades: List[Trade]) -> float:
        """
        计算盈亏比
        Calculate profit factor
        
        Args:
            trades: 交易记录列表 / Trade record list
            
        Returns:
            float: 盈亏比 / Profit factor
        """
        if not trades:
            return 0.0
        
        gross_profit = sum(t.pnl for t in trades if t.pnl > 0)
        gross_loss = abs(sum(t.pnl for t in trades if t.pnl < 0))
        
        if gross_loss == 0:
            return float('inf') if gross_profit > 0 else 0.0
        
        return gross_profit / gross_loss
    
    @staticmethod
    def calculate_all_metrics(
        equity_curve: pd.Series,
        trades: List[Trade],
        risk_free_rate: float = 0.0
    ) -> PerformanceMetrics:
        """
        计算所有绩效指标
        Calculate all performance metrics
        
        Args:
            equity_curve: 资金曲线 / Equity curve
            trades: 交易记录列表 / Trade record list
            risk_free_rate: 无风险利率 / Risk-free rate
            
        Returns:
            PerformanceMetrics: 绩效指标 / Performance metrics
        """
        # 计算收益率序列 / Calculate returns series
        returns = equity_curve.pct_change().dropna()
        
        annual_return = MetricsCalculator.calculate_annual_return(equity_curve)
        sharpe_ratio = MetricsCalculator.calculate_sharpe_ratio(returns, risk_free_rate)
        max_drawdown = MetricsCalculator.calculate_max_drawdown(equity_curve)
        win_rate = MetricsCalculator.calculate_win_rate(trades)
        profit_factor = MetricsCalculator.calculate_profit_factor(trades)
        
        return PerformanceMetrics(
            annual_return=annual_return,
            sharpe_ratio=sharpe_ratio,
            max_drawdown=max_drawdown,
            win_rate=win_rate,
            total_trades=len(trades),
            profit_factor=profit_factor
        )
