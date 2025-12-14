"""
测试数据和Hypothesis策略 / Test Data and Hypothesis Strategies

提供测试所需的示例数据和属性测试策略
Provides sample data and property-based testing strategies for tests
"""
from datetime import datetime, timedelta
from hypothesis import strategies as st

from src.core.contracts import MarketData, Signal, Order


# =============================================================================
# 示例数据工厂 / Sample Data Factories
# =============================================================================

def create_sample_market_data(
    symbol: str = "AAPL",
    timestamp: datetime = None,
    open_price: float = 150.0,
    high: float = 155.0,
    low: float = 149.0,
    close: float = 154.0,
    volume: float = 1000000.0,
) -> MarketData:
    """
    创建示例市场数据 / Create sample market data
    
    Args:
        symbol: 标的代码 / Symbol code
        timestamp: 时间戳 / Timestamp
        open_price: 开盘价 / Open price
        high: 最高价 / High price
        low: 最低价 / Low price
        close: 收盘价 / Close price
        volume: 成交量 / Volume
        
    Returns:
        MarketData: 市场数据实例 / Market data instance
    """
    return MarketData(
        symbol=symbol,
        timestamp=timestamp or datetime.utcnow(),
        open=open_price,
        high=high,
        low=low,
        close=close,
        volume=volume,
        source="test",
        version="v1.0",
    )


def create_sample_signal(
    symbol: str = "AAPL",
    timestamp: datetime = None,
    direction: int = 1,
    strength: float = 0.8,
    confidence: float = 0.9,
) -> Signal:
    """
    创建示例信号 / Create sample signal
    
    Args:
        symbol: 标的代码 / Symbol code
        timestamp: 时间戳 / Timestamp
        direction: 方向 / Direction
        strength: 强度 / Strength
        confidence: 置信度 / Confidence
        
    Returns:
        Signal: 信号实例 / Signal instance
    """
    return Signal(
        symbol=symbol,
        timestamp=timestamp or datetime.utcnow(),
        direction=direction,
        strength=strength,
        confidence=confidence,
        model_id="test_model",
        model_version="1.0.0",
    )


def create_sample_order(
    symbol: str = "AAPL",
    timestamp: datetime = None,
    side: str = "buy",
    order_type: str = "limit",
    quantity: float = 100.0,
    price: float = 150.0,
) -> Order:
    """
    创建示例订单 / Create sample order
    
    Args:
        symbol: 标的代码 / Symbol code
        timestamp: 时间戳 / Timestamp
        side: 买卖方向 / Side
        order_type: 订单类型 / Order type
        quantity: 数量 / Quantity
        price: 价格 / Price
        
    Returns:
        Order: 订单实例 / Order instance
    """
    return Order(
        symbol=symbol,
        timestamp=timestamp or datetime.utcnow(),
        side=side,
        order_type=order_type,
        quantity=quantity,
        price=price,
        strategy_id="test_strategy",
    )


# =============================================================================
# Hypothesis策略 / Hypothesis Strategies
# =============================================================================

# 标的代码策略 / Symbol strategy
symbol_strategy = st.text(
    alphabet=st.characters(whitelist_categories=("Lu", "Nd"), whitelist_characters="._"),
    min_size=1,
    max_size=20,
).filter(lambda x: len(x.strip()) > 0)

# 时间戳策略 / Timestamp strategy
timestamp_strategy = st.datetimes(
    min_value=datetime(2000, 1, 1),
    max_value=datetime(2030, 12, 31),
)

# 价格策略 / Price strategy
price_strategy = st.floats(min_value=0.01, max_value=1000000.0, allow_nan=False, allow_infinity=False)

# 成交量策略 / Volume strategy
volume_strategy = st.floats(min_value=0.0, max_value=1e12, allow_nan=False, allow_infinity=False)

# 方向策略 / Direction strategy
direction_strategy = st.sampled_from([-1, 0, 1])

# 强度/置信度策略 / Strength/Confidence strategy
probability_strategy = st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False)

# 买卖方向策略 / Side strategy
side_strategy = st.sampled_from(["buy", "sell"])

# 订单类型策略 / Order type strategy
order_type_strategy = st.sampled_from(["market", "limit"])


# MarketData策略 / MarketData strategy
@st.composite
def market_data_strategy(draw):
    """
    生成随机MarketData / Generate random MarketData
    """
    open_price = draw(price_strategy)
    high = draw(st.floats(min_value=open_price, max_value=open_price * 1.5, allow_nan=False, allow_infinity=False))
    low = draw(st.floats(min_value=open_price * 0.5, max_value=open_price, allow_nan=False, allow_infinity=False))
    close = draw(st.floats(min_value=low, max_value=high, allow_nan=False, allow_infinity=False))
    
    return MarketData(
        symbol=draw(symbol_strategy),
        timestamp=draw(timestamp_strategy),
        open=open_price,
        high=high,
        low=low,
        close=close,
        volume=draw(volume_strategy),
        source=draw(st.text(min_size=0, max_size=20)),
        version=draw(st.text(min_size=0, max_size=10)),
    )


# Signal策略 / Signal strategy
@st.composite
def signal_strategy(draw):
    """
    生成随机Signal / Generate random Signal
    """
    return Signal(
        symbol=draw(symbol_strategy),
        timestamp=draw(timestamp_strategy),
        direction=draw(direction_strategy),
        strength=draw(probability_strategy),
        confidence=draw(probability_strategy),
        model_id=draw(st.text(min_size=0, max_size=50)),
        model_version=draw(st.text(min_size=0, max_size=20)),
    )


# Order策略 / Order strategy
@st.composite
def order_strategy(draw):
    """
    生成随机Order / Generate random Order
    """
    order_type = draw(order_type_strategy)
    price = draw(price_strategy) if order_type == "limit" else None
    
    return Order(
        symbol=draw(symbol_strategy),
        timestamp=draw(timestamp_strategy),
        side=draw(side_strategy),
        order_type=order_type,
        quantity=draw(st.floats(min_value=0.01, max_value=1000000.0, allow_nan=False, allow_infinity=False)),
        price=price,
        strategy_id=draw(st.text(min_size=0, max_size=50)),
    )
