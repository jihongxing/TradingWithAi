"""
MarketData单元测试 / MarketData Unit Tests

测试市场数据契约的创建和验证
Tests market data contract creation and validation
"""
import pytest
from datetime import datetime

from src.core.contracts import MarketData


class TestMarketData:
    """MarketData测试类 / MarketData test class"""
    
    def test_create_market_data(self, sample_market_data_dict: dict):
        """
        测试创建MarketData / Test creating MarketData
        """
        data = MarketData(**sample_market_data_dict)
        
        assert data.symbol == sample_market_data_dict["symbol"]
        assert data.timestamp == sample_market_data_dict["timestamp"]
        assert data.open == sample_market_data_dict["open"]
        assert data.high == sample_market_data_dict["high"]
        assert data.low == sample_market_data_dict["low"]
        assert data.close == sample_market_data_dict["close"]
        assert data.volume == sample_market_data_dict["volume"]
        assert data.source == sample_market_data_dict["source"]
        assert data.version == sample_market_data_dict["version"]
    
    def test_market_data_default_values(self, sample_timestamp: datetime):
        """
        测试MarketData默认值 / Test MarketData default values
        """
        data = MarketData(
            symbol="AAPL",
            timestamp=sample_timestamp,
            open=150.0,
            high=155.0,
            low=149.0,
            close=154.0,
            volume=1000000.0,
        )
        
        assert data.source == ""
        assert data.version == ""
        assert data.extra == {}
    
    def test_market_data_with_extra(self, sample_timestamp: datetime):
        """
        测试MarketData扩展字段 / Test MarketData extra fields
        """
        extra_data = {"turnover": 15000000.0, "vwap": 152.5}
        data = MarketData(
            symbol="AAPL",
            timestamp=sample_timestamp,
            open=150.0,
            high=155.0,
            low=149.0,
            close=154.0,
            volume=1000000.0,
            extra=extra_data,
        )
        
        assert data.extra == extra_data
        assert data.extra["turnover"] == 15000000.0
