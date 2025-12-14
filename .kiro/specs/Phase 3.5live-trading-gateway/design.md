# Design Document: Live Trading Gateway

## Overview

实盘交易接口集成模块是AI量化投资决策平台Phase 3的核心组件，负责将经过验证的交易策略连接到真实的券商交易系统。该模块提供统一的交易接口抽象，支持多种协议（FIX、券商私有API），实现订单管理、执行监控、风控校验等功能。

### Key Design Goals

1. **协议抽象**: 通过适配器模式支持多种券商协议
2. **高可靠性**: 确保订单不丢失、不重复
3. **低延迟**: 订单提交到执行的端到端延迟最小化
4. **风控集成**: 所有订单必须经过风控检查
5. **完整审计**: 所有操作可追溯，满足合规要求

### Integration Points

```
┌─────────────────────────────────────────────────────────────────────────────┐
│              实盘交易网关架构 / Live Trading Gateway Architecture            │
└─────────────────────────────────────────────────────────────────────────────┘

  策略层                                                 交易网关层
  ┌─────────────┐                                     ┌─────────────────────┐
  │ Strategy    │──── 提交订单 ─────────────────────▶│ Order Router        │
  │ Service     │                                     │ • 订单验证           │
  │             │◀─── 执行报告 ─────────────────────  │ • 路由分发           │
  └─────────────┘                                     └──────────┬──────────┘
                                                                 │
  ┌─────────────┐                                                ▼
  │ Risk        │◀─── 风控检查 ─────────────────────▶┌─────────────────────┐
  │ Service     │                                     │ Risk Gateway        │
  │             │                                     │ • 预交易检查         │
  └─────────────┘                                     │ • 熔断控制           │
                                                      └──────────┬──────────┘
                                                                 │
                                                                 ▼
                                                      ┌─────────────────────┐
                                                      │ Broker Adapters     │
                                                      │ • FIX Adapter       │
                                                      │ • REST Adapter      │
                                                      │ • WebSocket Adapter │
                                                      └──────────┬──────────┘
                                                                 │
  券商层                                                         ▼
  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │ Broker A    │     │ Broker B    │     │ Broker C    │
  │ (FIX)       │     │ (REST API)  │     │ (WebSocket) │
  └─────────────┘     └─────────────┘     └─────────────┘
```


## Architecture

### Component Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          API Layer                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                      │
│  │ REST API     │  │ WebSocket    │  │ Health API   │                      │
│  │ /api/v1/     │  │ Real-time    │  │ /health      │                      │
│  │ trading/     │  │ Updates      │  │ /metrics     │                      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘                      │
└─────────┼─────────────────┼─────────────────┼───────────────────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Service Layer                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ Order        │  │ Risk         │  │ Position     │  │ Execution    │    │
│  │ Router       │  │ Gateway      │  │ Manager      │  │ Reporter     │    │
│  │              │  │              │  │              │  │              │    │
│  │ • submit()   │  │ • check()    │  │ • update()   │  │ • notify()   │    │
│  │ • cancel()   │  │ • breach()   │  │ • query()    │  │ • query()    │    │
│  │ • modify()   │  │ • status()   │  │ • reconcile()│  │ • export()   │    │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘    │
│         │                 │                 │                 │            │
│  ┌──────┴───────┐  ┌──────┴───────┐  ┌──────┴───────┐  ┌──────┴───────┐    │
│  │ Order Book   │  │ Circuit      │  │ P&L          │  │ Audit        │    │
│  │ Manager      │  │ Breaker      │  │ Calculator   │  │ Logger       │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
          │                 │                 │                 │
          ▼                 ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Adapter Layer                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ FIX          │  │ REST         │  │ WebSocket    │  │ Mock         │    │
│  │ Adapter      │  │ Adapter      │  │ Adapter      │  │ Adapter      │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
          │                 │                 │                 │
          ▼                 ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Infrastructure Layer                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ PostgreSQL   │  │ Redis        │  │ Kafka        │  │ Prometheus   │    │
│  │ Order Store  │  │ Cache/State  │  │ Events       │  │ Metrics      │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Order Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    订单处理流程 / Order Processing Flow                      │
└─────────────────────────────────────────────────────────────────────────────┘

  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │ Receive     │────▶│ Validate    │────▶│ Risk Check  │────▶│ Route       │
  │ Order       │     │ Parameters  │     │             │     │ to Broker   │
  └─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
        │                   │                   │                   │
        ▼                   ▼                   ▼                   ▼
  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │ Assign      │     │ Reject if   │     │ Reject if   │     │ Send to     │
  │ Order ID    │     │ Invalid     │     │ Risk Fail   │     │ Adapter     │
  └─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
                                                                    │
                                                                    ▼
  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │ Notify      │◀────│ Update      │◀────│ Receive     │◀────│ Broker      │
  │ Subscribers │     │ Order Book  │     │ Exec Report │     │ Response    │
  └─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘

