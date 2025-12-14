"""
序列化属性测试 / Serialization Property Tests

测试数据契约的序列化/反序列化功能
Tests data contract serialization/deserialization functionality
"""
import pytest
from datetime import datetime
from hypothesis import given, settings

from src.core.contracts import MarketData, Signal, Order
from tests.fixtures.sample_data import (
    market_data_strategy,
    signal_strategy,
    order_strategy,
)


class TestSerializationRoundTrip:
    """
    序列化往返测试 / Serialization Round-Trip Tests
    
    Property 1: Data Contract Serialization Round-Trip
    验证序列化后反序列化能恢复原始数据
    Validates that serialization followed by deserialization recovers original data
    """
    
    @given(market_data=market_data_strategy())
    @settings(max_examples=100)
    @pytest.mark.property
    def test_market_data_round_trip(self, market_data: MarketData):
        """
        测试MarketData序列化往返 / Test MarketData serialization round-trip
        
        Property 1: Data Contract Serialization Round-Trip
        """
        # 序列化 / Serialize
        json_str = market_data.to_json()
        
        # 反序列化 / Deserialize
        restored = MarketData.from_json(json_str)
        
        # 验证字段相等 / Verify fields are equal
        assert restored.symbol == market_data.symbol
        assert restored.timestamp == market_data.timestamp
        assert restored.open == market_data.open
        assert restored.high == market_data.high
        assert restored.low == market_data.low
        assert restored.close == market_data.close
        assert restored.volume == market_data.volume
        assert restored.source == market_data.source
        assert restored.version == market_data.version
    
    @given(signal=signal_strategy())
    @settings(max_examples=100)
    @pytest.mark.property
    def test_signal_round_trip(self, signal: Signal):
        """
        测试Signal序列化往返 / Test Signal serialization round-trip
        
        Property 1: Data Contract Serialization Round-Trip
        """
        # 序列化 / Serialize
        json_str = signal.to_json()
        
        # 反序列化 / Deserialize
        restored = Signal.from_json(json_str)
        
        # 验证字段相等 / Verify fields are equal
        assert restored.signal_id == signal.signal_id
        assert restored.symbol == signal.symbol
        assert restored.timestamp == signal.timestamp
        assert restored.direction == signal.direction
        assert restored.strength == signal.strength
        assert restored.confidence == signal.confidence
        assert restored.model_id == signal.model_id
        assert restored.model_version == signal.model_version
    
    @given(order=order_strategy())
    @settings(max_examples=100)
    @pytest.mark.property
    def test_order_round_trip(self, order: Order):
        """
        测试Order序列化往返 / Test Order serialization round-trip
        
        Property 1: Data Contract Serialization Round-Trip
        """
        # 序列化 / Serialize
        json_str = order.to_json()
        
        # 反序列化 / Deserialize
        restored = Order.from_json(json_str)
        
        # 验证字段相等 / Verify fields are equal
        assert restored.order_id == order.order_id
        assert restored.symbol == order.symbol
        assert restored.timestamp == order.timestamp
        assert restored.side == order.side
        assert restored.order_type == order.order_type
        assert restored.quantity == order.quantity
        assert restored.price == order.price
        assert restored.status == order.status


class TestFieldCompleteness:
    """
    字段完整性测试 / Field Completeness Tests
    
    Property 2: Data Contract Field Completeness
    验证所有必需字段都存在且类型正确
    Validates that all required fields are present with correct types
    """
    
    @given(market_data=market_data_strategy())
    @settings(max_examples=100)
    @pytest.mark.property
    def test_market_data_field_completeness(self, market_data: MarketData):
        """
        测试MarketData字段完整性 / Test MarketData field completeness
        
        Property 2: Data Contract Field Completeness
        """
        # 验证必需字段存在 / Verify required fields exist
        assert hasattr(market_data, 'symbol')
        assert hasattr(market_data, 'timestamp')
        assert hasattr(market_data, 'open')
        assert hasattr(market_data, 'high')
        assert hasattr(market_data, 'low')
        assert hasattr(market_data, 'close')
        assert hasattr(market_data, 'volume')
        
        # 验证类型 / Verify types
        assert isinstance(market_data.symbol, str)
        assert isinstance(market_data.timestamp, datetime)
        assert isinstance(market_data.open, float)
        assert isinstance(market_data.high, float)
        assert isinstance(market_data.low, float)
        assert isinstance(market_data.close, float)
        assert isinstance(market_data.volume, float)
    
    @given(signal=signal_strategy())
    @settings(max_examples=100)
    @pytest.mark.property
    def test_signal_field_completeness(self, signal: Signal):
        """
        测试Signal字段完整性 / Test Signal field completeness
        
        Property 2: Data Contract Field Completeness
        """
        # 验证必需字段存在 / Verify required fields exist
        assert hasattr(signal, 'signal_id')
        assert hasattr(signal, 'symbol')
        assert hasattr(signal, 'timestamp')
        assert hasattr(signal, 'direction')
        assert hasattr(signal, 'strength')
        assert hasattr(signal, 'confidence')
        
        # 验证类型 / Verify types
        assert isinstance(signal.signal_id, str)
        assert isinstance(signal.symbol, str)
        assert isinstance(signal.timestamp, datetime)
        assert isinstance(signal.direction, int)
        assert isinstance(signal.strength, float)
        assert isinstance(signal.confidence, float)
    
    @given(order=order_strategy())
    @settings(max_examples=100)
    @pytest.mark.property
    def test_order_field_completeness(self, order: Order):
        """
        测试Order字段完整性 / Test Order field completeness
        
        Property 2: Data Contract Field Completeness
        """
        # 验证必需字段存在 / Verify required fields exist
        assert hasattr(order, 'order_id')
        assert hasattr(order, 'symbol')
        assert hasattr(order, 'timestamp')
        assert hasattr(order, 'side')
        assert hasattr(order, 'order_type')
        assert hasattr(order, 'quantity')
        assert hasattr(order, 'status')
        
        # 验证类型 / Verify types
        assert isinstance(order.order_id, str)
        assert isinstance(order.symbol, str)
        assert isinstance(order.timestamp, datetime)
        assert isinstance(order.side, str)
        assert isinstance(order.order_type, str)
        assert isinstance(order.quantity, float)
        assert isinstance(order.status, str)


class TestDictSerialization:
    """
    字典序列化测试 / Dictionary Serialization Tests
    """
    
    def test_market_data_to_dict(self, sample_market_data_dict: dict):
        """
        测试MarketData转字典 / Test MarketData to dict
        """
        data = MarketData(**sample_market_data_dict)
        result = data.to_dict()
        
        assert result["symbol"] == sample_market_data_dict["symbol"]
        assert result["open"] == sample_market_data_dict["open"]
        # timestamp应该是ISO格式字符串 / timestamp should be ISO format string
        assert isinstance(result["timestamp"], str)
    
    def test_market_data_from_dict(self, sample_market_data_dict: dict):
        """
        测试从字典创建MarketData / Test creating MarketData from dict
        """
        # 将timestamp转为字符串 / Convert timestamp to string
        dict_with_str_timestamp = sample_market_data_dict.copy()
        dict_with_str_timestamp["timestamp"] = sample_market_data_dict["timestamp"].isoformat()
        
        data = MarketData.from_dict(dict_with_str_timestamp)
        
        assert data.symbol == sample_market_data_dict["symbol"]
        assert data.timestamp == sample_market_data_dict["timestamp"]
