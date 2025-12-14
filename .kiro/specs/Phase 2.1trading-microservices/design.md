# Design Document: Trading Microservices

## Overview

本设计文档描述了AI量化投资决策平台Phase 2的核心组件——交易环境微服务系统的技术架构和实现方案。该系统包含三个核心微服务：

1. **Signal Service (信号服务)**: 接收实时行情，调用模型服务生成交易信号
2. **Risk Control Service (风控服务)**: 对交易指令进行风险检查和拦截
3. **Order Service (订单服务)**: 负责订单路由、执行和状态管理

系统采用Active-Standby高可用架构，核心服务无状态化设计，状态信息存入Redis集群，实现RTO < 3分钟的快速故障切换。

### 技术栈

| 组件 | 技术选型 | 用途 |
|------|----------|------|
| 服务框架 | FastAPI + gRPC | REST API + 内部RPC |
| 消息队列 | Kafka | 实时行情订阅 |
| 消息总线 | Redis Stream | 服务间异步通信 |
| 状态存储 | Redis Cluster | 风控状态、信号缓存 |
| 持久化 | PostgreSQL | 订单记录、审计日志 |
| 序列化 | Protobuf + Pydantic | 内部通信 + API |
| 监控 | Prometheus + Grafana | 指标采集与可视化 |

## Architecture

### 系统架构图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         交易环境 / Trading Environment                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐                   │
│  │   Kafka     │     │   Redis     │     │ PostgreSQL  │                   │
│  │  (行情流)   │     │  Cluster    │     │  (持久化)   │                   │
│  └──────┬──────┘     └──────┬──────┘     └──────┬──────┘                   │
│         │                   │                   │                           │
│         ▼                   ▼                   ▼                           │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      Service Mesh / Load Balancer                    │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│         │                   │                   │                           │
│         ▼                   ▼                   ▼                           │
│  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐                   │
│  │Signal Service│────▶│Risk Control │────▶│Order Service│                   │
│  │  (Active)   │     │  Service    │     │  (Active)   │                   │
│  ├─────────────┤     ├─────────────┤     ├─────────────┤                   │
│  │Signal Service│     │Risk Control │     │Order Service│                   │
│  │  (Standby)  │     │  (Standby)  │     │  (Standby)  │                   │
│  └─────────────┘     └─────────────┘     └─────────────┘                   │
│         │                   │                   │                           │
│         └───────────────────┼───────────────────┘                           │
│                             ▼                                               │
│                    ┌─────────────┐                                          │
│                    │   Broker    │                                          │
│                    │  Adapter    │                                          │
│                    └─────────────┘                                          │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 数据流设计

```
实时行情(Kafka) ──▶ Signal Service ──▶ Redis Stream(signals)
                         │
                         ▼
                   Model Service (gRPC)
                         │
                         ▼
                   Trading Signal
                         │
                         ▼
               Risk Control Service ──▶ Redis Stream(risk_events)
                         │
                    ┌────┴────┐
                    │         │
                 通过       拒绝
                    │         │
                    ▼         ▼
              Order Service  告警通道
                    │
                    ▼
              Broker Adapter ──▶ Redis Stream(orders)
                    │
                    ▼
                券商API
```

## Components and Interfaces

### Signal Service (信号服务)

#### 职责
- 订阅Kafka实时行情数据
- 调用模型服务获取预测结果
- 将预测结果转换为标准化交易信号
- 实现熔断机制（低置信度时生成保护性信号）
- 发布信号到Redis Stream

#### 接口定义

```python
# gRPC Service Definition
service SignalService {
    rpc GenerateSignal(MarketDataRequest) returns (TradingSignal);
    rpc GetSignalStatus(SignalStatusRequest) returns (SignalStatus);
    rpc SetConfidenceThreshold(ThresholdRequest) returns (ThresholdResponse);
}

# REST API Endpoints
POST /api/v1/signals/generate          # 手动触发信号生成
GET  /api/v1/signals/{signal_id}       # 查询信号详情
GET  /api/v1/signals/latest            # 获取最新信号列表
PUT  /api/v1/signals/config/threshold  # 更新置信度阈值
```

#### 核心类

