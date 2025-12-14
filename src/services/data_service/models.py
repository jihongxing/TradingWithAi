"""
数据服务模型 / Data Service Models
"""
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field, field_validator, ConfigDict


class DataSourceType(str, Enum):
    QLIB = "qlib"
    OPENBB = "openbb"
    YAHOO = "yahoo"
    CUSTOM = "custom"


class PipelineStatusEnum(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"


class MarketDataRecord(BaseModel):
    symbol: str = Field(..., description="标的代码")
    timestamp: datetime = Field(..., description="时间戳(UTC)")
    open: float = Field(..., ge=0, description="开盘价")
    high: float = Field(..., ge=0, description="最高价")
    low: float = Field(..., ge=0, description="最低价")
    close: float = Field(..., ge=0, description="收盘价")
    volume: float = Field(..., ge=0, description="成交量")
    source: str = Field(default="", description="数据源")
    version: str = Field(default="", description="版本")
    extra: Dict[str, Any] = Field(default_factory=dict)
    model_config = ConfigDict(json_schema_extra={"example": {"symbol": "AAPL"}})


class DataSourceConfig(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    name: str = Field(..., min_length=1, max_length=100)
    source_type: DataSourceType
    enabled: bool = Field(default=True)
    priority: int = Field(default=100, ge=1, le=1000)
    connection_params: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    model_config = ConfigDict(json_schema_extra={"example": {"name": "Yahoo"}})


class DataVersion(BaseModel):
    version_id: UUID = Field(default_factory=uuid4)
    version_tag: str
    data_hash: str
    row_count: int = Field(..., ge=0)
    symbols: List[str] = Field(default_factory=list)
    start_date: datetime
    end_date: datetime
    source: str
    file_path: str
    file_size_bytes: int = Field(..., ge=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = None
    description: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)
    model_config = ConfigDict(json_schema_extra={"example": {"version_tag": "v1"}})


class PipelineStatus(BaseModel):
    pipeline_id: UUID = Field(default_factory=uuid4)
    pipeline_name: str
    status: PipelineStatusEnum = Field(default=PipelineStatusEnum.PENDING)
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    progress: float = Field(default=0.0, ge=0.0, le=100.0)
    current_step: str = ""
    total_steps: int = Field(default=0, ge=0)
    error_message: Optional[str] = None
    metrics: Dict[str, Any] = Field(default_factory=dict)
    model_config = ConfigDict(json_schema_extra={"example": {"pipeline_name": "daily"}})
