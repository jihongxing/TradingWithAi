# Design Document: Backtest Engine

## Overview

回测引擎是AI量化投资平台的核心模块，基于Backtrader框架构建，提供策略历史验证能力。该模块支持可配置的交易成本模型、版本化回测结果，确保回测结果的完全可复现性。

Backtest Engine is a core module of the AI Quantitative Investment Platform, built on the Backtrader framework, providing strategy historical validation capabilities. This module supports configurable transaction cost models and versioned backtest results, ensuring complete reproducibility.

### Key Design Goals

1. **可复现性** - 回测结果与代码、数据、模型版本绑定，支持精确复现
2. **真实成本模拟** - 支持手续费、滑点、印花税等多种成本模型
3. **性能目标** - 单策略3年日线回测 < 30秒
4. **防止前视偏差** - 严格使用point-in-time数据
5. **可扩展性** - 支持未来并行回测和多策略

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Backtest Engine Module                             │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      API Layer (FastAPI)                             │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │   │
│  │  │ Backtest     │  │ History      │  │ Template     │               │   │
│  │  │ API          │  │ API          │  │ API          │               │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘               │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────▼───────────────────────────────────┐   │
│  │                      Service Layer                                   │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │   │
│  │  │ Backtest     │  │ Cost Model   │  │ Report       │               │   │
│  │  │ Service      │  │ Service      │  │ Service      │               │   │
│  │  │              │  │              │  │              │               │   │
│  │  │ • 回测执行    │  │ • 手续费计算  │  │ • 指标计算    │               │   │
│  │  │ • 版本绑定    │  │ • 滑点模拟    │  │ • 报告生成    │               │   │
│  │  │ • 进度追踪    │  │ • 模板管理    │  │ • 对比分析    │               │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘               │   │
│  │  ┌──────────────┐  ┌──────────────┐                                 │   │
│  │  │ Version      │  │ Task         │                                 │   │
│  │  │ Service      │  │ Manager      │                                 │   │
│  │  │              │  │              │                                 │   │
│  │  │ • Git版本    │  │ • 队列管理    │                                 │   │
│  │  │ • DVC版本    │  │ • 资源限制    │                                 │   │
│  │  │ • MLflow版本 │  │ • 超时控制    │                                 │   │
│  │  └──────────────┘  └──────────────┘                                 │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────▼───────────────────────────────────┐   │
│  │                      Adapter Layer                                   │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐               │   │
│  │  │ Backtrader   │  │ Data         │  │ Model        │               │   │
│  │  │ Adapter      │  │ Adapter      │  │ Adapter      │               │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘               │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```


## Components and Interfaces

### 1. Backtest Service

负责回测执行和版本管理。

```python
class IBacktestService(ABC):
    """
    回测服务接口 / Backtest Service Interface
    """
    
    @abstractmethod
    async def run_backtest(
        self,
        strategy_id: str,
        config: BacktestConfig
    ) -> str:
        """提交回测任务，返回backtest_id / Submit backtest, return backtest_id"""
        pass
    
    @abstractmethod
    async def get_result(
        self,
        backtest_id: str
    ) -> BacktestResult:
        """获取回测结果 / Get backtest result"""
        pass
    
    @abstractmethod
    async def reproduce_backtest(
        self,
        backtest_id: str
    ) -> str:
        """复现历史回测 / Reproduce historical backtest"""
        pass
    
    @abstractmethod
    async def get_progress(
        self,
        backtest_id: str
    ) -> BacktestProgress:
        """获取回测进度 / Get backtest progress"""
        pass
    
    @abstractmethod
    async def cancel_backtest(
        self,
        backtest_id: str
    ) -> bool:
        """取消回测任务 / Cancel backtest task"""
        pass
```

### 2. Cost Model Service

负责交易成本计算。

```python
class ICostModelService(ABC):
    """
    成本模型服务接口 / Cost Model Service Interface
    """
    
    @abstractmethod
    def calculate_commission(
        self,
        price: float,
        quantity: float,
        side: str,
        config: CommissionConfig
    ) -> float:
        """计算手续费 / Calculate commission"""
        pass
    
    @abstractmethod
    def apply_slippage(
        self,
        price: float,
        side: str,
        config: SlippageConfig
    ) -> float:
        """应用滑点 / Apply slippage"""
        pass
    
    @abstractmethod
    def get_market_template(
        self,
        market: MarketType
    ) -> CostTemplate:
        """获取市场成本模板 / Get market cost template"""
        pass
    
    @abstractmethod
    def list_templates(self) -> List[CostTemplate]:
        """列出所有成本模板 / List all cost templates"""
        pass
