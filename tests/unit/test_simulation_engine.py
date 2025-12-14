"""
模拟引擎单元测试 / Simulation Engine Unit Tests

测试模拟交易引擎的核心功能
Tests core functionality of simulation trading engine
"""
import asyncio
import pytest
from datetime import datetime, timedelta
from uuid import uuid4
from hypothesis import given, strategies as st, settings

from src.services.simulation.simulation_engine.models import (
    VirtualAccount,
    Position,
    PositionSide,
    CostConfig,
    CommissionType,
    SlippageType,
    SimulationConfig,
    SimulationSession,
    SimulationStatus,
)
from src.services.simulation.simulation_engine.account_manager import VirtualAccountManager
from src.services.simulation.simulation_engine.cost_model import CostModelEngine, MARKET_TEMPLATES
from src.services.simulation.simulation_engine.market_replay import MarketReplayService


# ==================== Fixtures ====================

@pytest.fixture
def account_manager():
    """创建账户管理器 / Create account manager"""
    return VirtualAccountManager()


@pytest.fixture
def cost_engine():
    """创建成本引擎 / Create cost engine"""
    return CostModelEngine()


@pytest.fixture
def market_replay():
    """创建市场回放服务 / Create market replay service"""
    return MarketReplayService()


# ==================== Virtual Account Tests ====================

class TestVirtualAccountManager:
    """虚拟账户管理器测试 / Virtual Account Manager Tests"""
    
    @pytest.mark.asyncio
    async def test_create_account(self, account_manager):
        """测试创建账户 / Test account creation"""
        session_id = uuid4()
        initial_capital = 1000000.0
        
        account = await account_manager.create_account(
            session_id=session_id,
            initial_capital=initial_capital
        )
        
        assert account is not None
        assert account.session_id == session_id
        assert account.initial_capital == initial_capital
        assert account.cash == initial_capital
        assert account.total_value == initial_capital
        assert len(account.positions) == 0
    
    @pytest.mark.asyncio
    async def test_add_position(self, account_manager):
        """测试添加持仓 / Test adding position"""
        session_id = uuid4()
        account = await account_manager.create_account(
            session_id=session_id,
            initial_capital=1000000.0
        )
        
        position = await account_manager.add_position(
            account_id=account.account_id,
            symbol="000001.SZ",
            quantity=1000,
            price=10.0,
            side="long",
            commission=5.0,
            slippage=10.0
        )
        
        assert position is not None
        assert position.symbol == "000001.SZ"
        assert position.quantity == 1000
        assert position.avg_cost == 10.0
        
        # 验证现金扣除 / Verify cash deduction
        updated_account = await account_manager.get_account(account.account_id)
        expected_cash = 1000000.0 - (1000 * 10.0) - 5.0 - 10.0
        assert updated_account.cash == expected_cash
    
    @pytest.mark.asyncio
    async def test_close_position(self, account_manager):
        """测试平仓 / Test closing position"""
        session_id = uuid4()
        account = await account_manager.create_account(
            session_id=session_id,
            initial_capital=1000000.0
        )
        
        # 先建仓 / First open position
        await account_manager.add_position(
            account_id=account.account_id,
            symbol="000001.SZ",
            quantity=1000,
            price=10.0,
            side="long"
        )
        
        # 平仓(盈利) / Close position (profit)
        realized_pnl = await account_manager.close_position(
            account_id=account.account_id,
            symbol="000001.SZ",
            quantity=1000,
            price=11.0,  # 涨了1元 / Up 1 CNY
            commission=5.0
        )
        
        # 盈利 = (11-10) * 1000 - 5 = 995
        assert realized_pnl == 995.0
        
        # 验证持仓已清空 / Verify position cleared
        updated_account = await account_manager.get_account(account.account_id)
        assert "000001.SZ" not in updated_account.positions
    
    @pytest.mark.asyncio
    async def test_update_market_prices(self, account_manager):
        """测试更新市场价格 / Test updating market prices"""
        session_id = uuid4()
        account = await account_manager.create_account(
            session_id=session_id,
            initial_capital=1000000.0
        )
        
        await account_manager.add_position(
            account_id=account.account_id,
            symbol="000001.SZ",
            quantity=1000,
            price=10.0,
            side="long"
        )
        
        # 更新价格 / Update price
        updated_account = await account_manager.update_market_prices(
            account_id=account.account_id,
            prices={"000001.SZ": 12.0}
        )
        
        position = updated_account.positions["000001.SZ"]
        assert position.last_price == 12.0
        assert position.market_value == 12000.0
        assert position.unrealized_pnl == 2000.0  # (12-10) * 1000


