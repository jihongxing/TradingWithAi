"""
数据服务单元测试 / Data Service Unit Tests

测试数据服务层的功能
Tests data service layer functionality
"""

from datetime import datetime
from pathlib import Path
from uuid import uuid4

import pandas as pd
import pytest

from src.services.data_service.models import (
    DataSourceType,
    DataVersion,
    DataSourceConfig,
    MarketDataRecord,
    PipelineStatus,
    PipelineStatusEnum,
)
from src.services.data_service.versioning import DataVersionService
from src.services.data_service.exceptions import (
    DataPipelineError,
    DataSourceConnectionError,
    DataValidationError,
    DataQualityError,
)


class TestMarketDataRecord:
    """市场数据记录测试 / Market data record tests"""
    
    def test_valid_record(self):
        """测试有效记录 / Test valid record"""
        record = MarketDataRecord(
            symbol="AAPL",
            timestamp=datetime(2023, 1, 1),
            open=100.0,
            high=105.0,
            low=95.0,
            close=102.0,
            volume=1000000.0,
            source="openbb"
        )
        assert record.symbol == "AAPL"
        assert record.open == 100.0
        assert record.source == "openbb"
    
    def test_record_with_extra(self):
        """测试带额外字段的记录 / Test record with extra fields"""
        record = MarketDataRecord(
            symbol="AAPL",
            timestamp=datetime(2023, 1, 1),
            open=100.0,
            high=105.0,
            low=95.0,
            close=102.0,
            volume=1000000.0,
            extra={"adj_close": 101.5}
        )
        assert record.extra["adj_close"] == 101.5


class TestDataSourceConfig:
    """数据源配置测试 / Data source config tests"""
    
    def test_config_creation(self):
        """测试创建配置 / Test creating config"""
        config = DataSourceConfig(
            name="OpenBB",
            source_type=DataSourceType.OPENBB,
            enabled=True,
            priority=100
        )
        assert config.name == "OpenBB"
        assert config.source_type == DataSourceType.OPENBB
        assert config.enabled is True
    
    def test_config_with_connection_params(self):
        """测试带连接参数的配置 / Test config with connection params"""
        config = DataSourceConfig(
            name="Custom",
            source_type=DataSourceType.CUSTOM,
            connection_params={"api_key": "test_key"}
        )
        assert config.connection_params["api_key"] == "test_key"


class TestDataVersionService:
    """数据版本服务测试 / Data version service tests"""
    
    @pytest.fixture
    def version_service(self, tmp_path):
        """创建版本服务实例 / Create version service instance"""
        return DataVersionService(data_dir=str(tmp_path), use_dvc=False)
    
    @pytest.fixture
    def sample_df(self):
        """创建示例数据 / Create sample data"""
        return pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=10, freq="D"),
            "symbol": ["AAPL"] * 10,
            "open": [100.0 + i for i in range(10)],
            "high": [105.0 + i for i in range(10)],
            "low": [95.0 + i for i in range(10)],
            "close": [102.0 + i for i in range(10)],
            "volume": [1000.0 + i * 100 for i in range(10)],
        })
    
    @pytest.mark.asyncio
    async def test_create_version(self, version_service, sample_df):
        """测试创建版本 / Test creating version"""
        version = await version_service.create_version(
            df=sample_df,
            version_tag="v20231001_120000",
            source="openbb",
            description="Test version"
        )
        assert version is not None
        assert version.version_tag == "v20231001_120000"
        assert version.row_count == 10
        assert version.source == "openbb"
        assert "AAPL" in version.symbols
    
    @pytest.mark.asyncio
    async def test_checkout_version(self, version_service, sample_df):
        """测试检出版本 / Test checking out version"""
        await version_service.create_version(
            df=sample_df,
            version_tag="v20231001_120000",
            source="openbb"
        )
        loaded_df = await version_service.checkout_version("v20231001_120000")
        assert loaded_df is not None
        assert len(loaded_df) == len(sample_df)
    
    @pytest.mark.asyncio
    async def test_checkout_nonexistent_version(self, version_service):
        """测试检出不存在的版本 / Test checking out nonexistent version"""
        with pytest.raises(DataPipelineError):
            await version_service.checkout_version("nonexistent_version")
    
    @pytest.mark.asyncio
    async def test_list_versions(self, version_service, sample_df):
        """测试列出版本 / Test listing versions"""
        await version_service.create_version(
            df=sample_df,
            version_tag="v20231001_120000",
            source="openbb"
        )
        await version_service.create_version(
            df=sample_df,
            version_tag="v20231002_120000",
            source="openbb"
        )
        versions = await version_service.list_versions()
        assert len(versions) >= 2
    
    @pytest.mark.asyncio
    async def test_get_version_metadata(self, version_service, sample_df):
        """测试获取版本元数据 / Test getting version metadata"""
        await version_service.create_version(
            df=sample_df,
            version_tag="v20231001_120000",
            source="openbb",
            description="Test version"
        )
        metadata = await version_service.get_version_metadata("v20231001_120000")
        assert metadata is not None
        assert metadata.version_tag == "v20231001_120000"
    
    @pytest.mark.asyncio
    async def test_version_hash_calculation(self, version_service, sample_df):
        """测试版本哈希计算 / Test version hash calculation"""
        version = await version_service.create_version(
            df=sample_df,
            version_tag="v20231001_120000",
            source="openbb"
        )
        assert version.data_hash is not None
        assert version.data_hash.startswith("sha256:")