```python
class SignalService:
    """信号服务核心类 / Signal Service Core Class"""
    
    async def process_market_data(self, market_data: MarketData) -> TradingSignal:
        """处理行情数据生成信号 / Process market data to generate signal"""
        pass
    
    async def call_model_service(self, features: FeatureVector) -> ModelPrediction:
        """调用模型服务 / Call model service"""
        pass
    
    async def apply_circuit_breaker(self, prediction: ModelPrediction) -> TradingSignal:
        """应用熔断机制 / Apply circuit breaker"""
        pass
    
    async def publish_signal(self, signal: TradingSignal) -> None:
        """发布信号到Redis Stream / Publish signal to Redis Stream"""
        pass
```

### Risk Control Service (风控服务)

#### 职责
- 接收交易指令进行风控检查
- 按优先级执行风控规则
- 维护实时风控状态（仓位、盈亏、交易频率）
- 实现熔断机制（止损线触发）
- 支持风控规则热加载

#### 接口定义

```python
# gRPC Service Definition
service RiskControlService {
    rpc CheckOrder(OrderCheckRequest) returns (RiskCheckResult);
    rpc GetRiskStatus(AccountRequest) returns (RiskStatus);
    rpc UpdateRiskRule(RiskRuleRequest) returns (RiskRuleResponse);
    rpc TriggerCircuitBreaker(CircuitBreakerRequest) returns (CircuitBreakerResponse);
}

# REST API Endpoints
POST /api/v1/risk/check                # 风控检查
GET  /api/v1/risk/status/{account_id}  # 获取账户风控状态
GET  /api/v1/risk/rules                # 获取风控规则列表
PUT  /api/v1/risk/rules/{rule_id}      # 更新风控规则
POST /api/v1/risk/rules                # 创建风控规则
DELETE /api/v1/risk/rules/{rule_id}    # 删除风控规则
```

#### 风控规则类型

| 规则类型 | 参数 | 说明 |
|----------|------|------|
| `single_loss_limit` | `max_loss_pct: float` | 单笔最大亏损比例 |
| `position_limit` | `max_position_pct: float` | 总仓位限制 |
| `symbol_position_limit` | `max_symbol_pct: float` | 单标的持仓比例 |
| `daily_trade_limit` | `max_trades: int` | 日交易频率限制 |
| `max_drawdown` | `max_drawdown_pct: float` | 最大回撤限制 |

### Order Service (订单服务)

#### 职责
- 接收经风控通过的交易指令
- 转换为券商API格式
- 管理订单生命周期
- 实现重试机制
- 发布订单事件

#### 接口定义

```python
# gRPC Service Definition
service OrderService {
    rpc SubmitOrder(OrderRequest) returns (OrderResponse);
    rpc CancelOrder(CancelRequest) returns (CancelResponse);
    rpc GetOrderStatus(OrderStatusRequest) returns (OrderStatus);
    rpc GetOrders(OrderQueryRequest) returns (OrderList);
}

# REST API Endpoints
POST   /api/v1/orders                  # 提交订单
DELETE /api/v1/orders/{order_id}       # 取消订单
GET    /api/v1/orders/{order_id}       # 查询订单状态
GET    /api/v1/orders                  # 查询订单列表
GET    /api/v1/orders/{order_id}/executions  # 查询成交明细
```

#### 订单状态机

```
                    ┌─────────┐
                    │ pending │
                    └────┬────┘
                         │ submit
                         ▼
                    ┌─────────┐
         ┌─────────│submitted│─────────┐
         │         └────┬────┘         │
         │ reject       │ fill         │ cancel
         ▼              ▼              ▼
    ┌─────────┐   ┌─────────┐   ┌─────────┐
    │rejected │   │ filled  │   │cancelled│
    └─────────┘   └─────────┘   └─────────┘
```

## Data Models

### Trading Signal (交易信号)

