# Design Document: Research Workbench

## Overview

研究工作台（Research Workbench）是AI量化投资决策平台的核心前端应用，基于Streamlit构建，为量化研究员提供统一的Web界面进行数据探索、策略开发、回测执行和结果分析。

本设计遵循以下原则：
- **模块化架构**: 各功能组件独立开发，通过统一的状态管理协调
- **API优先**: 所有数据操作通过后端API完成，前端专注于展示和交互
- **响应式设计**: 适配不同屏幕尺寸，提供一致的用户体验
- **错误容错**: 完善的错误处理和用户反馈机制

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Research Workbench (Streamlit)                │
├─────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐          │
│  │ Data Browser │  │Strategy Editor│  │Backtest Viz │          │
│  └──────────────┘  └──────────────┘  └──────────────┘          │
│  ┌──────────────┐  ┌──────────────┐                            │
│  │Model Exp Panel│  │Version Tracker│                           │
│  └──────────────┘  └──────────────┘                            │
├─────────────────────────────────────────────────────────────────┤
│                    State Management Layer                        │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              Session State Manager                        │  │
│  │  - user_context    - current_strategy   - backtest_results│  │
│  │  - selected_data   - model_selection    - ui_state        │  │
│  └──────────────────────────────────────────────────────────┘  │
├─────────────────────────────────────────────────────────────────┤
│                    API Client Layer                              │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐  │
│  │Data Client │ │Model Client│ │Backtest    │ │Auth Client │  │
│  │            │ │            │ │Client      │ │            │  │
│  └────────────┘ └────────────┘ └────────────┘ └────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Backend Services (FastAPI)                    │
│  ┌────────────┐ ┌────────────┐ ┌────────────┐ ┌────────────┐  │
│  │Data Service│ │Model Service│ │Backtest   │ │Auth Service│  │
│  │            │ │            │ │Service     │ │            │  │
│  └────────────┘ └────────────┘ └────────────┘ └────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

## Components and Interfaces

### 1. Page Components

#### 1.1 Data Browser Page (`pages/data_browser.py`)

```python
class DataBrowserPage:
    """
    数据浏览器页面组件
    Data browser page component
    """
    
    def render(self) -> None:
        """渲染数据浏览器页面 / Render data browser page"""
        pass
    
    def render_symbol_selector(self) -> str:
        """渲染标的选择器 / Render symbol selector"""
        pass
    
    def render_date_range_picker(self) -> Tuple[datetime, datetime]:
        """渲染日期范围选择器 / Render date range picker"""
        pass
    
    def render_data_table(self, data: pd.DataFrame) -> None:
        """渲染数据表格 / Render data table"""
        pass
    
    def render_candlestick_chart(self, data: pd.DataFrame) -> None:
        """渲染K线图 / Render candlestick chart"""
        pass
    
    def render_data_statistics(self, data: pd.DataFrame) -> None:
        """渲染数据统计摘要 / Render data statistics summary"""
        pass
```

#### 1.2 Strategy Editor Page (`pages/strategy_editor.py`)

```python
class StrategyEditorPage:
    """
    策略编辑器页面组件
    Strategy editor page component
    """
    
    def render(self) -> None:
        """渲染策略编辑器页面 / Render strategy editor page"""
        pass
    
    def render_code_editor(self, initial_code: str = "") -> str:
        """渲染代码编辑器 / Render code editor"""
        pass
    
    def render_template_selector(self) -> Optional[str]:
        """渲染模板选择器 / Render template selector"""
        pass
    
    def render_parameter_form(self) -> StrategyConfig:
        """渲染参数配置表单 / Render parameter configuration form"""
        pass
    
    def validate_strategy_code(self, code: str) -> ValidationResult:
        """验证策略代码语法 / Validate strategy code syntax"""
        pass
```

#### 1.3 Backtest Visualizer Page (`pages/backtest_visualizer.py`)

```python
class BacktestVisualizerPage:
    """
    回测可视化页面组件
    Backtest visualizer page component
    """
    
    def render(self) -> None:
        """渲染回测可视化页面 / Render backtest visualizer page"""
        pass
    
    def render_equity_curve(self, result: BacktestResult) -> None:
        """渲染资金曲线 / Render equity curve"""
        pass
    
    def render_metrics_cards(self, metrics: PerformanceMetrics) -> None:
        """渲染绩效指标卡片 / Render performance metrics cards"""
        pass
    
    def render_trade_table(self, trades: List[Trade], page: int) -> None:
        """渲染交易明细表格 / Render trade detail table"""
        pass
    
    def render_drawdown_analysis(self, result: BacktestResult) -> None:
        """渲染回撤分析 / Render drawdown analysis"""
        pass
```

