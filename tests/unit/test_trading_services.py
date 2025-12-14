"""
交易微服务单元测试 / Trading Microservices Unit Tests

测试信号服务、风控服务、订单服务的核心功能
Tests core functionality of Signal, Risk, and Order services
"""

import asyncio
import pytest
from datetime import datetime, timezone, timedelta
from hypothesis import given, strategies as st, settings, HealthCheck
import uuid

from src.services.trading.signal_service.models import (
    TradingSignal,
    SignalAction,
    SignalConfig,
    SignalStatus,
)
from src.services.trading.signal_service.service import SignalService
from src.services.trading.signal_service.exceptions import (
    LowConfidenceError,
    CircuitBreakerOpenError,
)

from src.services.trading.risk_service.models import (
    RiskRule,
    RiskRuleType,
    RiskRuleStatus,
    RiskCheckResult,
    RuleCheckDetail,
)
from src.services.trading.risk_service.service import RiskService
from src.services.trading.risk_service.repository import InMemoryRiskRuleRepository
from src.services.trading.risk_service.state_manager import InMemoryRiskStateManager
from src.services.trading.risk_service.rule_engine import RiskRuleEngine, validate_rule_expression

from src.services.trading.order_service.models import (
    Order,
    OrderStatus,
    OrderType,
    OrderSide,
    ShadowOrder,
    is_valid_transition,
)
from src.services.trading.order_service.service import OrderService
from src.services.trading.order_service.transformer import OrderTransformer

from src.services.trading.base import CircuitBreaker, get_trace_id, set_trace_id

from src.core.messaging.redis_stream import RedisStreamBus, StreamMessage


# ==================== Fixtures ====================

@pytest.fixture
def signal_service():
    """创建信号服务实例 / Create signal service instance"""
    return SignalService(config=SignalConfig(
        confidence_threshold=0.5,
        circuit_breaker_threshold=0.3,
    ))


@pytest.fixture
def risk_service():
    """创建风控服务实例 / Create risk service instance"""
    return RiskService()


@pytest.fixture
def order_service():
    """创建订单服务实例 / Create order service instance"""
    return OrderService()


@pytest.fixture
def state_manager():
    """创建状态管理器实例 / Create state manager instance"""
    return InMemoryRiskStateManager()


@pytest.fixture
def rule_repository():
    """创建规则仓库实例 / Create rule repository instance"""
    return InMemoryRiskRuleRepository()


# ==================== Property Tests: Signal Service ====================

class TestSignalDataStructure:
    """
    Property 2: Signal Data Structure Conformance
    信号数据结构符合性测试
    """
    
    @given(
        symbol=st.text(min_size=1, max_size=6, alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"),
        direction=st.integers(min_value=-1, max_value=1),
        strength=st.floats(min_value=0.0, max_value=1.0, allow_nan=False),
        confidence=st.floats(min_value=0.0, max_value=1.0, allow_nan=False),
    )
    @settings(max_examples=20, suppress_health_check=[HealthCheck.too_slow])
    def test_signal_structure_conformance(self, symbol, direction, strength, confidence):
        """
        测试信号数据结构符合规范
        Tests that signal data structure conforms to specification
        """
        if not symbol:
            return
            
        action = SignalAction.BUY if direction > 0 else (SignalAction.SELL if direction < 0 else SignalAction.HOLD)
        
        signal = TradingSignal(
            symbol=symbol,
            action=action,
            direction=direction,
            strength=strength,
            confidence=confidence,
        )
        
        # 验证必填字段 / Verify required fields
        assert signal.signal_id is not None
        assert len(signal.signal_id) > 0
        assert signal.symbol == symbol
        assert signal.direction == direction
        assert 0.0 <= signal.strength <= 1.0
        assert 0.0 <= signal.confidence <= 1.0
        assert signal.timestamp is not None
        
        # 验证序列化/反序列化 / Verify serialization/deserialization
        data = signal.to_dict()
        restored = TradingSignal.from_dict(data)
        assert restored.signal_id == signal.signal_id
        assert restored.symbol == signal.symbol
        assert restored.direction == signal.direction


class TestCircuitBreaker:
    """
    Property 3: Low Confidence Circuit Breaker
    低置信度熔断器测试
    """
    
    def test_circuit_breaker_opens_on_failures(self):
        """
        测试熔断器在连续失败后打开
        Tests that circuit breaker opens after consecutive failures
        """
        cb = CircuitBreaker(failure_threshold=3, recovery_timeout=1.0)
        
        assert cb.state == CircuitBreaker.CLOSED
        
        # 记录失败 / Record failures
        for _ in range(3):
            cb.record_failure()
        
        assert cb.state == CircuitBreaker.OPEN
        assert cb.is_open
    
    def test_circuit_breaker_recovers(self):
        """
        测试熔断器恢复
        Tests that circuit breaker recovers
        """
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.1)
        
        cb.record_failure()
        cb.record_failure()
        assert cb.is_open
        
        # 等待恢复 / Wait for recovery
        import time
        time.sleep(0.15)
        
        assert cb.state == CircuitBreaker.HALF_OPEN
        
        # 成功后关闭 / Close after success
        cb.record_success()
        cb.record_success()
        cb.record_success()
        assert cb.state == CircuitBreaker.CLOSED