```python
class TradingSignal(BaseModel):
    """交易信号数据模型 / Trading Signal Data Model"""
    signal_id: str = Field(..., description="信号唯一ID")
    strategy_id: str = Field(..., description="策略ID")
    strategy_version: str = Field(..., description="策略版本")
    symbol: str = Field(..., description="标的代码")
    signal_time: datetime = Field(..., description="信号生成时间")
    action: SignalAction = Field(..., description="信号动作: buy/sell/hold")
    strength: float = Field(..., ge=0, le=1, description="信号强度")
    confidence: float = Field(..., ge=0, le=1, description="置信度")
    
    # 来源追踪
    model_id: str = Field(..., description="模型ID")
    model_version: str = Field(..., description="模型版本")
    input_data_hash: str = Field(..., description="输入数据摘要")
    
    # 建议参数
    suggested_price: Optional[float] = Field(None, description="建议价格")
    suggested_quantity: Optional[float] = Field(None, description="建议数量")
    stop_loss_price: Optional[float] = Field(None, description="止损价")
    take_profit_price: Optional[float] = Field(None, description="止盈价")
```

### Risk Check Result (风控检查结果)

```python
class RiskCheckResult(BaseModel):
    """风控检查结果 / Risk Check Result"""
    check_id: str = Field(..., description="检查ID")
    signal_id: str = Field(..., description="关联信号ID")
    passed: bool = Field(..., description="是否通过")
    checked_rules: List[RuleCheckDetail] = Field(..., description="检查的规则列表")
    failed_rules: List[str] = Field(default=[], description="失败的规则ID列表")
    rejection_reason: Optional[str] = Field(None, description="拒绝原因")
    check_duration_ms: float = Field(..., description="检查耗时(毫秒)")
    timestamp: datetime = Field(..., description="检查时间")

class RuleCheckDetail(BaseModel):
    """规则检查详情 / Rule Check Detail"""
    rule_id: str
    rule_type: str
    passed: bool
    current_value: float
    threshold_value: float
    message: str
```

### Order (订单)

```python
class Order(BaseModel):
    """订单数据模型 / Order Data Model"""
    order_id: str = Field(..., description="订单唯一ID")
    signal_id: str = Field(..., description="来源信号ID")
    account_id: str = Field(..., description="账户ID")
    symbol: str = Field(..., description="标的代码")
    side: OrderSide = Field(..., description="买卖方向")
    order_type: OrderType = Field(..., description="订单类型")
    quantity: float = Field(..., gt=0, description="委托数量")
    price: Optional[float] = Field(None, description="委托价格")
    
    # 状态
    status: OrderStatus = Field(..., description="订单状态")
    filled_quantity: float = Field(default=0, description="已成交数量")
    filled_price: Optional[float] = Field(None, description="成交均价")
    
    # 执行信息
    slippage: float = Field(default=0, description="滑点")
    commission: float = Field(default=0, description="手续费")
    execution_time: Optional[datetime] = Field(None, description="执行时间")
    
    # 时间戳
    created_at: datetime = Field(..., description="创建时间")
    updated_at: datetime = Field(..., description="更新时间")
```

### Shadow Order (影子订单)

```python
class ShadowOrder(BaseModel):
    """影子订单数据模型 / Shadow Order Data Model"""
    shadow_order_id: str = Field(..., description="影子订单ID")
    signal_id: str = Field(..., description="来源信号ID")
    symbol: str = Field(..., description="标的代码")
    side: OrderSide = Field(..., description="买卖方向")
    quantity: float = Field(..., description="数量")
    
    # 价格信息
    signal_price: float = Field(..., description="信号时价格")
    market_price_at_signal: float = Field(..., description="信号时市场价")
    current_market_price: Optional[float] = Field(None, description="当前市场价")
    
    # 模拟盈亏
    simulated_pnl: float = Field(default=0, description="模拟盈亏")
    simulated_pnl_pct: float = Field(default=0, description="模拟盈亏百分比")
    
    # 时间戳
    created_at: datetime = Field(..., description="创建时间")
```

### Risk Rule (风控规则)

