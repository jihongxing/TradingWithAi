# Design Document: Simulation and Shadow Trading Engine

## Overview

本设计文档描述了AI量化投资决策平台Phase 2的模拟与影子交易引擎。该系统提供两种交易验证模式：

1. **Simulation Engine (模拟交易引擎)**: 基于历史数据回放或实时数据流的完整交易模拟
2. **Shadow Engine (影子交易引擎)**: 与实盘并行运行，产生拟订单但不实际执行
3. **Recording Service (数据录制服务)**: 记录实时行情和信号用于事后分析

模拟交易是策略发布到实盘的**必经关卡**，确保策略在上线前经过充分验证。

### 技术栈

| 组件 | 技术选型 | 用途 |
|------|----------|------|
| 模拟引擎 | Python + asyncio | 异步事件驱动模拟 |
| 数据回放 | DuckDB + Parquet | 历史数据查询和回放 |
| 实时数据 | Kafka | 实时行情订阅 |
| 状态存储 | Redis | 会话状态、实时P&L |
| 持久化 | PostgreSQL | 订单记录、审计日志 |
| 数据录制 | Parquet + S3 | 行情和信号录制 |
| 监控 | Prometheus + Grafana | 指标采集与可视化 |

## Architecture

### 系统架构图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    模拟与影子交易引擎 / Simulation & Shadow Trading           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌───────────────────────────────┐  ┌───────────────────────────────┐      │
│  │     Simulation Engine         │  │      Shadow Engine            │      │
│  │     (模拟交易引擎)             │  │      (影子交易引擎)            │      │
│  │  ┌─────────────────────────┐  │  │  ┌─────────────────────────┐  │      │
│  │  │ Market Replay Service   │  │  │  │ Real-time Data Consumer │  │      │
│  │  │ (行情回放服务)           │  │  │  │ (实时数据消费)           │  │      │
│  │  └───────────┬─────────────┘  │  │  └───────────┬─────────────┘  │      │
│  │              ▼                │  │              ▼                │      │
│  │  ┌─────────────────────────┐  │  │  ┌─────────────────────────┐  │      │
│  │  │ Virtual Account Manager │  │  │  │ Shadow Order Generator  │  │      │
│  │  │ (虚拟账户管理)           │  │  │  │ (影子订单生成)           │  │      │
│  │  └───────────┬─────────────┘  │  │  └───────────┬─────────────┘  │      │
│  │              ▼                │  │              ▼                │      │
│  │  ┌─────────────────────────┐  │  │  ┌─────────────────────────┐  │      │
│  │  │ Simulated Order Executor│  │  │  │ Shadow P&L Calculator   │  │      │
│  │  │ (模拟订单执行)           │  │  │  │ (影子盈亏计算)           │  │      │
│  │  └─────────────────────────┘  │  │  └─────────────────────────┘  │      │
│  └───────────────────────────────┘  └───────────────────────────────┘      │
│                    │                              │                         │
│                    └──────────────┬───────────────┘                         │
│                                   ▼                                         │
│                    ┌─────────────────────────────┐                          │
│                    │    Risk Control Service     │                          │
│                    │    (风控服务 - 共用)         │                          │
│                    └─────────────────────────────┘                          │
│                                   │                                         │
│                    ┌──────────────┼──────────────┐                          │
│                    ▼              ▼              ▼                          │
│  ┌─────────────────────┐ ┌─────────────┐ ┌─────────────────────┐           │
│  │  Recording Service  │ │   Redis     │ │    PostgreSQL       │           │
│  │  (数据录制服务)      │ │  (状态)     │ │    (持久化)         │           │
│  └─────────────────────┘ └─────────────┘ └─────────────────────┘           │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 数据流设计

#### 模拟交易数据流
```
历史数据(Parquet) ──▶ Market Replay ──▶ Signal Service ──▶ Risk Check
                           │                                    │
                           ▼                                    ▼
                    Virtual Account ◀── Simulated Executor ◀── Order
                           │
                           ▼
                    Performance Report
```

#### 影子交易数据流
```
实时行情(Kafka) ──▶ Shadow Engine ──▶ Signal Service ──▶ Risk Check
                         │                                   │
                         ▼                                   ▼
                  Shadow Order ◀─────────────────────── Risk Result
                         │
                         ▼
                  P&L Calculator ──▶ Monitoring Dashboard
```

## Components and Interfaces

### Simulation Engine (模拟交易引擎)

#### 职责
- 管理模拟交易会话生命周期
- 执行历史数据回放
- 管理虚拟账户状态
- 模拟订单成交
- 生成模拟交易报告

#### 接口定义

```python
# REST API Endpoints
POST /api/v1/simulation/sessions              # 创建模拟会话
GET  /api/v1/simulation/sessions/{session_id} # 获取会话状态
POST /api/v1/simulation/sessions/{session_id}/start   # 启动模拟
POST /api/v1/simulation/sessions/{session_id}/stop    # 停止模拟
GET  /api/v1/simulation/sessions/{session_id}/orders  # 获取订单列表
GET  /api/v1/simulation/sessions/{session_id}/report  # 获取报告
DELETE /api/v1/simulation/sessions/{session_id}       # 删除会话
```