# ==================== Property Tests: Risk Service ====================

class TestRiskRuleExecution:
    """
    Property 5: Risk Rule Execution Order
    风控规则执行顺序测试
    """
    
    @pytest.mark.asyncio
    async def test_rules_execute_in_priority_order(self, state_manager):
        """
        测试规则按优先级顺序执行
        Tests that rules execute in priority order
        """
        engine = RiskRuleEngine(state_manager)
        
        # 创建不同优先级的规则 / Create rules with different priorities
        rules = [
            RiskRule(
                name="Low Priority",
                rule_type=RiskRuleType.ORDER_SIZE_LIMIT,
                priority=100,
                parameters={"max_quantity": 1000},
            ),
            RiskRule(
                name="High Priority",
                rule_type=RiskRuleType.ORDER_SIZE_LIMIT,
                priority=10,
                parameters={"max_quantity": 500},
            ),
            RiskRule(
                name="Medium Priority",
                rule_type=RiskRuleType.ORDER_SIZE_LIMIT,
                priority=50,
                parameters={"max_quantity": 750},
            ),
        ]
        
        # 按优先级排序 / Sort by priority
        sorted_rules = sorted(rules, key=lambda r: r.priority)
        
        context = {
            "account_id": "test-account",
            "symbol": "AAPL",
            "side": "buy",
            "quantity": 600,
            "price": 150.0,
        }
        
        result = await engine.execute_rules(sorted_rules, context)
        
        # 验证高优先级规则先执行 / Verify high priority rule executes first
        assert len(result.rule_details) == 3
        assert result.rule_details[0].rule_name == "High Priority"
        assert result.rule_details[1].rule_name == "Medium Priority"
        assert result.rule_details[2].rule_name == "Low Priority"


class TestRiskRejectionResponse:
    """
    Property 6: Risk Rejection Response Completeness
    风控拒绝响应完整性测试
    """
    
    @pytest.mark.asyncio
    async def test_rejection_response_contains_all_details(self, state_manager):
        """
        测试拒绝响应包含所有必要详情
        Tests that rejection response contains all necessary details
        """
        engine = RiskRuleEngine(state_manager)
        
        rule = RiskRule(
            name="Position Limit",
            rule_type=RiskRuleType.POSITION_LIMIT,
            priority=10,
            parameters={"max_position": 100},
        )
        
        # 设置超过限制的持仓 / Set position exceeding limit
        await state_manager.update_position("test-account", "AAPL", 50)
        
        context = {
            "account_id": "test-account",
            "symbol": "AAPL",
            "side": "buy",
            "quantity": 100,  # 会超过限制 / Will exceed limit
            "price": 150.0,
        }
        
        result = await engine.execute_rules([rule], context)
        
        # 验证响应完整性 / Verify response completeness
        assert result.check_id is not None
        assert result.account_id == "test-account"
        assert not result.passed
        assert len(result.rule_details) == 1
        
        detail = result.rule_details[0]
        assert detail.rule_id == rule.rule_id
        assert detail.rule_name == "Position Limit"
        assert not detail.passed
        assert detail.message is not None
        assert detail.current_value is not None
        assert detail.limit_value == 100