#### 1.4 Model Experiment Panel (`pages/model_experiments.py`)

```python
class ModelExperimentPage:
    """
    模型实验面板页面组件
    Model experiment panel page component
    """
    
    def render(self) -> None:
        """渲染模型实验页面 / Render model experiment page"""
        pass
    
    def render_experiment_list(self, experiments: List[Experiment]) -> None:
        """渲染实验列表 / Render experiment list"""
        pass
    
    def render_experiment_comparison(self, selected: List[str]) -> None:
        """渲染实验对比 / Render experiment comparison"""
        pass
    
    def render_experiment_detail(self, experiment_id: str) -> None:
        """渲染实验详情 / Render experiment detail"""
        pass
```

### 2. State Management

#### 2.1 Session State Manager (`state/session_manager.py`)

```python
@dataclass
class AppState:
    """
    应用状态数据类
    Application state dataclass
    """
    user_id: Optional[str] = None
    access_token: Optional[str] = None
    current_strategy_id: Optional[str] = None
    current_strategy_code: str = ""
    strategy_config: Optional[StrategyConfig] = None
    selected_symbol: str = ""
    date_range: Optional[Tuple[datetime, datetime]] = None
    selected_model_version: Optional[str] = None
    backtest_results: Optional[BacktestResult] = None
    ui_state: Dict[str, Any] = field(default_factory=dict)


class SessionStateManager:
    """
    会话状态管理器
    Session state manager
    """
    
    def get_state(self) -> AppState:
        """获取当前应用状态 / Get current application state"""
        pass
    
    def update_state(self, **kwargs) -> None:
        """更新应用状态 / Update application state"""
        pass
    
    def clear_state(self) -> None:
        """清除应用状态 / Clear application state"""
        pass
    
    def persist_to_session(self) -> None:
        """持久化状态到Streamlit session / Persist state to Streamlit session"""
        pass
```

### 3. API Client Layer

#### 3.1 Base API Client (`api/base_client.py`)

```python
class BaseAPIClient:
    """
    基础API客户端
    Base API client
    """
    
    def __init__(self, base_url: str, token: Optional[str] = None):
        self.base_url = base_url
        self.token = token
    
    async def request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict] = None,
        timeout: float = 10.0
    ) -> APIResponse:
        """
        发送API请求
        Send API request
        """
        pass
    
    def _build_headers(self) -> Dict[str, str]:
        """构建请求头 / Build request headers"""
        pass
    
    def _handle_error(self, response: httpx.Response) -> None:
        """处理错误响应 / Handle error response"""
        pass
```

#### 3.2 Data API Client (`api/data_client.py`)

```python
class DataAPIClient(BaseAPIClient):
    """
    数据服务API客户端
    Data service API client
    """
    
    async def get_ohlcv(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        data_version: Optional[str] = None
    ) -> pd.DataFrame:
        """
        获取OHLCV数据
        Get OHLCV data
        """
        pass
    
    async def get_symbols(self) -> List[str]:
        """获取可用标的列表 / Get available symbols list"""
        pass
    
    async def get_data_versions(self) -> List[DataVersion]:
        """获取数据版本列表 / Get data version list"""
        pass
```

#### 3.3 Backtest API Client (`api/backtest_client.py`)

```python
class BacktestAPIClient(BaseAPIClient):
    """
    回测服务API客户端
    Backtest service API client
    """
    
    async def submit_backtest(
        self,
        strategy_id: str,
        config: BacktestConfig
    ) -> str:
        """
        提交回测任务
        Submit backtest task
        Returns: backtest_id
        """
        pass
    
    async def get_backtest_status(self, backtest_id: str) -> BacktestStatus:
        """获取回测状态 / Get backtest status"""
        pass
    
    async def get_backtest_result(self, backtest_id: str) -> BacktestResult:
        """获取回测结果 / Get backtest result"""
        pass
    
    async def cancel_backtest(self, backtest_id: str) -> bool:
        """取消回测任务 / Cancel backtest task"""
        pass
    
    async def get_backtest_history(self) -> List[BacktestSummary]:
        """获取历史回测列表 / Get backtest history list"""
        pass
```

#### 3.4 Model API Client (`api/model_client.py`)

```python
class ModelAPIClient(BaseAPIClient):
    """
    模型服务API客户端
    Model service API client
    """
    
    async def get_experiments(self) -> List[Experiment]:
        """获取实验列表 / Get experiment list"""
        pass
    
    async def get_experiment_detail(self, experiment_id: str) -> ExperimentDetail:
        """获取实验详情 / Get experiment detail"""
        pass
    
    async def compare_experiments(self, experiment_ids: List[str]) -> ComparisonResult:
        """对比多个实验 / Compare multiple experiments"""
        pass
```

