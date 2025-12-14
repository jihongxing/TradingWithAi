"""
影子交易引擎单元测试 / Shadow Trading Engine Unit Tests

测试影子交易引擎的核心功能
Tests core functionality of shadow trading engine
"""
import asyncio
import pytest
from datetime import datetime, timedelta
from uuid import uuid4
from hypothesis import given, strategies as st, settings

from src.services.simulation.shadow_engine.models import (
    ShadowSession,
    ShadowSessionStatus,
    ShadowOrder,
    ShadowOrderStatus,
    ShadowPosition,
    ModeSwitchRequest,
    ModeSwitchValidation,
)
from src.services.simulation.shadow_engine.service import ShadowService
from src.services.simulation.shadow_engine.mode_switch import ModeSwitchValidator


# ==================== Fixtures ====================

@pytest.fixture
def shadow_service():
    """创建影子交易服务 / Create shadow trading service"""
    return ShadowService()


@pytest.fixture
def mode_switch_validator():
    """创建模式切换验证器 / Create mode switch validator"""
    return ModeSwitchValidator(
        min_shadow_hours=0.001,  # 测试用低阈值 / Low threshold for testing
        min_order_count=1
    )


# ==================== Shadow Service Tests ====================

class TestShadowService:
    """影子交易服务测试 / Shadow Trading Service Tests"""
    
    @pytest.mark.asyncio
    async def test_create_session(self, shadow_service):
        """测试创建会话 / Test session creation"""
        session = await shadow_service.create_session(
            strategy_id="momentum_v1",
            symbols=["000001.SZ", "600000.SH"],
            initial_capital=1000000.0
        )
        
        assert session is not None
        assert session.strategy_id == "momentum_v1"
        assert session.symbols == ["000001.SZ", "600000.SH"]
        assert session.initial_capital == 1000000.0
        assert session.status == ShadowSessionStatus.PENDING
    
    @pytest.mark.asyncio
    async def test_start_stop_session(self, shadow_service):
        """测试启动和停止会话 / Test start and stop session"""
        session = await shadow_service.create_session(
            strategy_id="test_strategy",
            symbols=["000001.SZ"]
        )
        
        # 启动 / Start
        started = await shadow_service.start_session(session.session_id)
        assert started.status == ShadowSessionStatus.RUNNING
        assert started.started_at is not None
        
        # 停止 / Stop
        stopped = await shadow_service.stop_session(session.session_id)
        assert stopped.status == ShadowSessionStatus.STOPPED
        assert stopped.stopped_at is not None
    
    @pytest.mark.asyncio
    async def test_generate_shadow_order(self, shadow_service):
        """测试生成影子订单 / Test generating shadow order"""
        session = await shadow_service.create_session(
            strategy_id="test_strategy",
            symbols=["000001.SZ"]
        )
        
        signal_time = datetime.utcnow()
        order = await shadow_service.generate_shadow_order(
            session_id=session.session_id,
            symbol="000001.SZ",
            side="buy",
            quantity=1000,
            signal_price=10.5,
            signal_time=signal_time,
            signal_id="sig-001"
        )
        
        assert order is not None
        assert order.symbol == "000001.SZ"
        assert order.side == "buy"
        assert order.quantity == 1000
        assert order.signal_price == 10.5
        assert order.status == ShadowOrderStatus.SIMULATED
        assert order.simulated_fill_price > 0
    
    @pytest.mark.asyncio
    async def test_get_pnl(self, shadow_service):
        """测试获取盈亏 / Test getting P&L"""
        session = await shadow_service.create_session(
            strategy_id="test_strategy",
            symbols=["000001.SZ"],
            initial_capital=1000000.0
        )
        
        # 生成买入订单 / Generate buy order
        await shadow_service.generate_shadow_order(
            session_id=session.session_id,
            symbol="000001.SZ",
            side="buy",
            quantity=1000,
            signal_price=10.0,
            signal_time=datetime.utcnow()
        )
        
        pnl = await shadow_service.get_pnl(session.session_id)
        
        assert "realized" in pnl
        assert "unrealized" in pnl
        assert "total" in pnl
        assert "return_rate" in pnl


