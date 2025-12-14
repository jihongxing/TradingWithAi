"""
数据清洗服务单元测试 / Data Cleaning Service Unit Tests

测试数据清洗和验证功能
Tests data cleaning and validation functionality
"""

from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from src.services.data_service.cleaning import DataCleaningService
from src.services.data_service.exceptions import DataQualityError


class TestDataCleaningService:
    """数据清洗服务测试 / Data cleaning service tests"""
    
    @pytest.fixture
    def cleaning_service(self):
        """创建清洗服务实例 / Create cleaning service instance"""
        return DataCleaningService()
    
    @pytest.fixture
    def valid_df(self):
        """创建有效的测试数据 / Create valid test data"""
        return pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=10, freq="D"),
            "open": [100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0],
            "high": [105.0, 106.0, 107.0, 108.0, 109.0, 110.0, 111.0, 112.0, 113.0, 114.0],
            "low": [95.0, 96.0, 97.0, 98.0, 99.0, 100.0, 101.0, 102.0, 103.0, 104.0],
            "close": [102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0, 110.0, 111.0],
            "volume": [1000.0, 1100.0, 1200.0, 1300.0, 1400.0, 1500.0, 1600.0, 1700.0, 1800.0, 1900.0],
        })
    
    @pytest.mark.asyncio
    async def test_clean_valid_data(self, cleaning_service, valid_df):
        """测试清洗有效数据 / Test cleaning valid data"""
        result = await cleaning_service.clean_data(valid_df)
        
        assert isinstance(result, pd.DataFrame)
        assert len(result) == len(valid_df)
    
    @pytest.mark.asyncio
    async def test_clean_with_missing_values(self, cleaning_service):
        """测试清洗含缺失值的数据 / Test cleaning data with missing values"""
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=5, freq="D"),
            "open": [100.0, np.nan, 102.0, 103.0, 104.0],
            "high": [105.0, 106.0, np.nan, 108.0, 109.0],
            "low": [95.0, 96.0, 97.0, np.nan, 99.0],
            "close": [102.0, 103.0, 104.0, 105.0, np.nan],
            "volume": [1000.0, 1100.0, 1200.0, 1300.0, 1400.0],
        })
        
        result = await cleaning_service.clean_data(df, fill_missing=True)
        
        assert isinstance(result, pd.DataFrame)
        # 验证缺失值已被填充 / Verify missing values are filled
        assert not result[["open", "high", "low", "close"]].isnull().any().any()
    
    @pytest.mark.asyncio
    async def test_clean_empty_dataframe(self, cleaning_service):
        """测试清洗空DataFrame / Test cleaning empty DataFrame"""
        df = pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
        
        result = await cleaning_service.clean_data(df)
        
        assert isinstance(result, pd.DataFrame)
        assert result.empty
    
    @pytest.mark.asyncio
    async def test_fill_missing_values(self, cleaning_service):
        """测试填充缺失值 / Test filling missing values"""
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=5, freq="D"),
            "open": [100.0, np.nan, np.nan, 103.0, 104.0],
            "high": [105.0, 106.0, 107.0, 108.0, 109.0],
            "low": [95.0, 96.0, 97.0, 98.0, 99.0],
            "close": [102.0, 103.0, 104.0, 105.0, 106.0],
            "volume": [1000.0, 1100.0, 1200.0, 1300.0, 1400.0],
        })
        
        result = await cleaning_service.fill_missing_values(df)
        
        assert not result["open"].isnull().any()
    
    @pytest.mark.asyncio
    async def test_detect_anomalies(self, cleaning_service):
        """测试检测异常值 / Test detecting anomalies"""
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=5, freq="D"),
            "open": [100.0, 101.0, 102.0, 103.0, 104.0],
            "high": [105.0, 106.0, 107.0, 108.0, 109.0],
            "low": [95.0, 96.0, 97.0, 98.0, 99.0],
            "close": [100.0, 101.0, 150.0, 103.0, 104.0],  # 第三个值是异常跳跃 / Third value is anomaly jump
            "volume": [1000.0, 1100.0, 1200.0, 1300.0, 1400.0],
        })
        
        anomalies = await cleaning_service.detect_anomalies(df, threshold=0.1)
        
        assert isinstance(anomalies, pd.DataFrame)
        # 应该检测到异常 / Should detect anomaly
        assert len(anomalies) > 0
    
    @pytest.mark.asyncio
    async def test_detect_anomalies_no_anomalies(self, cleaning_service, valid_df):
        """测试无异常数据 / Test data without anomalies"""
        anomalies = await cleaning_service.detect_anomalies(valid_df)
        
        # 正常数据应该没有或很少异常 / Normal data should have no or few anomalies
        assert isinstance(anomalies, pd.DataFrame)
    
    @pytest.mark.asyncio
    async def test_normalize_timestamps(self, cleaning_service):
        """测试时间戳标准化 / Test timestamp normalization"""
        df = pd.DataFrame({
            "timestamp": ["2023-01-01", "2023-01-02", "2023-01-03"],
            "close": [100.0, 101.0, 102.0],
        })
        
        result = await cleaning_service.normalize_timestamps(df)
        
        assert pd.api.types.is_datetime64_any_dtype(result["timestamp"])
    
    @pytest.mark.asyncio
    async def test_validate_quality_valid_data(self, cleaning_service, valid_df):
        """测试有效数据的质量验证 / Test quality validation for valid data"""
        report = await cleaning_service.validate_quality(valid_df)
        
        assert isinstance(report, dict)
        assert "passed" in report
        assert "quality_score" in report
        assert report["quality_score"] > 0
    
    @pytest.mark.asyncio
    async def test_validate_quality_with_missing(self, cleaning_service):
        """测试含缺失值数据的质量验证 / Test quality validation for data with missing values"""
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=10, freq="D"),
            "open": [100.0, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan],
            "high": [105.0, 106.0, 107.0, 108.0, 109.0, 110.0, 111.0, 112.0, 113.0, 114.0],
            "low": [95.0, 96.0, 97.0, 98.0, 99.0, 100.0, 101.0, 102.0, 103.0, 104.0],
            "close": [102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0, 110.0, 111.0],
            "volume": [1000.0, 1100.0, 1200.0, 1300.0, 1400.0, 1500.0, 1600.0, 1700.0, 1800.0, 1900.0],
        })
        
        report = await cleaning_service.validate_quality(df)
        
        assert report["missing_rate"] > 0
    
    @pytest.mark.asyncio
    async def test_validate_quality_raise_on_failure(self, cleaning_service):
        """测试质量验证失败时抛出异常 / Test raising exception on quality validation failure"""
        # 创建高缺失率数据 / Create data with high missing rate
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=10, freq="D"),
            "open": [np.nan] * 10,
            "high": [np.nan] * 10,
            "low": [np.nan] * 10,
            "close": [np.nan] * 10,
            "volume": [np.nan] * 10,
        })
        
        with pytest.raises(DataQualityError):
            await cleaning_service.validate_quality(df, raise_on_failure=True)
    
    @pytest.mark.asyncio
    async def test_validate_quality_empty_df(self, cleaning_service):
        """测试空DataFrame的质量验证 / Test quality validation for empty DataFrame"""
        df = pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
        
        report = await cleaning_service.validate_quality(df)
        
        assert report["passed"] is True
        assert report["row_count"] == 0
    
    @pytest.mark.asyncio
    async def test_get_quality_metrics(self, cleaning_service, valid_df):
        """测试获取质量指标 / Test getting quality metrics"""
        metrics = await cleaning_service.get_quality_metrics(valid_df)
        
        assert isinstance(metrics, dict)
        assert "completeness" in metrics
        assert "consistency" in metrics
        assert "validity" in metrics
        assert "overall" in metrics
        
        # 有效数据应该有高质量分数 / Valid data should have high quality scores
        assert metrics["completeness"] > 0.9
        assert metrics["consistency"] > 0.9
        assert metrics["validity"] > 0.9
    
    @pytest.mark.asyncio
    async def test_get_quality_metrics_empty_df(self, cleaning_service):
        """测试空DataFrame的质量指标 / Test quality metrics for empty DataFrame"""
        df = pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
        
        metrics = await cleaning_service.get_quality_metrics(df)
        
        assert metrics["overall"] == 1.0
    
    @pytest.mark.asyncio
    async def test_clean_with_symbol_column(self, cleaning_service):
        """测试带symbol列的数据清洗 / Test cleaning data with symbol column"""
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=6, freq="D").tolist() * 1,
            "symbol": ["AAPL"] * 3 + ["MSFT"] * 3,
            "open": [100.0, np.nan, 102.0, 200.0, np.nan, 202.0],
            "high": [105.0, 106.0, 107.0, 205.0, 206.0, 207.0],
            "low": [95.0, 96.0, 97.0, 195.0, 196.0, 197.0],
            "close": [102.0, 103.0, 104.0, 202.0, 203.0, 204.0],
            "volume": [1000.0, 1100.0, 1200.0, 2000.0, 2100.0, 2200.0],
        })
        
        result = await cleaning_service.fill_missing_values(df)
        
        assert not result["open"].isnull().any()


class TestDataCleaningServiceConfig:
    """数据清洗服务配置测试 / Data cleaning service configuration tests"""
    
    def test_default_config(self):
        """测试默认配置 / Test default configuration"""
        service = DataCleaningService()
        
        assert service.price_jump_threshold == 0.10
        assert service.missing_rate_threshold == 0.05
        assert service.anomaly_rate_threshold == 0.01
    
    def test_custom_config(self):
        """测试自定义配置 / Test custom configuration"""
        service = DataCleaningService(
            price_jump_threshold=0.15,
            missing_rate_threshold=0.10,
            anomaly_rate_threshold=0.02
        )
        
        assert service.price_jump_threshold == 0.15
        assert service.missing_rate_threshold == 0.10
        assert service.anomaly_rate_threshold == 0.02