```python
class RiskRule(BaseModel):
    """风控规则数据模型 / Risk Rule Data Model"""
    rule_id: str = Field(..., description="规则ID")
    rule_type: RiskRuleType = Field(..., description="规则类型")
    name: str = Field(..., description="规则名称")
    description: str = Field(..., description="规则描述")
    priority: int = Field(..., ge=1, description="优先级(数字越小优先级越高)")
    enabled: bool = Field(default=True, description="是否启用")
    parameters: Dict[str, Any] = Field(..., description="规则参数")
    
    # 审计信息
    created_by: str = Field(..., description="创建人")
    created_at: datetime = Field(..., description="创建时间")
    updated_by: Optional[str] = Field(None, description="更新人")
    updated_at: Optional[datetime] = Field(None, description="更新时间")
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, the following correctness properties have been identified:

### Property 1: Signal Generation Latency
*For any* valid market data input, the signal service SHALL complete signal generation within 100ms from receiving the data.
**Validates: Requirements 1.1**

### Property 2: Signal Data Structure Conformance
*For any* model prediction, the signal service SHALL produce a TradingSignal that conforms to the standard schema with all required fields populated.
**Validates: Requirements 1.2**

### Property 3: Low Confidence Circuit Breaker
*For any* model prediction with confidence below the configured threshold, the signal service SHALL generate a signal with action type "hold" or "reduce_position".
**Validates: Requirements 1.3**

### Property 4: Signal Publication Completeness
*For any* generated trading signal, the signal SHALL appear in the Redis Stream within 50ms of generation.
**Validates: Requirements 1.4, 3.5**

### Property 5: Risk Rule Execution Order
*For any* set of configured risk rules, the risk control service SHALL execute rules in ascending priority order (lower number = higher priority).
**Validates: Requirements 2.1**

### Property 6: Risk Rejection Response Completeness
*For any* order that violates a risk rule, the rejection response SHALL contain the violated rule ID and a human-readable reason.
**Validates: Requirements 2.2**

### Property 7: Risk Alert Generation
*For any* rejected order, the risk control service SHALL publish an alert event to the alert channel within 100ms.
**Validates: Requirements 2.3**

### Property 8: Circuit Breaker Activation
*For any* account where cumulative loss reaches the stop-loss threshold, ALL subsequent new position orders SHALL be rejected until manual reset.
**Validates: Requirements 2.5**

### Property 9: Order Transformation Correctness
*For any* valid trading signal that passes risk check, the order service SHALL produce a broker-compatible order with equivalent symbol, side, and quantity.
**Validates: Requirements 3.1**

### Property 10: Order State Persistence
*For any* order state change, the new state SHALL be persisted to the database before the state change event is published.
**Validates: Requirements 3.2, 4.1**

### Property 11: Order Retry Behavior
*For any* failed order submission, the order service SHALL retry with exponential backoff (base 2 seconds) up to 3 times before marking as failed.
**Validates: Requirements 3.4**

### Property 12: Failover Order Consistency
*For any* failover event, the count of orders in pending/submitted state before failover SHALL equal the count after failover (no duplicates, no losses).
**Validates: Requirements 4.4**

### Property 13: Shadow Mode Order Isolation
*For any* strategy in shadow mode, the system SHALL NOT submit any actual orders to the broker adapter.
**Validates: Requirements 5.1**

### Property 14: Shadow Order P&L Calculation
*For any* shadow order, the simulated P&L SHALL equal (current_market_price - signal_price) * quantity * direction_multiplier.
**Validates: Requirements 5.2, 5.3**

### Property 15: Risk Rule Hot Reload
*For any* risk rule update via API, the new rule SHALL take effect for subsequent risk checks without service restart.
**Validates: Requirements 6.1**

### Property 16: Rule Validation
*For any* custom risk rule with invalid expression syntax, the save operation SHALL be rejected with a validation error.
**Validates: Requirements 6.4**

### Property 17: Trace ID Propagation
*For any* request processed by the trading microservices, the response and all related log entries SHALL contain the same trace_id.
**Validates: Requirements 7.4**

### Property 18: Audit Record Completeness
*For any* signal generation, risk check, or order state change, the audit log SHALL contain: entity_id, related_ids, timestamp, actor, action, and result.
**Validates: Requirements 1.5, 2.6, 8.1, 8.2, 8.3**

### Property 19: Audit Chain Query
*For any* trade ID, the audit system SHALL return the complete chain: signal → risk_check → order with all related records.
**Validates: Requirements 8.4**

## Error Handling

### 错误分类

| 错误类型 | HTTP状态码 | 处理策略 |
|----------|------------|----------|
| 参数验证错误 | 400 | 返回详细字段错误信息 |
| 认证失败 | 401 | 返回认证错误，要求重新登录 |
| 权限不足 | 403 | 返回权限错误，记录审计日志 |
| 资源不存在 | 404 | 返回资源不存在错误 |
| 风控拦截 | 422 | 返回风控拦截详情 |
| 服务超时 | 504 | 触发重试或降级 |
| 内部错误 | 500 | 记录错误日志，返回通用错误 |

### 熔断与降级策略

```python
class CircuitBreakerConfig:
    """熔断器配置 / Circuit Breaker Config"""
    failure_threshold: int = 5      # 失败阈值
    recovery_timeout: int = 30      # 恢复超时(秒)
    half_open_requests: int = 3     # 半开状态允许请求数

