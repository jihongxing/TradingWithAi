"""
Signal单元测试 / Signal Unit Tests

测试交易信号契约的创建和验证
Tests trading signal contract creation and validation
"""
import pytest
from datetime import datetime
import uuid

from src.core.contracts import Signal


class TestSignal:
    """Signal测试类 / Signal test class"""
    
    def test_create_signal(self, sample_signal_dict: dict):
        """
        测试创建Signal / Test creating Signal
        """
        signal = Signal(**sample_signal_dict)
        
        assert signal.symbol == sample_signal_dict["symbol"]
        assert signal.timestamp == sample_signal_dict["timestamp"]
        assert signal.direction == sample_signal_dict["direction"]
        assert signal.strength == sample_signal_dict["strength"]
        assert signal.confidence == sample_signal_dict["confidence"]
        assert signal.model_id == sample_signal_dict["model_id"]
        assert signal.model_version == sample_signal_dict["model_version"]
    
    def test_signal_auto_generates_id(self, sample_timestamp: datetime):
        """
        测试Signal自动生成ID / Test Signal auto-generates ID
        """
        signal = Signal(
            symbol="AAPL",
            timestamp=sample_timestamp,
            direction=1,
            strength=0.8,
            confidence=0.9,
        )
        
        # 验证signal_id是有效的UUID / Verify signal_id is valid UUID
        assert signal.signal_id is not None
        uuid.UUID(signal.signal_id)  # 如果无效会抛出异常 / Raises if invalid
    
    def test_signal_unique_ids(self, sample_timestamp: datetime):
        """
        测试Signal生成唯一ID / Test Signal generates unique IDs
        """
        signals = [
            Signal(
                symbol="AAPL",
                timestamp=sample_timestamp,
                direction=1,
                strength=0.8,
                confidence=0.9,
            )
            for _ in range(10)
        ]
        
        ids = [s.signal_id for s in signals]
        assert len(ids) == len(set(ids))  # 所有ID应该唯一 / All IDs should be unique
    
    def test_signal_default_values(self, sample_timestamp: datetime):
        """
        测试Signal默认值 / Test Signal default values
        """
        signal = Signal(
            symbol="AAPL",
            timestamp=sample_timestamp,
            direction=1,
            strength=0.8,
            confidence=0.9,
        )
        
        assert signal.model_id == ""
        assert signal.model_version == ""
        assert signal.metadata == {}
    
    def test_signal_directions(self, sample_timestamp: datetime):
        """
        测试Signal方向值 / Test Signal direction values
        """
        for direction in [-1, 0, 1]:
            signal = Signal(
                symbol="AAPL",
                timestamp=sample_timestamp,
                direction=direction,
                strength=0.5,
                confidence=0.5,
            )
            assert signal.direction == direction
