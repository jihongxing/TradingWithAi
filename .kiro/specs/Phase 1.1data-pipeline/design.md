# Design Document - Data Pipeline

## Overview

数据管道模块负责从多个数据源获取市场数据，进行清洗、标准化，并通过DVC进行版本化管理。采用适配器模式实现数据源解耦，通过Airflow实现定时调度。

The Data Pipeline module is responsible for fetching market data from multiple sources, cleaning and standardizing it, and managing versions through DVC. It uses the adapter pattern for data source decoupling and Airflow for scheduled execution.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        Data Pipeline Architecture                        │
└─────────────────────────────────────────────────────────────────────────┘

  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │ Data Sources│     │ Adapters    │     │ Pipeline    │     │ Storage     │
  │             │     │             │     │ Engine      │     │             │
  │ • Qlib      │────▶│ QlibAdapter │────▶│             │────▶│ • Parquet   │
  │ • OpenBB    │────▶│ OpenBBAdapt │────▶│ • Fetch     │────▶│ • DVC       │
  │ • Custom    │────▶│ CustomAdapt │────▶│ • Clean     │────▶│ • PostgreSQL│
  └─────────────┘     └─────────────┘     │ • Validate  │     └─────────────┘
                                          │ • Version   │
                                          └─────────────┘
                                                │
                                                ▼
                                          ┌─────────────┐
                                          │ Airflow     │
                                          │ Scheduler   │
                                          └─────────────┘
```

## Components and Interfaces

### 1. DataSourceAdapter (Abstract Interface)

```python
class DataSourceAdapter(ABC):
    """
    数据源适配器抽象接口 / Data Source Adapter Abstract Interface
    所有数据源必须实现此接口 / All data sources must implement this interface
    """
    
    @abstractmethod
    async def fetch_market_data(
        self,
        symbols: List[str],
        start_date: datetime,
        end_date: datetime,
        frequency: str = "1d"
    ) -> pd.DataFrame:
        """获取市场数据 / Fetch market data"""
        pass
    
    @abstractmethod
    async def fetch_symbols(self, market: str) -> List[SymbolInfo]:
        """获取可用标的列表 / Fetch available symbols"""
        pass
    
    @abstractmethod
    async def test_connection(self) -> bool:
        """测试连接 / Test connection"""
        pass
```

### 2. DataPipelineService

```python
class DataPipelineService:
    """
    数据管道服务 / Data Pipeline Service
    协调数据获取、清洗、存储流程 / Coordinate fetch, clean, store workflow
    """
    
    async def run_pipeline(self, config: PipelineConfig) -> PipelineResult
    async def get_data(self, symbol: str, version: str = None) -> pd.DataFrame
    async def list_versions(self, symbol: str) -> List[DataVersion]
    async def get_pipeline_status(self) -> PipelineStatus
```

### 3. DataCleaningService

```python
class DataCleaningService:
    """
    数据清洗服务 / Data Cleaning Service
    """
    
    def fill_missing_values(self, df: pd.DataFrame) -> pd.DataFrame
    def detect_anomalies(self, df: pd.DataFrame) -> List[Anomaly]
    def normalize_timestamps(self, df: pd.DataFrame) -> pd.DataFrame
    def validate_quality(self, df: pd.DataFrame) -> QualityReport
```

### 4. DataVersionService

```python
class DataVersionService:
    """
    数据版本服务 / Data Version Service
    封装DVC操作 / Wrap DVC operations
    """
    
    async def create_version(self, data_path: str, metadata: dict) -> str
    async def checkout_version(self, version: str) -> str
    async def list_versions(self) -> List[DataVersion]
    async def get_version_metadata(self, version: str) -> dict
```


## Data Models

### MarketData (Core Contract)

```python
@dataclass
class MarketData:
    """
    市场数据标准格式 / Standard Market Data Format
    """
    symbol: str
    timestamp: datetime  # UTC
    open: float
    high: float
    low: float
    close: float
    volume: float
    source: str = ""
    version: str = ""
```

### DataSourceConfig

```python
class DataSourceConfig(BaseModel):
    """
    数据源配置 / Data Source Configuration
    """
    source_id: str
    source_type: str  # "qlib" | "openbb" | "custom"
    enabled: bool = True
    credentials: Optional[dict] = None
    symbols: List[str] = []
    markets: List[str] = []
    update_frequency: str = "1d"  # "1d" | "1h" | "realtime"
```

### DataVersion

```python
class DataVersion(BaseModel):
    """
    数据版本信息 / Data Version Info
    """
    version_id: str
    created_at: datetime
    source: str
    symbols_count: int
    start_date: datetime
    end_date: datetime
    row_count: int
    checksum: str
    metadata: dict = {}
```

### PipelineStatus

```python
class PipelineStatus(BaseModel):
    """
    管道状态 / Pipeline Status
    """
    status: str  # "idle" | "running" | "failed" | "completed"
    current_task: Optional[str]
    progress: float  # 0-1
    last_run_at: Optional[datetime]
    last_success_at: Optional[datetime]
    error_message: Optional[str]
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Adapter Loading Consistency
*For any* valid data source configuration, loading the adapter should return an instance of the correct adapter type matching the source_type field.
**Validates: Requirements 1.1**