class DegradationStrategy:
    """降级策略 / Degradation Strategy"""
    
    # 模型服务不可用时
    model_service_unavailable: str = "use_cached_prediction"
    
    # 风控服务超时时
    risk_service_timeout: str = "reject_all_orders"
    
    # 券商接口断连时
    broker_disconnected: str = "queue_orders_for_retry"
```

### 重试策略

```python
class RetryConfig:
    """重试配置 / Retry Config"""
    max_retries: int = 3
    base_delay_seconds: float = 2.0
    max_delay_seconds: float = 30.0
    exponential_base: float = 2.0
    
    def get_delay(self, attempt: int) -> float:
        """计算重试延迟 / Calculate retry delay"""
        delay = self.base_delay_seconds * (self.exponential_base ** attempt)
        return min(delay, self.max_delay_seconds)
```

## Testing Strategy

### 测试框架选型

| 测试类型 | 框架 | 用途 |
|----------|------|------|
| 单元测试 | pytest + pytest-asyncio | 核心逻辑测试 |
| 属性测试 | hypothesis | 正确性属性验证 |
| 集成测试 | pytest + testcontainers | 服务间集成测试 |
| 性能测试 | locust | 延迟和吞吐量测试 |

### 单元测试策略

- 每个服务的核心业务逻辑需要单元测试覆盖
- 使用mock隔离外部依赖（Redis、PostgreSQL、Kafka）
- 测试覆盖率目标：核心模块 > 70%

### 属性测试策略

属性测试使用 `hypothesis` 库实现，每个属性测试运行至少100次迭代。

测试标注格式：
```python
# **Feature: trading-microservices, Property {number}: {property_text}**
```

#### 属性测试示例

```python
from hypothesis import given, strategies as st, settings

@settings(max_examples=100)
@given(
    confidence=st.floats(min_value=0.0, max_value=1.0),
    threshold=st.floats(min_value=0.0, max_value=1.0)
)
def test_low_confidence_circuit_breaker(confidence: float, threshold: float):
    """
    **Feature: trading-microservices, Property 3: Low Confidence Circuit Breaker**
    **Validates: Requirements 1.3**
    
    For any model prediction with confidence below threshold,
    signal action should be 'hold' or 'reduce_position'
    """
    prediction = ModelPrediction(confidence=confidence, ...)
    signal = signal_service.apply_circuit_breaker(prediction, threshold)
    
    if confidence < threshold:
        assert signal.action in [SignalAction.HOLD, SignalAction.REDUCE_POSITION]
```

### 集成测试策略

- 使用 testcontainers 启动 Redis、PostgreSQL、Kafka 容器
- 测试完整的信号 → 风控 → 订单流程
- 验证消息在 Redis Stream 中的正确传递

### 性能测试策略

| 场景 | 目标 | 测试方法 |
|------|------|----------|
| 信号生成延迟 | P99 < 100ms | 发送1000个行情数据，测量响应时间 |
| 风控检查延迟 | P99 < 20ms | 发送1000个订单，测量检查时间 |
| 订单提交延迟 | P99 < 30ms | 发送1000个订单，测量提交时间 |
| 端到端延迟 | P99 < 100ms | 从行情到订单提交的完整链路 |