class TestDataVersion:
    """数据版本模型测试 / Data version model tests"""
    
    def test_data_version_creation(self):
        """测试创建数据版本 / Test creating data version"""
        version = DataVersion(
            version_id=uuid4(),
            version_tag="v20231001_120000",
            data_hash="sha256:abc123",
            row_count=100,
            symbols=["AAPL", "MSFT"],
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 12, 31),
            source="openbb",
            file_path="data/v20231001_120000.parquet",
            file_size_bytes=1024,
            created_at=datetime.now()
        )
        assert version.version_tag == "v20231001_120000"
        assert version.row_count == 100


class TestPipelineStatus:
    """管道状态测试 / Pipeline status tests"""
    
    def test_pipeline_status_creation(self):
        """测试创建管道状态 / Test creating pipeline status"""
        status = PipelineStatus(
            pipeline_name="daily_data_pipeline",
            status=PipelineStatusEnum.RUNNING,
            progress=50.0,
            current_step="fetching_data",
            total_steps=4
        )
        assert status.pipeline_name == "daily_data_pipeline"
        assert status.status == PipelineStatusEnum.RUNNING


class TestDataServiceExceptions:
    """数据服务异常测试 / Data service exception tests"""
    
    def test_data_pipeline_error(self):
        """测试数据管道错误 / Test data pipeline error"""
        error = DataPipelineError("处理失败", step="create_version")
        assert "处理失败" in str(error)
    
    def test_data_source_connection_error(self):
        """测试数据源连接错误 / Test data source connection error"""
        error = DataSourceConnectionError("连接超时", source_type="openbb", source_name="test")
        assert "连接超时" in str(error)
    
    def test_data_validation_error(self):
        """测试数据验证错误 / Test data validation error"""
        error = DataValidationError("缺少必需列", field="symbol")
        assert "缺少必需列" in str(error)
    
    def test_data_quality_error(self):
        """测试数据质量错误 / Test data quality error"""
        error = DataQualityError("质量检查失败", quality_score=0.5, threshold=0.8)
        assert "质量检查失败" in str(error)


class TestDataSourceType:
    """数据源类型测试 / Data source type tests"""
    
    def test_data_source_types(self):
        """测试数据源类型枚举 / Test data source type enum"""
        assert DataSourceType.OPENBB.value == "openbb"
        assert DataSourceType.QLIB.value == "qlib"
