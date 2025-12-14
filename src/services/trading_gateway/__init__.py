"""
实时交易网关模块 / Live Trading Gateway Module

提供实时交易的核心功能:
- 订单路由 / Order routing
- 风控网关 / Risk gateway
- 持仓管理 / Position management
- 执行报告 / Execution reporting
- 审计日志 / Audit logging

Provides core functionality for live trading:
- Order routing
- Risk gateway
- Position management
- Execution reporting
- Audit logging
"""

from src.services.trading_gateway.models import (
    # Enums
    OrderSide,
    OrderType,
    OrderStatus,
    TimeInForce,
    BrokerProtocol,
    ConnectionStatus,
    RiskCheckResultType,
    # Data models
    GatewayOrder,
    Fill,
    Position,
    BrokerConfig,
    RiskLimit,
    ExecutionReport,
    AuditEntry,
)

from src.services.trading_gateway.interfaces import (
    BrokerAdapterInterface,
    OrderRouterInterface,
    RiskGatewayInterface,
    PositionManagerInterface,
    ExecutionReporterInterface,
    TradingGatewayInterface,
    AuditLoggerInterface,
)

from src.services.trading_gateway.order_router import OrderRouter
from src.services.trading_gateway.risk_gateway import RiskGateway
from src.services.trading_gateway.position_manager import PositionManager
from src.services.trading_gateway.execution_reporter import ExecutionReporter
from src.services.trading_gateway.gateway_service import TradingGateway
from src.services.trading_gateway.audit_logger import AuditLogger

__all__ = [
    # Enums
    "OrderSide",
    "OrderType",
    "OrderStatus",
    "TimeInForce",
    "BrokerProtocol",
    "ConnectionStatus",
    "RiskCheckResultType",
    # Data models
    "GatewayOrder",
    "Fill",
    "Position",
    "BrokerConfig",
    "RiskLimit",
    "ExecutionReport",
    "AuditEntry",
    # Interfaces
    "BrokerAdapterInterface",
    "OrderRouterInterface",
    "RiskGatewayInterface",
    "PositionManagerInterface",
    "ExecutionReporterInterface",
    "TradingGatewayInterface",
    "AuditLoggerInterface",
    # Service implementations
    "OrderRouter",
    "RiskGateway",
    "PositionManager",
    "ExecutionReporter",
    "TradingGateway",
    "AuditLogger",
]
