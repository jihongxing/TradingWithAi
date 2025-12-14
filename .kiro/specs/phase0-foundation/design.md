# Design Document - Phase 0 Foundation Infrastructure

## Overview

Phase 0 建立 AI 量化投资决策平台的基础设施层，为所有后续功能模块提供统一的项目结构、数据契约、事件通信、配置管理和开发环境。

Phase 0 establishes the foundation infrastructure layer for the AI Quantitative Investment Decision Platform, providing unified project structure, data contracts, event communication, configuration management, and development environment for all subsequent feature modules.

### Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| Dataclass + Pydantic | 轻量级数据结构 + 强类型验证 |
| In-memory Event Bus | Phase 1 简单实现，Phase 2 可切换 Redis Stream |
| Pydantic Settings | 类型安全的配置管理，支持环境变量 |
| Docker Compose | 本地开发环境标准化 |
| Hypothesis | 成熟的 Python 属性测试库 |

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Project Root                                     │
├─────────────────────────────────────────────────────────────────────────┤
│  src/                                                                    │
│  ├── core/                    # 核心模块 / Core Modules                  │
│  │   ├── contracts/           # 数据契约 / Data Contracts                │
│  │   │   ├── __init__.py                                                │
│  │   │   ├── market_data.py   # MarketData 定义                         │
│  │   │   ├── signal.py        # Signal 定义                             │
│  │   │   ├── order.py         # Order 定义                              │
│  │   │   └── base.py          # 基础序列化混入                           │
│  │   ├── events/              # 事件总线 / Event Bus                     │
│  │   │   ├── __init__.py                                                │
│  │   │   ├── bus.py           # EventBus 实现                           │
│  │   │   ├── types.py         # EventType 枚举                          │
│  │   │   └── middleware.py    # 中间件                                   │
│  │   ├── config/              # 配置管理 / Configuration                 │
│  │   │   ├── __init__.py                                                │
│  │   │   └── settings.py      # Pydantic Settings                       │
│  │   └── exceptions/          # 异常体系 / Exceptions                    │
│  │       ├── __init__.py                                                │
│  │       └── base.py          # 异常类定义                               │
│  ├── adapters/                # 适配器层 (Phase 1.x 实现)                │
│  ├── services/                # 服务层 (Phase 1.x 实现)                  │
│  ├── api/                     # API层 (Phase 1.x 实现)                   │
│  └── __init__.py                                                        │
│                                                                          │
│  tests/                       # 测试目录                                 │
│  ├── unit/                    # 单元测试                                 │
│  ├── integration/             # 集成测试                                 │
│  ├── conftest.py              # pytest 配置                             │
│  └── fixtures/                # 测试数据                                 │
│                                                                          │
│  docker/                      # Docker 配置                              │
│  ├── postgres/                # PostgreSQL 初始化脚本                    │
│  └── mlflow/                  # MLflow 配置                              │
│                                                                          │
│  pyproject.toml               # 项目配置                                 │
│  requirements.txt             # 依赖列表                                 │
│  docker-compose.yml           # 本地开发环境                             │
│  .env.example                 # 环境变量模板                             │
└─────────────────────────────────────────────────────────────────────────┘
```

## Components and Interfaces

### 1. Data Contracts (数据契约)

```python
# src/core/contracts/base.py
"""
数据契约基础类 / Data Contract Base Classes

提供序列化/反序列化的通用功能
Provides common serialization/deserialization functionality
"""
from dataclasses import dataclass, asdict, fields
from datetime import datetime
from typing import TypeVar, Type, Dict, Any
import json

T = TypeVar('T', bound='SerializableMixin')

