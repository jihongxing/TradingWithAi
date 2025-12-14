"""
数据相关API模型 / Data-related API Models

定义数据服务相关的请求和响应模型
Defines request and response models for data service
"""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class OHLCVBar(BaseModel):
    """
    K线数据 / OHLCV Bar
    
    表示单根K线的数据结构
    Represents data structure for a single candlestick
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "AAPL",
                "timestamp": "2023-10-27T00:00:00Z",
                "open": 170.50,
                "high": 172.30,
                "low": 169.80,
                "close": 171.20,
                "volume": 50000000.0,
                "adj_close": 171.20
            }
        }
    )
    
    # 标的代码 / Symbol code
    symbol: str = Field(
        ...,
        description="标的代码 / Symbol code"
    )
    
    # 时间戳 / Timestamp
    timestamp: datetime = Field(
        ...,
        description="时间戳(UTC) / Timestamp (UTC)"
    )
    
    # 开盘价 / Open price
    open: float = Field(
        ...,
        ge=0,
        description="开盘价 / Open price"
    )
    
    # 最高价 / High price
    high: float = Field(
        ...,
        ge=0,
        description="最高价 / High price"
    )
    
    # 最低价 / Low price
    low: float = Field(
        ...,
        ge=0,
        description="最低价 / Low price"
    )
    
    # 收盘价 / Close price
    close: float = Field(
        ...,
        ge=0,
        description="收盘价 / Close price"
    )
    
    # 成交量 / Volume
    volume: float = Field(
        ...,
        ge=0,
        description="成交量 / Volume"
    )
    
    # 调整后收盘价 / Adjusted close price
    adj_close: Optional[float] = Field(
        default=None,
        ge=0,
        description="调整后收盘价 / Adjusted close price"
    )


class OHLCVRequest(BaseModel):
    """
    K线数据请求 / OHLCV Data Request
    
    请求K线数据的参数
    Parameters for requesting OHLCV data
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "AAPL",
                "start_date": "2023-01-01",
                "end_date": "2023-12-31",
                "interval": "1d",
                "source": "openbb"
            }
        }
    )
    
    # 标的代码 / Symbol code
    symbol: str = Field(
        ...,
        min_length=1,
        description="标的代码 / Symbol code"
    )
    
    # 开始日期 / Start date
    start_date: datetime = Field(
        ...,
        description="开始日期 / Start date"
    )
    
    # 结束日期 / End date
    end_date: datetime = Field(
        ...,
        description="结束日期 / End date"
    )
    
    # 数据间隔 / Data interval
    interval: str = Field(
        default="1d",
        description="数据间隔 / Data interval (1d/1h/5m等)"
    )
    
    # 数据源 / Data source
    source: str = Field(
        default="openbb",
        description="数据源 / Data source (openbb/qlib)"
    )


class SymbolInfo(BaseModel):
    """
    标的信息 / Symbol Information
    
    描述单个标的的基本信息
    Describes basic information of a single symbol
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "symbol": "AAPL",
                "name": "Apple Inc.",
                "market": "US",
                "asset_type": "stock",
                "exchange": "NASDAQ",
                "currency": "USD",
                "is_active": True
            }
        }
    )
    
    # 标的代码 / Symbol code
    symbol: str = Field(
        ...,
        description="标的代码 / Symbol code"
    )
    
    # 标的名称 / Symbol name
    name: str = Field(
        ...,
        description="标的名称 / Symbol name"
    )
    
    # 市场 / Market
    market: str = Field(
        ...,
        description="市场代码 / Market code (US/CN/HK等)"
    )
    
    # 资产类型 / Asset type
    asset_type: str = Field(
        default="stock",
        description="资产类型 / Asset type (stock/etf/future等)"
    )
    
    # 交易所 / Exchange
    exchange: Optional[str] = Field(
        default=None,
        description="交易所 / Exchange"
    )
    
    # 货币 / Currency
    currency: Optional[str] = Field(
        default=None,
        description="货币 / Currency"
    )
    
    # 是否活跃 / Is active
    is_active: bool = Field(
        default=True,
        description="是否活跃 / Is active"
    )


class SymbolListRequest(BaseModel):
    """
    标的列表请求 / Symbol List Request
    
    请求标的列表的参数
    Parameters for requesting symbol list
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "market": "US",
                "asset_type": "stock",
                "page": 1,
                "page_size": 20
            }
        }
    )
    
    # 市场 / Market
    market: Optional[str] = Field(
        default=None,
        description="市场代码 / Market code"
    )
    
    # 资产类型 / Asset type
    asset_type: Optional[str] = Field(
        default=None,
        description="资产类型 / Asset type"
    )
    
    # 页码 / Page number
    page: int = Field(
        default=1,
        ge=1,
        description="页码 / Page number"
    )
    
    # 每页大小 / Page size
    page_size: int = Field(
        default=20,
        ge=1,
        le=100,
        description="每页记录数 / Records per page"
    )


class DataVersionInfo(BaseModel):
    """
    数据版本信息 / Data Version Information
    
    描述数据版本的详细信息
    Describes detailed information of a data version
    """
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "version_id": "v1.0.0",
                "symbol": "AAPL",
                "start_date": "2023-01-01T00:00:00Z",
                "end_date": "2023-12-31T00:00:00Z",
                "source": "openbb",
                "row_count": 252,
                "file_path": "data/AAPL/2023/v1.0.0.parquet",
                "checksum": "sha256:abc123...",
                "created_at": "2023-12-31T10:30:00Z",
                "metadata": {"interval": "1d"}
            }
        }
    )
    
    # 版本ID / Version ID
    version_id: str = Field(
        ...,
        description="版本ID / Version ID"
    )
    
    # 标的代码 / Symbol code
    symbol: str = Field(
        ...,
        description="标的代码 / Symbol code"
    )
    
    # 开始日期 / Start date
    start_date: datetime = Field(
        ...,
        description="数据开始日期 / Data start date"
    )
    
    # 结束日期 / End date
    end_date: datetime = Field(
        ...,
        description="数据结束日期 / Data end date"
    )
    
    # 数据源 / Data source
    source: str = Field(
        ...,
        description="数据源 / Data source"
    )
    
    # 行数 / Row count
    row_count: int = Field(
        ...,
        ge=0,
        description="数据行数 / Data row count"
    )
    
    # 文件路径 / File path
    file_path: str = Field(
        ...,
        description="文件路径 / File path"
    )
    
    # 校验和 / Checksum
    checksum: str = Field(
        ...,
        description="数据校验和 / Data checksum"
    )
    
    # 创建时间 / Created at
    created_at: datetime = Field(
        ...,
        description="创建时间 / Created at"
    )
    
    # 元数据 / Metadata
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="额外元数据 / Additional metadata"
    )