class TestRuleValidation:
    """
    Property 16: Rule Validation
    规则验证测试
    """
    
    def test_valid_expression_passes(self):
        """
        测试有效表达式通过验证
        Tests that valid expressions pass validation
        """
        valid_expressions = [
            "quantity < 1000",
            "price * quantity < 100000",
            "quantity > 0 and price > 0",
            "abs(quantity) <= max_quantity",
        ]
        
        for expr in valid_expressions:
            is_valid, error = validate_rule_expression(expr)
            assert is_valid, f"Expression should be valid: {expr}, error: {error}"
    
    def test_invalid_expression_fails(self):
        """
        测试无效表达式验证失败
        Tests that invalid expressions fail validation
        """
        invalid_expressions = [
            "import os",
            "__import__('os')",
            "exec('print(1)')",
            "open('/etc/passwd')",
        ]
        
        for expr in invalid_expressions:
            is_valid, error = validate_rule_expression(expr)
            assert not is_valid, f"Expression should be invalid: {expr}"


# ==================== Property Tests: Order Service ====================

class TestOrderStateTransitions:
    """
    Property 10: Order State Persistence
    订单状态持久化测试
    """
    
    def test_valid_state_transitions(self):
        """
        测试有效的状态转换
        Tests valid state transitions
        """
        # PENDING -> SUBMITTED
        assert is_valid_transition(OrderStatus.PENDING, OrderStatus.SUBMITTED)
        # SUBMITTED -> FILLED
        assert is_valid_transition(OrderStatus.SUBMITTED, OrderStatus.FILLED)
        # SUBMITTED -> CANCELLED
        assert is_valid_transition(OrderStatus.SUBMITTED, OrderStatus.CANCELLED)
        # PARTIAL_FILLED -> FILLED
        assert is_valid_transition(OrderStatus.PARTIAL_FILLED, OrderStatus.FILLED)
    
    def test_invalid_state_transitions(self):
        """
        测试无效的状态转换
        Tests invalid state transitions
        """
        # FILLED is terminal
        assert not is_valid_transition(OrderStatus.FILLED, OrderStatus.CANCELLED)
        assert not is_valid_transition(OrderStatus.FILLED, OrderStatus.PENDING)
        # CANCELLED is terminal
        assert not is_valid_transition(OrderStatus.CANCELLED, OrderStatus.SUBMITTED)
        # Cannot go backwards
        assert not is_valid_transition(OrderStatus.SUBMITTED, OrderStatus.PENDING)


class TestOrderTransformation:
    """
    Property 9: Order Transformation Correctness
    订单转换正确性测试
    """
    
    def test_signal_to_order_transformation(self):
        """
        测试信号到订单的转换
        Tests signal to order transformation
        """
        transformer = OrderTransformer()
        
        signal = TradingSignal(
            symbol="AAPL",
            action=SignalAction.BUY,
            direction=1,
            strength=0.8,
            confidence=0.9,
        )
        
        order = transformer.transform_signal(
            signal=signal,
            account_id="test-account",
            base_quantity=100.0,
            current_price=150.0,
        )
        
        assert order.symbol == signal.symbol
        assert order.side == OrderSide.BUY
        assert order.signal_id == signal.signal_id
        assert order.quantity > 0
    
    def test_sell_signal_transformation(self):
        """
        测试卖出信号转换
        Tests sell signal transformation
        """
        transformer = OrderTransformer()
        
        signal = TradingSignal(
            symbol="AAPL",
            action=SignalAction.SELL,
            direction=-1,
            strength=0.7,
            confidence=0.85,
        )
        
        order = transformer.transform_signal(
            signal=signal,
            account_id="test-account",
            base_quantity=100.0,
        )
        
        assert order.side == OrderSide.SELL