订单状态 / Order States:
  • PENDING_NEW: 待提交 / Pending submission
  • NEW: 已提交 / Submitted
  • PARTIALLY_FILLED: 部分成交 / Partially filled
  • FILLED: 全部成交 / Fully filled
  • PENDING_CANCEL: 待取消 / Pending cancellation
  • CANCELED: 已取消 / Canceled
  • REJECTED: 已拒绝 / Rejected
```


## Components and Interfaces

### Core Interfaces

```python
"""
实盘交易网关核心接口 / Live Trading Gateway Core Interfaces
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from enum import Enum
from decimal import Decimal
import uuid

# =============================================================================
# 枚举定义 / Enum Definitions
# =============================================================================

class OrderSide(Enum):
    """订单方向 / Order Side"""
    BUY = "buy"
    SELL = "sell"

class OrderType(Enum):
    """订单类型 / Order Type"""
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"
    STOP_LIMIT = "stop_limit"
    ALGO = "algo"

class OrderStatus(Enum):
    """订单状态 / Order Status"""
    PENDING_NEW = "pending_new"
    NEW = "new"
    PARTIALLY_FILLED = "partially_filled"
    FILLED = "filled"
    PENDING_CANCEL = "pending_cancel"
    CANCELED = "canceled"
    REJECTED = "rejected"
    EXPIRED = "expired"

class TimeInForce(Enum):
    """有效期类型 / Time In Force"""
    DAY = "day"
    GTC = "gtc"  # Good Till Cancel
    IOC = "ioc"  # Immediate Or Cancel
    FOK = "fok"  # Fill Or Kill

class BrokerProtocol(Enum):
    """券商协议 / Broker Protocol"""
    FIX = "fix"
    REST = "rest"
    WEBSOCKET = "websocket"

class ConnectionStatus(Enum):
    """连接状态 / Connection Status"""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    ERROR = "error"

class RiskCheckResult(Enum):
    """风控检查结果 / Risk Check Result"""
    PASSED = "passed"
    REJECTED = "rejected"
    CIRCUIT_BREAKER = "circuit_breaker"


# =============================================================================
# 数据模型 / Data Models
# =============================================================================

@dataclass
class Order:
    """
    订单 / Order
    """
    order_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    client_order_id: str = ""
    # 订单信息 / Order info
    symbol: str = ""
    side: OrderSide = OrderSide.BUY
    order_type: OrderType = OrderType.LIMIT
    quantity: Decimal = Decimal("0")
    price: Optional[Decimal] = None
    stop_price: Optional[Decimal] = None
    time_in_force: TimeInForce = TimeInForce.DAY
    # 执行信息 / Execution info
    filled_quantity: Decimal = Decimal("0")
    average_price: Decimal = Decimal("0")
    # 状态 / Status
    status: OrderStatus = OrderStatus.PENDING_NEW
    # 路由信息 / Routing info
    broker_id: str = ""
    broker_order_id: str = ""
    # 算法参数 / Algo parameters
    algo_params: Dict[str, Any] = field(default_factory=dict)
    # 元数据 / Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    account_id: str = ""
    strategy_id: str = ""


@dataclass
class Fill:
    """
    成交 / Fill
    """
    fill_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    order_id: str = ""
    # 成交信息 / Fill info
    symbol: str = ""
    side: OrderSide = OrderSide.BUY
    quantity: Decimal = Decimal("0")
    price: Decimal = Decimal("0")
    commission: Decimal = Decimal("0")
    # 时间 / Timing
    fill_time: datetime = field(default_factory=datetime.utcnow)
    # 券商信息 / Broker info
    broker_id: str = ""
    broker_fill_id: str = ""


@dataclass
class Position:
    """
    持仓 / Position
    """
    position_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    account_id: str = ""
    symbol: str = ""
    # 持仓信息 / Position info
    quantity: Decimal = Decimal("0")
    average_cost: Decimal = Decimal("0")
    market_value: Decimal = Decimal("0")
    unrealized_pnl: Decimal = Decimal("0")
    realized_pnl: Decimal = Decimal("0")
    # 时间 / Timing
    updated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class BrokerConfig:
    """
    券商配置 / Broker Configuration
    """
    broker_id: str = ""
    name: str = ""
    protocol: BrokerProtocol = BrokerProtocol.REST
    # 连接配置 / Connection config
    host: str = ""
    port: int = 0
    # 认证 / Authentication
    api_key: str = ""
    api_secret: str = ""
    # 选项 / Options
    timeout_seconds: int = 30
    max_retries: int = 3
    retry_delay_seconds: int = 1
    # 支持的订单类型 / Supported order types
    supported_order_types: List[OrderType] = field(default_factory=list)
    # 状态 / Status
    is_active: bool = True


@dataclass
class RiskLimit:
    """
    风控限制 / Risk Limit
    """
    limit_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    # 限制类型 / Limit type
    limit_type: str = ""  # "position", "order_size", "daily_loss", etc.
    # 限制值 / Limit values
    max_value: Decimal = Decimal("0")
    current_value: Decimal = Decimal("0")
    # 适用范围 / Scope
    account_id: Optional[str] = None
    symbol: Optional[str] = None
    # 状态 / Status
    is_breached: bool = False


@dataclass
class ExecutionReport:
    """
    执行报告 / Execution Report
    """
    report_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    order_id: str = ""
    # 状态变更 / Status change
    previous_status: OrderStatus = OrderStatus.PENDING_NEW
    current_status: OrderStatus = OrderStatus.NEW
    # 执行信息 / Execution info
    filled_quantity: Decimal = Decimal("0")
    remaining_quantity: Decimal = Decimal("0")
    average_price: Decimal = Decimal("0")
    last_fill_price: Optional[Decimal] = None
    last_fill_quantity: Optional[Decimal] = None
    # 拒绝原因 / Rejection reason
    reject_reason: Optional[str] = None
    # 时间 / Timing
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class AuditEntry:
    """
    审计条目 / Audit Entry
    """
    entry_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    # 操作信息 / Operation info
    operation: str = ""
    resource_type: str = ""
    resource_id: str = ""
    # 变更内容 / Change content
    before_state: Optional[Dict[str, Any]] = None
    after_state: Optional[Dict[str, Any]] = None
    # 操作者 / Actor
    user_id: str = ""
    # 时间 / Timing
    timestamp: datetime = field(default_factory=datetime.utcnow)
    # 完整性 / Integrity
    hash: str = ""
    previous_hash: str = ""
```


# =============================================================================
# 服务接口 / Service Interfaces
# =============================================================================

class BrokerAdapterInterface(ABC):
    """
    券商适配器接口 / Broker Adapter Interface
    """
    
    @abstractmethod
    async def connect(self) -> bool:
        """建立连接 / Establish connection"""
        pass
    
    @abstractmethod
    async def disconnect(self) -> bool:
        """断开连接 / Disconnect"""
        pass
    
    @abstractmethod
    async def submit_order(self, order: Order) -> str:
        """提交订单 / Submit order"""
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str) -> bool:
        """取消订单 / Cancel order"""
        pass
    
    @abstractmethod
    async def modify_order(self, order_id: str, new_params: Dict[str, Any]) -> bool:
        """修改订单 / Modify order"""
        pass
    
    @abstractmethod
    async def get_order_status(self, order_id: str) -> OrderStatus:
        """获取订单状态 / Get order status"""
        pass
    
    @abstractmethod
    def get_connection_status(self) -> ConnectionStatus:
        """获取连接状态 / Get connection status"""
        pass
    
    @abstractmethod
    def serialize_order(self, order: Order) -> bytes:
        """序列化订单 / Serialize order"""
        pass
    
    @abstractmethod
    def deserialize_order(self, data: bytes) -> Order:
        """反序列化订单 / Deserialize order"""
        pass


class OrderRouterInterface(ABC):
    """
    订单路由器接口 / Order Router Interface
    """
    
    @abstractmethod
    async def submit_order(self, order: Order) -> str:
        """提交订单 / Submit order"""
        pass
    
    @abstractmethod
    async def submit_batch(self, orders: List[Order]) -> List[str]:
        """批量提交订单 / Submit batch orders"""
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str) -> bool:
        """取消订单 / Cancel order"""
        pass
    
    @abstractmethod
    async def modify_order(self, order_id: str, new_params: Dict[str, Any]) -> bool:
        """修改订单 / Modify order"""
        pass
    
    @abstractmethod
    async def get_order(self, order_id: str) -> Order:
        """获取订单 / Get order"""
        pass
    
    @abstractmethod
    async def get_open_orders(self, account_id: str) -> List[Order]:
        """获取未完成订单 / Get open orders"""
        pass


class RiskGatewayInterface(ABC):
    """
    风控网关接口 / Risk Gateway Interface
    """
    
    @abstractmethod
    async def check_order(self, order: Order) -> RiskCheckResult:
        """检查订单风控 / Check order risk"""
        pass
    
    @abstractmethod
    async def get_risk_status(self, account_id: str) -> Dict[str, Any]:
        """获取风控状态 / Get risk status"""
        pass
    
    @abstractmethod
    async def update_limits(self, limits: List[RiskLimit]) -> bool:
        """更新风控限制 / Update risk limits"""
        pass
    
    @abstractmethod
    async def trigger_circuit_breaker(self, reason: str) -> bool:
        """触发熔断 / Trigger circuit breaker"""
        pass
    
    @abstractmethod
    async def reset_circuit_breaker(self) -> bool:
        """重置熔断 / Reset circuit breaker"""
        pass


class PositionManagerInterface(ABC):
    """
    持仓管理器接口 / Position Manager Interface
    """
    
    @abstractmethod
    async def update_position(self, fill: Fill) -> Position:
        """更新持仓 / Update position"""
        pass
    
    @abstractmethod
    async def get_position(self, account_id: str, symbol: str) -> Position:
        """获取持仓 / Get position"""
        pass
    
    @abstractmethod
    async def get_all_positions(self, account_id: str) -> List[Position]:
        """获取所有持仓 / Get all positions"""
        pass
    
    @abstractmethod
    async def reconcile(self, account_id: str) -> List[Dict[str, Any]]:
        """对账 / Reconcile positions"""
        pass
    
    @abstractmethod
    async def export_snapshot(self, account_id: str, timestamp: datetime) -> bytes:
        """导出快照 / Export snapshot"""
        pass


class ExecutionReporterInterface(ABC):
    """
    执行报告器接口 / Execution Reporter Interface
    """
    
    @abstractmethod
    async def report(self, report: ExecutionReport) -> bool:
        """报告执行状态 / Report execution status"""
        pass
    
    @abstractmethod
    def subscribe(self, callback: Callable[[ExecutionReport], None]) -> str:
        """订阅执行报告 / Subscribe to execution reports"""
        pass
    
    @abstractmethod
    def unsubscribe(self, subscription_id: str) -> bool:
        """取消订阅 / Unsubscribe"""
        pass
    
    @abstractmethod
    async def get_execution_history(self, order_id: str) -> List[ExecutionReport]:
        """获取执行历史 / Get execution history"""
        pass
    
    @abstractmethod
    async def export_history(self, filters: Dict[str, Any], format: str) -> bytes:
        """导出历史 / Export history"""
        pass


class TradingGatewayInterface(ABC):
    """
    交易网关接口 / Trading Gateway Interface
    """
    
    @abstractmethod
    async def add_broker(self, config: BrokerConfig) -> bool:
        """添加券商 / Add broker"""
        pass
    
    @abstractmethod
    async def remove_broker(self, broker_id: str) -> bool:
        """移除券商 / Remove broker"""
        pass
    
    @abstractmethod
    async def test_connection(self, broker_id: str) -> Dict[str, Any]:
        """测试连接 / Test connection"""
        pass
    
    @abstractmethod
    async def get_broker_status(self, broker_id: str) -> Dict[str, Any]:
        """获取券商状态 / Get broker status"""
        pass
    
    @abstractmethod
    async def get_all_broker_status(self) -> Dict[str, Dict[str, Any]]:
        """获取所有券商状态 / Get all broker status"""
        pass


class AuditLoggerInterface(ABC):
    """
    审计日志接口 / Audit Logger Interface
    """
    
    @abstractmethod
    async def log(self, entry: AuditEntry) -> str:
        """记录审计日志 / Log audit entry"""
        pass
    
    @abstractmethod
    async def query(self, filters: Dict[str, Any], page: int, page_size: int) -> List[AuditEntry]:
        """查询审计日志 / Query audit logs"""
        pass
    
    @abstractmethod
    async def export(self, filters: Dict[str, Any], format: str) -> bytes:
        """导出审计日志 / Export audit logs"""
        pass
    
    @abstractmethod
    async def verify_integrity(self, start_id: str, end_id: str) -> bool:
        """验证完整性 / Verify integrity"""
        pass
```


## Data Models

### Database Schema

```sql
-- =============================================================================
-- 订单表 / Orders Table
-- =============================================================================
CREATE TABLE orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    order_id VARCHAR(100) NOT NULL UNIQUE,
    client_order_id VARCHAR(100),
    -- 订单信息 / Order info
    symbol VARCHAR(50) NOT NULL,
    side VARCHAR(10) NOT NULL,
    order_type VARCHAR(20) NOT NULL,
    quantity DECIMAL(20, 8) NOT NULL,
    price DECIMAL(20, 8),
    stop_price DECIMAL(20, 8),
    time_in_force VARCHAR(10) NOT NULL DEFAULT 'day',
    -- 执行信息 / Execution info
    filled_quantity DECIMAL(20, 8) NOT NULL DEFAULT 0,
    average_price DECIMAL(20, 8) NOT NULL DEFAULT 0,
    -- 状态 / Status
    status VARCHAR(20) NOT NULL DEFAULT 'pending_new',
    -- 路由信息 / Routing info
    broker_id VARCHAR(100) NOT NULL,
    broker_order_id VARCHAR(100),
    -- 算法参数 / Algo parameters
    algo_params JSONB DEFAULT '{}',
    -- 元数据 / Metadata
    account_id VARCHAR(100) NOT NULL,
    strategy_id VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_order_side CHECK (side IN ('buy', 'sell')),
    CONSTRAINT chk_order_type CHECK (order_type IN ('market', 'limit', 'stop', 'stop_limit', 'algo')),
    CONSTRAINT chk_order_status CHECK (status IN ('pending_new', 'new', 'partially_filled', 'filled', 'pending_cancel', 'canceled', 'rejected', 'expired'))
);

CREATE INDEX idx_orders_account ON orders(account_id);
CREATE INDEX idx_orders_status ON orders(status);
CREATE INDEX idx_orders_symbol ON orders(symbol);
CREATE INDEX idx_orders_broker ON orders(broker_id);
CREATE INDEX idx_orders_created ON orders(created_at DESC);


-- =============================================================================
-- 成交表 / Fills Table
-- =============================================================================
CREATE TABLE fills (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fill_id VARCHAR(100) NOT NULL UNIQUE,
    order_id VARCHAR(100) NOT NULL REFERENCES orders(order_id),
    -- 成交信息 / Fill info
    symbol VARCHAR(50) NOT NULL,
    side VARCHAR(10) NOT NULL,
    quantity DECIMAL(20, 8) NOT NULL,
    price DECIMAL(20, 8) NOT NULL,
    commission DECIMAL(20, 8) NOT NULL DEFAULT 0,
    -- 时间 / Timing
    fill_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- 券商信息 / Broker info
    broker_id VARCHAR(100) NOT NULL,
    broker_fill_id VARCHAR(100)
);

CREATE INDEX idx_fills_order ON fills(order_id);
CREATE INDEX idx_fills_time ON fills(fill_time DESC);


-- =============================================================================
-- 持仓表 / Positions Table
-- =============================================================================
CREATE TABLE positions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    position_id VARCHAR(100) NOT NULL UNIQUE,
    account_id VARCHAR(100) NOT NULL,
    symbol VARCHAR(50) NOT NULL,
    -- 持仓信息 / Position info
    quantity DECIMAL(20, 8) NOT NULL DEFAULT 0,
    average_cost DECIMAL(20, 8) NOT NULL DEFAULT 0,
    market_value DECIMAL(20, 8) NOT NULL DEFAULT 0,
    unrealized_pnl DECIMAL(20, 8) NOT NULL DEFAULT 0,
    realized_pnl DECIMAL(20, 8) NOT NULL DEFAULT 0,
    -- 时间 / Timing
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(account_id, symbol)
);

CREATE INDEX idx_positions_account ON positions(account_id);


-- =============================================================================
-- 券商配置表 / Broker Configs Table
-- =============================================================================
CREATE TABLE broker_configs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    broker_id VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    protocol VARCHAR(20) NOT NULL,
    -- 连接配置 / Connection config
    host VARCHAR(200) NOT NULL,
    port INTEGER NOT NULL,
    -- 认证 / Authentication (加密存储)
    api_key_encrypted BYTEA,
    api_secret_encrypted BYTEA,
    -- 选项 / Options
    timeout_seconds INTEGER NOT NULL DEFAULT 30,
    max_retries INTEGER NOT NULL DEFAULT 3,
    retry_delay_seconds INTEGER NOT NULL DEFAULT 1,
    -- 支持的订单类型 / Supported order types
    supported_order_types JSONB NOT NULL DEFAULT '[]',
    -- 状态 / Status
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_broker_protocol CHECK (protocol IN ('fix', 'rest', 'websocket'))
);


-- =============================================================================
-- 风控限制表 / Risk Limits Table
-- =============================================================================
CREATE TABLE risk_limits (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    limit_id VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    -- 限制类型 / Limit type
    limit_type VARCHAR(50) NOT NULL,
    -- 限制值 / Limit values
    max_value DECIMAL(20, 8) NOT NULL,
    current_value DECIMAL(20, 8) NOT NULL DEFAULT 0,
    -- 适用范围 / Scope
    account_id VARCHAR(100),
    symbol VARCHAR(50),
    -- 状态 / Status
    is_breached BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_risk_limits_account ON risk_limits(account_id);
CREATE INDEX idx_risk_limits_type ON risk_limits(limit_type);


-- =============================================================================
-- 执行报告表 / Execution Reports Table
-- =============================================================================
CREATE TABLE execution_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id VARCHAR(100) NOT NULL UNIQUE,
    order_id VARCHAR(100) NOT NULL REFERENCES orders(order_id),
    -- 状态变更 / Status change
    previous_status VARCHAR(20) NOT NULL,
    current_status VARCHAR(20) NOT NULL,
    -- 执行信息 / Execution info
    filled_quantity DECIMAL(20, 8) NOT NULL DEFAULT 0,
    remaining_quantity DECIMAL(20, 8) NOT NULL DEFAULT 0,
    average_price DECIMAL(20, 8) NOT NULL DEFAULT 0,
    last_fill_price DECIMAL(20, 8),
    last_fill_quantity DECIMAL(20, 8),
    -- 拒绝原因 / Rejection reason
    reject_reason TEXT,
    -- 时间 / Timing
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_exec_reports_order ON execution_reports(order_id);
CREATE INDEX idx_exec_reports_time ON execution_reports(timestamp DESC);


-- =============================================================================
-- 审计日志表 / Audit Logs Table
-- =============================================================================
CREATE TABLE trading_audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entry_id VARCHAR(100) NOT NULL UNIQUE,
    -- 操作信息 / Operation info
    operation VARCHAR(50) NOT NULL,
    resource_type VARCHAR(50) NOT NULL,
    resource_id VARCHAR(100) NOT NULL,
    -- 变更内容 / Change content
    before_state JSONB,
    after_state JSONB,
    -- 操作者 / Actor
    user_id VARCHAR(100),
    -- 时间 / Timing
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- 完整性 / Integrity
    hash VARCHAR(64) NOT NULL,
    previous_hash VARCHAR(64)
);

CREATE INDEX idx_trading_audit_resource ON trading_audit_logs(resource_type, resource_id);
CREATE INDEX idx_trading_audit_time ON trading_audit_logs(timestamp DESC);
CREATE INDEX idx_trading_audit_user ON trading_audit_logs(user_id);
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. 
Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, the following correctness properties have been identified for property-based testing:

### Property 1: Order Serialization Round-Trip

*For any* valid order, serializing to broker-specific format and deserializing back SHALL produce an order with identical field values.

**Validates: Requirements 2.5**

### Property 2: Order Validation and Risk Check Flow

*For any* submitted order, the system SHALL: (1) validate parameters first, (2) perform risk check second, (3) route to broker only if both pass. Invalid orders SHALL be rejected before risk check.

**Validates: Requirements 2.1, 4.1**

### Property 3: Order ID Uniqueness

*For any* set of submitted orders, each order SHALL receive a unique order ID, and no two orders SHALL share the same ID.

**Validates: Requirements 2.2**

### Property 4: Batch Order Atomicity

*For any* batch order submission, the system SHALL either: (1) successfully submit all orders, or (2) report partial failures with specific order IDs and reasons.

**Validates: Requirements 2.4**

### Property 5: Order Status Completeness

*For any* order status query, the response SHALL include: current status, filled quantity, remaining quantity, and average fill price (if applicable).

**Validates: Requirements 3.2, 5.4**

### Property 6: Partial Fill Calculation

*For any* partially filled order, the remaining quantity SHALL equal original quantity minus filled quantity, and average fill price SHALL be the weighted average of all fills.

**Validates: Requirements 3.3**

### Property 7: Risk Check Rejection Recording

*For any* order rejected by risk check, the system SHALL record: violation type, limit breached, current value, and max allowed value.

**Validates: Requirements 4.2**

### Property 8: Circuit Breaker Enforcement

*For any* risk limit breach that triggers circuit breaker, all subsequent order submissions SHALL be rejected until circuit breaker is reset.

**Validates: Requirements 4.3**

### Property 9: Risk Rule Hot Reload

*For any* risk rule update, subsequent orders SHALL be evaluated against the new rules without requiring system restart.

**Validates: Requirements 4.5**

### Property 10: Cancel/Modify State Preservation

*For any* failed cancel or modify operation, the original order state SHALL be preserved unchanged.

**Validates: Requirements 5.3**

### Property 11: Position Update Correctness

*For any* fill received, the position quantity SHALL be updated by the fill quantity (positive for buy, negative for sell), and average cost SHALL be recalculated correctly.

**Validates: Requirements 6.1, 6.2**

### Property 12: Position Reconciliation Detection

*For any* position reconciliation, discrepancies between local and broker records SHALL be detected and flagged.

**Validates: Requirements 6.3**

### Property 13: Broker Removal Graceful Shutdown

*For any* broker removal, all connections SHALL be closed and related data SHALL be archived before removal completes.

**Validates: Requirements 7.2**

### Property 14: Audit Trail Completeness

*For any* order operation (submit, cancel, modify, fill), a complete audit entry SHALL be recorded with timestamp, before state, and after state.

**Validates: Requirements 8.1, 8.2**

### Property 15: Audit Integrity Verification

*For any* audit log range, integrity verification SHALL detect any tampering with records using hash chain validation.

**Validates: Requirements 8.4**

### Property 16: Health Metrics Completeness

*For any* health status query, the response SHALL include: latency metrics, throughput metrics, error rate, and connection status for all brokers.

**Validates: Requirements 9.1, 9.4**

### Property 17: Backpressure Enforcement

*For any* system under resource constraint, backpressure SHALL be applied to prevent overload, and order submission rate SHALL be throttled.

**Validates: Requirements 9.3**

### Property 18: Order Type Validation

*For any* order with type not supported by the target broker, the system SHALL reject with clear error message specifying the unsupported type.

**Validates: Requirements 10.5**

### Property 19: Connection Retry Exponential Backoff

*For any* broker connection failure, retry intervals SHALL follow exponential backoff pattern (delay = base * 2^attempt).

**Validates: Requirements 1.2**

### Property 20: Session Recovery State Preservation

*For any* broker session expiry and re-authentication, pending order state SHALL be preserved and no orders SHALL be lost.

**Validates: Requirements 1.5**


## Error Handling

### Error Categories

```python
"""
错误处理设计 / Error Handling Design
"""
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any

class TradingErrorCategory(Enum):
    """错误类别 / Error Category"""
    CONNECTION = "connection"          # 连接错误
    VALIDATION = "validation"          # 验证错误
    RISK = "risk"                      # 风控错误
    EXECUTION = "execution"            # 执行错误
    BROKER = "broker"                  # 券商错误
    SYSTEM = "system"                  # 系统错误


class TradingErrorCode(Enum):
    """错误代码 / Error Code"""
    # 连接错误 / Connection errors (1xxx)
    CONNECTION_FAILED = 1001
    CONNECTION_TIMEOUT = 1002
    AUTHENTICATION_FAILED = 1003
    SESSION_EXPIRED = 1004
    
    # 验证错误 / Validation errors (2xxx)
    INVALID_SYMBOL = 2001
    INVALID_QUANTITY = 2002
    INVALID_PRICE = 2003
    INVALID_ORDER_TYPE = 2004
    UNSUPPORTED_ORDER_TYPE = 2005
    
    # 风控错误 / Risk errors (3xxx)
    POSITION_LIMIT_EXCEEDED = 3001
    ORDER_SIZE_LIMIT_EXCEEDED = 3002
    DAILY_LOSS_LIMIT_EXCEEDED = 3003
    CIRCUIT_BREAKER_ACTIVE = 3004
    
    # 执行错误 / Execution errors (4xxx)
    ORDER_NOT_FOUND = 4001
    ORDER_ALREADY_FILLED = 4002
    ORDER_ALREADY_CANCELED = 4003
    CANCEL_REJECTED = 4004
    MODIFY_REJECTED = 4005
    
    # 券商错误 / Broker errors (5xxx)
    BROKER_NOT_FOUND = 5001
    BROKER_UNAVAILABLE = 5002
    BROKER_REJECTED = 5003
    INSUFFICIENT_FUNDS = 5004
    
    # 系统错误 / System errors (9xxx)
    INTERNAL_ERROR = 9001
    DATABASE_ERROR = 9002
    TIMEOUT = 9003


@dataclass
class TradingError(Exception):
    """
    交易错误基类 / Trading Error Base Class
    """
    code: TradingErrorCode
    message: str
    category: TradingErrorCategory
    details: Optional[Dict[str, Any]] = None
    order_id: Optional[str] = None
```


## Testing Strategy

### Property-Based Testing Framework

**选用框架**: `hypothesis` (Python)

```python
"""
属性测试示例 / Property-Based Test Example
"""
from hypothesis import given, strategies as st
from decimal import Decimal

# **Feature: live-trading-gateway, Property 1: Order Serialization Round-Trip**
# **Validates: Requirements 2.5**
@given(
    symbol=st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('Lu', 'Ll', 'Nd'))),
    side=st.sampled_from(["buy", "sell"]),
    order_type=st.sampled_from(["market", "limit", "stop"]),
    quantity=st.decimals(min_value=Decimal("0.001"), max_value=Decimal("1000000"), places=8),
    price=st.decimals(min_value=Decimal("0.01"), max_value=Decimal("1000000"), places=8)
)
def test_order_serialization_round_trip(symbol, side, order_type, quantity, price):
    """
    测试订单序列化往返
    Test order serialization round-trip
    """
    original = Order(
        symbol=symbol,
        side=OrderSide(side),
        order_type=OrderType(order_type),
        quantity=quantity,
        price=price if order_type != "market" else None
    )
    
    adapter = MockBrokerAdapter()
    serialized = adapter.serialize_order(original)
    restored = adapter.deserialize_order(serialized)
    
    assert restored.symbol == original.symbol
    assert restored.side == original.side
    assert restored.order_type == original.order_type
    assert restored.quantity == original.quantity
    assert restored.price == original.price


# **Feature: live-trading-gateway, Property 6: Partial Fill Calculation**
# **Validates: Requirements 3.3**
@given(
    original_quantity=st.decimals(min_value=Decimal("1"), max_value=Decimal("10000"), places=2),
    fills=st.lists(
        st.tuples(
            st.decimals(min_value=Decimal("0.1"), max_value=Decimal("100"), places=2),
            st.decimals(min_value=Decimal("1"), max_value=Decimal("1000"), places=2)
        ),
        min_size=1,
        max_size=10
    )
)
def test_partial_fill_calculation(original_quantity, fills):
    """
    测试部分成交计算
    Test partial fill calculation
    """
    order = Order(quantity=original_quantity)
    position_manager = PositionManager()
    
    total_filled = Decimal("0")
    total_value = Decimal("0")
    
    for fill_qty, fill_price in fills:
        if total_filled + fill_qty > original_quantity:
            fill_qty = original_quantity - total_filled
        
        if fill_qty <= 0:
            break
            
        fill = Fill(
            order_id=order.order_id,
            quantity=fill_qty,
            price=fill_price
        )
        
        total_filled += fill_qty
        total_value += fill_qty * fill_price
        
        order.filled_quantity = total_filled
        order.average_price = total_value / total_filled if total_filled > 0 else Decimal("0")
    
    remaining = original_quantity - order.filled_quantity
    
    assert remaining >= Decimal("0")
    assert order.filled_quantity <= original_quantity
    if order.filled_quantity > 0:
        expected_avg = total_value / order.filled_quantity
        assert abs(order.average_price - expected_avg) < Decimal("0.0001")


# **Feature: live-trading-gateway, Property 11: Position Update Correctness**
# **Validates: Requirements 6.1, 6.2**
@given(
    initial_quantity=st.decimals(min_value=Decimal("0"), max_value=Decimal("10000"), places=2),
    initial_cost=st.decimals(min_value=Decimal("1"), max_value=Decimal("1000"), places=2),
    fill_side=st.sampled_from(["buy", "sell"]),
    fill_quantity=st.decimals(min_value=Decimal("1"), max_value=Decimal("100"), places=2),
    fill_price=st.decimals(min_value=Decimal("1"), max_value=Decimal("1000"), places=2)
)
def test_position_update_correctness(initial_quantity, initial_cost, fill_side, fill_quantity, fill_price):
    """
    测试持仓更新正确性
    Test position update correctness
    """
    position = Position(
        quantity=initial_quantity,
        average_cost=initial_cost
    )
    
    fill = Fill(
        side=OrderSide(fill_side),
        quantity=fill_quantity,
        price=fill_price
    )
    
    manager = PositionManager()
    updated = manager.update_position_with_fill(position, fill)
    
    if fill_side == "buy":
        expected_quantity = initial_quantity + fill_quantity
        if expected_quantity > 0:
            expected_cost = (initial_quantity * initial_cost + fill_quantity * fill_price) / expected_quantity
    else:
        expected_quantity = initial_quantity - fill_quantity
        expected_cost = initial_cost  # Average cost doesn't change on sell
    
    assert updated.quantity == expected_quantity
    if expected_quantity > 0 and fill_side == "buy":
        assert abs(updated.average_cost - expected_cost) < Decimal("0.0001")
```