class SerializableMixin:
    """
    序列化混入类 / Serialization Mixin
    
    用途: 为数据契约提供 JSON 序列化能力
    Purpose: Provide JSON serialization capability for data contracts
    """
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        
        处理 datetime 类型转换为 ISO 8601 格式
        Handles datetime conversion to ISO 8601 format
        """
        result = asdict(self)
        for key, value in result.items():
            if isinstance(value, datetime):
                result[key] = value.isoformat()
        return result
    
    def to_json(self) -> str:
        """序列化为 JSON 字符串 / Serialize to JSON string"""
        return json.dumps(self.to_dict(), ensure_ascii=False)
    
    @classmethod
    def from_dict(cls: Type[T], data: Dict[str, Any]) -> T:
        """
        从字典创建实例 / Create instance from dictionary
        
        自动处理 datetime 字段的解析
        Automatically handles datetime field parsing
        """
        field_types = {f.name: f.type for f in fields(cls)}
        processed = {}
        for key, value in data.items():
            if key in field_types:
                if field_types[key] == datetime and isinstance(value, str):
                    processed[key] = datetime.fromisoformat(value)
                else:
                    processed[key] = value
        return cls(**processed)
    
    @classmethod
    def from_json(cls: Type[T], json_str: str) -> T:
        """从 JSON 字符串创建实例 / Create instance from JSON string"""
        return cls.from_dict(json.loads(json_str))
```

```python
# src/core/contracts/market_data.py
"""
市场数据契约 / Market Data Contract
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any
from .base import SerializableMixin

@dataclass
class MarketData(SerializableMixin):
    """
    市场数据标准格式 / Standard Market Data Format
    
    用途: 统一所有数据源的行情数据格式
    Purpose: Unify market data format from all data sources
    
    Fields:
        symbol: 标的代码 / Symbol code (e.g., "AAPL", "600000.SH")
        timestamp: 数据时间戳(UTC) / Data timestamp (UTC)
        open: 开盘价 / Open price
        high: 最高价 / High price
        low: 最低价 / Low price
        close: 收盘价 / Close price
        volume: 成交量 / Volume
        source: 数据源标识 / Data source identifier
        version: 数据版本(DVC) / Data version (DVC)
        extra: 扩展字段 / Extended fields
    """
    symbol: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    source: str = ""
    version: str = ""
    extra: Dict[str, Any] = field(default_factory=dict)
```

```python
# src/core/contracts/signal.py
"""
交易信号契约 / Trading Signal Contract
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any
import uuid
from .base import SerializableMixin

@dataclass
class Signal(SerializableMixin):
    """
    交易信号标准格式 / Standard Trading Signal Format
    
    用途: 统一模型输出和策略输入的信号格式
    Purpose: Unify signal format between model output and strategy input
    
    Fields:
        signal_id: 信号唯一ID / Signal unique ID
        timestamp: 信号生成时间 / Signal generation time
        symbol: 标的代码 / Symbol code
        direction: 方向 1=买, -1=卖, 0=持有 / Direction: 1=buy, -1=sell, 0=hold
        strength: 信号强度 0-1 / Signal strength: 0-1
        confidence: 置信度 0-1 / Confidence: 0-1
        model_id: 产生信号的模型ID / Model ID that generated signal
        model_version: 模型版本 / Model version
        metadata: 元数据 / Metadata
    """
    symbol: str
    timestamp: datetime
    direction: int  # 1=buy, -1=sell, 0=hold
    strength: float  # 0-1
    confidence: float  # 0-1
    signal_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    model_id: str = ""
    model_version: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
```

```python
# src/core/contracts/order.py
"""
订单契约 / Order Contract
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any
import uuid
from .base import SerializableMixin

@dataclass
class Order(SerializableMixin):
    """
    订单标准格式 / Standard Order Format
    
    用途: 统一策略输出和交易执行的订单格式
    Purpose: Unify order format between strategy output and trade execution
    
    Fields:
        order_id: 订单唯一ID / Order unique ID
        timestamp: 订单创建时间 / Order creation time
        symbol: 标的代码 / Symbol code
        side: 买卖方向 "buy"/"sell" / Side
        order_type: 订单类型 "market"/"limit" / Order type
        quantity: 数量 / Quantity
        price: 限价(市价单为None) / Limit price
        status: 状态 / Status
        filled_quantity: 已成交数量 / Filled quantity
        filled_price: 成交均价 / Average filled price
        strategy_id: 策略ID / Strategy ID
        signal_id: 触发信号ID / Triggering signal ID
    """
    symbol: str
    timestamp: datetime
    side: str  # "buy" or "sell"
    order_type: str  # "market" or "limit"
    quantity: float
    price: Optional[float] = None
    order_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: str = "pending"
    filled_quantity: float = 0.0
    filled_price: float = 0.0
    strategy_id: str = ""
    signal_id: str = ""