### 4. Utility Components

#### 4.1 Chart Generator (`utils/charts.py`)

```python
class ChartGenerator:
    """
    图表生成器
    Chart generator
    """
    
    @staticmethod
    def create_candlestick_chart(data: pd.DataFrame) -> go.Figure:
        """
        创建K线图
        Create candlestick chart
        """
        pass
    
    @staticmethod
    def create_equity_curve(
        equity: pd.Series,
        benchmark: Optional[pd.Series] = None
    ) -> go.Figure:
        """
        创建资金曲线图
        Create equity curve chart
        """
        pass
    
    @staticmethod
    def create_drawdown_chart(drawdown: pd.Series) -> go.Figure:
        """
        创建回撤图
        Create drawdown chart
        """
        pass
```

#### 4.2 Report Generator (`utils/reports.py`)

```python
class ReportGenerator:
    """
    报告生成器
    Report generator
    """
    
    def generate_html_report(self, result: BacktestResult) -> str:
        """
        生成HTML报告
        Generate HTML report
        """
        pass
    
    def generate_pdf_report(self, result: BacktestResult) -> bytes:
        """
        生成PDF报告
        Generate PDF report
        """
        pass
```

#### 4.3 Metrics Calculator (`utils/metrics.py`)

```python
class MetricsCalculator:
    """
    绩效指标计算器
    Performance metrics calculator
    """
    
    @staticmethod
    def calculate_annual_return(equity_curve: pd.Series) -> float:
        """计算年化收益率 / Calculate annual return"""
        pass
    
    @staticmethod
    def calculate_sharpe_ratio(
        returns: pd.Series,
        risk_free_rate: float = 0.0
    ) -> float:
        """计算夏普比率 / Calculate Sharpe ratio"""
        pass
    
    @staticmethod
    def calculate_max_drawdown(equity_curve: pd.Series) -> float:
        """计算最大回撤 / Calculate max drawdown"""
        pass
    
    @staticmethod
    def calculate_win_rate(trades: List[Trade]) -> float:
        """计算胜率 / Calculate win rate"""
        pass
    
    @staticmethod
    def calculate_all_metrics(result: BacktestResult) -> PerformanceMetrics:
        """计算所有绩效指标 / Calculate all performance metrics"""
        pass
```

#### 4.4 Code Validator (`utils/validator.py`)

```python
class CodeValidator:
    """
    代码验证器
    Code validator
    """
    
    @staticmethod
    def validate_syntax(code: str) -> ValidationResult:
        """
        验证Python语法
        Validate Python syntax
        """
        pass
    
    @staticmethod
    def validate_strategy_structure(code: str) -> ValidationResult:
        """
        验证策略代码结构
        Validate strategy code structure
        """
        pass
```

#### 4.5 Error Handler (`utils/error_handler.py`)

```python
class ErrorHandler:
    """
    错误处理器
    Error handler
    """
    
    @staticmethod
    def handle_api_error(error: APIError) -> str:
        """
        处理API错误，返回用户友好消息
        Handle API error, return user-friendly message
        """
        pass
    
    @staticmethod
    def handle_validation_error(error: ValidationError) -> str:
        """
        处理验证错误
        Handle validation error
        """
        pass
```

## Data Models

### Request/Response Models