### Shadow Engine (影子交易引擎)

#### 职责
- 接收实时行情数据
- 生成影子订单
- 计算模拟盈亏
- 支持模式切换

#### 接口定义

```python
# REST API Endpoints
POST /api/v1/shadow/sessions                  # 创建影子会话
GET  /api/v1/shadow/sessions/{session_id}     # 获取会话状态
POST /api/v1/shadow/sessions/{session_id}/start    # 启动影子交易
POST /api/v1/shadow/sessions/{session_id}/stop     # 停止影子交易
GET  /api/v1/shadow/sessions/{session_id}/orders   # 获取影子订单
GET  /api/v1/shadow/sessions/{session_id}/pnl      # 获取盈亏
POST /api/v1/shadow/sessions/{session_id}/switch-to-live  # 切换到实盘
```

### Recording Service (数据录制服务)

#### 职责
- 录制实时行情数据
- 录制信号和订单数据
- 支持数据回放
- 支持数据导出

#### 接口定义

```python
# REST API Endpoints
POST /api/v1/recording/sessions               # 创建录制会话
GET  /api/v1/recording/sessions/{session_id}  # 获取录制状态
POST /api/v1/recording/sessions/{session_id}/start  # 开始录制
POST /api/v1/recording/sessions/{session_id}/stop   # 停止录制
GET  /api/v1/recording/sessions/{session_id}/export # 导出数据
POST /api/v1/recording/sessions/{session_id}/replay # 回放数据
```

## Data Models

### Simulation Session (模拟会话)

```python
class SimulationSession(BaseModel):
    """模拟交易会话 / Simulation Trading Session"""
    session_id: str = Field(..., description="会话唯一ID")
    strategy_id: str = Field(..., description="策略ID")
    strategy_version: str = Field(..., description="策略版本")
    
    # 配置
    mode: SimulationMode = Field(..., description="模式: historical/realtime")
    initial_capital: float = Field(..., gt=0, description="初始资金")
    start_time: datetime = Field(..., description="开始时间")
    end_time: Optional[datetime] = Field(None, description="结束时间")
    symbols: List[str] = Field(..., description="交易标的列表")
    
    # 成本模型
    cost_model: CostModel = Field(..., description="成本模型配置")
    
    # 状态
    status: SessionStatus = Field(..., description="会话状态")
    created_at: datetime = Field(..., description="创建时间")
    created_by: str = Field(..., description="创建人")

class CostModel(BaseModel):
    """成本模型 / Cost Model"""
    commission_type: str = Field(..., description="手续费类型: fixed/percentage")
    commission_rate: float = Field(..., ge=0, description="手续费率")
    slippage_type: str = Field(..., description="滑点类型: fixed/percentage/volume_based")
    slippage_rate: float = Field(..., ge=0, description="滑点率")
    min_commission: float = Field(default=0, description="最低手续费")
```

### Virtual Account (虚拟账户)

```python
class VirtualAccount(BaseModel):
    """虚拟账户 / Virtual Account"""
    account_id: str = Field(..., description="账户ID")
    session_id: str = Field(..., description="关联会话ID")
    
    # 资金
    initial_capital: float = Field(..., description="初始资金")
    cash: float = Field(..., description="可用现金")
    total_value: float = Field(..., description="总资产")
    
    # 持仓
    positions: Dict[str, Position] = Field(default={}, description="持仓")
    
    # 盈亏
    realized_pnl: float = Field(default=0, description="已实现盈亏")
    unrealized_pnl: float = Field(default=0, description="未实现盈亏")
    total_pnl: float = Field(default=0, description="总盈亏")
    
    # 统计
    total_trades: int = Field(default=0, description="总交易次数")
    winning_trades: int = Field(default=0, description="盈利交易次数")
    total_commission: float = Field(default=0, description="总手续费")
    total_slippage: float = Field(default=0, description="总滑点")
```

### Shadow Order (影子订单)

```python
class ShadowOrder(BaseModel):
    """影子订单 / Shadow Order"""
    shadow_order_id: str = Field(..., description="影子订单ID")
    session_id: str = Field(..., description="会话ID")
    signal_id: str = Field(..., description="来源信号ID")
    
    # 订单信息
    symbol: str = Field(..., description="标的代码")
    side: OrderSide = Field(..., description="买卖方向")
    quantity: float = Field(..., description="数量")
    
    # 价格信息
    signal_price: float = Field(..., description="信号时价格")
    market_price_at_signal: float = Field(..., description="信号时市场价")
    current_market_price: Optional[float] = Field(None, description="当前市场价")
    
    # 风控结果
    risk_check_passed: bool = Field(..., description="是否通过风控")
    risk_check_details: Optional[Dict] = Field(None, description="风控详情")
    
    # 模拟盈亏
    simulated_pnl: float = Field(default=0, description="模拟盈亏")
    simulated_pnl_pct: float = Field(default=0, description="模拟盈亏百分比")
    
    # 时间戳
    created_at: datetime = Field(..., description="创建时间")
    data_latency_ms: float = Field(default=0, description="数据延迟(毫秒)")
```