```

### 2. Event Bus (事件总线)

```python
# src/core/events/types.py
"""
事件类型定义 / Event Type Definitions
"""
from enum import Enum

class EventType(Enum):
    """
    事件类型枚举 / Event Type Enumeration
    
    命名规则: 领域.动作.状态 / Naming: domain.action.status
    """
    # 数据事件 / Data events
    DATA_UPDATED = "data.updated"
    DATA_QUALITY_ALERT = "data.quality.alert"
    
    # 模型事件 / Model events
    MODEL_TRAINED = "model.trained"
    MODEL_DEPLOYED = "model.deployed"
    MODEL_PREDICTION_READY = "model.prediction.ready"
    
    # 信号事件 / Signal events
    SIGNAL_GENERATED = "signal.generated"
    SIGNAL_VALIDATED = "signal.validated"
    
    # 订单事件 / Order events
    ORDER_CREATED = "order.created"
    ORDER_SUBMITTED = "order.submitted"
    ORDER_FILLED = "order.filled"
    ORDER_REJECTED = "order.rejected"
    
    # 风控事件 / Risk events
    RISK_CHECK_PASSED = "risk.check.passed"
    RISK_CHECK_FAILED = "risk.check.failed"
    RISK_ALERT = "risk.alert"
    
    # 系统事件 / System events
    SYSTEM_HEALTH_CHECK = "system.health.check"
    SYSTEM_ERROR = "system.error"
```

```python
# src/core/events/bus.py
"""
事件总线实现 / Event Bus Implementation
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Dict, List, Any, Awaitable
import asyncio
import uuid
import logging
from .types import EventType

logger = logging.getLogger(__name__)

@dataclass
class Event:
    """
    事件基类 / Event Base Class
    """
    event_type: EventType
    payload: Dict[str, Any] = field(default_factory=dict)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    source: str = ""
    correlation_id: str = ""


class EventBus:
    """
    事件总线 / Event Bus
    
    用途: 管理事件的发布和订阅
    Purpose: Manage event publishing and subscription
    """
    
    def __init__(self):
        self._handlers: Dict[EventType, List[Callable]] = {}
        self._middleware: List[Callable] = []
    
    def subscribe(self, event_type: EventType):
        """
        订阅装饰器 / Subscribe decorator
        
        用法 / Usage:
            @bus.subscribe(EventType.SIGNAL_GENERATED)
            async def handle_signal(event: Event):
                ...
        """
        def decorator(handler: Callable[[Event], Awaitable[None]]):
            if event_type not in self._handlers:
                self._handlers[event_type] = []
            self._handlers[event_type].append(handler)
            return handler
        return decorator
    
    def add_middleware(self, middleware: Callable):
        """添加中间件 / Add middleware"""
        self._middleware.append(middleware)
    
    async def publish(self, event: Event) -> None:
        """
        发布事件 / Publish event
        
        执行中间件链后调用所有订阅者
        Execute middleware chain then call all subscribers
        """
        async def dispatch(evt: Event):
            handlers = self._handlers.get(evt.event_type, [])
            results = await asyncio.gather(
                *[self._safe_call(h, evt) for h in handlers],
                return_exceptions=True
            )
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(
                        f"Handler failed for {evt.event_type.value}: {result}",
                        exc_info=result
                    )
        
        handler = dispatch
        for mw in reversed(self._middleware):
            handler = self._wrap_middleware(mw, handler)
        
        await handler(event)
    
    async def _safe_call(self, handler: Callable, event: Event) -> Any:
        """安全调用处理器 / Safely call handler"""
        try:
            return await handler(event)
        except Exception as e:
            return e
    
    def _wrap_middleware(self, middleware: Callable, next_handler: Callable):
        async def wrapped(event: Event):
            await middleware(event, next_handler)
        return wrapped


# 全局事件总线实例 / Global event bus instance
event_bus = EventBus()
```

### 3. Configuration Management (配置管理)

```python
# src/core/config/settings.py
"""
配置管理 / Configuration Management
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
from functools import lru_cache