# ==================== Property Tests ====================

class TestAccountBalanceConsistency:
    """
    Property 1: 虚拟账户余额一致性 / Virtual Account Balance Consistency
    
    验证: 任何交易后，账户总值 = 现金 + 持仓市值
    Validates: After any trade, total_value = cash + position_value
    """
    
    @given(
        initial_capital=st.floats(min_value=10000, max_value=10000000),
        price=st.floats(min_value=1, max_value=1000),
        quantity=st.integers(min_value=100, max_value=10000)
    )
    @settings(max_examples=50)
    @pytest.mark.asyncio
    async def test_balance_consistency_after_buy(
        self,
        initial_capital: float,
        price: float,
        quantity: int
    ):
        """测试买入后余额一致性 / Test balance consistency after buy"""
        manager = VirtualAccountManager()
        session_id = uuid4()
        
        account = await manager.create_account(
            session_id=session_id,
            initial_capital=initial_capital
        )
        
        trade_value = price * quantity
        if trade_value < initial_capital * 0.9:  # 确保有足够现金 / Ensure enough cash
            await manager.add_position(
                account_id=account.account_id,
                symbol="TEST",
                quantity=quantity,
                price=price,
                side="long"
            )
            
            updated = await manager.get_account(account.account_id)
            updated.calculate_total_value()
            
            # 验证一致性 / Verify consistency
            position_value = sum(p.market_value for p in updated.positions.values())
            assert abs(updated.total_value - (updated.cash + position_value)) < 0.01


class TestCostModelApplication:
    """
    Property 3: 成本模型应用 / Cost Model Application
    
    验证: 成本计算结果始终非负，且总成本 = 佣金 + 滑点 + 印花税 + 过户费
    Validates: Cost calculation is always non-negative and total = sum of components
    """
    
    @given(
        price=st.floats(min_value=1, max_value=1000),
        quantity=st.floats(min_value=100, max_value=100000),
        side=st.sampled_from(["buy", "sell"])
    )
    @settings(max_examples=100)
    def test_cost_calculation_consistency(
        self,
        price: float,
        quantity: float,
        side: str
    ):
        """测试成本计算一致性 / Test cost calculation consistency"""
        engine = CostModelEngine()
        
        costs = engine.calculate_costs(
            price=price,
            quantity=quantity,
            side=side,
            market_type="a_share"
        )
        
        # 所有成本非负 / All costs non-negative
        assert costs["commission"] >= 0
        assert costs["slippage"] >= 0
        assert costs["stamp_duty"] >= 0
        assert costs["transfer_fee"] >= 0
        
        # 总成本等于各项之和 / Total equals sum of components
        expected_total = (
            costs["commission"] +
            costs["slippage"] +
            costs["stamp_duty"] +
            costs["transfer_fee"]
        )
        assert abs(costs["total_cost"] - expected_total) < 0.01
        
        # 买入无印花税 / No stamp duty for buy
        if side == "buy":
            assert costs["stamp_duty"] == 0


# ==================== Cost Model Tests ====================

