"""
数据契约模块 / Data Contracts Module

提供模块间数据传递的标准化结构
Provides standardized structures for data transfer between modules
"""
from .base import SerializableMixin
from .market_data import MarketData
from .signal import Signal
from .order import Order

__all__ = ["SerializableMixin", "MarketData", "Signal", "Order"]
