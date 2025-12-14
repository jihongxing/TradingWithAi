"""
券商适配器模块 / Broker Adapters Module

提供券商连接和订单执行功能
Provides broker connection and order execution functionality
"""

from src.adapters.brokers.interface import (
    BrokerAdapter,
    BrokerOrderResult,
    BrokerPosition,
    BrokerAccount,
)
from src.adapters.brokers.simulated import SimulatedBrokerAdapter

__all__ = [
    "BrokerAdapter",
    "BrokerOrderResult",
    "BrokerPosition",
    "BrokerAccount",
    "SimulatedBrokerAdapter",
]