```

### 3. Report Service

负责回测报告生成。

```python
class IReportService(ABC):
    """
    报告服务接口 / Report Service Interface
    """
    
    @abstractmethod
    def calculate_metrics(
        self,
        equity_curve: List[float],
        trades: List[TradeRecord],
        benchmark: Optional[List[float]] = None
    ) -> BacktestMetrics:
        """计算回测指标 / Calculate backtest metrics"""
        pass
    
    @abstractmethod
    def generate_equity_curve(
        self,
        trades: List[TradeRecord],
        initial_capital: float
    ) -> List[EquityPoint]:
        """生成权益曲线 / Generate equity curve"""
        pass
    
    @abstractmethod
    def analyze_drawdown(
        self,
        equity_curve: List[EquityPoint]
    ) -> DrawdownAnalysis:
        """分析回撤 / Analyze drawdown"""
        pass
    
    @abstractmethod
    def compare_backtests(
        self,
        backtest_ids: List[str]
    ) -> ComparisonReport:
        """对比多个回测 / Compare multiple backtests"""
        pass
```

### 4. Version Service

负责版本捕获和管理。

```python
class IVersionService(ABC):
    """
    版本服务接口 / Version Service Interface
    """
    
    @abstractmethod
    async def capture_versions(
        self,
        strategy_id: str,
        data_source: str,
        model_id: Optional[str] = None
    ) -> VersionBinding:
        """捕获当前版本 / Capture current versions"""
        pass
    
    @abstractmethod
    async def checkout_versions(
        self,
        version_binding: VersionBinding
    ) -> bool:
        """切换到指定版本 / Checkout specified versions"""
        pass
    
    @abstractmethod
    async def verify_reproducibility(
        self,
        backtest_id: str,
        new_result: BacktestResult
    ) -> bool:
        """验证可复现性 / Verify reproducibility"""
        pass
```

### 5. Task Manager

负责回测任务调度和资源管理。

```python
class ITaskManager(ABC):
    """
    任务管理器接口 / Task Manager Interface
    """
    
    @abstractmethod
    async def submit_task(
        self,
        task: BacktestTask
    ) -> str:
        """提交任务 / Submit task"""
        pass
    
    @abstractmethod
    async def get_task_status(
        self,
        task_id: str
    ) -> TaskStatus:
        """获取任务状态 / Get task status"""
        pass
    
    @abstractmethod
    async def get_queue_status(self) -> QueueStatus:
        """获取队列状态 / Get queue status"""
        pass
    
    @abstractmethod
    async def enforce_timeout(
        self,
        task_id: str,
        timeout_seconds: int
    ) -> None:
        """强制超时 / Enforce timeout"""
        pass
```

## Data Models

```python
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Dict, List, Optional, Any
from enum import Enum

class MarketType(str, Enum):
    """市场类型 / Market Type"""
    A_SHARE = "a_share"
    US_STOCK = "us_stock"
    CRYPTO = "crypto"

