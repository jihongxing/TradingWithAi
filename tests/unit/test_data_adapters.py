"""
数据适配器单元测试 / Data Adapter Unit Tests

测试数据源适配器的功能
Tests data source adapter functionality
"""

from datetime import datetime, timedelta

import pandas as pd
import pytest

from src.adapters.data.base import AdapterConfig, DataSourceAdapter
from src.adapters.data.registry import AdapterRegistry, register_adapter
from src.adapters.data.openbb_adapter import OpenBBAdapterConfig, OpenBBDataAdapter
from src.adapters.data.qlib_adapter import QlibAdapterConfig, QlibDataAdapter


class TestAdapterConfig:
    """适配器配置测试 / Adapter configuration tests"""
    
    def test_default_config(self):
        """测试默认配置 / Test default configuration"""
        config = AdapterConfig()
        
        assert config.mock_mode is False
        assert config.max_retries == 3
        assert config.retry_delay == 1.0
        assert config.timeout == 30.0
    
    def test_custom_config(self):
        """测试自定义配置 / Test custom configuration"""
        config = AdapterConfig(
            mock_mode=True,
            max_retries=5,
            retry_delay=2.0,
            timeout=60.0
        )
        
        assert config.mock_mode is True
        assert config.max_retries == 5
        assert config.retry_delay == 2.0
        assert config.timeout == 60.0


class TestAdapterRegistry:
    """适配器注册表测试 / Adapter registry tests"""
    
    def test_singleton_pattern(self):
        """测试单例模式 / Test singleton pattern"""
        registry1 = AdapterRegistry()
        registry2 = AdapterRegistry()
        
        assert registry1 is registry2
    
    def test_register_and_get_adapter(self):
        """测试注册和获取适配器 / Test register and get adapter"""
        # OpenBB和Qlib适配器已通过装饰器注册 / OpenBB and Qlib adapters registered via decorator
        assert AdapterRegistry.is_registered("openbb")
        assert AdapterRegistry.is_registered("qlib")
        
        # 获取适配器 / Get adapter
        adapter = AdapterRegistry.get("openbb")
        assert isinstance(adapter, OpenBBDataAdapter)
    
    def test_get_nonexistent_adapter(self):
        """测试获取不存在的适配器 / Test getting nonexistent adapter"""
        with pytest.raises(KeyError):
            AdapterRegistry.get("nonexistent_adapter")
    
    def test_list_adapters(self):
        """测试列出适配器 / Test listing adapters"""
        adapters = AdapterRegistry.list_adapters()
        
        assert "openbb" in adapters
        assert "qlib" in adapters


class TestOpenBBAdapter:
    """OpenBB适配器测试 / OpenBB adapter tests"""
    
    @pytest.fixture
    def mock_adapter(self):
        """创建模拟模式适配器 / Create mock mode adapter"""
        config = OpenBBAdapterConfig(mock_mode=True)
        return OpenBBDataAdapter(config=config)
    
    @pytest.mark.asyncio
    async def test_fetch_market_data_mock(self, mock_adapter):
        """测试模拟模式获取数据 / Test fetching data in mock mode"""
        start_date = datetime(2023, 1, 1)
        end_date = datetime(2023, 1, 31)
        
        async with mock_adapter:
            df = await mock_adapter.fetch_market_data(
                symbol="AAPL",
                start_date=start_date,
                end_date=end_date
            )
        
        # 验证返回DataFrame / Verify returned DataFrame
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
        
        # 验证必需列 / Verify required columns
        required_cols = ["timestamp", "open", "high", "low", "close", "volume"]
        for col in required_cols:
            assert col in df.columns
        
        # 验证数据有效性 / Verify data validity
        assert (df["open"] > 0).all()
        assert (df["high"] >= df["low"]).all()
        assert (df["volume"] >= 0).all()
    
    @pytest.mark.asyncio
    async def test_fetch_symbols_mock(self, mock_adapter):
        """测试模拟模式获取标的列表 / Test fetching symbols in mock mode"""
        async with mock_adapter:
            symbols = await mock_adapter.fetch_symbols()
        
        assert isinstance(symbols, list)
        assert len(symbols) > 0
        
        # 验证标的信息结构 / Verify symbol info structure
        for symbol in symbols:
            assert "symbol" in symbol
            assert "name" in symbol
            assert "market" in symbol
    
    @pytest.mark.asyncio
    async def test_fetch_symbols_filtered(self, mock_adapter):
        """测试筛选标的列表 / Test filtering symbols"""
        async with mock_adapter:
            # 按市场筛选 / Filter by market
            us_symbols = await mock_adapter.fetch_symbols(market="US")
            assert all(s["market"] == "US" for s in us_symbols)
            
            # 按资产类型筛选 / Filter by asset type
            etf_symbols = await mock_adapter.fetch_symbols(asset_type="etf")
            assert all(s["asset_type"] == "etf" for s in etf_symbols)
    
    @pytest.mark.asyncio
    async def test_test_connection_mock(self, mock_adapter):
        """测试模拟模式连接测试 / Test connection test in mock mode"""
        async with mock_adapter:
            result = await mock_adapter.test_connection()
        
        assert result is True