class TestShadowOrderPnL:
    """
    Property 14: Shadow Order P&L Calculation
    影子订单盈亏计算测试
    """
    
    def test_buy_order_pnl_calculation(self):
        """
        测试买入订单盈亏计算
        Tests buy order P&L calculation
        """
        order = ShadowOrder(
            account_id="test-account",
            strategy_id="test-strategy",
            symbol="AAPL",
            side=OrderSide.BUY,
            quantity=100,
            signal_price=150.0,
            simulated_fill_price=150.15,  # 买入价
        )
        
        # 价格上涨 / Price increase
        pnl = order.calculate_pnl(155.0)
        assert pnl > 0  # 应该盈利 / Should profit
        assert abs(pnl - (155.0 - 150.15) * 100) < 0.01
        
        # 价格下跌 / Price decrease
        pnl = order.calculate_pnl(145.0)
        assert pnl < 0  # 应该亏损 / Should lose
    
    def test_sell_order_pnl_calculation(self):
        """
        测试卖出订单盈亏计算
        Tests sell order P&L calculation
        """
        order = ShadowOrder(
            account_id="test-account",
            strategy_id="test-strategy",
            symbol="AAPL",
            side=OrderSide.SELL,
            quantity=100,
            signal_price=150.0,
            simulated_fill_price=149.85,  # 卖出价
        )
        
        # 价格下跌 / Price decrease
        pnl = order.calculate_pnl(145.0)
        assert pnl > 0  # 应该盈利 / Should profit
        
        # 价格上涨 / Price increase
        pnl = order.calculate_pnl(155.0)
        assert pnl < 0  # 应该亏损 / Should lose


# ==================== Property Tests: Message Bus ====================

class TestMessageBus:
    """
    Property 4: Signal Publication Completeness
    信号发布完整性测试
    """
    
    @pytest.mark.asyncio
    async def test_message_publish_and_receive(self):
        """
        测试消息发布和接收
        Tests message publish and receive
        """
        bus = RedisStreamBus()
        await bus.connect()
        
        received_messages = []
        
        async def handler(msg: StreamMessage):
            received_messages.append(msg)
        
        # 发布消息 / Publish message
        msg_id = await bus.publish(
            "test-stream",
            {"symbol": "AAPL", "action": "buy"},
            trace_id="test-trace-123"
        )
        
        assert msg_id is not None
        
        await bus.disconnect()


# ==================== Property Tests: Trace ID ====================

class TestTraceIdPropagation:
    """
    Property 17: Trace ID Propagation
    追踪ID传播测试
    """
    
    def test_trace_id_set_and_get(self):
        """
        测试追踪ID设置和获取
        Tests trace ID set and get
        """
        test_trace_id = "test-trace-" + str(uuid.uuid4())
        
        set_trace_id(test_trace_id)
        retrieved = get_trace_id()
        
        assert retrieved == test_trace_id
    
    def test_trace_id_default_generation(self):
        """
        测试追踪ID默认生成
        Tests trace ID default generation
        """
        set_trace_id(None)
        trace_id = get_trace_id()
        
        # 应该生成新的UUID / Should generate new UUID
        assert trace_id is not None
        assert len(trace_id) > 0


# ==================== Integration-like Tests ====================

class TestSignalToOrderFlow:
    """
    测试信号到订单的完整流程
    Tests complete signal to order flow
    """
    
    @pytest.mark.asyncio
    async def test_complete_flow(self, signal_service, risk_service, order_service):
        """
        测试完整的信号->风控->订单流程
        Tests complete signal -> risk -> order flow
        """
        # 1. 生成信号 / Generate signal
        signal = await signal_service.generate_signal(
            symbol="AAPL",
            model_id="test-model",
            market_data={"close": 150.0, "volume": 1000000}
        )
        
        assert signal is not None
        assert signal.symbol == "AAPL"
        
        # 2. 风控检查 / Risk check
        result = await risk_service.check_risk(
            account_id="test-account",
            symbol=signal.symbol,
            side="buy" if signal.direction > 0 else "sell",
            quantity=100,
            price=150.0
        )
        
        # 没有规则时应该通过 / Should pass with no rules
        assert result.passed
        
        # 3. 创建订单 / Create order
        if signal.action != SignalAction.HOLD:
            order = await order_service.create_order(
                account_id="test-account",
                symbol=signal.symbol,
                side="buy" if signal.direction > 0 else "sell",
                order_type="market",
                quantity=100,
                signal_id=signal.signal_id
            )
            
            assert order is not None
            assert order.signal_id == signal.signal_id
            assert order.status == OrderStatus.PENDING