```python
from pydantic import BaseModel, Field
from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum


class StrategyConfig(BaseModel):
    """
    策略配置
    Strategy configuration
    """
    start_date: datetime = Field(..., description="回测开始日期")
    end_date: datetime = Field(..., description="回测结束日期")
    initial_capital: float = Field(default=100000.0, ge=0, description="初始资金")
    commission_rate: float = Field(default=0.001, ge=0, le=0.1, description="手续费率")
    slippage: float = Field(default=0.001, ge=0, le=0.1, description="滑点")
    benchmark_symbol: Optional[str] = Field(default=None, description="基准标的")


class BacktestConfig(BaseModel):
    """
    回测配置
    Backtest configuration
    """
    strategy_id: str = Field(..., description="策略ID")
    strategy_config: StrategyConfig
    data_version: Optional[str] = Field(default=None, description="数据版本")
    model_version: Optional[str] = Field(default=None, description="模型版本")


class BacktestStatus(str, Enum):
    """回测状态枚举 / Backtest status enum"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Trade(BaseModel):
    """
    交易记录
    Trade record
    """
    timestamp: datetime
    symbol: str
    direction: str  # "buy" or "sell"
    price: float
    quantity: float
    commission: float
    pnl: float


class PerformanceMetrics(BaseModel):
    """
    绩效指标
    Performance metrics
    """
    annual_return: float = Field(..., description="年化收益率")
    sharpe_ratio: float = Field(..., description="夏普比率")
    max_drawdown: float = Field(..., description="最大回撤")
    win_rate: float = Field(..., description="胜率")
    total_trades: int = Field(..., description="总交易次数")
    profit_factor: float = Field(..., description="盈亏比")


class BacktestResult(BaseModel):
    """
    回测结果
    Backtest result
    """
    backtest_id: str
    strategy_id: str
    status: BacktestStatus
    config: BacktestConfig
    metrics: Optional[PerformanceMetrics] = None
    equity_curve: Optional[List[Dict[str, Any]]] = None
    trades: Optional[List[Trade]] = None
    version_info: Optional[Dict[str, str]] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class ValidationResult(BaseModel):
    """
    验证结果
    Validation result
    """
    is_valid: bool
    errors: List[Dict[str, Any]] = Field(default_factory=list)
    warnings: List[Dict[str, Any]] = Field(default_factory=list)


class Experiment(BaseModel):
    """
    MLflow实验
    MLflow experiment
    """
    experiment_id: str
    name: str
    status: str
    created_at: datetime
    metrics: Dict[str, float]
    params: Dict[str, Any]


class DataStatistics(BaseModel):
    """
    数据统计摘要
    Data statistics summary
    """
    record_count: int = Field(..., description="记录数")
    start_date: datetime = Field(..., description="开始日期")
    end_date: datetime = Field(..., description="结束日期")
    missing_ratio: float = Field(..., description="缺失值比例")
    symbols: List[str] = Field(..., description="包含的标的")
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, the following correctness properties have been identified:

### Property 1: Data Statistics Accuracy
*For any* valid OHLCV DataFrame, the data statistics calculation function SHALL return correct record count equal to DataFrame length, time span matching first and last timestamps, and missing ratio equal to actual null value proportion.
**Validates: Requirements 1.3**

### Property 2: Error Message Transformation
*For any* API error response with error code and message, the error handler SHALL return a non-empty user-friendly message string that does not expose internal implementation details.
**Validates: Requirements 1.5, 8.4**

### Property 3: Strategy Template Structure
*For any* valid template ID, the template loader SHALL return a Python code string containing required import statements and the `execute_strategy` function signature.
**Validates: Requirements 2.2**

### Property 4: Strategy Save-Load Round Trip
*For any* valid strategy code and configuration, saving the strategy and then loading it by the returned ID SHALL produce identical code content and configuration values.
**Validates: Requirements 2.4, 2.5**

### Property 5: Syntax Validation Detection
*For any* Python code string containing syntax errors, the code validator SHALL return `is_valid=False` with at least one error entry containing line number and error description.
**Validates: Requirements 2.6**

### Property 6: Backtest Error Display Completeness
*For any* failed backtest result with error information, the error display function SHALL render output containing both the error reason and stack trace information.
**Validates: Requirements 3.4**

### Property 7: Equity Curve Chart Generation
*For any* valid backtest result with equity curve data, the chart generator SHALL return a Plotly Figure object containing at least one trace for strategy equity and optionally a benchmark trace if benchmark data is provided.
**Validates: Requirements 4.1**

### Property 8: Performance Metrics Calculation
*For any* list of trades with non-zero entries, the metrics calculator SHALL return a PerformanceMetrics object where win_rate is between 0 and 1, max_drawdown is non-positive, and total_trades equals the input trade count.
**Validates: Requirements 4.2**

### Property 9: Trade Table Pagination
*For any* list of trades and valid page number, the pagination function SHALL return a subset of trades with size less than or equal to page_size, and the union of all pages SHALL equal the original trade list.
**Validates: Requirements 4.3**

### Property 10: Report Generation Validity
*For any* valid backtest result, the HTML report generator SHALL return a non-empty string containing valid HTML structure with metrics and chart sections.
**Validates: Requirements 4.5**

### Property 11: Experiment Comparison Table
*For any* list of two or more experiments, the comparison function SHALL return a table structure containing all experiment IDs as columns and all unique parameter/metric names as rows.
**Validates: Requirements 5.2**

### Property 12: Model Version Association
*For any* model selection action, the strategy configuration SHALL be updated to contain the exact model version string that was selected.
**Validates: Requirements 5.4**

### Property 13: Version Information Capture
*For any* completed backtest, the version recording function SHALL capture and return a dictionary containing non-empty values for keys: `git_hash`, `data_version`, and `model_version`.
**Validates: Requirements 6.1**

### Property 14: Backtest Reproducibility
*For any* backtest executed twice with identical strategy code, data version, and model version, the resulting equity curves and trade lists SHALL be identical within floating-point tolerance.
**Validates: Requirements 6.4**

### Property 15: Session State Preservation
*For any* application state stored in session, navigating between pages and returning SHALL preserve all state values unchanged.
**Validates: Requirements 7.2**

### Property 16: API Request Authentication
*For any* API request made by the client when a valid token is set, the request headers SHALL contain an `Authorization` field with value starting with `Bearer `.
**Validates: Requirements 8.1**

## Error Handling

### API Error Handling Strategy

```python
class APIErrorHandler:
    """
    API错误处理策略
    API error handling strategy
    """
    
    ERROR_MESSAGES = {
        400: "请求参数错误，请检查输入 / Invalid request parameters",
        401: "登录已过期，请重新登录 / Session expired, please login again",
        403: "您没有权限执行此操作 / You don't have permission",
        404: "请求的资源不存在 / Resource not found",
        422: "业务处理失败 / Business logic error",
        500: "服务器内部错误，请稍后重试 / Server error, please retry later",
        503: "服务暂时不可用 / Service temporarily unavailable",
    }
    
    @classmethod
    def get_user_message(cls, status_code: int, detail: str = "") -> str:
        """获取用户友好的错误消息 / Get user-friendly error message"""
        base_message = cls.ERROR_MESSAGES.get(status_code, "未知错误 / Unknown error")
        if detail:
            return f"{base_message}: {detail}"
        return base_message