class TestQlibAdapter:
    """Qlib适配器测试 / Qlib adapter tests"""
    
    @pytest.fixture
    def mock_adapter(self):
        """创建模拟模式适配器 / Create mock mode adapter"""
        config = QlibAdapterConfig(mock_mode=True)
        return QlibDataAdapter(config=config)
    
    @pytest.mark.asyncio
    async def test_fetch_market_data_mock(self, mock_adapter):
        """测试模拟模式获取数据 / Test fetching data in mock mode"""
        start_date = datetime(2023, 1, 1)
        end_date = datetime(2023, 1, 31)
        
        async with mock_adapter:
            df = await mock_adapter.fetch_market_data(
                symbol="000001.SZ",
                start_date=start_date,
                end_date=end_date
            )
        
        # 验证返回DataFrame / Verify returned DataFrame
        assert isinstance(df, pd.DataFrame)
        assert not df.empty
        
        # 验证必需列 / Verify required columns
        required_cols = ["timestamp", "open", "high", "low", "close", "volume"]
        for col in required_cols:
            assert col in df.columns
    
    @pytest.mark.asyncio
    async def test_fetch_symbols_mock(self, mock_adapter):
        """测试模拟模式获取标的列表 / Test fetching symbols in mock mode"""
        async with mock_adapter:
            symbols = await mock_adapter.fetch_symbols()
        
        assert isinstance(symbols, list)
        assert len(symbols) > 0
        
        # 验证A股标的格式 / Verify A-share symbol format
        for symbol in symbols:
            assert "symbol" in symbol
            # A股标的应包含.SZ或.SH / A-share symbols should contain .SZ or .SH
            assert ".SZ" in symbol["symbol"] or ".SH" in symbol["symbol"]
    
    @pytest.mark.asyncio
    async def test_test_connection_mock(self, mock_adapter):
        """测试模拟模式连接测试 / Test connection test in mock mode"""
        async with mock_adapter:
            result = await mock_adapter.test_connection()
        
        assert result is True


class TestDataSourceAdapterBase:
    """数据源适配器基类测试 / Data source adapter base class tests"""
    
    @pytest.fixture
    def mock_adapter(self):
        """创建模拟适配器 / Create mock adapter"""
        config = OpenBBAdapterConfig(mock_mode=True)
        return OpenBBDataAdapter(config=config)
    
    def test_normalize_columns(self, mock_adapter):
        """测试列名标准化 / Test column normalization"""
        # 创建带有非标准列名的DataFrame / Create DataFrame with non-standard column names
        df = pd.DataFrame({
            "Date": pd.date_range("2023-01-01", periods=5),
            "Open": [100, 101, 102, 103, 104],
            "High": [105, 106, 107, 108, 109],
            "Low": [95, 96, 97, 98, 99],
            "Close": [102, 103, 104, 105, 106],
            "Volume": [1000, 1100, 1200, 1300, 1400],
        })
        
        normalized = mock_adapter.normalize_columns(df)
        
        # 验证列名已标准化 / Verify columns are normalized
        assert "timestamp" in normalized.columns
        assert "open" in normalized.columns
        assert "high" in normalized.columns
        assert "low" in normalized.columns
        assert "close" in normalized.columns
        assert "volume" in normalized.columns
    
    def test_validate_data_valid(self, mock_adapter):
        """测试有效数据验证 / Test valid data validation"""
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=5),
            "open": [100, 101, 102, 103, 104],
            "high": [105, 106, 107, 108, 109],
            "low": [95, 96, 97, 98, 99],
            "close": [102, 103, 104, 105, 106],
            "volume": [1000, 1100, 1200, 1300, 1400],
        })
        
        result = mock_adapter.validate_data(df)
        assert result is True
    
    def test_validate_data_missing_columns(self, mock_adapter):
        """测试缺少列的数据验证 / Test validation with missing columns"""
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=5),
            "open": [100, 101, 102, 103, 104],
            # 缺少其他列 / Missing other columns
        })
        
        with pytest.raises(ValueError, match="缺少必需列"):
            mock_adapter.validate_data(df)
    
    def test_validate_data_negative_prices(self, mock_adapter):
        """测试负价格数据验证 / Test validation with negative prices"""
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=5),
            "open": [100, -101, 102, 103, 104],  # 负值 / Negative value
            "high": [105, 106, 107, 108, 109],
            "low": [95, 96, 97, 98, 99],
            "close": [102, 103, 104, 105, 106],
            "volume": [1000, 1100, 1200, 1300, 1400],
        })
        
        with pytest.raises(ValueError, match="包含负值"):
            mock_adapter.validate_data(df)
    
    def test_validate_data_invalid_ohlc(self, mock_adapter):
        """测试无效OHLC关系 / Test invalid OHLC relationship"""
        df = pd.DataFrame({
            "timestamp": pd.date_range("2023-01-01", periods=5),
            "open": [100, 101, 102, 103, 104],
            "high": [90, 91, 92, 93, 94],  # high < low，无效 / high < low, invalid
            "low": [95, 96, 97, 98, 99],
            "close": [102, 103, 104, 105, 106],
            "volume": [1000, 1100, 1200, 1300, 1400],
        })
        
        with pytest.raises(ValueError, match="最高价小于最低价"):
            mock_adapter.validate_data(df)
    
    def test_validate_data_empty_dataframe(self, mock_adapter):
        """测试空DataFrame验证 / Test empty DataFrame validation"""
        df = pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])
        
        with pytest.raises(ValueError, match="DataFrame为空"):
            mock_adapter.validate_data(df)