### Recording Session (录制会话)

```python
class RecordingSession(BaseModel):
    """录制会话 / Recording Session"""
    session_id: str = Field(..., description="会话ID")
    
    # 配置
    symbols: List[str] = Field(..., description="录制标的")
    record_quotes: bool = Field(default=True, description="是否录制行情")
    record_signals: bool = Field(default=True, description="是否录制信号")
    record_orders: bool = Field(default=True, description="是否录制订单")
    
    # 状态
    status: RecordingStatus = Field(..., description="录制状态")
    start_time: Optional[datetime] = Field(None, description="开始时间")
    end_time: Optional[datetime] = Field(None, description="结束时间")
    
    # 统计
    quote_count: int = Field(default=0, description="行情记录数")
    signal_count: int = Field(default=0, description="信号记录数")
    order_count: int = Field(default=0, description="订单记录数")
    storage_size_bytes: int = Field(default=0, description="存储大小")
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Virtual Account Balance Consistency
*For any* simulation session, the virtual account total_value SHALL equal cash + sum(position_value for all positions) at all times.
**Validates: Requirements 1.4**

### Property 2: Historical Data Isolation
*For any* historical replay at time T, the strategy SHALL only have access to market data with timestamp <= T (no future data leakage).
**Validates: Requirements 2.2**

### Property 3: Cost Model Application
*For any* simulated order execution, the actual fill price SHALL equal market_price + slippage, and commission SHALL be calculated according to the configured cost model.
**Validates: Requirements 6.3**

### Property 4: Shadow Order Data Completeness
*For any* shadow order, the record SHALL contain signal_price, market_price_at_signal, and data_latency_ms fields with valid values.
**Validates: Requirements 3.3, 3.5**

### Property 5: Shadow P&L Calculation Correctness
*For any* shadow order, simulated_pnl SHALL equal (current_market_price - signal_price) * quantity * direction_multiplier.
**Validates: Requirements 3.4**

### Property 6: Risk Check Enforcement
*For any* order in simulation or shadow mode, the order SHALL pass through the same risk check rules as live trading.
**Validates: Requirements 5.1, 5.2**

### Property 7: Mode Switch Validation
*For any* shadow-to-live switch request, the system SHALL verify strategy configuration completeness before allowing the switch.
**Validates: Requirements 4.1**

### Property 8: Recording Data Integrity
*For any* recorded data point, the record SHALL contain the original timestamp and the receive_timestamp for latency calculation.
**Validates: Requirements 7.3**

### Property 9: Replay Speed Control
*For any* historical replay with speed multiplier N, the simulated time SHALL advance N times faster than wall clock time.
**Validates: Requirements 2.5**

### Property 10: Audit Trail Completeness
*For any* simulation/shadow session, the audit log SHALL contain session creation, all orders, and session termination events.
**Validates: Requirements 9.1, 9.2, 9.3**

### Property 11: Data Version Tracking
*For any* completed historical replay, the result SHALL include the data_version used for reproducibility.
**Validates: Requirements 2.4**

### Property 12: Real-time Data Source Consistency
*For any* shadow trading session, the data source SHALL be identical to the live trading data source.
**Validates: Requirements 3.1**

## Error Handling

### 错误分类

| 错误类型 | HTTP状态码 | 处理策略 |
|----------|------------|----------|
| 会话不存在 | 404 | 返回会话未找到错误 |
| 会话状态无效 | 409 | 返回状态冲突错误 |
| 配置验证失败 | 422 | 返回详细验证错误 |
| 数据源不可用 | 503 | 暂停模拟，等待恢复 |
| 存储空间不足 | 507 | 停止录制，发送告警 |

### 降级策略

| 场景 | 降级策略 |
|------|----------|
| 实时数据延迟过高 | 记录延迟指标，继续处理 |
| 风控服务超时 | 拒绝订单，记录异常 |
| 存储写入失败 | 缓存到内存，重试写入 |

## Testing Strategy

### 测试框架选型

| 测试类型 | 框架 | 用途 |
|----------|------|------|
| 单元测试 | pytest + pytest-asyncio | 核心逻辑测试 |
| 属性测试 | hypothesis | 正确性属性验证 |
| 集成测试 | pytest + testcontainers | 服务间集成测试 |

### 属性测试策略

属性测试使用 `hypothesis` 库实现，每个属性测试运行至少100次迭代。

测试标注格式：
```python
# **Feature: simulation-shadow-trading, Property {number}: {property_text}**
```

### 关键测试场景

1. **虚拟账户一致性测试**: 验证任意交易序列后账户余额一致
2. **未来函数检测测试**: 验证历史回放不会泄露未来数据
3. **成本模型测试**: 验证各种成本模型配置的正确应用
4. **影子盈亏计算测试**: 验证盈亏计算的数学正确性
5. **模式切换测试**: 验证切换验证逻辑的完整性