### Property 2: Data Format Normalization
*For any* data fetched from any supported data source (Qlib, OpenBB), the returned DataFrame should have exactly the standard columns: timestamp, symbol, open, high, low, close, volume.
**Validates: Requirements 1.2, 1.3, 1.4**

### Property 3: Retry Behavior on Failure
*For any* data source that fails, the system should retry exactly 3 times with exponential backoff (delays of 1s, 2s, 4s) before giving up.
**Validates: Requirements 1.5**

### Property 4: Missing Value Handling
*For any* DataFrame with missing values (except leading NaN), after forward-fill processing, there should be no NaN values in the middle or end of the series.
**Validates: Requirements 2.1**

### Property 5: Anomaly Detection Accuracy
*For any* price series where consecutive prices differ by more than 10%, the anomaly detector should flag all such occurrences.
**Validates: Requirements 2.2**

### Property 6: Timestamp Normalization
*For any* timestamp in any timezone, after normalization, the timestamp should be in UTC timezone.
**Validates: Requirements 2.3**

### Property 7: Version Round-Trip Consistency
*For any* data saved with a version tag, requesting that exact version should return identical data (same rows, same values, same checksum).
**Validates: Requirements 3.2**

### Property 8: Version Metadata Completeness
*For any* created data version, the metadata should contain all required fields: source, timestamp range, row count, and checksum.
**Validates: Requirements 3.4, 3.5**

### Property 9: Pipeline Idempotency
*For any* pipeline configuration, running the pipeline twice with the same parameters should produce identical output data.
**Validates: Requirements 4.5**

### Property 10: Incremental Fetch Correctness
*For any* incremental pipeline run, the fetched data should only include records with timestamps after the last successful run timestamp.
**Validates: Requirements 4.2**

### Property 11: Data Source Configuration Persistence
*For any* data source configuration saved, all fields (source_type, credentials, symbols, update_frequency) should be retrievable unchanged.
**Validates: Requirements 5.2**

### Property 12: Symbol Registry Consistency
*For any* symbol query, the returned symbols should be grouped by market and include required metadata (name, sector, listing_date, status).
**Validates: Requirements 6.3, 6.4**


## Error Handling

### Exception Hierarchy

```python
class DataPipelineError(Exception):
    """数据管道基础异常 / Base exception for data pipeline"""
    pass

class DataSourceConnectionError(DataPipelineError):
    """数据源连接失败 / Data source connection failed"""
    pass

class DataValidationError(DataPipelineError):
    """数据验证失败 / Data validation failed"""
    pass

class DataVersionError(DataPipelineError):
    """数据版本操作失败 / Data version operation failed"""
    pass

class DataQualityError(DataPipelineError):
    """数据质量检查失败 / Data quality check failed"""
    pass
```

### Error Handling Strategy

| 错误类型 | 处理策略 | 重试 |
|----------|----------|------|
| ConnectionError | 指数退避重试3次 | Yes |
| ValidationError | 记录日志，跳过该记录 | No |
| QualityError | 暂停管道，发送告警 | No |
| VersionError | 回滚到上一版本 | No |

## Testing Strategy

### Unit Testing (pytest)

- 测试各适配器的列名映射
- 测试数据清洗函数
- 测试异常检测逻辑
- 测试版本元数据生成

### Property-Based Testing (Hypothesis)

使用 `hypothesis` 库进行属性测试：

```python
from hypothesis import given, strategies as st

@given(st.lists(st.floats(min_value=0.01, max_value=1000)))
def test_forward_fill_removes_internal_nans(prices):
    """
    **Feature: data-pipeline, Property 4: Missing Value Handling**
    For any price series with gaps, forward-fill should remove internal NaNs
    """
    # Insert random NaN values
    # Apply forward fill
    # Assert no internal NaN remains
    pass
```

### Integration Testing

- 测试完整管道流程（mock数据源）
- 测试DVC版本创建和检出
- 测试Airflow DAG触发

### Test Configuration

```python
# pytest.ini
[pytest]
asyncio_mode = auto
testpaths = tests
python_files = test_*.py
python_functions = test_*

# 属性测试配置
hypothesis_settings = {
    "max_examples": 100,
    "deadline": None
}
```

## File Structure

```
src/
├── services/
│   └── data_service/
│       ├── __init__.py
│       ├── service.py              # DataPipelineService
│       ├── interfaces.py           # DataSourceAdapter ABC
│       ├── cleaning.py             # DataCleaningService
│       ├── versioning.py           # DataVersionService
│       ├── models.py               # Pydantic models
│       └── exceptions.py           # Custom exceptions
├── adapters/
│   └── data/
│       ├── __init__.py
│       ├── base.py                 # Base adapter
│       ├── qlib_adapter.py         # Qlib implementation
│       ├── openbb_adapter.py       # OpenBB implementation
│       └── registry.py             # Adapter registry
├── pipelines/
│   └── airflow/
│       └── dags/
│           └── data_pipeline_dag.py
└── api/
    └── routes/
        └── data.py                 # Data API endpoints
```