```

### Timeout Handling

```python
async def request_with_timeout(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    timeout: float = 10.0,
    **kwargs
) -> httpx.Response:
    """
    带超时处理的请求
    Request with timeout handling
    """
    try:
        response = await client.request(method, url, timeout=timeout, **kwargs)
        return response
    except httpx.TimeoutException:
        raise APITimeoutError(
            message="请求超时，请检查网络连接后重试 / Request timeout, please check network and retry",
            timeout=timeout
        )
```

### Network Error Detection

```python
class NetworkStatusChecker:
    """
    网络状态检测器
    Network status checker
    """
    
    @staticmethod
    async def check_connectivity(base_url: str) -> bool:
        """检查网络连接 / Check network connectivity"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{base_url}/health", timeout=5.0)
                return response.status_code == 200
        except Exception:
            return False
```

## Testing Strategy

### Dual Testing Approach

本模块采用单元测试和属性测试相结合的测试策略：

#### Unit Tests
- 测试各UI组件的渲染逻辑
- 测试API客户端的请求构建
- 测试特定边界条件和错误场景

#### Property-Based Tests
- 使用 **Hypothesis** 库进行属性测试
- 每个属性测试运行至少100次迭代
- 测试核心计算逻辑的正确性

### Test Configuration

```python
# pytest.ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
asyncio_mode = auto

# conftest.py
import pytest
from hypothesis import settings

settings.register_profile("ci", max_examples=100)
settings.register_profile("dev", max_examples=50)
```

### Property Test Examples

```python
from hypothesis import given, strategies as st
import pandas as pd

class TestDataStatistics:
    """
    数据统计属性测试
    Data statistics property tests
    """
    
    @given(st.integers(min_value=1, max_value=1000))
    def test_record_count_accuracy(self, n: int):
        """
        **Feature: Phase 1.5research-workbench, Property 1: Data Statistics Accuracy**
        
        For any DataFrame with n rows, record_count should equal n
        """
        # Generate test data
        df = generate_ohlcv_dataframe(n)
        
        # Calculate statistics
        stats = calculate_data_statistics(df)
        
        # Verify
        assert stats.record_count == n


class TestStrategyRoundTrip:
    """
    策略保存加载往返测试
    Strategy save-load round trip tests
    """
    
    @given(
        st.text(min_size=1, max_size=10000),
        st.floats(min_value=1000, max_value=1000000)
    )
    def test_strategy_round_trip(self, code: str, capital: float):
        """
        **Feature: Phase 1.5research-workbench, Property 4: Strategy Save-Load Round Trip**
        
        Saving and loading a strategy should preserve all data
        """
        config = StrategyConfig(
            start_date=datetime(2020, 1, 1),
            end_date=datetime(2023, 1, 1),
            initial_capital=capital
        )
        
        # Save
        strategy_id = save_strategy(code, config)
        
        # Load
        loaded_code, loaded_config = load_strategy(strategy_id)
        
        # Verify round trip
        assert loaded_code == code
        assert loaded_config.initial_capital == config.initial_capital
```