class BacktestStatus(str, Enum):
    """回测状态 / Backtest Status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"

@dataclass
class CommissionConfig:
    """手续费配置 / Commission Config"""
    rate: float = 0.0003          # 费率
    min_fee: float = 5.0          # 最低手续费
    stamp_duty: float = 0.001     # 印花税(卖出)
    stamp_duty_side: str = "sell" # 印花税方向

@dataclass
class SlippageConfig:
    """滑点配置 / Slippage Config"""
    rate: float = 0.001           # 滑点率
    fixed_amount: float = 0.0     # 固定滑点

@dataclass
class CostTemplate:
    """成本模板 / Cost Template"""
    market: MarketType
    name: str
    commission: CommissionConfig
    slippage: SlippageConfig
    description: str

@dataclass
class BacktestConfig:
    """回测配置 / Backtest Config"""
    symbols: List[str]
    start_date: date
    end_date: date
    initial_capital: float
    market: MarketType
    commission: Optional[CommissionConfig] = None
    slippage: Optional[SlippageConfig] = None
    benchmark_symbol: Optional[str] = None
    timeout_seconds: int = 300
    data_version: Optional[str] = None
    model_id: Optional[str] = None
    model_version: Optional[str] = None

@dataclass
class VersionBinding:
    """版本绑定 / Version Binding"""
    strategy_version: str    # Git commit hash
    data_version: str        # DVC version
    model_version: Optional[str] = None  # MLflow version
    captured_at: datetime = field(default_factory=datetime.utcnow)

@dataclass
class TradeRecord:
    """交易记录 / Trade Record"""
    trade_id: str
    timestamp: datetime
    symbol: str
    side: str               # buy/sell
    quantity: float
    price: float            # 信号价格
    execution_price: float  # 实际成交价(含滑点)
    commission: float
    pnl: float
    cumulative_pnl: float

@dataclass
class EquityPoint:
    """权益点 / Equity Point"""
    date: date
    equity: float
    cash: float
    position_value: float
    daily_return: float

@dataclass
class DrawdownAnalysis:
    """回撤分析 / Drawdown Analysis"""
    max_drawdown: float
    max_drawdown_percent: float
    drawdown_start: date
    drawdown_end: date
    recovery_date: Optional[date]
    drawdown_duration_days: int
    recovery_duration_days: Optional[int]

@dataclass
class BacktestMetrics:
    """回测指标 / Backtest Metrics"""
    total_return: float
    total_return_percent: float
    annual_return: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    max_drawdown: float
    volatility: float
    win_rate: float
    profit_factor: float
    total_trades: int
    avg_trade_return: float
    avg_win: float
    avg_loss: float
    gross_return: float
    net_return: float
    total_commission: float
    total_slippage: float

@dataclass
class BacktestResult:
    """回测结果 / Backtest Result"""
    backtest_id: str
    strategy_id: str
    config: BacktestConfig
    version_binding: VersionBinding
    status: BacktestStatus
    metrics: Optional[BacktestMetrics]
    equity_curve: List[EquityPoint]
    trades: List[TradeRecord]
    drawdown: Optional[DrawdownAnalysis]
    benchmark_metrics: Optional[BacktestMetrics]
    started_at: datetime
    completed_at: Optional[datetime]
    execution_time_seconds: float
    error_message: Optional[str]

@dataclass
class BacktestProgress:
    """回测进度 / Backtest Progress"""
    backtest_id: str
    status: BacktestStatus
    progress_percent: float
    current_date: Optional[date]
    elapsed_seconds: float
    estimated_remaining_seconds: Optional[float]
```


## Database Schema

```sql
-- 回测记录表 / Backtest Records Table
CREATE TABLE backtests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    strategy_id VARCHAR(100) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    config JSONB NOT NULL,
    strategy_version VARCHAR(100) NOT NULL,
    data_version VARCHAR(100) NOT NULL,
    model_version VARCHAR(100),
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    execution_time_seconds FLOAT,
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    deleted_at TIMESTAMPTZ,
    CONSTRAINT chk_backtest_status CHECK (
        status IN ('pending', 'running', 'completed', 'failed', 'timeout', 'cancelled')
    )
);

CREATE INDEX idx_backtests_strategy ON backtests(strategy_id);
CREATE INDEX idx_backtests_status ON backtests(status);
CREATE INDEX idx_backtests_created ON backtests(created_at DESC);

-- 回测指标表 / Backtest Metrics Table
CREATE TABLE backtest_metrics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    backtest_id UUID NOT NULL REFERENCES backtests(id),
    total_return FLOAT NOT NULL,
    annual_return FLOAT NOT NULL,
    sharpe_ratio FLOAT NOT NULL,
    sortino_ratio FLOAT,
    calmar_ratio FLOAT,
    max_drawdown FLOAT NOT NULL,
    volatility FLOAT NOT NULL,
    win_rate FLOAT NOT NULL,
    profit_factor FLOAT,
    total_trades INTEGER NOT NULL,
    gross_return FLOAT NOT NULL,
    net_return FLOAT NOT NULL,
    total_commission FLOAT NOT NULL,
    total_slippage FLOAT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE(backtest_id)
);

-- 交易记录表 / Trade Records Table
CREATE TABLE backtest_trades (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    backtest_id UUID NOT NULL REFERENCES backtests(id),
    trade_id VARCHAR(100) NOT NULL,
    timestamp TIMESTAMPTZ NOT NULL,
    symbol VARCHAR(50) NOT NULL,
    side VARCHAR(10) NOT NULL,
    quantity FLOAT NOT NULL,
    price FLOAT NOT NULL,
    execution_price FLOAT NOT NULL,
    commission FLOAT NOT NULL,
    pnl FLOAT NOT NULL,
    cumulative_pnl FLOAT NOT NULL,
    CONSTRAINT chk_trade_side CHECK (side IN ('buy', 'sell'))
);

CREATE INDEX idx_trades_backtest ON backtest_trades(backtest_id);
CREATE INDEX idx_trades_timestamp ON backtest_trades(timestamp);

-- 权益曲线表 / Equity Curve Table
CREATE TABLE backtest_equity (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    backtest_id UUID NOT NULL REFERENCES backtests(id),
    date DATE NOT NULL,
    equity FLOAT NOT NULL,
    cash FLOAT NOT NULL,
    position_value FLOAT NOT NULL,
    daily_return FLOAT NOT NULL,
    UNIQUE(backtest_id, date)
);

CREATE INDEX idx_equity_backtest ON backtest_equity(backtest_id);

-- 成本模板表 / Cost Template Table
CREATE TABLE cost_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    market VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    commission_config JSONB NOT NULL,
    slippage_config JSONB NOT NULL,
    description TEXT,
    is_default BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Chronological Data Processing
*For any* backtest execution, all trade timestamps SHALL be monotonically increasing, ensuring data is processed in chronological order.
**Validates: Requirements 1.2**

### Property 2: Metrics Completeness
*For any* completed backtest, the result SHALL contain all required performance metrics (total_return, sharpe_ratio, max_drawdown, win_rate).
**Validates: Requirements 1.3**

### Property 3: Trade Recording Completeness
*For any* trade signal generated during backtest, there SHALL be a corresponding trade record with all required fields.
**Validates: Requirements 1.4**

### Property 4: Commission Deduction Accuracy
*For any* trade execution, the account balance SHALL decrease by exactly the calculated commission amount.
**Validates: Requirements 2.3**

### Property 5: Slippage Application
*For any* trade execution, the execution_price SHALL differ from signal price by the configured slippage amount (within tolerance).
**Validates: Requirements 2.4**

### Property 6: Gross vs Net Return Relationship
*For any* backtest result, net_return SHALL be less than or equal to gross_return (costs are always non-negative).
**Validates: Requirements 2.5**

### Property 7: Version Binding Completeness
*For any* backtest result, the version_binding SHALL contain valid strategy_version (Git hash) and data_version (DVC version).
**Validates: Requirements 3.1, 3.2**

### Property 8: Reproducibility
*For any* backtest, running with identical version_binding SHALL produce identical results (within floating-point tolerance).
**Validates: Requirements 3.5**

### Property 9: Equity Curve Consistency
*For any* backtest, the equity curve SHALL have exactly one data point per trading day in the backtest period.
**Validates: Requirements 4.1**

### Property 10: Drawdown Calculation Accuracy
*For any* backtest, the identified max_drawdown SHALL equal the actual maximum peak-to-trough decline in the equity curve.
**Validates: Requirements 4.3**

### Property 11: Win Rate Calculation
*For any* backtest with trades, win_rate SHALL equal (number of profitable trades) / (total trades).
**Validates: Requirements 4.4**

### Property 12: Custom Parameter Override
*For any* backtest with custom cost parameters, the custom values SHALL take precedence over market template defaults.
**Validates: Requirements 5.4**

### Property 13: Persistence Round-Trip
*For any* completed backtest, saving and then retrieving by ID SHALL return an equivalent result.
**Validates: Requirements 6.1**

### Property 14: Query Filter Accuracy
*For any* backtest query with filters, all returned results SHALL match the specified filter criteria.
**Validates: Requirements 6.2**

### Property 15: Soft Delete Preservation
*For any* soft-deleted backtest, the data SHALL remain in the database but not appear in normal queries.
**Validates: Requirements 6.4**

### Property 16: Point-in-Time Data Integrity
*For any* model prediction during backtest, only data available at or before the prediction timestamp SHALL be used as input.
**Validates: Requirements 7.2**

### Property 17: Model Failure Resilience
*For any* model prediction failure during backtest, the backtest SHALL continue execution without crashing.
**Validates: Requirements 7.3**

### Property 18: Timeout Enforcement
*For any* backtest exceeding the configured timeout, the execution SHALL terminate and return partial results with timeout status.
**Validates: Requirements 1.5**

## Error Handling

### Error Codes

```python
class BacktestErrorCode(str, Enum):
    # Validation Errors
    INVALID_CONFIG = "50001"
    INVALID_DATE_RANGE = "50002"
    SYMBOL_NOT_FOUND = "50003"
    
    # Execution Errors
    BACKTEST_FAILED = "50101"
    TIMEOUT = "50102"
    RESOURCE_LIMIT = "50103"
    QUEUE_FULL = "50104"
    
    # Data Errors
    DATA_NOT_FOUND = "50201"
    DATA_VERSION_MISMATCH = "50202"
    
    # Model Errors
    MODEL_PREDICTION_FAILED = "50301"
    MODEL_NOT_AVAILABLE = "50302"
    
    # System Errors
    INTERNAL_ERROR = "50901"
    SERVICE_UNAVAILABLE = "50902"
```

## Testing Strategy

### Property-Based Testing Framework

使用 **Hypothesis** 作为Python属性测试库。

```python
# pytest配置
[tool.hypothesis]
max_examples = 100
deadline = 10000  # 回测测试需要更长时间
```

### Test Categories

| Category | Type | Coverage Target |
|----------|------|-----------------|
| Backtest Execution | Unit + Property | 80% |
| Cost Calculation | Property | 90% |
| Metrics Calculation | Property | 90% |
| Version Binding | Property | 85% |
| Reproducibility | Property | 95% |

### Performance Testing

```python
PERFORMANCE_TARGETS = {
    "single_strategy_3y_daily_seconds": 30,
    "metrics_calculation_ms": 100,
    "report_generation_ms": 500
}
```
