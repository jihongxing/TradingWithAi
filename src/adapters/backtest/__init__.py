"""
回测适配器模块 / Backtest Adapter Module

提供回测引擎的适配器实现
Provides adapter implementations for backtest engines
"""
from .backtrader_adapter import BacktraderAdapter, BacktraderDataFeed

__all__ = [
    "BacktraderAdapter",
    "BacktraderDataFeed",
]
