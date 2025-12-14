"""
Order单元测试 / Order Unit Tests

测试订单契约的创建和验证
Tests order contract creation and validation
"""
import pytest
from datetime import datetime
import uuid

from src.core.contracts import Order


class TestOrder:
    """Order测试类 / Order test class"""
    
    def test_create_order(self, sample_order_dict: dict):
        """
        测试创建Order / Test creating Order
        """
        order = Order(**sample_order_dict)
        
        assert order.symbol == sample_order_dict["symbol"]
        assert order.timestamp == sample_order_dict["timestamp"]
        assert order.side == sample_order_dict["side"]
        assert order.order_type == sample_order_dict["order_type"]
        assert order.quantity == sample_order_dict["quantity"]
        assert order.price == sample_order_dict["price"]
        assert order.strategy_id == sample_order_dict["strategy_id"]
    
    def test_order_auto_generates_id(self, sample_timestamp: datetime):
        """
        测试Order自动生成ID / Test Order auto-generates ID
        """
        order = Order(
            symbol="AAPL",
            timestamp=sample_timestamp,
            side="buy",
            order_type="limit",
            quantity=100.0,
            price=150.0,
        )
        
        # 验证order_id是有效的UUID / Verify order_id is valid UUID
        assert order.order_id is not None
        uuid.UUID(order.order_id)  # 如果无效会抛出异常 / Raises if invalid
    
    def test_order_unique_ids(self, sample_timestamp: datetime):
        """
        测试Order生成唯一ID / Test Order generates unique IDs
        """
        orders = [
            Order(
                symbol="AAPL",
                timestamp=sample_timestamp,
                side="buy",
                order_type="limit",
                quantity=100.0,
                price=150.0,
            )
            for _ in range(10)
        ]
        
        ids = [o.order_id for o in orders]
        assert len(ids) == len(set(ids))  # 所有ID应该唯一 / All IDs should be unique
    
    def test_order_default_values(self, sample_timestamp: datetime):
        """
        测试Order默认值 / Test Order default values
        """
        order = Order(
            symbol="AAPL",
            timestamp=sample_timestamp,
            side="buy",
            order_type="market",
            quantity=100.0,
        )
        
        assert order.price is None
        assert order.status == "pending"
        assert order.filled_quantity == 0.0
        assert order.filled_price == 0.0
        assert order.strategy_id == ""
        assert order.signal_id == ""
    
    def test_order_sides(self, sample_timestamp: datetime):
        """
        测试Order买卖方向 / Test Order sides
        """
        for side in ["buy", "sell"]:
            order = Order(
                symbol="AAPL",
                timestamp=sample_timestamp,
                side=side,
                order_type="market",
                quantity=100.0,
            )
            assert order.side == side
    
    def test_order_types(self, sample_timestamp: datetime):
        """
        测试Order订单类型 / Test Order types
        """
        for order_type in ["market", "limit"]:
            order = Order(
                symbol="AAPL",
                timestamp=sample_timestamp,
                side="buy",
                order_type=order_type,
                quantity=100.0,
                price=150.0 if order_type == "limit" else None,
            )
            assert order.order_type == order_type