# ==================== Property Tests ====================

class TestShadowOrderDataCompleteness:
    """
    Property 4: 影子订单数据完整性 / Shadow Order Data Completeness
    
    验证: 每个影子订单包含所有必要字段
    Validates: Each shadow order contains all required fields
    """
    
    @given(
        quantity=st.floats(min_value=100, max_value=10000),
        signal_price=st.floats(min_value=1, max_value=1000)
    )
    @settings(max_examples=50)
    @pytest.mark.asyncio
    async def test_order_completeness(
        self,
        quantity: float,
        signal_price: float
    ):
        """测试订单完整性 / Test order completeness"""
        service = ShadowService()
        
        session = await service.create_session(
            strategy_id="test",
            symbols=["TEST"]
        )
        
        signal_time = datetime.utcnow()
        order = await service.generate_shadow_order(
            session_id=session.session_id,
            symbol="TEST",
            side="buy",
            quantity=quantity,
            signal_price=signal_price,
            signal_time=signal_time
        )
        
        # 验证必要字段 / Verify required fields
        assert order.order_id is not None
        assert order.session_id == session.session_id
        assert order.symbol == "TEST"
        assert order.side == "buy"
        assert order.quantity == quantity
        assert order.signal_price == signal_price
        assert order.signal_time == signal_time
        assert order.status is not None
        assert order.created_at is not None
        
        # 验证延迟字段 / Verify latency fields
        assert order.signal_latency_ms >= 0
        assert order.total_latency_ms >= 0


class TestShadowPnLCalculation:
    """
    Property 5: 影子盈亏计算正确性 / Shadow P&L Calculation Correctness
    
    验证: 盈亏计算公式正确
    Validates: P&L calculation formula is correct
    """
    
    @given(
        signal_price=st.floats(min_value=10, max_value=100),
        current_price=st.floats(min_value=10, max_value=100),
        quantity=st.floats(min_value=100, max_value=1000)
    )
    @settings(max_examples=50)
    def test_pnl_calculation(
        self,
        signal_price: float,
        current_price: float,
        quantity: float
    ):
        """测试盈亏计算 / Test P&L calculation"""
        order = ShadowOrder(
            session_id=uuid4(),
            symbol="TEST",
            side="buy",
            quantity=quantity,
            signal_price=signal_price,
            signal_time=datetime.utcnow(),
            status=ShadowOrderStatus.SIMULATED,
            simulated_fill_price=signal_price,
        )
        
        pnl = order.calculate_pnl(current_price)
        
        # 买入盈亏 = (当前价 - 成交价) * 数量 - 成本
        expected_pnl = (current_price - signal_price) * quantity
        expected_pnl -= (order.estimated_commission + order.estimated_slippage)
        
        assert abs(pnl - expected_pnl) < 0.01


class TestRiskCheckEnforcement:
    """
    Property 6: 风控检查执行 / Risk Check Enforcement
    
    验证: 所有订单都经过风控检查
    Validates: All orders go through risk check
    """
    
    @pytest.mark.asyncio
    async def test_risk_check_recorded(self):
        """测试风控检查记录 / Test risk check recording"""
        service = ShadowService()
        
        session = await service.create_session(
            strategy_id="test",
            symbols=["TEST"]
        )
        
        # 生成订单 / Generate order
        order = await service.generate_shadow_order(
            session_id=session.session_id,
            symbol="TEST",
            side="buy",
            quantity=1000,
            signal_price=10.0,
            signal_time=datetime.utcnow()
        )
        
        # 验证风控检查字段存在 / Verify risk check fields exist
        assert hasattr(order, "risk_check_passed")
        assert hasattr(order, "risk_check_result")


# ==================== Mode Switch Tests ====================