class DatabaseSettings(BaseSettings):
    """数据库配置 / Database Configuration"""
    host: str = Field(default="localhost", alias="DB_HOST")
    port: int = Field(default=5500, alias="DB_PORT")
    user: str = Field(default="quant", alias="DB_USER")
    password: str = Field(default="quant123", alias="DB_PASSWORD")
    database: str = Field(default="quant_platform", alias="DB_NAME")
    
    @property
    def url(self) -> str:
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    class Config:
        env_file = ".env"
        extra = "ignore"


class RedisSettings(BaseSettings):
    """Redis配置 / Redis Configuration"""
    host: str = Field(default="localhost", alias="REDIS_HOST")
    port: int = Field(default=5600, alias="REDIS_PORT")
    password: Optional[str] = Field(default=None, alias="REDIS_PASSWORD")
    db: int = Field(default=0, alias="REDIS_DB")
    
    @property
    def url(self) -> str:
        if self.password:
            return f"redis://:{self.password}@{self.host}:{self.port}/{self.db}"
        return f"redis://{self.host}:{self.port}/{self.db}"
    
    class Config:
        env_file = ".env"
        extra = "ignore"


class MLflowSettings(BaseSettings):
    """MLflow配置 / MLflow Configuration"""
    tracking_uri: str = Field(default="http://localhost:5000", alias="MLFLOW_TRACKING_URI")
    
    class Config:
        env_file = ".env"
        extra = "ignore"


class Settings(BaseSettings):
    """
    应用主配置 / Main Application Settings
    
    用途: 聚合所有配置项，提供统一访问入口
    Purpose: Aggregate all settings, provide unified access point
    """
    app_name: str = Field(default="quant-platform", alias="APP_NAME")
    debug: bool = Field(default=False, alias="DEBUG")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    mlflow: MLflowSettings = Field(default_factory=MLflowSettings)
    
    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """
    获取配置单例 / Get settings singleton
    
    使用 lru_cache 确保只创建一次
    Use lru_cache to ensure single creation
    """
    return Settings()
```

### 4. Exception Hierarchy (异常体系)

```python
# src/core/exceptions/base.py
"""
异常体系 / Exception Hierarchy
"""
from typing import Optional, Dict, Any

