"""
pytest配置 / pytest Configuration

提供测试所需的fixtures和配置
Provides fixtures and configuration for tests
"""
import pytest
import asyncio
from datetime import datetime
from typing import Generator

# 配置异步测试 / Configure async tests
@pytest.fixture(scope="session")
def event_loop() -> Generator[asyncio.AbstractEventLoop, None, None]:
    """
    创建事件循环 / Create event loop
    
    为整个测试会话提供单一事件循环
    Provides a single event loop for the entire test session
    """
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_timestamp() -> datetime:
    """
    提供示例时间戳 / Provide sample timestamp
    
    Returns:
        datetime: 固定的UTC时间戳 / Fixed UTC timestamp
    """
    return datetime(2024, 1, 15, 10, 30, 0)


@pytest.fixture
def sample_symbol() -> str:
    """
    提供示例标的代码 / Provide sample symbol
    
    Returns:
        str: 标的代码 / Symbol code
    """
    return "AAPL"


@pytest.fixture
def sample_market_data_dict(sample_symbol: str, sample_timestamp: datetime) -> dict:
    """
    提供示例市场数据字典 / Provide sample market data dictionary
    
    Args:
        sample_symbol: 标的代码 / Symbol code
        sample_timestamp: 时间戳 / Timestamp
        
    Returns:
        dict: 市场数据字典 / Market data dictionary
    """
    return {
        "symbol": sample_symbol,
        "timestamp": sample_timestamp,
        "open": 150.0,
        "high": 155.0,
        "low": 149.0,
        "close": 154.0,
        "volume": 1000000.0,
        "source": "test",
        "version": "v1.0",
    }


@pytest.fixture
def sample_signal_dict(sample_symbol: str, sample_timestamp: datetime) -> dict:
    """
    提供示例信号字典 / Provide sample signal dictionary
    
    Args:
        sample_symbol: 标的代码 / Symbol code
        sample_timestamp: 时间戳 / Timestamp
        
    Returns:
        dict: 信号字典 / Signal dictionary
    """
    return {
        "symbol": sample_symbol,
        "timestamp": sample_timestamp,
        "direction": 1,
        "strength": 0.8,
        "confidence": 0.9,
        "model_id": "test_model",
        "model_version": "1.0.0",
    }


@pytest.fixture
def sample_order_dict(sample_symbol: str, sample_timestamp: datetime) -> dict:
    """
    提供示例订单字典 / Provide sample order dictionary
    
    Args:
        sample_symbol: 标的代码 / Symbol code
        sample_timestamp: 时间戳 / Timestamp
        
    Returns:
        dict: 订单字典 / Order dictionary
    """
    return {
        "symbol": sample_symbol,
        "timestamp": sample_timestamp,
        "side": "buy",
        "order_type": "limit",
        "quantity": 100.0,
        "price": 150.0,
        "strategy_id": "test_strategy",
    }