class TestCostModelEngine:
    """成本模型引擎测试 / Cost Model Engine Tests"""
    
    def test_market_templates(self, cost_engine):
        """测试市场模板 / Test market templates"""
        assert "a_share" in MARKET_TEMPLATES
        assert "us_stock" in MARKET_TEMPLATES
        assert "crypto" in MARKET_TEMPLATES
        
        a_share = cost_engine.get_market_template("a_share")
        assert a_share is not None
        assert a_share.commission_rate == 0.0003
        assert a_share.stamp_duty_rate == 0.001
    
    def test_commission_calculation(self, cost_engine):
        """测试佣金计算 / Test commission calculation"""
        costs = cost_engine.calculate_costs(
            price=10.0,
            quantity=1000,
            side="buy",
            market_type="a_share"
        )
        
        # 交易金额 10000, 佣金率 0.0003, 最低5元
        # Trade value 10000, rate 0.0003, min 5
        expected_commission = max(10000 * 0.0003, 5.0)
        assert costs["commission"] == expected_commission
    
    def test_slippage_calculation(self, cost_engine):
        """测试滑点计算 / Test slippage calculation"""
        costs = cost_engine.calculate_costs(
            price=10.0,
            quantity=1000,
            side="buy",
            market_type="a_share"
        )
        
        # 滑点率 0.001
        expected_slippage = 10.0 * 1000 * 0.001
        assert abs(costs["slippage"] - expected_slippage) < 0.01
    
    def test_stamp_duty_sell_only(self, cost_engine):
        """测试印花税仅卖出 / Test stamp duty sell only"""
        buy_costs = cost_engine.calculate_costs(
            price=10.0,
            quantity=1000,
            side="buy",
            market_type="a_share"
        )
        
        sell_costs = cost_engine.calculate_costs(
            price=10.0,
            quantity=1000,
            side="sell",
            market_type="a_share"
        )
        
        assert buy_costs["stamp_duty"] == 0
        assert sell_costs["stamp_duty"] == 10.0  # 10000 * 0.001
    
    def test_fill_price_calculation(self, cost_engine):
        """测试成交价格计算 / Test fill price calculation"""
        buy_price = cost_engine.calculate_fill_price(
            price=10.0,
            side="buy",
            market_type="a_share"
        )
        
        sell_price = cost_engine.calculate_fill_price(
            price=10.0,
            side="sell",
            market_type="a_share"
        )
        
        # 买入价格上滑，卖出价格下滑 / Buy slips up, sell slips down
        assert buy_price > 10.0
        assert sell_price < 10.0


# ==================== Market Replay Tests ====================

class TestMarketReplayService:
    """市场回放服务测试 / Market Replay Service Tests"""
    
    @pytest.mark.asyncio
    async def test_load_data(self, market_replay):
        """测试加载数据 / Test loading data"""
        symbols = ["000001.SZ", "600000.SH"]
        start_date = datetime(2023, 1, 1)
        end_date = datetime(2023, 1, 31)
        
        count = await market_replay.load_data(
            symbols=symbols,
            start_date=start_date,
            end_date=end_date
        )
        
        assert count > 0
        assert market_replay.total_bars == count
    
    @pytest.mark.asyncio
    async def test_iterate_data(self, market_replay):
        """测试迭代数据 / Test iterating data"""
        await market_replay.load_data(
            symbols=["000001.SZ"],
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 1, 10)
        )
        
        bars = []
        async for bar in market_replay.iterate():
            bars.append(bar)
            if len(bars) >= 5:
                market_replay.stop()
                break
        
        assert len(bars) > 0
        # 验证时间顺序 / Verify time order
        for i in range(1, len(bars)):
            assert bars[i]["timestamp"] >= bars[i-1]["timestamp"]
    
    @pytest.mark.asyncio
    async def test_future_data_isolation(self, market_replay):
        """
        Property 2: 历史数据隔离 / Historical Data Isolation
        
        验证: 策略只能访问当前回放时间之前的数据
        Validates: Strategy can only access data up to current replay time
        """
        await market_replay.load_data(
            symbols=["000001.SZ"],
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 1, 31)
        )
        
        # 获取中间时间点的数据 / Get data at middle time point
        mid_time = datetime(2023, 1, 15)
        historical_data = market_replay.get_data_up_to(mid_time)
        
        # 验证所有数据都在截止时间之前 / Verify all data before cutoff
        for bar in historical_data:
            assert bar["timestamp"] <= mid_time
    
    def test_speed_control(self, market_replay):
        """
        Property 9: 回放速度控制 / Replay Speed Control
        
        验证: 速度倍数在1-100范围内
        Validates: Speed multiplier is within 1-100 range
        """
        market_replay.set_speed(50.0)
        assert market_replay.get_speed() == 50.0
        
        # 测试边界 / Test boundaries
        market_replay.set_speed(0.5)  # 低于最小值 / Below minimum
        assert market_replay.get_speed() == 1.0
        
        market_replay.set_speed(150.0)  # 高于最大值 / Above maximum
        assert market_replay.get_speed() == 100.0


class TestDataVersionTracking:
    """
    Property 11: 数据版本追踪 / Data Version Tracking
    
    验证: 回放时记录使用的数据版本
    Validates: Data version is recorded during replay
    """
    
    @pytest.mark.asyncio
    async def test_data_version_recorded(self):
        """测试数据版本记录 / Test data version recording"""
        replay = MarketReplayService()
        
        await replay.load_data(
            symbols=["000001.SZ"],
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 1, 10),
            data_version="v20231027"
        )
        
        assert replay.data_version == "v20231027"