class QuantPlatformError(Exception):
    """
    平台基础异常 / Platform Base Exception
    
    所有自定义异常的基类
    Base class for all custom exceptions
    """
    
    def __init__(
        self,
        message: str,
        error_code: str = "UNKNOWN_ERROR",
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典用于日志/API响应 / Convert to dict for logging/API response"""
        return {
            "error_code": self.error_code,
            "message": self.message,
            "details": self.details
        }


class DataError(QuantPlatformError):
    """数据相关错误 / Data-related errors"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "DATA_ERROR", details)


class ModelError(QuantPlatformError):
    """模型相关错误 / Model-related errors"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "MODEL_ERROR", details)


class TradingError(QuantPlatformError):
    """交易相关错误 / Trading-related errors"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "TRADING_ERROR", details)


class RiskError(QuantPlatformError):
    """风控相关错误 / Risk-related errors"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "RISK_ERROR", details)


class ConfigurationError(QuantPlatformError):
    """配置相关错误 / Configuration-related errors"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "CONFIG_ERROR", details)


class ValidationError(QuantPlatformError):
    """验证相关错误 / Validation-related errors"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "VALIDATION_ERROR", details)
```

## Data Models

### Port Configuration

| Service | Port | Environment Variable |
|---------|------|---------------------|
| PostgreSQL | 5500 | DB_PORT |
| Redis | 5600 | REDIS_PORT |
| MLflow | 5000 | MLFLOW_TRACKING_URI |

### Docker Compose Services

```yaml
# docker-compose.yml structure
services:
  postgres:
    image: postgres:15
    ports: ["5500:5432"]
    volumes: [postgres_data:/var/lib/postgresql/data]
    
  redis:
    image: redis:7-alpine
    ports: ["5600:6379"]
    volumes: [redis_data:/data]
    
  mlflow:
    image: ghcr.io/mlflow/mlflow:v2.9.0
    ports: ["5000:5000"]
    volumes: [mlflow_data:/mlflow]

networks:
  quant-net:
    driver: bridge

volumes:
  postgres_data:
  redis_data:
  mlflow_data:
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Data Contract Serialization Round-Trip

*For any* valid data contract instance (MarketData, Signal, or Order), serializing to JSON and then deserializing should produce an equivalent object with all fields preserved.

**Validates: Requirements 2.4, 2.5**

### Property 2: Data Contract Field Completeness

*For any* data contract instance, all required fields defined in the dataclass should be present and have the correct types.

**Validates: Requirements 2.1, 2.2, 2.3**

### Property 3: Event ID Uniqueness

*For any* collection of events created, each event should have a unique event_id and a valid timestamp.

**Validates: Requirements 3.2**

### Property 4: Event Delivery to All Subscribers

*For any* event published to the event bus, all registered handlers for that event type should be invoked.

**Validates: Requirements 3.1**

### Property 5: Event Handler Isolation

*For any* event with multiple handlers where one handler fails, all other handlers should still execute successfully.

**Validates: Requirements 3.5**

### Property 6: Middleware Execution Order

*For any* event processed through the event bus with middleware, all middleware should be executed in the correct order (LIFO for wrapping).

**Validates: Requirements 3.4**

### Property 7: Configuration Default Fallback

*For any* configuration field, if the environment variable is not set, the default value should be used.

**Validates: Requirements 4.1**

### Property 8: Configuration Type Safety

*For any* configuration access, the returned value should match the declared type in the Settings class.

**Validates: Requirements 4.2**

### Property 9: Configuration Validation

*For any* invalid configuration value (e.g., non-integer for port), a validation error should be raised at startup.

**Validates: Requirements 4.4**

### Property 10: Exception Hierarchy

*For any* custom exception class, it should inherit from QuantPlatformError and include error_code, message, and details fields.

**Validates: Requirements 5.1, 5.2**

## Error Handling

| Error Type | Handling Strategy |
|------------|-------------------|
| Serialization Error | Raise ValidationError with field details |
| Event Handler Failure | Log error, continue with other handlers |
| Configuration Invalid | Raise ConfigurationError at startup |
| Missing Required Field | Raise ValidationError with field name |

## Testing Strategy

### Unit Testing

- Use pytest as the test runner
- Use pytest-asyncio for async test support
- Test each data contract's serialization/deserialization
- Test event bus subscription and publishing
- Test configuration loading with various environment setups
- Test exception hierarchy and error codes

### Property-Based Testing

- Use Hypothesis as the property-based testing library
- Configure minimum 100 iterations per property test
- Tag each property test with the corresponding correctness property number

**Property Test Coverage:**

| Property | Test Strategy |
|----------|---------------|
| Round-Trip Serialization | Generate random data contracts, serialize/deserialize, compare |
| Event ID Uniqueness | Generate many events, verify all IDs are unique |
| Handler Isolation | Register failing and succeeding handlers, verify isolation |
| Config Defaults | Clear env vars, verify defaults are used |
| Exception Structure | Create all exception types, verify fields |

### Test File Organization

```
tests/
├── unit/
│   ├── core/
│   │   ├── contracts/
│   │   │   ├── test_market_data.py
│   │   │   ├── test_signal.py
│   │   │   ├── test_order.py
│   │   │   └── test_serialization.py  # Property tests
│   │   ├── events/
│   │   │   ├── test_event_bus.py
│   │   │   └── test_middleware.py
│   │   ├── config/
│   │   │   └── test_settings.py
│   │   └── exceptions/
│   │       └── test_exceptions.py
├── integration/
│   └── test_docker_services.py
├── conftest.py
└── fixtures/
    └── sample_data.py
```
