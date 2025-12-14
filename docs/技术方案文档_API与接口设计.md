# **模块化AI量化投资决策平台 - 技术方案文档**

**文档版本：** 1.0  
**创建日期：** 2023年10月27日  
**文档类型：** 技术架构与接口设计  
**适用范围：** 开发团队、架构师、后端工程师

---

## **目录**

1. [架构概述](#1-架构概述)
2. [统一数据接口定义](#2-统一数据接口定义)
3. [API契约规范](#3-api契约规范)
4. [模块间通信设计](#4-模块间通信设计)
5. [数据层API设计](#5-数据层api设计)
6. [模型层API设计](#6-模型层api设计)
7. [策略层API设计](#7-策略层api设计)
8. [应用层API设计](#8-应用层api设计)
9. [事件驱动架构](#9-事件驱动架构)
10. [错误处理与响应规范](#10-错误处理与响应规范)
11. [安全与认证](#11-安全与认证)
12. [版本管理策略](#12-版本管理策略)

---

## **1. 架构概述**

### **1.1 分层架构图**

```
┌─────────────────────────────────────────────────────────────────────┐
│                        应用层 (Application Layer)                    │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │ Web UI       │  │ REST API     │  │ WebSocket    │              │
│  │ (Streamlit)  │  │ Gateway      │  │ Server       │              │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘              │
└─────────┼─────────────────┼─────────────────┼───────────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      API Gateway / 服务编排层                        │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  统一认证 │ 限流 │ 路由 │ 日志 │ 监控 │ 熔断                  │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        服务层 (Service Layer)                        │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │ 数据服务     │  │ 模型服务     │  │ 策略服务     │              │
│  │ Data Service │  │ Model Service│  │Strategy Svc  │              │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘              │
└─────────┼─────────────────┼─────────────────┼───────────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     消息总线 (Message Bus)                           │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Redis Stream / Kafka  │  事件发布订阅  │  异步任务队列       │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────┐
│                        数据层 (Data Layer)                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │ PostgreSQL   │  │ Redis        │  │ DVC/S3      │              │
│  │ (元数据)     │  │ (缓存/状态)  │  │ (数据版本)  │              │
│  └──────────────┘  └──────────────┘  └──────────────┘              │
└─────────────────────────────────────────────────────────────────────┘
```

### **1.2 松耦合设计原则**

| 原则 | 说明 | 实现方式 |
|------|------|----------|
| **接口隔离** | 模块间通过接口通信，不直接依赖实现 | 定义抽象接口层 |
| **依赖倒置** | 高层模块不依赖低层模块，都依赖抽象 | 使用依赖注入 |
| **单一职责** | 每个服务只负责一个业务领域 | 微服务拆分 |
| **事件驱动** | 模块间通过事件异步通信 | 消息队列 |
| **契约优先** | 先定义API契约，再实现功能 | OpenAPI规范 |

### **1.3 技术栈选型**

| 层级 | 技术选型 | 用途 |
|------|----------|------|
| API框架 | FastAPI | RESTful API服务 |
| 序列化 | Pydantic | 数据验证与序列化 |
| 消息队列 | Redis Stream (Phase1) / Kafka (Phase2) | 异步通信 |
| RPC | gRPC + Protobuf | 内部服务通信 |
| API文档 | OpenAPI 3.0 / Swagger | API契约定义 |
| 数据格式 | JSON (外部) / Protobuf (内部) | 数据交换 |

---

## **2. 统一数据接口定义**

### **2.1 核心数据模型 (Pydantic Schema)**

#### **2.1.1 基础时间序列数据**

```python
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class TimeGranularity(str, Enum):
    """时间粒度枚举"""
    TICK = "tick"
    MINUTE_1 = "1m"
    MINUTE_5 = "5m"
    MINUTE_15 = "15m"
    MINUTE_30 = "30m"
    HOUR_1 = "1h"
    HOUR_4 = "4h"
    DAY_1 = "1d"
    WEEK_1 = "1w"
    MONTH_1 = "1M"

class MarketType(str, Enum):
    """市场类型枚举"""
    A_SHARE = "a_share"      # A股
    US_STOCK = "us_stock"    # 美股
    HK_STOCK = "hk_stock"    # 港股
    CRYPTO = "crypto"        # 加密货币
    FUTURES = "futures"      # 期货
    OPTIONS = "options"      # 期权

class OHLCVBar(BaseModel):
    """标准K线数据结构"""
    symbol: str = Field(..., description="标的代码，如 '000001.SZ'")
    timestamp: datetime = Field(..., description="K线时间戳（UTC）")
    open: float = Field(..., ge=0, description="开盘价")
    high: float = Field(..., ge=0, description="最高价")
    low: float = Field(..., ge=0, description="最低价")
    close: float = Field(..., ge=0, description="收盘价")
    volume: float = Field(..., ge=0, description="成交量")
    amount: Optional[float] = Field(None, ge=0, description="成交额")
    granularity: TimeGranularity = Field(..., description="时间粒度")
    market: MarketType = Field(..., description="市场类型")
    
    # 数据溯源
    data_source: str = Field(..., description="数据来源")
    update_time: datetime = Field(..., description="数据更新时间")
    data_version: Optional[str] = Field(None, description="DVC数据版本号")

    class Config:
        json_schema_extra = {
            "example": {
                "symbol": "000001.SZ",
                "timestamp": "2023-10-27T09:30:00Z",
                "open": 10.50,
                "high": 10.80,
                "low": 10.45,
                "close": 10.75,
                "volume": 1000000,
                "amount": 10500000,
                "granularity": "1d",
                "market": "a_share",
                "data_source": "qlib",
                "update_time": "2023-10-27T16:00:00Z",
                "data_version": "v1.0.0"
            }
        }
```

#### **2.1.2 特征数据结构**

```python
class FeatureVector(BaseModel):
    """特征向量数据结构"""
    symbol: str = Field(..., description="标的代码")
    timestamp: datetime = Field(..., description="特征计算时间点")
    features: Dict[str, float] = Field(..., description="特征名称到值的映射")
    feature_version: str = Field(..., description="特征工程版本号")
    
    class Config:
        json_schema_extra = {
            "example": {
                "symbol": "000001.SZ",
                "timestamp": "2023-10-27T00:00:00Z",
                "features": {
                    "ma_5": 10.5,
                    "ma_20": 10.2,
                    "rsi_14": 55.3,
                    "macd": 0.15,
                    "volume_ratio": 1.2
                },
                "feature_version": "fe_v1.2.0"
            }
        }

class FeatureDefinition(BaseModel):
    """特征定义元数据"""
    name: str = Field(..., description="特征名称")
    description: str = Field(..., description="特征描述")
    formula: Optional[str] = Field(None, description="计算公式")
    dependencies: List[str] = Field(default=[], description="依赖的原始字段")
    data_type: str = Field(..., description="数据类型: float, int, bool")
    value_range: Optional[Dict[str, float]] = Field(None, description="值域范围")
```

#### **2.1.3 模型预测结果**

```python
class PredictionType(str, Enum):
    """预测类型枚举"""
    PRICE = "price"              # 价格预测
    DIRECTION = "direction"      # 方向预测（涨/跌）
    PROBABILITY = "probability"  # 概率预测
    RETURN = "return"            # 收益率预测
    VOLATILITY = "volatility"    # 波动率预测

class ModelPrediction(BaseModel):
    """模型预测结果标准结构"""
    prediction_id: str = Field(..., description="预测唯一ID")
    model_id: str = Field(..., description="模型ID")
    model_version: str = Field(..., description="模型版本（MLflow版本号）")
    symbol: str = Field(..., description="标的代码")
    prediction_time: datetime = Field(..., description="预测生成时间")
    target_time: datetime = Field(..., description="预测目标时间")
    prediction_type: PredictionType = Field(..., description="预测类型")
    
    # 预测值
    value: float = Field(..., description="预测值")
    confidence: float = Field(..., ge=0, le=1, description="置信度 [0,1]")
    
    # 预测区间（可选）
    lower_bound: Optional[float] = Field(None, description="预测下界")
    upper_bound: Optional[float] = Field(None, description="预测上界")
    
    # 溯源信息
    input_data_version: str = Field(..., description="输入数据版本")
    feature_version: str = Field(..., description="特征版本")
    
    class Config:
        json_schema_extra = {
            "example": {
                "prediction_id": "pred_20231027_001",
                "model_id": "kronos_base_v1",
                "model_version": "1.2.3",
                "symbol": "000001.SZ",
                "prediction_time": "2023-10-27T15:00:00Z",
                "target_time": "2023-10-28T15:00:00Z",
                "prediction_type": "probability",
                "value": 0.72,
                "confidence": 0.85,
                "lower_bound": 0.65,
                "upper_bound": 0.79,
                "input_data_version": "data_v1.0.0",
                "feature_version": "fe_v1.2.0"
            }
        }
```

#### **2.1.4 交易信号与订单**

```python
class SignalAction(str, Enum):
    """信号动作枚举"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"
    CLOSE_LONG = "close_long"
    CLOSE_SHORT = "close_short"

class OrderType(str, Enum):
    """订单类型枚举"""
    MARKET = "market"        # 市价单
    LIMIT = "limit"          # 限价单
    STOP = "stop"            # 止损单
    STOP_LIMIT = "stop_limit"  # 止损限价单

class OrderStatus(str, Enum):
    """订单状态枚举"""
    PENDING = "pending"          # 待提交
    SUBMITTED = "submitted"      # 已提交
    PARTIAL_FILLED = "partial"   # 部分成交
    FILLED = "filled"            # 完全成交
    CANCELLED = "cancelled"      # 已取消
    REJECTED = "rejected"        # 被拒绝
    EXPIRED = "expired"          # 已过期

class TradingSignal(BaseModel):
    """交易信号标准结构"""
    signal_id: str = Field(..., description="信号唯一ID")
    strategy_id: str = Field(..., description="策略ID")
    strategy_version: str = Field(..., description="策略版本")
    symbol: str = Field(..., description="标的代码")
    signal_time: datetime = Field(..., description="信号生成时间")
    action: SignalAction = Field(..., description="信号动作")
    
    # 信号强度与来源
    strength: float = Field(..., ge=0, le=1, description="信号强度 [0,1]")
    source_prediction_id: str = Field(..., description="来源预测ID")
    
    # 建议参数
    suggested_price: Optional[float] = Field(None, description="建议价格")
    suggested_quantity: Optional[float] = Field(None, description="建议数量")
    suggested_amount: Optional[float] = Field(None, description="建议金额")
    
    # 风控参数
    stop_loss_price: Optional[float] = Field(None, description="止损价")
    take_profit_price: Optional[float] = Field(None, description="止盈价")
    max_position_ratio: Optional[float] = Field(None, description="最大仓位比例")
    
    class Config:
        json_schema_extra = {
            "example": {
                "signal_id": "sig_20231027_001",
                "strategy_id": "momentum_v1",
                "strategy_version": "1.0.0",
                "symbol": "000001.SZ",
                "signal_time": "2023-10-27T09:30:00Z",
                "action": "buy",
                "strength": 0.85,
                "source_prediction_id": "pred_20231027_001",
                "suggested_price": 10.50,
                "suggested_amount": 10000,
                "stop_loss_price": 10.00,
                "take_profit_price": 11.50,
                "max_position_ratio": 0.1
            }
        }

class Order(BaseModel):
    """订单标准结构"""
    order_id: str = Field(..., description="订单唯一ID")
    signal_id: str = Field(..., description="来源信号ID")
    symbol: str = Field(..., description="标的代码")
    order_type: OrderType = Field(..., description="订单类型")
    action: SignalAction = Field(..., description="买卖方向")
    
    # 订单参数
    quantity: float = Field(..., gt=0, description="委托数量")
    price: Optional[float] = Field(None, description="委托价格（限价单）")
    stop_price: Optional[float] = Field(None, description="触发价格（止损单）")
    
    # 状态与时间
    status: OrderStatus = Field(..., description="订单状态")
    created_time: datetime = Field(..., description="创建时间")
    updated_time: datetime = Field(..., description="更新时间")
    
    # 成交信息
    filled_quantity: float = Field(default=0, description="已成交数量")
    filled_price: Optional[float] = Field(None, description="成交均价")
    commission: float = Field(default=0, description="手续费")
    slippage: float = Field(default=0, description="滑点")
    
    # 风控检查结果
    risk_check_passed: bool = Field(..., description="是否通过风控检查")
    risk_check_details: Optional[Dict[str, Any]] = Field(None, description="风控检查详情")
```

#### **2.1.5 回测结果**

```python
class BacktestMetrics(BaseModel):
    """回测指标标准结构"""
    total_return: float = Field(..., description="总收益率")
    annual_return: float = Field(..., description="年化收益率")
    sharpe_ratio: float = Field(..., description="夏普比率")
    max_drawdown: float = Field(..., description="最大回撤")
    max_drawdown_duration: int = Field(..., description="最大回撤持续天数")
    win_rate: float = Field(..., ge=0, le=1, description="胜率")
    profit_factor: float = Field(..., description="盈亏比")
    total_trades: int = Field(..., ge=0, description="总交易次数")
    avg_trade_return: float = Field(..., description="平均每笔收益")
    volatility: float = Field(..., description="波动率")
    calmar_ratio: float = Field(..., description="卡玛比率")
    sortino_ratio: float = Field(..., description="索提诺比率")

class BacktestResult(BaseModel):
    """回测结果标准结构"""
    backtest_id: str = Field(..., description="回测唯一ID")
    strategy_id: str = Field(..., description="策略ID")
    
    # 版本溯源（关键！）
    strategy_version: str = Field(..., description="策略代码Git提交哈希")
    data_version: str = Field(..., description="数据DVC版本号")
    model_version: str = Field(..., description="模型MLflow版本号")
    
    # 回测参数
    start_date: datetime = Field(..., description="回测开始日期")
    end_date: datetime = Field(..., description="回测结束日期")
    initial_capital: float = Field(..., description="初始资金")
    symbols: List[str] = Field(..., description="回测标的列表")
    
    # 成本模型
    commission_rate: float = Field(..., description="手续费率")
    slippage_rate: float = Field(..., description="滑点率")
    
    # 回测结果
    metrics: BacktestMetrics = Field(..., description="回测指标")
    final_capital: float = Field(..., description="最终资金")
    
    # 执行信息
    executed_time: datetime = Field(..., description="回测执行时间")
    execution_duration_seconds: float = Field(..., description="执行耗时（秒）")
    
    # 可复现性标记
    is_reproducible: bool = Field(default=True, description="是否可复现")

class TradeRecord(BaseModel):
    """交易记录"""
    trade_id: str = Field(..., description="交易ID")
    backtest_id: str = Field(..., description="所属回测ID")
    symbol: str = Field(..., description="标的代码")
    action: SignalAction = Field(..., description="买卖方向")
    timestamp: datetime = Field(..., description="成交时间")
    price: float = Field(..., description="成交价格")
    quantity: float = Field(..., description="成交数量")
    commission: float = Field(..., description="手续费")
    pnl: float = Field(..., description="该笔盈亏")
    cumulative_pnl: float = Field(..., description="累计盈亏")
```

#### **2.1.6 通用响应结构**

```python
from typing import TypeVar, Generic

T = TypeVar('T')

class APIResponse(BaseModel, Generic[T]):
    """统一API响应结构"""
    success: bool = Field(..., description="请求是否成功")
    code: int = Field(..., description="业务状态码")
    message: str = Field(..., description="响应消息")
    data: Optional[T] = Field(None, description="响应数据")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="响应时间")
    request_id: str = Field(..., description="请求追踪ID")

class PaginatedResponse(BaseModel, Generic[T]):
    """分页响应结构"""
    items: List[T] = Field(..., description="数据列表")
    total: int = Field(..., ge=0, description="总数量")
    page: int = Field(..., ge=1, description="当前页码")
    page_size: int = Field(..., ge=1, le=1000, description="每页数量")
    has_next: bool = Field(..., description="是否有下一页")
    has_prev: bool = Field(..., description="是否有上一页")

class ErrorDetail(BaseModel):
    """错误详情"""
    field: Optional[str] = Field(None, description="错误字段")
    message: str = Field(..., description="错误信息")
    code: str = Field(..., description="错误代码")

class ErrorResponse(BaseModel):
    """错误响应结构"""
    success: bool = Field(default=False)
    code: int = Field(..., description="HTTP状态码")
    message: str = Field(..., description="错误概述")
    errors: List[ErrorDetail] = Field(default=[], description="详细错误列表")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    request_id: str = Field(..., description="请求追踪ID")
    trace_id: Optional[str] = Field(None, description="链路追踪ID")
```

---

## **3. API契约规范**

### **3.1 RESTful API设计规范**

#### **3.1.1 URL命名规范**

```
# 基础格式
https://{host}/api/{version}/{resource}/{resource_id}/{sub_resource}

# 示例
GET    /api/v1/data/symbols                    # 获取标的列表
GET    /api/v1/data/symbols/{symbol}/ohlcv     # 获取K线数据
POST   /api/v1/models/{model_id}/predict       # 模型预测
GET    /api/v1/strategies/{strategy_id}/backtest/{backtest_id}  # 获取回测结果
```

#### **3.1.2 HTTP方法语义**

| 方法 | 语义 | 幂等性 | 示例 |
|------|------|--------|------|
| GET | 查询资源 | 是 | 获取K线数据 |
| POST | 创建资源/执行操作 | 否 | 提交回测任务 |
| PUT | 全量更新资源 | 是 | 更新策略配置 |
| PATCH | 部分更新资源 | 否 | 修改策略参数 |
| DELETE | 删除资源 | 是 | 删除策略 |

#### **3.1.3 请求头规范**

```yaml
# 必需请求头
Content-Type: application/json
Accept: application/json
Authorization: Bearer {jwt_token}
X-Request-ID: {uuid}           # 请求追踪ID
X-Trace-ID: {trace_id}         # 链路追踪ID（可选）

# 可选请求头
X-API-Version: v1              # API版本（也可通过URL指定）
X-Tenant-ID: {tenant_id}       # 租户ID（多租户场景）
Accept-Language: zh-CN         # 语言偏好
```

#### **3.1.4 响应状态码规范**

| 状态码 | 含义 | 使用场景 |
|--------|------|----------|
| 200 | OK | 请求成功 |
| 201 | Created | 资源创建成功 |
| 202 | Accepted | 异步任务已接受 |
| 204 | No Content | 删除成功 |
| 400 | Bad Request | 请求参数错误 |
| 401 | Unauthorized | 未认证 |
| 403 | Forbidden | 无权限 |
| 404 | Not Found | 资源不存在 |
| 409 | Conflict | 资源冲突 |
| 422 | Unprocessable Entity | 业务逻辑错误 |
| 429 | Too Many Requests | 请求过于频繁 |
| 500 | Internal Server Error | 服务器内部错误 |
| 503 | Service Unavailable | 服务不可用 |

### **3.2 OpenAPI 3.0 规范示例**

```yaml
openapi: 3.0.3
info:
  title: AI量化投资平台 API
  description: 模块化AI量化投资决策平台的RESTful API接口
  version: 1.0.0
  contact:
    name: API Support
    email: api-support@example.com

servers:
  - url: https://api.quant-platform.com/api/v1
    description: 生产环境
  - url: https://staging-api.quant-platform.com/api/v1
    description: 预发布环境
  - url: http://localhost:8000/api/v1
    description: 本地开发环境

tags:
  - name: Data
    description: 数据服务相关接口
  - name: Model
    description: 模型服务相关接口
  - name: Strategy
    description: 策略服务相关接口
  - name: Trading
    description: 交易服务相关接口
  - name: System
    description: 系统管理接口

security:
  - BearerAuth: []

components:
  securitySchemes:
    BearerAuth:
      type: http
      scheme: bearer
      bearerFormat: JWT
```

---

## **4. 模块间通信设计**

### **4.1 服务间通信模式**

```
┌─────────────────────────────────────────────────────────────────────┐
│                        通信模式选择矩阵                              │
├─────────────────┬─────────────────┬─────────────────────────────────┤
│ 场景            │ 通信模式         │ 技术选型                        │
├─────────────────┼─────────────────┼─────────────────────────────────┤
│ 同步请求响应    │ REST / gRPC     │ FastAPI / gRPC                  │
│ 异步任务        │ 消息队列         │ Redis Stream / Celery           │
│ 事件通知        │ 发布订阅         │ Redis Pub/Sub / Kafka           │
│ 实时数据流      │ WebSocket       │ FastAPI WebSocket               │
│ 批量数据传输    │ 文件/对象存储    │ S3 / MinIO                      │
└─────────────────┴─────────────────┴─────────────────────────────────┘
```

### **4.2 服务接口抽象层**

```python
from abc import ABC, abstractmethod
from typing import List, Optional

# ============================================
# 数据服务接口定义
# ============================================
class IDataService(ABC):
    """数据服务抽象接口"""
    
    @abstractmethod
    async def get_ohlcv(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        granularity: TimeGranularity,
        data_version: Optional[str] = None
    ) -> List[OHLCVBar]:
        """获取K线数据"""
        pass
    
    @abstractmethod
    async def get_features(
        self,
        symbol: str,
        timestamp: datetime,
        feature_names: List[str],
        feature_version: Optional[str] = None
    ) -> FeatureVector:
        """获取特征数据"""
        pass
    
    @abstractmethod
    async def list_symbols(
        self,
        market: MarketType,
        active_only: bool = True
    ) -> List[str]:
        """获取标的列表"""
        pass

# ============================================
# 模型服务接口定义
# ============================================
class IModelService(ABC):
    """模型服务抽象接口"""
    
    @abstractmethod
    async def predict(
        self,
        model_id: str,
        model_version: str,
        features: FeatureVector
    ) -> ModelPrediction:
        """单次预测"""
        pass
    
    @abstractmethod
    async def batch_predict(
        self,
        model_id: str,
        model_version: str,
        features_list: List[FeatureVector]
    ) -> List[ModelPrediction]:
        """批量预测"""
        pass
    
    @abstractmethod
    async def get_model_info(
        self,
        model_id: str,
        model_version: Optional[str] = None
    ) -> Dict[str, Any]:
        """获取模型信息"""
        pass

# ============================================
# 策略服务接口定义
# ============================================
class IStrategyService(ABC):
    """策略服务抽象接口"""
    
    @abstractmethod
    async def generate_signal(
        self,
        strategy_id: str,
        prediction: ModelPrediction
    ) -> TradingSignal:
        """生成交易信号"""
        pass
    
    @abstractmethod
    async def run_backtest(
        self,
        strategy_id: str,
        config: Dict[str, Any]
    ) -> str:  # 返回backtest_id
        """运行回测（异步）"""
        pass
    
    @abstractmethod
    async def get_backtest_result(
        self,
        backtest_id: str
    ) -> BacktestResult:
        """获取回测结果"""
        pass

# ============================================
# 风控服务接口定义
# ============================================
class IRiskService(ABC):
    """风控服务抽象接口"""
    
    @abstractmethod
    async def check_signal(
        self,
        signal: TradingSignal,
        portfolio_state: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """检查信号是否通过风控，返回(是否通过, 原因列表)"""
        pass
    
    @abstractmethod
    async def check_order(
        self,
        order: Order,
        portfolio_state: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """检查订单是否通过风控"""
        pass

# ============================================
# 交易服务接口定义
# ============================================
class ITradingService(ABC):
    """交易服务抽象接口"""
    
    @abstractmethod
    async def submit_order(
        self,
        order: Order
    ) -> Order:
        """提交订单"""
        pass
    
    @abstractmethod
    async def cancel_order(
        self,
        order_id: str
    ) -> bool:
        """取消订单"""
        pass
    
    @abstractmethod
    async def get_order_status(
        self,
        order_id: str
    ) -> Order:
        """查询订单状态"""
        pass
    
    @abstractmethod
    async def get_positions(
        self,
        account_id: str
    ) -> List[Dict[str, Any]]:
        """获取持仓"""
        pass
```

### **4.3 依赖注入配置**

```python
from dependency_injector import containers, providers

class ServiceContainer(containers.DeclarativeContainer):
    """服务容器 - 依赖注入配置"""
    
    # 配置
    config = providers.Configuration()
    
    # 基础设施
    redis_client = providers.Singleton(
        Redis,
        host=config.redis.host,
        port=config.redis.port,
        db=config.redis.db
    )
    
    db_session = providers.Singleton(
        create_async_session,
        database_url=config.database.url
    )
    
    # 数据服务
    data_service = providers.Singleton(
        DataServiceImpl,
        db_session=db_session,
        redis_client=redis_client,
        data_source_config=config.data_sources
    )
    
    # 模型服务
    model_service = providers.Singleton(
        ModelServiceImpl,
        mlflow_tracking_uri=config.mlflow.tracking_uri,
        triton_url=config.triton.url,
        redis_client=redis_client
    )
    
    # 策略服务
    strategy_service = providers.Singleton(
        StrategyServiceImpl,
        data_service=data_service,
        model_service=model_service,
        db_session=db_session
    )
    
    # 风控服务
    risk_service = providers.Singleton(
        RiskServiceImpl,
        config=config.risk,
        redis_client=redis_client
    )
    
    # 交易服务
    trading_service = providers.Singleton(
        TradingServiceImpl,
        risk_service=risk_service,
        broker_config=config.broker
    )
```

### **4.4 gRPC服务定义 (Protobuf)**

```protobuf
// proto/data_service.proto
syntax = "proto3";

package quant.data;

import "google/protobuf/timestamp.proto";

// 数据服务定义
service DataService {
    // 获取K线数据
    rpc GetOHLCV(GetOHLCVRequest) returns (GetOHLCVResponse);
    
    // 流式获取实时行情
    rpc StreamQuotes(StreamQuotesRequest) returns (stream Quote);
    
    // 获取特征数据
    rpc GetFeatures(GetFeaturesRequest) returns (GetFeaturesResponse);
}

message GetOHLCVRequest {
    string symbol = 1;
    google.protobuf.Timestamp start_time = 2;
    google.protobuf.Timestamp end_time = 3;
    string granularity = 4;
    optional string data_version = 5;
}

message OHLCVBar {
    string symbol = 1;
    google.protobuf.Timestamp timestamp = 2;
    double open = 3;
    double high = 4;
    double low = 5;
    double close = 6;
    double volume = 7;
    double amount = 8;
    string data_source = 9;
}

message GetOHLCVResponse {
    repeated OHLCVBar bars = 1;
    string data_version = 2;
}

message Quote {
    string symbol = 1;
    google.protobuf.Timestamp timestamp = 2;
    double last_price = 3;
    double bid_price = 4;
    double ask_price = 5;
    double bid_volume = 6;
    double ask_volume = 7;
}

message StreamQuotesRequest {
    repeated string symbols = 1;
}

// proto/model_service.proto
syntax = "proto3";

package quant.model;

service ModelService {
    // 单次预测
    rpc Predict(PredictRequest) returns (PredictResponse);
    
    // 批量预测
    rpc BatchPredict(BatchPredictRequest) returns (BatchPredictResponse);
    
    // 获取模型信息
    rpc GetModelInfo(GetModelInfoRequest) returns (ModelInfo);
}

message PredictRequest {
    string model_id = 1;
    string model_version = 2;
    map<string, double> features = 3;
    string symbol = 4;
}

message PredictResponse {
    string prediction_id = 1;
    double value = 2;
    double confidence = 3;
    string prediction_type = 4;
}

message BatchPredictRequest {
    string model_id = 1;
    string model_version = 2;
    repeated PredictRequest requests = 3;
}

message BatchPredictResponse {
    repeated PredictResponse predictions = 1;
}

message GetModelInfoRequest {
    string model_id = 1;
    optional string model_version = 2;
}

message ModelInfo {
    string model_id = 1;
    string model_version = 2;
    string model_type = 3;
    repeated string input_features = 4;
    string output_type = 5;
    map<string, string> metadata = 6;
}
```

---

## **5. 数据层API设计**

### **5.1 数据服务REST API**

```yaml
# OpenAPI 3.0 - 数据服务接口定义
paths:
  /data/symbols:
    get:
      tags: [Data]
      summary: 获取标的列表
      parameters:
        - name: market
          in: query
          schema:
            $ref: '#/components/schemas/MarketType'
        - name: active_only
          in: query
          schema:
            type: boolean
            default: true
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/SymbolListResponse'

  /data/symbols/{symbol}/ohlcv:
    get:
      tags: [Data]
      summary: 获取K线数据
      parameters:
        - name: symbol
          in: path
          required: true
          schema:
            type: string
          example: "000001.SZ"
        - name: start_date
          in: query
          required: true
          schema:
            type: string
            format: date
        - name: end_date
          in: query
          required: true
          schema:
            type: string
            format: date
        - name: granularity
          in: query
          required: true
          schema:
            $ref: '#/components/schemas/TimeGranularity'
        - name: data_version
          in: query
          description: DVC数据版本号，不指定则使用最新版本
          schema:
            type: string
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/OHLCVResponse'

  /data/features:
    post:
      tags: [Data]
      summary: 批量获取特征数据
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/GetFeaturesRequest'
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/FeaturesResponse'

  /data/versions:
    get:
      tags: [Data]
      summary: 获取数据版本列表
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DataVersionListResponse'
```

### **5.2 数据服务实现示例**

```python
from fastapi import APIRouter, Depends, Query, HTTPException
from typing import List, Optional

router = APIRouter(prefix="/data", tags=["Data"])

@router.get("/symbols", response_model=APIResponse[List[str]])
async def list_symbols(
    market: MarketType = Query(..., description="市场类型"),
    active_only: bool = Query(True, description="仅返回活跃标的"),
    data_service: IDataService = Depends(get_data_service)
) -> APIResponse[List[str]]:
    """获取标的列表"""
    symbols = await data_service.list_symbols(market, active_only)
    return APIResponse(
        success=True,
        code=200,
        message="获取成功",
        data=symbols,
        request_id=get_request_id()
    )

@router.get("/symbols/{symbol}/ohlcv", response_model=APIResponse[List[OHLCVBar]])
async def get_ohlcv(
    symbol: str,
    start_date: date = Query(..., description="开始日期"),
    end_date: date = Query(..., description="结束日期"),
    granularity: TimeGranularity = Query(..., description="时间粒度"),
    data_version: Optional[str] = Query(None, description="数据版本"),
    data_service: IDataService = Depends(get_data_service)
) -> APIResponse[List[OHLCVBar]]:
    """获取K线数据"""
    # 参数校验
    if start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="start_date不能大于end_date"
        )
    
    bars = await data_service.get_ohlcv(
        symbol=symbol,
        start_date=datetime.combine(start_date, datetime.min.time()),
        end_date=datetime.combine(end_date, datetime.max.time()),
        granularity=granularity,
        data_version=data_version
    )
    
    return APIResponse(
        success=True,
        code=200,
        message="获取成功",
        data=bars,
        request_id=get_request_id()
    )

@router.post("/features", response_model=APIResponse[List[FeatureVector]])
async def get_features(
    request: GetFeaturesRequest,
    data_service: IDataService = Depends(get_data_service)
) -> APIResponse[List[FeatureVector]]:
    """批量获取特征数据"""
    features_list = []
    for item in request.items:
        features = await data_service.get_features(
            symbol=item.symbol,
            timestamp=item.timestamp,
            feature_names=item.feature_names,
            feature_version=request.feature_version
        )
        features_list.append(features)
    
    return APIResponse(
        success=True,
        code=200,
        message="获取成功",
        data=features_list,
        request_id=get_request_id()
    )
```

---

## **6. 模型层API设计**

### **6.1 模型服务REST API**

```yaml
paths:
  /models:
    get:
      tags: [Model]
      summary: 获取模型列表
      parameters:
        - name: model_type
          in: query
          schema:
            type: string
        - name: status
          in: query
          schema:
            type: string
            enum: [active, archived, training]
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ModelListResponse'

  /models/{model_id}:
    get:
      tags: [Model]
      summary: 获取模型详情
      parameters:
        - name: model_id
          in: path
          required: true
          schema:
            type: string
        - name: version
          in: query
          schema:
            type: string
          description: 模型版本，不指定则返回最新版本
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/ModelDetailResponse'

  /models/{model_id}/predict:
    post:
      tags: [Model]
      summary: 模型预测
      parameters:
        - name: model_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/PredictRequest'
      responses:
        '200':
          description: 预测成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/PredictResponse'

  /models/{model_id}/batch-predict:
    post:
      tags: [Model]
      summary: 批量预测
      parameters:
        - name: model_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/BatchPredictRequest'
      responses:
        '200':
          description: 预测成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/BatchPredictResponse'

  /models/{model_id}/deploy:
    post:
      tags: [Model]
      summary: 部署模型
      parameters:
        - name: model_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/DeployModelRequest'
      responses:
        '202':
          description: 部署任务已接受
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/DeploymentResponse'
```

### **6.2 模型服务实现示例**

```python
router = APIRouter(prefix="/models", tags=["Model"])

@router.get("", response_model=APIResponse[PaginatedResponse[ModelInfo]])
async def list_models(
    model_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    model_service: IModelService = Depends(get_model_service)
) -> APIResponse[PaginatedResponse[ModelInfo]]:
    """获取模型列表"""
    models, total = await model_service.list_models(
        model_type=model_type,
        status=status,
        page=page,
        page_size=page_size
    )
    
    return APIResponse(
        success=True,
        code=200,
        message="获取成功",
        data=PaginatedResponse(
            items=models,
            total=total,
            page=page,
            page_size=page_size,
            has_next=page * page_size < total,
            has_prev=page > 1
        ),
        request_id=get_request_id()
    )

@router.post("/{model_id}/predict", response_model=APIResponse[ModelPrediction])
async def predict(
    model_id: str,
    request: PredictRequest,
    model_service: IModelService = Depends(get_model_service)
) -> APIResponse[ModelPrediction]:
    """模型预测"""
    # 构建特征向量
    features = FeatureVector(
        symbol=request.symbol,
        timestamp=request.timestamp,
        features=request.features,
        feature_version=request.feature_version
    )
    
    # 执行预测
    prediction = await model_service.predict(
        model_id=model_id,
        model_version=request.model_version,
        features=features
    )
    
    return APIResponse(
        success=True,
        code=200,
        message="预测成功",
        data=prediction,
        request_id=get_request_id()
    )

@router.post("/{model_id}/batch-predict", response_model=APIResponse[List[ModelPrediction]])
async def batch_predict(
    model_id: str,
    request: BatchPredictRequest,
    model_service: IModelService = Depends(get_model_service)
) -> APIResponse[List[ModelPrediction]]:
    """批量预测"""
    features_list = [
        FeatureVector(
            symbol=item.symbol,
            timestamp=item.timestamp,
            features=item.features,
            feature_version=request.feature_version
        )
        for item in request.items
    ]
    
    predictions = await model_service.batch_predict(
        model_id=model_id,
        model_version=request.model_version,
        features_list=features_list
    )
    
    return APIResponse(
        success=True,
        code=200,
        message="批量预测成功",
        data=predictions,
        request_id=get_request_id()
    )

@router.post("/{model_id}/deploy", response_model=APIResponse[DeploymentInfo])
async def deploy_model(
    model_id: str,
    request: DeployModelRequest,
    model_service: IModelService = Depends(get_model_service),
    background_tasks: BackgroundTasks = None
) -> APIResponse[DeploymentInfo]:
    """部署模型（异步）"""
    deployment_id = await model_service.start_deployment(
        model_id=model_id,
        model_version=request.model_version,
        target_env=request.target_env,
        config=request.config
    )
    
    return APIResponse(
        success=True,
        code=202,
        message="部署任务已提交",
        data=DeploymentInfo(
            deployment_id=deployment_id,
            status="pending",
            model_id=model_id,
            model_version=request.model_version
        ),
        request_id=get_request_id()
    )
```

---

## **7. 策略层API设计**

### **7.1 策略服务REST API**

```yaml
paths:
  /strategies:
    get:
      tags: [Strategy]
      summary: 获取策略列表
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StrategyListResponse'
    post:
      tags: [Strategy]
      summary: 创建策略
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateStrategyRequest'
      responses:
        '201':
          description: 创建成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StrategyResponse'

  /strategies/{strategy_id}:
    get:
      tags: [Strategy]
      summary: 获取策略详情
      parameters:
        - name: strategy_id
          in: path
          required: true
          schema:
            type: string
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/StrategyDetailResponse'
    put:
      tags: [Strategy]
      summary: 更新策略
      parameters:
        - name: strategy_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/UpdateStrategyRequest'
      responses:
        '200':
          description: 更新成功

  /strategies/{strategy_id}/backtest:
    post:
      tags: [Strategy]
      summary: 提交回测任务
      parameters:
        - name: strategy_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/BacktestRequest'
      responses:
        '202':
          description: 回测任务已接受
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/BacktestTaskResponse'

  /strategies/{strategy_id}/backtest/{backtest_id}:
    get:
      tags: [Strategy]
      summary: 获取回测结果
      parameters:
        - name: strategy_id
          in: path
          required: true
          schema:
            type: string
        - name: backtest_id
          in: path
          required: true
          schema:
            type: string
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/BacktestResultResponse'

  /strategies/{strategy_id}/backtest/{backtest_id}/trades:
    get:
      tags: [Strategy]
      summary: 获取回测交易记录
      parameters:
        - name: strategy_id
          in: path
          required: true
          schema:
            type: string
        - name: backtest_id
          in: path
          required: true
          schema:
            type: string
        - name: page
          in: query
          schema:
            type: integer
            default: 1
        - name: page_size
          in: query
          schema:
            type: integer
            default: 50
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/TradeRecordListResponse'

  /strategies/{strategy_id}/backtest/{backtest_id}/reproduce:
    post:
      tags: [Strategy]
      summary: 复现回测
      description: 根据历史回测的版本信息重新执行回测
      parameters:
        - name: strategy_id
          in: path
          required: true
          schema:
            type: string
        - name: backtest_id
          in: path
          required: true
          schema:
            type: string
      responses:
        '202':
          description: 复现任务已接受
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/BacktestTaskResponse'

  /strategies/{strategy_id}/signals:
    post:
      tags: [Strategy]
      summary: 生成交易信号
      parameters:
        - name: strategy_id
          in: path
          required: true
          schema:
            type: string
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/GenerateSignalRequest'
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/TradingSignalResponse'
```

### **7.2 策略服务请求/响应模型**

```python
# ============================================
# 策略相关请求模型
# ============================================

class CreateStrategyRequest(BaseModel):
    """创建策略请求"""
    name: str = Field(..., min_length=1, max_length=100, description="策略名称")
    description: Optional[str] = Field(None, description="策略描述")
    strategy_type: str = Field(..., description="策略类型: rule_based, ml_based, hybrid")
    
    # 关联的模型
    model_id: Optional[str] = Field(None, description="关联的模型ID")
    model_version: Optional[str] = Field(None, description="模型版本")
    
    # 策略参数
    parameters: Dict[str, Any] = Field(default={}, description="策略参数")
    
    # 风控配置
    risk_config: RiskConfig = Field(..., description="风控配置")
    
    # 适用标的
    symbols: List[str] = Field(..., min_items=1, description="适用标的列表")
    market: MarketType = Field(..., description="市场类型")

class RiskConfig(BaseModel):
    """风控配置"""
    max_position_ratio: float = Field(0.1, ge=0, le=1, description="单标的最大仓位比例")
    max_total_position_ratio: float = Field(0.8, ge=0, le=1, description="总仓位上限")
    stop_loss_ratio: float = Field(0.05, ge=0, le=1, description="止损比例")
    take_profit_ratio: Optional[float] = Field(None, ge=0, description="止盈比例")
    max_daily_trades: int = Field(10, ge=1, description="每日最大交易次数")
    max_drawdown: float = Field(0.2, ge=0, le=1, description="最大回撤限制")
    min_confidence: float = Field(0.6, ge=0, le=1, description="最小信号置信度")

class BacktestRequest(BaseModel):
    """回测请求"""
    # 时间范围
    start_date: date = Field(..., description="回测开始日期")
    end_date: date = Field(..., description="回测结束日期")
    
    # 资金配置
    initial_capital: float = Field(1000000, gt=0, description="初始资金")
    
    # 成本模型
    commission_rate: float = Field(0.0003, ge=0, description="手续费率")
    slippage_rate: float = Field(0.001, ge=0, description="滑点率")
    
    # 版本指定（可选，不指定则使用最新版本）
    strategy_version: Optional[str] = Field(None, description="策略代码版本(Git commit)")
    data_version: Optional[str] = Field(None, description="数据版本(DVC version)")
    model_version: Optional[str] = Field(None, description="模型版本(MLflow version)")
    
    # 回测配置
    granularity: TimeGranularity = Field(TimeGranularity.DAY_1, description="回测粒度")
    benchmark: Optional[str] = Field("000300.SH", description="基准指数")

class GenerateSignalRequest(BaseModel):
    """生成信号请求"""
    symbol: str = Field(..., description="标的代码")
    timestamp: datetime = Field(..., description="信号时间点")
    prediction: ModelPrediction = Field(..., description="模型预测结果")
    portfolio_state: Optional[Dict[str, Any]] = Field(None, description="当前组合状态")

# ============================================
# 策略相关响应模型
# ============================================

class StrategyInfo(BaseModel):
    """策略信息"""
    strategy_id: str
    name: str
    description: Optional[str]
    strategy_type: str
    model_id: Optional[str]
    model_version: Optional[str]
    parameters: Dict[str, Any]
    risk_config: RiskConfig
    symbols: List[str]
    market: MarketType
    status: str  # active, paused, archived
    created_at: datetime
    updated_at: datetime
    current_version: str  # Git commit hash

class BacktestTaskResponse(BaseModel):
    """回测任务响应"""
    backtest_id: str = Field(..., description="回测任务ID")
    strategy_id: str = Field(..., description="策略ID")
    status: str = Field(..., description="任务状态: pending, running, completed, failed")
    created_at: datetime = Field(..., description="创建时间")
    
    # 版本快照
    strategy_version: str = Field(..., description="策略版本")
    data_version: str = Field(..., description="数据版本")
    model_version: Optional[str] = Field(None, description="模型版本")
    
    # 进度信息（运行中时）
    progress: Optional[float] = Field(None, ge=0, le=1, description="进度 [0,1]")
    current_date: Optional[date] = Field(None, description="当前处理日期")
```

### **7.3 策略服务实现示例**

```python
router = APIRouter(prefix="/strategies", tags=["Strategy"])

@router.post("", response_model=APIResponse[StrategyInfo], status_code=201)
async def create_strategy(
    request: CreateStrategyRequest,
    strategy_service: IStrategyService = Depends(get_strategy_service),
    current_user: User = Depends(get_current_user)
) -> APIResponse[StrategyInfo]:
    """创建策略"""
    strategy = await strategy_service.create_strategy(
        user_id=current_user.id,
        name=request.name,
        description=request.description,
        strategy_type=request.strategy_type,
        model_id=request.model_id,
        model_version=request.model_version,
        parameters=request.parameters,
        risk_config=request.risk_config,
        symbols=request.symbols,
        market=request.market
    )
    
    return APIResponse(
        success=True,
        code=201,
        message="策略创建成功",
        data=strategy,
        request_id=get_request_id()
    )

@router.post("/{strategy_id}/backtest", response_model=APIResponse[BacktestTaskResponse], status_code=202)
async def submit_backtest(
    strategy_id: str,
    request: BacktestRequest,
    strategy_service: IStrategyService = Depends(get_strategy_service),
    current_user: User = Depends(get_current_user)
) -> APIResponse[BacktestTaskResponse]:
    """提交回测任务"""
    # 验证策略权限
    strategy = await strategy_service.get_strategy(strategy_id)
    if strategy.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权访问该策略")
    
    # 获取版本信息（如果未指定则使用最新版本）
    versions = await strategy_service.resolve_versions(
        strategy_id=strategy_id,
        strategy_version=request.strategy_version,
        data_version=request.data_version,
        model_version=request.model_version
    )
    
    # 提交回测任务
    backtest_id = await strategy_service.run_backtest(
        strategy_id=strategy_id,
        config={
            "start_date": request.start_date.isoformat(),
            "end_date": request.end_date.isoformat(),
            "initial_capital": request.initial_capital,
            "commission_rate": request.commission_rate,
            "slippage_rate": request.slippage_rate,
            "granularity": request.granularity.value,
            "benchmark": request.benchmark,
            **versions
        }
    )
    
    return APIResponse(
        success=True,
        code=202,
        message="回测任务已提交",
        data=BacktestTaskResponse(
            backtest_id=backtest_id,
            strategy_id=strategy_id,
            status="pending",
            created_at=datetime.utcnow(),
            **versions
        ),
        request_id=get_request_id()
    )

@router.get("/{strategy_id}/backtest/{backtest_id}", response_model=APIResponse[BacktestResult])
async def get_backtest_result(
    strategy_id: str,
    backtest_id: str,
    strategy_service: IStrategyService = Depends(get_strategy_service),
    current_user: User = Depends(get_current_user)
) -> APIResponse[BacktestResult]:
    """获取回测结果"""
    result = await strategy_service.get_backtest_result(backtest_id)
    
    if result is None:
        raise HTTPException(status_code=404, detail="回测结果不存在")
    
    return APIResponse(
        success=True,
        code=200,
        message="获取成功",
        data=result,
        request_id=get_request_id()
    )

@router.post("/{strategy_id}/backtest/{backtest_id}/reproduce", 
             response_model=APIResponse[BacktestTaskResponse], status_code=202)
async def reproduce_backtest(
    strategy_id: str,
    backtest_id: str,
    strategy_service: IStrategyService = Depends(get_strategy_service),
    current_user: User = Depends(get_current_user)
) -> APIResponse[BacktestTaskResponse]:
    """复现回测 - 使用历史回测的完全相同版本重新执行"""
    # 获取原始回测的版本信息
    original_result = await strategy_service.get_backtest_result(backtest_id)
    if original_result is None:
        raise HTTPException(status_code=404, detail="原始回测不存在")
    
    # 使用相同版本重新执行
    new_backtest_id = await strategy_service.run_backtest(
        strategy_id=strategy_id,
        config={
            "start_date": original_result.start_date.isoformat(),
            "end_date": original_result.end_date.isoformat(),
            "initial_capital": original_result.initial_capital,
            "commission_rate": original_result.commission_rate,
            "slippage_rate": original_result.slippage_rate,
            "strategy_version": original_result.strategy_version,
            "data_version": original_result.data_version,
            "model_version": original_result.model_version,
            "is_reproduction": True,
            "original_backtest_id": backtest_id
        }
    )
    
    return APIResponse(
        success=True,
        code=202,
        message="复现任务已提交",
        data=BacktestTaskResponse(
            backtest_id=new_backtest_id,
            strategy_id=strategy_id,
            status="pending",
            created_at=datetime.utcnow(),
            strategy_version=original_result.strategy_version,
            data_version=original_result.data_version,
            model_version=original_result.model_version
        ),
        request_id=get_request_id()
    )
```

---

## **8. 应用层API设计**

### **8.1 交易服务REST API**

```yaml
paths:
  /trading/orders:
    get:
      tags: [Trading]
      summary: 获取订单列表
      parameters:
        - name: status
          in: query
          schema:
            $ref: '#/components/schemas/OrderStatus'
        - name: start_date
          in: query
          schema:
            type: string
            format: date
        - name: end_date
          in: query
          schema:
            type: string
            format: date
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/OrderListResponse'
    post:
      tags: [Trading]
      summary: 提交订单
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/SubmitOrderRequest'
      responses:
        '201':
          description: 订单已提交
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/OrderResponse'

  /trading/orders/{order_id}:
    get:
      tags: [Trading]
      summary: 获取订单详情
      parameters:
        - name: order_id
          in: path
          required: true
          schema:
            type: string
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/OrderResponse'
    delete:
      tags: [Trading]
      summary: 取消订单
      parameters:
        - name: order_id
          in: path
          required: true
          schema:
            type: string
      responses:
        '200':
          description: 取消成功

  /trading/positions:
    get:
      tags: [Trading]
      summary: 获取持仓列表
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/PositionListResponse'

  /trading/account:
    get:
      tags: [Trading]
      summary: 获取账户信息
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/AccountInfoResponse'

  /risk/check:
    post:
      tags: [Risk]
      summary: 风控检查
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/RiskCheckRequest'
      responses:
        '200':
          description: 检查完成
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/RiskCheckResponse'

  /risk/rules:
    get:
      tags: [Risk]
      summary: 获取风控规则列表
      responses:
        '200':
          description: 成功
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/RiskRuleListResponse'
    post:
      tags: [Risk]
      summary: 创建风控规则
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateRiskRuleRequest'
      responses:
        '201':
          description: 创建成功
```

### **8.2 交易相关数据模型**

```python
# ============================================
# 交易相关请求模型
# ============================================

class SubmitOrderRequest(BaseModel):
    """提交订单请求"""
    signal_id: str = Field(..., description="来源信号ID")
    symbol: str = Field(..., description="标的代码")
    order_type: OrderType = Field(..., description="订单类型")
    action: SignalAction = Field(..., description="买卖方向")
    quantity: float = Field(..., gt=0, description="委托数量")
    price: Optional[float] = Field(None, description="委托价格（限价单必填）")
    stop_price: Optional[float] = Field(None, description="触发价格（止损单必填）")
    
    # 风控参数
    stop_loss_price: Optional[float] = Field(None, description="止损价")
    take_profit_price: Optional[float] = Field(None, description="止盈价")
    
    # 有效期
    time_in_force: str = Field("GTC", description="有效期: GTC, IOC, FOK, DAY")
    expire_time: Optional[datetime] = Field(None, description="过期时间")

class RiskCheckRequest(BaseModel):
    """风控检查请求"""
    check_type: str = Field(..., description="检查类型: signal, order")
    signal: Optional[TradingSignal] = Field(None, description="待检查信号")
    order: Optional[Order] = Field(None, description="待检查订单")
    portfolio_state: Dict[str, Any] = Field(..., description="当前组合状态")

# ============================================
# 交易相关响应模型
# ============================================

class Position(BaseModel):
    """持仓信息"""
    symbol: str = Field(..., description="标的代码")
    quantity: float = Field(..., description="持仓数量")
    avg_cost: float = Field(..., description="持仓成本")
    current_price: float = Field(..., description="当前价格")
    market_value: float = Field(..., description="市值")
    unrealized_pnl: float = Field(..., description="未实现盈亏")
    unrealized_pnl_ratio: float = Field(..., description="未实现盈亏比例")
    position_ratio: float = Field(..., description="仓位占比")

class AccountInfo(BaseModel):
    """账户信息"""
    account_id: str = Field(..., description="账户ID")
    total_assets: float = Field(..., description="总资产")
    available_cash: float = Field(..., description="可用资金")
    frozen_cash: float = Field(..., description="冻结资金")
    market_value: float = Field(..., description="持仓市值")
    total_pnl: float = Field(..., description="总盈亏")
    today_pnl: float = Field(..., description="今日盈亏")
    position_ratio: float = Field(..., description="总仓位比例")

class RiskCheckResult(BaseModel):
    """风控检查结果"""
    passed: bool = Field(..., description="是否通过")
    rules_checked: List[str] = Field(..., description="检查的规则列表")
    violations: List[Dict[str, Any]] = Field(default=[], description="违规详情")
    warnings: List[str] = Field(default=[], description="警告信息")
    suggestions: List[str] = Field(default=[], description="建议")
```

---

## **9. 事件驱动架构**

### **9.1 事件定义**

```python
from enum import Enum
from pydantic import BaseModel
from typing import Any, Dict
from datetime import datetime

class EventType(str, Enum):
    """事件类型枚举"""
    # 数据事件
    DATA_UPDATED = "data.updated"
    DATA_VERSION_CREATED = "data.version.created"
    
    # 模型事件
    MODEL_TRAINED = "model.trained"
    MODEL_DEPLOYED = "model.deployed"
    MODEL_PREDICTION_COMPLETED = "model.prediction.completed"
    
    # 策略事件
    STRATEGY_CREATED = "strategy.created"
    STRATEGY_UPDATED = "strategy.updated"
    BACKTEST_STARTED = "backtest.started"
    BACKTEST_COMPLETED = "backtest.completed"
    BACKTEST_FAILED = "backtest.failed"
    
    # 交易事件
    SIGNAL_GENERATED = "signal.generated"
    ORDER_SUBMITTED = "order.submitted"
    ORDER_FILLED = "order.filled"
    ORDER_CANCELLED = "order.cancelled"
    ORDER_REJECTED = "order.rejected"
    
    # 风控事件
    RISK_CHECK_PASSED = "risk.check.passed"
    RISK_CHECK_FAILED = "risk.check.failed"
    RISK_ALERT = "risk.alert"
    CIRCUIT_BREAKER_TRIGGERED = "risk.circuit_breaker"
    
    # 系统事件
    SERVICE_STARTED = "system.service.started"
    SERVICE_STOPPED = "system.service.stopped"
    HEALTH_CHECK_FAILED = "system.health.failed"

class Event(BaseModel):
    """事件基类"""
    event_id: str = Field(..., description="事件唯一ID")
    event_type: EventType = Field(..., description="事件类型")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="事件时间")
    source: str = Field(..., description="事件来源服务")
    correlation_id: Optional[str] = Field(None, description="关联ID（用于追踪）")
    payload: Dict[str, Any] = Field(..., description="事件数据")
    metadata: Dict[str, Any] = Field(default={}, description="元数据")

# ============================================
# 具体事件定义
# ============================================

class DataUpdatedEvent(Event):
    """数据更新事件"""
    event_type: EventType = EventType.DATA_UPDATED
    
    class Payload(BaseModel):
        symbols: List[str]
        market: MarketType
        granularity: TimeGranularity
        data_version: str
        record_count: int

class ModelPredictionCompletedEvent(Event):
    """模型预测完成事件"""
    event_type: EventType = EventType.MODEL_PREDICTION_COMPLETED
    
    class Payload(BaseModel):
        prediction_id: str
        model_id: str
        model_version: str
        symbol: str
        prediction_type: PredictionType
        value: float
        confidence: float

class SignalGeneratedEvent(Event):
    """信号生成事件"""
    event_type: EventType = EventType.SIGNAL_GENERATED
    
    class Payload(BaseModel):
        signal_id: str
        strategy_id: str
        symbol: str
        action: SignalAction
        strength: float
        source_prediction_id: str

class RiskAlertEvent(Event):
    """风控告警事件"""
    event_type: EventType = EventType.RISK_ALERT
    
    class Payload(BaseModel):
        alert_level: str  # warning, critical
        rule_name: str
        message: str
        affected_strategies: List[str]
        current_value: float
        threshold: float
```

### **9.2 事件总线实现**

```python
from abc import ABC, abstractmethod
from typing import Callable, List, Dict
import asyncio
import json

class IEventBus(ABC):
    """事件总线抽象接口"""
    
    @abstractmethod
    async def publish(self, event: Event) -> None:
        """发布事件"""
        pass
    
    @abstractmethod
    async def subscribe(
        self, 
        event_types: List[EventType], 
        handler: Callable[[Event], None]
    ) -> str:
        """订阅事件，返回订阅ID"""
        pass
    
    @abstractmethod
    async def unsubscribe(self, subscription_id: str) -> None:
        """取消订阅"""
        pass

class RedisEventBus(IEventBus):
    """基于Redis Stream的事件总线实现"""
    
    def __init__(self, redis_client, stream_name: str = "quant_events"):
        self.redis = redis_client
        self.stream_name = stream_name
        self.subscriptions: Dict[str, Callable] = {}
        self.consumer_group = "quant_consumers"
    
    async def publish(self, event: Event) -> None:
        """发布事件到Redis Stream"""
        event_data = {
            "event_id": event.event_id,
            "event_type": event.event_type.value,
            "timestamp": event.timestamp.isoformat(),
            "source": event.source,
            "correlation_id": event.correlation_id or "",
            "payload": json.dumps(event.payload),
            "metadata": json.dumps(event.metadata)
        }
        
        await self.redis.xadd(self.stream_name, event_data)
        
        # 同时发布到Pub/Sub（用于实时通知）
        channel = f"event:{event.event_type.value}"
        await self.redis.publish(channel, event.json())
    
    async def subscribe(
        self, 
        event_types: List[EventType], 
        handler: Callable[[Event], None]
    ) -> str:
        """订阅事件"""
        subscription_id = str(uuid.uuid4())
        
        for event_type in event_types:
            channel = f"event:{event_type.value}"
            pubsub = self.redis.pubsub()
            await pubsub.subscribe(channel)
            
            # 启动监听协程
            asyncio.create_task(
                self._listen(pubsub, handler, subscription_id)
            )
        
        self.subscriptions[subscription_id] = handler
        return subscription_id
    
    async def _listen(self, pubsub, handler, subscription_id):
        """监听消息"""
        async for message in pubsub.listen():
            if message["type"] == "message":
                event_data = json.loads(message["data"])
                event = Event(**event_data)
                await handler(event)
```

### **9.3 事件处理流程示例**

```python
# ============================================
# 事件处理器示例
# ============================================

class SignalProcessor:
    """信号处理器 - 监听预测事件，生成交易信号"""
    
    def __init__(
        self,
        event_bus: IEventBus,
        strategy_service: IStrategyService,
        risk_service: IRiskService
    ):
        self.event_bus = event_bus
        self.strategy_service = strategy_service
        self.risk_service = risk_service
    
    async def start(self):
        """启动事件监听"""
        await self.event_bus.subscribe(
            event_types=[EventType.MODEL_PREDICTION_COMPLETED],
            handler=self.handle_prediction
        )
    
    async def handle_prediction(self, event: Event):
        """处理预测完成事件"""
        prediction_data = event.payload
        
        # 1. 获取关联的策略
        strategies = await self.strategy_service.get_strategies_by_model(
            model_id=prediction_data["model_id"]
        )
        
        for strategy in strategies:
            # 2. 生成交易信号
            signal = await self.strategy_service.generate_signal(
                strategy_id=strategy.strategy_id,
                prediction=ModelPrediction(**prediction_data)
            )
            
            if signal.action != SignalAction.HOLD:
                # 3. 风控检查
                portfolio_state = await self.get_portfolio_state(strategy.strategy_id)
                passed, violations = await self.risk_service.check_signal(
                    signal=signal,
                    portfolio_state=portfolio_state
                )
                
                # 4. 发布信号事件
                if passed:
                    await self.event_bus.publish(SignalGeneratedEvent(
                        event_id=str(uuid.uuid4()),
                        source="signal_processor",
                        correlation_id=event.correlation_id,
                        payload=signal.dict()
                    ))
                else:
                    await self.event_bus.publish(RiskAlertEvent(
                        event_id=str(uuid.uuid4()),
                        source="signal_processor",
                        correlation_id=event.correlation_id,
                        payload={
                            "alert_level": "warning",
                            "rule_name": "signal_risk_check",
                            "message": f"信号未通过风控检查: {violations}",
                            "affected_strategies": [strategy.strategy_id],
                            "current_value": signal.strength,
                            "threshold": strategy.risk_config.min_confidence
                        }
                    ))

class OrderExecutor:
    """订单执行器 - 监听信号事件，执行订单"""
    
    def __init__(
        self,
        event_bus: IEventBus,
        trading_service: ITradingService,
        risk_service: IRiskService
    ):
        self.event_bus = event_bus
        self.trading_service = trading_service
        self.risk_service = risk_service
    
    async def start(self):
        """启动事件监听"""
        await self.event_bus.subscribe(
            event_types=[EventType.SIGNAL_GENERATED],
            handler=self.handle_signal
        )
    
    async def handle_signal(self, event: Event):
        """处理信号事件"""
        signal = TradingSignal(**event.payload)
        
        # 1. 构建订单
        order = Order(
            order_id=str(uuid.uuid4()),
            signal_id=signal.signal_id,
            symbol=signal.symbol,
            order_type=OrderType.MARKET,
            action=signal.action,
            quantity=signal.suggested_quantity or self.calculate_quantity(signal),
            price=signal.suggested_price,
            status=OrderStatus.PENDING,
            created_time=datetime.utcnow(),
            updated_time=datetime.utcnow(),
            risk_check_passed=False
        )
        
        # 2. 订单级风控检查
        portfolio_state = await self.get_portfolio_state()
        passed, violations = await self.risk_service.check_order(
            order=order,
            portfolio_state=portfolio_state
        )
        
        order.risk_check_passed = passed
        order.risk_check_details = {"violations": violations}
        
        if passed:
            # 3. 提交订单
            submitted_order = await self.trading_service.submit_order(order)
            
            # 4. 发布订单提交事件
            await self.event_bus.publish(Event(
                event_id=str(uuid.uuid4()),
                event_type=EventType.ORDER_SUBMITTED,
                source="order_executor",
                correlation_id=event.correlation_id,
                payload=submitted_order.dict()
            ))
        else:
            # 发布订单拒绝事件
            await self.event_bus.publish(Event(
                event_id=str(uuid.uuid4()),
                event_type=EventType.ORDER_REJECTED,
                source="order_executor",
                correlation_id=event.correlation_id,
                payload={
                    "order": order.dict(),
                    "reason": violations
                }
            ))
```

---

## **10. 错误处理与响应规范**

### **10.1 错误码定义**

```python
class ErrorCode(str, Enum):
    """业务错误码定义"""
    
    # 通用错误 (1xxxx)
    UNKNOWN_ERROR = "10000"
    INVALID_PARAMETER = "10001"
    RESOURCE_NOT_FOUND = "10002"
    RESOURCE_ALREADY_EXISTS = "10003"
    OPERATION_NOT_ALLOWED = "10004"
    RATE_LIMIT_EXCEEDED = "10005"
    
    # 认证授权错误 (2xxxx)
    UNAUTHORIZED = "20001"
    TOKEN_EXPIRED = "20002"
    TOKEN_INVALID = "20003"
    PERMISSION_DENIED = "20004"
    
    # 数据服务错误 (3xxxx)
    DATA_NOT_FOUND = "30001"
    DATA_VERSION_NOT_FOUND = "30002"
    DATA_SOURCE_UNAVAILABLE = "30003"
    DATA_VALIDATION_FAILED = "30004"
    FEATURE_CALCULATION_FAILED = "30005"
    
    # 模型服务错误 (4xxxx)
    MODEL_NOT_FOUND = "40001"
    MODEL_VERSION_NOT_FOUND = "40002"
    MODEL_INFERENCE_FAILED = "40003"
    MODEL_DEPLOYMENT_FAILED = "40004"
    MODEL_INPUT_INVALID = "40005"
    
    # 策略服务错误 (5xxxx)
    STRATEGY_NOT_FOUND = "50001"
    STRATEGY_VALIDATION_FAILED = "50002"
    BACKTEST_FAILED = "50003"
    BACKTEST_TIMEOUT = "50004"
    SIGNAL_GENERATION_FAILED = "50005"
    VERSION_MISMATCH = "50006"
    
    # 交易服务错误 (6xxxx)
    ORDER_NOT_FOUND = "60001"
    ORDER_SUBMISSION_FAILED = "60002"
    ORDER_CANCELLATION_FAILED = "60003"
    INSUFFICIENT_FUNDS = "60004"
    POSITION_NOT_FOUND = "60005"
    BROKER_CONNECTION_FAILED = "60006"
    
    # 风控错误 (7xxxx)
    RISK_CHECK_FAILED = "70001"
    POSITION_LIMIT_EXCEEDED = "70002"
    DRAWDOWN_LIMIT_EXCEEDED = "70003"
    TRADE_FREQUENCY_EXCEEDED = "70004"
    CIRCUIT_BREAKER_ACTIVE = "70005"

# 错误码到HTTP状态码的映射
ERROR_CODE_TO_HTTP_STATUS = {
    ErrorCode.UNKNOWN_ERROR: 500,
    ErrorCode.INVALID_PARAMETER: 400,
    ErrorCode.RESOURCE_NOT_FOUND: 404,
    ErrorCode.RESOURCE_ALREADY_EXISTS: 409,
    ErrorCode.OPERATION_NOT_ALLOWED: 403,
    ErrorCode.RATE_LIMIT_EXCEEDED: 429,
    ErrorCode.UNAUTHORIZED: 401,
    ErrorCode.TOKEN_EXPIRED: 401,
    ErrorCode.TOKEN_INVALID: 401,
    ErrorCode.PERMISSION_DENIED: 403,
    ErrorCode.RISK_CHECK_FAILED: 422,
    # ... 其他映射
}
```

### **10.2 异常处理中间件**

```python
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import traceback
import logging

logger = logging.getLogger(__name__)

class BusinessException(Exception):
    """业务异常基类"""
    def __init__(
        self, 
        code: ErrorCode, 
        message: str, 
        details: List[ErrorDetail] = None
    ):
        self.code = code
        self.message = message
        self.details = details or []
        super().__init__(message)

class ExceptionHandlerMiddleware(BaseHTTPMiddleware):
    """全局异常处理中间件"""
    
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        
        try:
            response = await call_next(request)
            return response
            
        except BusinessException as e:
            # 业务异常
            http_status = ERROR_CODE_TO_HTTP_STATUS.get(e.code, 400)
            return JSONResponse(
                status_code=http_status,
                content=ErrorResponse(
                    success=False,
                    code=http_status,
                    message=e.message,
                    errors=e.details,
                    request_id=request_id
                ).dict()
            )
            
        except HTTPException as e:
            # FastAPI HTTP异常
            return JSONResponse(
                status_code=e.status_code,
                content=ErrorResponse(
                    success=False,
                    code=e.status_code,
                    message=e.detail,
                    request_id=request_id
                ).dict()
            )
            
        except Exception as e:
            # 未知异常
            logger.error(f"Unhandled exception: {e}\n{traceback.format_exc()}")
            return JSONResponse(
                status_code=500,
                content=ErrorResponse(
                    success=False,
                    code=500,
                    message="服务器内部错误",
                    errors=[ErrorDetail(
                        code=ErrorCode.UNKNOWN_ERROR,
                        message=str(e) if settings.DEBUG else "请联系管理员"
                    )],
                    request_id=request_id,
                    trace_id=traceback.format_exc() if settings.DEBUG else None
                ).dict()
            )
```

### **10.3 重试与熔断机制**

```python
from tenacity import retry, stop_after_attempt, wait_exponential
from circuitbreaker import circuit

class ServiceClient:
    """服务客户端基类 - 包含重试和熔断逻辑"""
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10)
    )
    @circuit(failure_threshold=5, recovery_timeout=30)
    async def call_with_retry(self, func, *args, **kwargs):
        """带重试和熔断的调用"""
        return await func(*args, **kwargs)
    
    async def call_model_service(self, model_id: str, features: Dict):
        """调用模型服务（带容错）"""
        try:
            return await self.call_with_retry(
                self.model_client.predict,
                model_id=model_id,
                features=features
            )
        except Exception as e:
            # 熔断器打开时的降级处理
            logger.warning(f"Model service unavailable, using fallback: {e}")
            return self.get_fallback_prediction(model_id, features)
    
    def get_fallback_prediction(self, model_id: str, features: Dict):
        """降级预测（返回保守值）"""
        return ModelPrediction(
            prediction_id=f"fallback_{uuid.uuid4()}",
            model_id=model_id,
            model_version="fallback",
            symbol=features.get("symbol", "unknown"),
            prediction_time=datetime.utcnow(),
            target_time=datetime.utcnow(),
            prediction_type=PredictionType.PROBABILITY,
            value=0.5,  # 中性值
            confidence=0.0,  # 零置信度
            input_data_version="unknown",
            feature_version="unknown"
        )
```

---

## **11. 安全与认证**

### **11.1 JWT认证流程**

```python
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta

# 配置
SECRET_KEY = "your-secret-key"  # 实际应从Vault获取
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class TokenPayload(BaseModel):
    """Token载荷"""
    sub: str  # 用户ID
    exp: datetime  # 过期时间
    iat: datetime  # 签发时间
    jti: str  # Token ID
    roles: List[str]  # 用户角色
    permissions: List[str]  # 权限列表

class AuthService:
    """认证服务"""
    
    def create_access_token(self, user: User) -> str:
        """创建访问令牌"""
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        payload = TokenPayload(
            sub=str(user.id),
            exp=expire,
            iat=datetime.utcnow(),
            jti=str(uuid.uuid4()),
            roles=user.roles,
            permissions=self.get_permissions(user.roles)
        )
        return jwt.encode(payload.dict(), SECRET_KEY, algorithm=ALGORITHM)
    
    def create_refresh_token(self, user: User) -> str:
        """创建刷新令牌"""
        expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        payload = {
            "sub": str(user.id),
            "exp": expire,
            "type": "refresh"
        }
        return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
    
    def verify_token(self, token: str) -> TokenPayload:
        """验证令牌"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return TokenPayload(**payload)
        except JWTError as e:
            raise BusinessException(
                code=ErrorCode.TOKEN_INVALID,
                message=f"Token验证失败: {str(e)}"
            )
    
    def get_permissions(self, roles: List[str]) -> List[str]:
        """根据角色获取权限"""
        permissions = set()
        for role in roles:
            permissions.update(ROLE_PERMISSIONS.get(role, []))
        return list(permissions)

# 角色权限映射
ROLE_PERMISSIONS = {
    "researcher": [
        "strategy:create", "strategy:read", "strategy:update", "strategy:delete",
        "backtest:create", "backtest:read",
        "model:read", "model:train",
        "data:read"
    ],
    "trader": [
        "strategy:read",
        "trading:read", "trading:execute",
        "order:create", "order:read", "order:cancel",
        "position:read"
    ],
    "risk_officer": [
        "risk:read", "risk:configure",
        "strategy:read",
        "trading:read",
        "audit:read"
    ],
    "auditor": [
        "audit:read", "audit:export",
        "strategy:read",
        "trading:read"
    ],
    "admin": [
        "*"  # 所有权限
    ]
}
```

### **11.2 权限检查装饰器**

```python
from functools import wraps
from fastapi import Depends, HTTPException

def require_permission(permission: str):
    """权限检查装饰器"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: User = Depends(get_current_user), **kwargs):
            if not has_permission(current_user, permission):
                raise HTTPException(
                    status_code=403,
                    detail=f"缺少权限: {permission}"
                )
            return await func(*args, current_user=current_user, **kwargs)
        return wrapper
    return decorator

def has_permission(user: User, permission: str) -> bool:
    """检查用户是否有指定权限"""
    if "*" in user.permissions:
        return True
    
    # 支持通配符匹配
    for p in user.permissions:
        if p == permission:
            return True
        if p.endswith(":*"):
            prefix = p[:-2]
            if permission.startswith(prefix):
                return True
    
    return False

# 使用示例
@router.post("/strategies", response_model=APIResponse[StrategyInfo])
@require_permission("strategy:create")
async def create_strategy(
    request: CreateStrategyRequest,
    current_user: User = Depends(get_current_user)
):
    """创建策略 - 需要strategy:create权限"""
    pass
```

### **11.3 API密钥管理**

```python
class APIKeyService:
    """API密钥服务"""
    
    def __init__(self, vault_client, redis_client):
        self.vault = vault_client
        self.redis = redis_client
    
    async def create_api_key(
        self, 
        user_id: str, 
        name: str, 
        permissions: List[str],
        expires_in_days: int = 365
    ) -> Dict[str, str]:
        """创建API密钥"""
        key_id = str(uuid.uuid4())
        secret = secrets.token_urlsafe(32)
        
        # 存储到Vault
        await self.vault.write(
            f"secret/api_keys/{key_id}",
            {
                "secret_hash": self.hash_secret(secret),
                "user_id": user_id,
                "name": name,
                "permissions": permissions,
                "created_at": datetime.utcnow().isoformat(),
                "expires_at": (datetime.utcnow() + timedelta(days=expires_in_days)).isoformat()
            }
        )
        
        return {
            "key_id": key_id,
            "secret": secret,  # 只返回一次，不存储明文
            "expires_at": (datetime.utcnow() + timedelta(days=expires_in_days)).isoformat()
        }
    
    async def verify_api_key(self, key_id: str, secret: str) -> Optional[Dict]:
        """验证API密钥"""
        # 先检查缓存
        cached = await self.redis.get(f"api_key:{key_id}")
        if cached:
            key_data = json.loads(cached)
        else:
            # 从Vault获取
            key_data = await self.vault.read(f"secret/api_keys/{key_id}")
            if key_data:
                # 缓存5分钟
                await self.redis.setex(
                    f"api_key:{key_id}",
                    300,
                    json.dumps(key_data)
                )
        
        if not key_data:
            return None
        
        # 验证密钥
        if not self.verify_secret(secret, key_data["secret_hash"]):
            return None
        
        # 检查过期
        if datetime.fromisoformat(key_data["expires_at"]) < datetime.utcnow():
            return None
        
        return key_data
```

---

## **12. 版本管理策略**

### **12.1 API版本管理**

```python
# ============================================
# API版本路由配置
# ============================================

from fastapi import FastAPI, APIRouter

app = FastAPI(
    title="AI量化投资平台 API",
    version="1.0.0"
)

# 版本化路由
v1_router = APIRouter(prefix="/api/v1")
v2_router = APIRouter(prefix="/api/v2")

# V1 API
v1_router.include_router(data_router_v1, prefix="/data", tags=["Data V1"])
v1_router.include_router(model_router_v1, prefix="/models", tags=["Model V1"])
v1_router.include_router(strategy_router_v1, prefix="/strategies", tags=["Strategy V1"])
v1_router.include_router(trading_router_v1, prefix="/trading", tags=["Trading V1"])

# V2 API（向后兼容，新增功能）
v2_router.include_router(data_router_v2, prefix="/data", tags=["Data V2"])
v2_router.include_router(model_router_v2, prefix="/models", tags=["Model V2"])

app.include_router(v1_router)
app.include_router(v2_router)

# 版本协商中间件
@app.middleware("http")
async def version_negotiation(request: Request, call_next):
    """API版本协商"""
    # 支持通过Header指定版本
    api_version = request.headers.get("X-API-Version", "v1")
    
    # 或通过Accept Header
    accept = request.headers.get("Accept", "")
    if "application/vnd.quant.v2+json" in accept:
        api_version = "v2"
    
    request.state.api_version = api_version
    response = await call_next(request)
    response.headers["X-API-Version"] = api_version
    return response
```

### **12.2 数据版本管理 (DVC集成)**

```python
class DataVersionService:
    """数据版本管理服务"""
    
    def __init__(self, dvc_repo_path: str, s3_remote: str):
        self.repo_path = dvc_repo_path
        self.s3_remote = s3_remote
    
    async def create_version(
        self, 
        data_path: str, 
        message: str,
        metadata: Dict[str, Any]
    ) -> str:
        """创建数据版本"""
        import subprocess
        
        # 添加到DVC跟踪
        subprocess.run(["dvc", "add", data_path], cwd=self.repo_path, check=True)
        
        # 推送到远程存储
        subprocess.run(["dvc", "push"], cwd=self.repo_path, check=True)
        
        # Git提交
        subprocess.run(["git", "add", f"{data_path}.dvc", ".gitignore"], 
                      cwd=self.repo_path, check=True)
        subprocess.run(["git", "commit", "-m", message], 
                      cwd=self.repo_path, check=True)
        
        # 创建标签
        version_tag = f"data-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
        subprocess.run(["git", "tag", version_tag], cwd=self.repo_path, check=True)
        
        # 存储元数据
        await self.save_version_metadata(version_tag, metadata)
        
        return version_tag
    
    async def checkout_version(self, version: str) -> str:
        """切换到指定数据版本"""
        import subprocess
        
        # Git checkout到指定版本
        subprocess.run(["git", "checkout", version], cwd=self.repo_path, check=True)
        
        # DVC checkout获取数据
        subprocess.run(["dvc", "checkout"], cwd=self.repo_path, check=True)
        
        return self.repo_path
    
    async def list_versions(self) -> List[Dict[str, Any]]:
        """列出所有数据版本"""
        import subprocess
        
        result = subprocess.run(
            ["git", "tag", "-l", "data-*", "--sort=-creatordate"],
            cwd=self.repo_path,
            capture_output=True,
            text=True
        )
        
        versions = []
        for tag in result.stdout.strip().split("\n"):
            if tag:
                metadata = await self.get_version_metadata(tag)
                versions.append({
                    "version": tag,
                    "created_at": metadata.get("created_at"),
                    "description": metadata.get("description"),
                    "record_count": metadata.get("record_count")
                })
        
        return versions
```

### **12.3 模型版本管理 (MLflow集成)**

```python
import mlflow
from mlflow.tracking import MlflowClient

class ModelVersionService:
    """模型版本管理服务"""
    
    def __init__(self, tracking_uri: str):
        mlflow.set_tracking_uri(tracking_uri)
        self.client = MlflowClient()
    
    async def register_model(
        self,
        run_id: str,
        model_name: str,
        description: str = None
    ) -> str:
        """注册模型版本"""
        # 从运行中注册模型
        model_uri = f"runs:/{run_id}/model"
        mv = mlflow.register_model(model_uri, model_name)
        
        # 更新描述
        if description:
            self.client.update_model_version(
                name=model_name,
                version=mv.version,
                description=description
            )
        
        return mv.version
    
    async def transition_stage(
        self,
        model_name: str,
        version: str,
        stage: str  # "Staging", "Production", "Archived"
    ):
        """转换模型阶段"""
        self.client.transition_model_version_stage(
            name=model_name,
            version=version,
            stage=stage
        )
    
    async def get_production_model(self, model_name: str) -> Dict[str, Any]:
        """获取生产环境模型"""
        versions = self.client.get_latest_versions(model_name, stages=["Production"])
        if not versions:
            raise BusinessException(
                code=ErrorCode.MODEL_NOT_FOUND,
                message=f"模型 {model_name} 没有生产版本"
            )
        
        mv = versions[0]
        return {
            "model_name": model_name,
            "version": mv.version,
            "stage": mv.current_stage,
            "run_id": mv.run_id,
            "source": mv.source,
            "created_at": mv.creation_timestamp
        }
    
    async def load_model(self, model_name: str, version: str = None):
        """加载模型"""
        if version:
            model_uri = f"models:/{model_name}/{version}"
        else:
            model_uri = f"models:/{model_name}/Production"
        
        return mlflow.pyfunc.load_model(model_uri)
```

### **12.4 策略版本管理 (Git集成)**

```python
import git
from pathlib import Path

class StrategyVersionService:
    """策略版本管理服务"""
    
    def __init__(self, strategies_repo_path: str):
        self.repo_path = Path(strategies_repo_path)
        self.repo = git.Repo(strategies_repo_path)
    
    async def save_strategy(
        self,
        strategy_id: str,
        code: str,
        config: Dict[str, Any],
        message: str
    ) -> str:
        """保存策略代码并提交"""
        strategy_dir = self.repo_path / "strategies" / strategy_id
        strategy_dir.mkdir(parents=True, exist_ok=True)
        
        # 保存代码
        code_file = strategy_dir / "strategy.py"
        code_file.write_text(code)
        
        # 保存配置
        config_file = strategy_dir / "config.yaml"
        with open(config_file, "w") as f:
            yaml.dump(config, f)
        
        # Git提交
        self.repo.index.add([str(code_file), str(config_file)])
        commit = self.repo.index.commit(message)
        
        return commit.hexsha
    
    async def get_strategy_at_version(
        self,
        strategy_id: str,
        version: str  # Git commit hash
    ) -> Dict[str, Any]:
        """获取指定版本的策略"""
        # 获取指定提交
        commit = self.repo.commit(version)
        
        # 读取文件内容
        strategy_path = f"strategies/{strategy_id}/strategy.py"
        config_path = f"strategies/{strategy_id}/config.yaml"
        
        try:
            code = (commit.tree / strategy_path).data_stream.read().decode()
            config_content = (commit.tree / config_path).data_stream.read().decode()
            config = yaml.safe_load(config_content)
        except KeyError:
            raise BusinessException(
                code=ErrorCode.STRATEGY_NOT_FOUND,
                message=f"策略 {strategy_id} 在版本 {version} 不存在"
            )
        
        return {
            "strategy_id": strategy_id,
            "version": version,
            "code": code,
            "config": config,
            "committed_at": commit.committed_datetime.isoformat()
        }
    
    async def list_versions(self, strategy_id: str) -> List[Dict[str, Any]]:
        """列出策略的所有版本"""
        strategy_path = f"strategies/{strategy_id}"
        
        versions = []
        for commit in self.repo.iter_commits(paths=strategy_path):
            versions.append({
                "version": commit.hexsha,
                "short_version": commit.hexsha[:8],
                "message": commit.message.strip(),
                "author": commit.author.name,
                "committed_at": commit.committed_datetime.isoformat()
            })
        
        return versions
```

---

## **附录A：完整API端点清单**

| 模块 | 方法 | 端点 | 描述 | 权限 |
|------|------|------|------|------|
| **数据服务** | | | | |
| | GET | /api/v1/data/symbols | 获取标的列表 | data:read |
| | GET | /api/v1/data/symbols/{symbol}/ohlcv | 获取K线数据 | data:read |
| | POST | /api/v1/data/features | 批量获取特征 | data:read |
| | GET | /api/v1/data/versions | 获取数据版本列表 | data:read |
| **模型服务** | | | | |
| | GET | /api/v1/models | 获取模型列表 | model:read |
| | GET | /api/v1/models/{model_id} | 获取模型详情 | model:read |
| | POST | /api/v1/models/{model_id}/predict | 模型预测 | model:read |
| | POST | /api/v1/models/{model_id}/batch-predict | 批量预测 | model:read |
| | POST | /api/v1/models/{model_id}/deploy | 部署模型 | model:deploy |
| **策略服务** | | | | |
| | GET | /api/v1/strategies | 获取策略列表 | strategy:read |
| | POST | /api/v1/strategies | 创建策略 | strategy:create |
| | GET | /api/v1/strategies/{strategy_id} | 获取策略详情 | strategy:read |
| | PUT | /api/v1/strategies/{strategy_id} | 更新策略 | strategy:update |
| | DELETE | /api/v1/strategies/{strategy_id} | 删除策略 | strategy:delete |
| | POST | /api/v1/strategies/{strategy_id}/backtest | 提交回测 | backtest:create |
| | GET | /api/v1/strategies/{strategy_id}/backtest/{backtest_id} | 获取回测结果 | backtest:read |
| | POST | /api/v1/strategies/{strategy_id}/backtest/{backtest_id}/reproduce | 复现回测 | backtest:create |
| | POST | /api/v1/strategies/{strategy_id}/signals | 生成信号 | strategy:read |
| **交易服务** | | | | |
| | GET | /api/v1/trading/orders | 获取订单列表 | order:read |
| | POST | /api/v1/trading/orders | 提交订单 | order:create |
| | GET | /api/v1/trading/orders/{order_id} | 获取订单详情 | order:read |
| | DELETE | /api/v1/trading/orders/{order_id} | 取消订单 | order:cancel |
| | GET | /api/v1/trading/positions | 获取持仓 | position:read |
| | GET | /api/v1/trading/account | 获取账户信息 | trading:read |
| **风控服务** | | | | |
| | POST | /api/v1/risk/check | 风控检查 | risk:read |
| | GET | /api/v1/risk/rules | 获取风控规则 | risk:read |
| | POST | /api/v1/risk/rules | 创建风控规则 | risk:configure |
| **系统服务** | | | | |
| | GET | /api/v1/system/health | 健康检查 | - |
| | GET | /api/v1/system/metrics | 获取指标 | admin |
| | POST | /api/v1/auth/login | 用户登录 | - |
| | POST | /api/v1/auth/refresh | 刷新Token | - |
| | GET | /api/v1/audit/logs | 获取审计日志 | audit:read |

---

## **附录B：数据流转图**

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              完整数据流转示意图                               │
└─────────────────────────────────────────────────────────────────────────────┘

1. 数据采集与处理流程
   ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
   │ 数据源   │───▶│ 数据管道 │───▶│ 特征工程 │───▶│ DVC存储  │
   │(OpenBB)  │    │(Airflow) │    │ (Qlib)   │    │ (版本化) │
   └──────────┘    └──────────┘    └──────────┘    └──────────┘
                         │                              │
                         ▼                              ▼
                   [数据更新事件]                  [数据版本号]

2. 模型训练与部署流程
   ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
   │ 特征数据 │───▶│ 模型训练 │───▶│ MLflow   │───▶│ Triton   │
   │          │    │ (Kronos) │    │ (版本化) │    │ (服务化) │
   └──────────┘    └──────────┘    └──────────┘    └──────────┘
                         │                              │
                         ▼                              ▼
                   [训练完成事件]                 [模型API端点]

3. 策略回测流程
   ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
   │ 策略代码 │───▶│ 回测引擎 │───▶│ 回测结果 │───▶│ 结果存储 │
   │ (Git)    │    │(Backtrader)│   │ (指标)   │    │(PostgreSQL)│
   └──────────┘    └──────────┘    └──────────┘    └──────────┘
        │               │                              │
        ▼               ▼                              ▼
   [策略版本]     [数据版本+模型版本]            [回测ID+版本快照]

4. 实时交易流程
   ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
   │ 实时行情 │───▶│ 模型预测 │───▶│ 信号生成 │───▶│ 风控检查 │
   │ (Kafka)  │    │ (Triton) │    │ (策略)   │    │ (规则)   │
   └──────────┘    └──────────┘    └──────────┘    └──────────┘
                                                        │
                                                        ▼
   ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
   │ 订单执行 │◀───│ 订单生成 │◀───│ 风控通过 │◀───│          │
   │ (券商)   │    │          │    │          │    │          │
   └──────────┘    └──────────┘    └──────────┘    └──────────┘
        │
        ▼
   [订单状态事件] ───▶ [审计日志]
```

---

## **附录C：部署架构图**

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Kubernetes 集群                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         Ingress Controller                           │   │
│  │                    (Nginx / Traefik / Kong)                         │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│           ┌────────────────────────┼────────────────────────┐              │
│           ▼                        ▼                        ▼              │
│  ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐        │
│  │   API Gateway   │    │   WebSocket     │    │   Streamlit     │        │
│  │   (FastAPI)     │    │   Server        │    │   UI            │        │
│  │   Replicas: 3   │    │   Replicas: 2   │    │   Replicas: 2   │        │
│  └─────────────────┘    └─────────────────┘    └─────────────────┘        │
│           │                        │                        │              │
│           └────────────────────────┼────────────────────────┘              │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        Service Mesh (Istio)                          │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│     ┌──────────────┬───────────────┼───────────────┬──────────────┐        │
│     ▼              ▼               ▼               ▼              ▼        │
│  ┌──────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────┐    │
│  │ Data │    │  Model   │    │ Strategy │    │ Trading  │    │ Risk │    │
│  │ Svc  │    │  Svc     │    │   Svc    │    │   Svc    │    │ Svc  │    │
│  │ (3)  │    │  (2)     │    │   (2)    │    │   (2)    │    │ (2)  │    │
│  └──────┘    └──────────┘    └──────────┘    └──────────┘    └──────┘    │
│                    │                                                        │
│                    ▼                                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    Triton Inference Server                           │   │
│  │                    (GPU Node Pool)                                   │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                              数据层                                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐     │
│  │PostgreSQL│  │  Redis   │  │  Kafka   │  │   S3     │  │  Vault   │     │
│  │ (HA)     │  │ Cluster  │  │ Cluster  │  │ (MinIO)  │  │          │     │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘  └──────────┘     │
│                                                                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                              监控层                                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐                    │
│  │Prometheus│  │  Loki    │  │ Grafana  │  │Alertmgr  │                    │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘                    │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## **文档版本历史**

| 版本 | 日期 | 更新内容 | 作者 |
|------|------|----------|------|
| 1.0 | 2023-10-27 | 初始版本，完整API与接口设计 | 技术架构组 |

---

**文档状态：** ✅ **技术评审通过**

本技术方案文档定义了完整的API契约、数据接口规范和模块间通信设计，确保系统各模块之间的松耦合和高内聚。开发团队应严格遵循本文档进行实现，任何接口变更需经过技术评审并更新本文档。