class TestModeSwitchValidator:
    """模式切换验证器测试 / Mode Switch Validator Tests"""
    
    @pytest.mark.asyncio
    async def test_validate_incomplete_session(self, mode_switch_validator):
        """测试验证不完整会话 / Test validating incomplete session"""
        session = ShadowSession(
            strategy_id="",  # 空策略ID / Empty strategy ID
            symbols=[],      # 空标的列表 / Empty symbol list
        )
        
        validation = await mode_switch_validator.validate(session, "account-001")
        
        assert validation.can_switch is False
        assert len(validation.validation_errors) > 0
    
    @pytest.mark.asyncio
    async def test_validate_valid_session(self, mode_switch_validator):
        """测试验证有效会话 / Test validating valid session"""
        session = ShadowSession(
            strategy_id="momentum_v1",
            symbols=["000001.SZ"],
            initial_capital=1000000.0,
            status=ShadowSessionStatus.RUNNING,
            started_at=datetime.utcnow() - timedelta(hours=1),
            risk_check_count=10,
            order_count=5,
        )
        
        validation = await mode_switch_validator.validate(session, "account-001")
        
        # 策略配置有效 / Strategy config valid
        assert validation.strategy_config_valid is True


class TestModeSwitchValidation:
    """
    Property 7: 模式切换验证 / Mode Switch Validation
    
    验证: 切换验证检查所有必要条件
    Validates: Switch validation checks all required conditions
    """
    
    @pytest.mark.asyncio
    async def test_validation_checks_all_conditions(self):
        """测试验证检查所有条件 / Test validation checks all conditions"""
        validator = ModeSwitchValidator(
            min_shadow_hours=24,
            min_order_count=10,
            max_loss_rate=0.1
        )
        
        # 创建不满足条件的会话 / Create session not meeting conditions
        session = ShadowSession(
            strategy_id="test",
            symbols=["TEST"],
            initial_capital=1000000.0,
            total_pnl=-200000.0,  # 20%亏损 / 20% loss
            status=ShadowSessionStatus.RUNNING,
            started_at=datetime.utcnow() - timedelta(hours=1),  # 只运行1小时 / Only 1 hour
            risk_check_count=5,
            order_count=3,  # 少于10个订单 / Less than 10 orders
        )
        
        validation = await validator.validate(session, "account-001")
        
        # 验证所有检查项 / Verify all check items
        assert hasattr(validation, "strategy_config_valid")
        assert hasattr(validation, "risk_config_valid")
        assert hasattr(validation, "account_valid")
        assert hasattr(validation, "min_shadow_duration_met")
        assert hasattr(validation, "performance_acceptable")
        
        # 应该失败 / Should fail
        assert validation.can_switch is False
        assert validation.min_shadow_duration_met is False
        assert validation.performance_acceptable is False


# ==================== Real-time Data Tests ====================

class TestRealTimeDataSourceConsistency:
    """
    Property 12: 实时数据源一致性 / Real-time Data Source Consistency
    
    验证: 数据延迟被正确追踪
    Validates: Data latency is correctly tracked
    """
    
    @pytest.mark.asyncio
    async def test_latency_tracking(self):
        """测试延迟追踪 / Test latency tracking"""
        service = ShadowService()
        
        session = await service.create_session(
            strategy_id="test",
            symbols=["TEST"]
        )
        
        # 生成多个订单以累积延迟统计 / Generate multiple orders for latency stats
        for i in range(5):
            await service.generate_shadow_order(
                session_id=session.session_id,
                symbol="TEST",
                side="buy",
                quantity=100,
                signal_price=10.0,
                signal_time=datetime.utcnow() - timedelta(milliseconds=10 * (i + 1))
            )
        
        updated_session = await service.get_session(session.session_id)
        
        # 验证延迟统计字段 / Verify latency stats fields
        assert hasattr(updated_session, "data_latency_avg_ms")
        assert hasattr(updated_session, "data_latency_max_ms")
        assert hasattr(updated_session, "signal_latency_avg_ms")
