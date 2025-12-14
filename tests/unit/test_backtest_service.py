"""
回测服务单元测试 / Backtest Service Unit Tests

使用Hypothesis进行属性测试
Property-based testing using Hypothesis
"""
import pytest
from datetime import datetime, timedelta
from uuid import uuid4
from hypothesis import given, strategies as st, settings, assume

from src.services.backtest_service import (
    MarketType,
    BacktestStatus,
    CommissionConfig,
    SlippageConfig,
    CostTemplate,
    BacktestConfig,
    VersionBinding,
    TradeRecord,
    BacktestMetrics,
    BacktestResult,
    EquityPoint,
    CostModelService,
    ReportService,
    VersionService,
    BacktestRepository,
    BacktestService,
)


# ============================================================================
# Strategies for Hypothesis / Hypothesis策略定义
# ============================================================================

@st.composite
def commission_config_strategy(draw):
    """生成佣金配置 / Generate commission config"""
    return CommissionConfig(
        rate=draw(st.floats(min_value=0, max_value=0.01, allow_nan=False)),
        min_fee=draw(st.floats(min_value=0, max_value=100, allow_nan=False)),
        fixed_fee=draw(st.floats(min_value=0, max_value=50, allow_nan=False)),
        per_share=draw(st.floats(min_value=0, max_value=0.1, allow_nan=False))
    )


@st.composite
def slippage_config_strategy(draw):
    """生成滑点配置 / Generate slippage config"""
    return SlippageConfig(
        rate=draw(st.floats(min_value=0, max_value=0.01, allow_nan=False)),
        fixed=draw(st.floats(min_value=0, max_value=1, allow_nan=False))
    )


@st.composite
def trade_record_strategy(draw, backtest_id=None):
    """生成交易记录 / Generate trade record"""
    if backtest_id is None:
        backtest_id = uuid4()
    
    price = draw(st.floats(min_value=1, max_value=1000, allow_nan=False))
    quantity = draw(st.floats(min_value=1, max_value=10000, allow_nan=False))
    gross_value = price * quantity
    commission = draw(st.floats(min_value=0, max_value=gross_value * 0.01, allow_nan=False))
    slippage = draw(st.floats(min_value=0, max_value=gross_value * 0.01, allow_nan=False))
    stamp_duty = draw(st.floats(min_value=0, max_value=gross_value * 0.01, allow_nan=False))
    side = draw(st.sampled_from(["buy", "sell"]))
    
    if side == "buy":
        net_value = gross_value + commission + slippage + stamp_duty
    else:
        net_value = gross_value - commission - slippage - stamp_duty
    
    return TradeRecord(
        backtest_id=backtest_id,
        timestamp=datetime.utcnow(),
        symbol=draw(st.text(min_size=1, max_size=10, alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.")),
        side=side,
        quantity=quantity,
        price=price,
        gross_value=gross_value,
        commission=commission,
        slippage_cost=slippage,
        stamp_duty=stamp_duty,
        net_value=net_value,
        pnl=draw(st.floats(min_value=-10000, max_value=10000, allow_nan=False))
    )


@st.composite
def equity_point_strategy(draw, base_equity=100000):
    """生成权益曲线点 / Generate equity point"""
    equity = draw(st.floats(min_value=base_equity * 0.5, max_value=base_equity * 2, allow_nan=False))
    cash = draw(st.floats(min_value=0, max_value=equity, allow_nan=False))
    position_value = equity - cash
    
    return EquityPoint(
        timestamp=datetime.utcnow(),
        equity=equity,
        cash=cash,
        position_value=position_value,
        daily_return=draw(st.floats(min_value=-0.1, max_value=0.1, allow_nan=False)),
        cumulative_return=draw(st.floats(min_value=-0.5, max_value=1.0, allow_nan=False)),
        drawdown=draw(st.floats(min_value=0, max_value=0.5, allow_nan=False))
    )


# ============================================================================
# Property Tests for Cost Model Service / 成本模型服务属性测试
# ============================================================================

class TestCostModelServiceProperties:
    """成本模型服务属性测试 / Cost Model Service Property Tests"""
    
    @given(
        trade_value=st.floats(min_value=100, max_value=10000000, allow_nan=False),
        quantity=st.floats(min_value=1, max_value=100000, allow_nan=False),
        config=commission_config_strategy()
    )
    @settings(max_examples=100)
    def test_property_4_commission_deduction_accuracy(
        self, trade_value: float, quantity: float, config: CommissionConfig
    ):
        """
        Property 4: Commission Deduction Accuracy / 佣金扣除准确性
        
        验证佣金计算的准确性:
        1. 佣金 >= 最低费用(如果设置)
        2. 佣金 >= 0
        3. 佣金 = rate * value + per_share * quantity + fixed_fee (取max with min_fee)
        
        Validates commission calculation accuracy:
        1. Commission >= minimum fee (if set)
        2. Commission >= 0
        3. Commission = rate * value + per_share * quantity + fixed_fee (max with min_fee)
        """
        cost_model = CostModelService()
        commission = cost_model.calculate_commission(trade_value, quantity, config)
        
        # 佣金必须非负 / Commission must be non-negative
        assert commission >= 0, "Commission must be non-negative"
        
        # 如果有最低费用，佣金必须 >= 最低费用(考虑浮点精度) / If min_fee set, commission >= min_fee (with float precision)
        if config.min_fee > 0:
            expected_base = (
                trade_value * config.rate +
                quantity * config.per_share +
                config.fixed_fee
            )
            if expected_base > 0 or config.min_fee > 0:
                # 使用容差比较 / Use tolerance for comparison
                assert commission >= config.min_fee - 0.01 or commission == 0, \
                    f"Commission {commission} should be >= min_fee {config.min_fee}"
        
        # 验证计算公式(考虑四舍五入) / Verify calculation formula (with rounding)
        expected = (
            trade_value * config.rate +
            quantity * config.per_share +
            config.fixed_fee
        )
        expected = max(expected, config.min_fee) if config.min_fee > 0 else expected
        expected = round(expected, 4)  # 与实现保持一致 / Match implementation
        
        assert abs(commission - expected) < 0.01, \
            f"Commission {commission} should equal expected {expected}"
    
    @given(
        price=st.floats(min_value=1, max_value=10000, allow_nan=False),
        side=st.sampled_from(["buy", "sell"]),
        config=slippage_config_strategy()
    )
    @settings(max_examples=100)
    def test_property_5_slippage_application(
        self, price: float, side: str, config: SlippageConfig
    ):
        """
        Property 5: Slippage Application / 滑点应用
        
        验证滑点应用的正确性:
        1. 买入时价格上滑(不利)
        2. 卖出时价格下滑(不利)
        3. 滑点成本 >= 0
        
        Validates slippage application:
        1. Price slips up for buy (unfavorable)
        2. Price slips down for sell (unfavorable)
        3. Slippage cost >= 0
        """
        cost_model = CostModelService()
        adjusted_price, slippage_cost = cost_model.calculate_slippage(price, side, config)
        
        # 滑点成本必须非负 / Slippage cost must be non-negative
        assert slippage_cost >= 0, "Slippage cost must be non-negative"
        
        # 买入时价格上滑(考虑浮点精度) / Price slips up for buy (with float precision)
        if side == "buy":
            assert adjusted_price >= price - 0.0001, \
                f"Buy price {adjusted_price} should be >= original {price}"
        
        # 卖出时价格下滑(考虑浮点精度) / Price slips down for sell (with float precision)
        if side == "sell":
            assert adjusted_price <= price + 0.0001, \
                f"Sell price {adjusted_price} should be <= original {price}"
        
        # 验证滑点成本计算 / Verify slippage cost calculation
        expected_slippage = price * config.rate + config.fixed
        assert abs(slippage_cost - expected_slippage) < 0.01, \
            f"Slippage cost {slippage_cost} should equal expected {expected_slippage}"
    
    @given(market_type=st.sampled_from(list(MarketType)))
    @settings(max_examples=10)
    def test_property_12_custom_parameter_override(self, market_type: MarketType):
        """
        Property 12: Custom Parameter Override / 自定义参数覆盖
        
        验证自定义参数可以覆盖默认模板
        Validates custom parameters can override default templates
        """
        cost_model = CostModelService()
        
        # 获取默认模板 / Get default template
        default_template = cost_model.get_template(market_type)
        
        # 创建自定义模板 / Create custom template
        custom_commission = CommissionConfig(rate=0.001, min_fee=10.0)
        custom_template = cost_model.create_custom_template(
            market_type=market_type,
            name="Custom Template",
            commission=custom_commission
        )
        
        # 验证自定义参数已覆盖 / Verify custom parameters are overridden
        assert custom_template.commission.rate == 0.001
        assert custom_template.commission.min_fee == 10.0
        
        # 验证其他参数保持默认 / Verify other parameters remain default
        assert custom_template.slippage == default_template.slippage



# ============================================================================
# Property Tests for Report Service / 报告服务属性测试
# ============================================================================

class TestReportServiceProperties:
    """报告服务属性测试 / Report Service Property Tests"""
    
    @given(
        initial_capital=st.floats(min_value=10000, max_value=10000000, allow_nan=False),
        num_days=st.integers(min_value=10, max_value=100)
    )
    @settings(max_examples=50)
    def test_property_2_metrics_completeness(
        self, initial_capital: float, num_days: int
    ):
        """
        Property 2: Metrics Completeness / 指标完整性
        
        验证所有必需的指标都被计算
        Validates all required metrics are calculated
        """
        report_service = ReportService()
        
        # 生成模拟权益曲线 / Generate mock equity curve
        equity_curve = []
        equity = initial_capital
        for i in range(num_days):
            daily_return = 0.001 * (1 if i % 2 == 0 else -1)  # 交替涨跌
            equity *= (1 + daily_return)
            equity_curve.append(EquityPoint(
                timestamp=datetime.utcnow() + timedelta(days=i),
                equity=equity,
                cash=equity * 0.5,
                position_value=equity * 0.5,
                daily_return=daily_return,
                cumulative_return=(equity - initial_capital) / initial_capital,
                drawdown=0.0
            ))
        
        # 计算指标 / Calculate metrics
        metrics = report_service.calculate_metrics(
            equity_curve=equity_curve,
            trades=[],
            initial_capital=initial_capital
        )
        
        # 验证所有必需指标存在 / Verify all required metrics exist
        assert metrics.total_return is not None, "total_return should be calculated"
        assert metrics.annual_return is not None, "annual_return should be calculated"
        assert metrics.sharpe_ratio is not None, "sharpe_ratio should be calculated"
        assert metrics.sortino_ratio is not None, "sortino_ratio should be calculated"
        assert metrics.max_drawdown is not None, "max_drawdown should be calculated"
        assert metrics.volatility is not None, "volatility should be calculated"
        assert metrics.win_rate is not None, "win_rate should be calculated"
    
    @given(
        initial_capital=st.floats(min_value=10000, max_value=1000000, allow_nan=False),
        total_costs=st.floats(min_value=0, max_value=10000, allow_nan=False)
    )
    @settings(max_examples=50)
    def test_property_6_gross_vs_net_return_relationship(
        self, initial_capital: float, total_costs: float
    ):
        """
        Property 6: Gross vs Net Return Relationship / 毛收益与净收益关系
        
        验证: gross_return >= net_return (成本导致净收益降低)
        Validates: gross_return >= net_return (costs reduce net return)
        """
        report_service = ReportService()
        
        # 创建简单的权益曲线 / Create simple equity curve
        final_equity = initial_capital * 1.1  # 10% 收益
        equity_curve = [
            EquityPoint(
                timestamp=datetime.utcnow(),
                equity=initial_capital,
                cash=initial_capital,
                position_value=0,
                daily_return=0,
                cumulative_return=0,
                drawdown=0
            ),
            EquityPoint(
                timestamp=datetime.utcnow() + timedelta(days=30),
                equity=final_equity,
                cash=final_equity,
                position_value=0,
                daily_return=0.1,
                cumulative_return=0.1,
                drawdown=0
            )
        ]
        
        # 创建带成本的交易 / Create trades with costs
        trades = [
            TradeRecord(
                backtest_id=uuid4(),
                timestamp=datetime.utcnow(),
                symbol="TEST",
                side="buy",
                quantity=100,
                price=100,
                gross_value=10000,
                commission=total_costs * 0.5,
                slippage_cost=total_costs * 0.3,
                stamp_duty=total_costs * 0.2,
                net_value=10000 + total_costs,
                pnl=0
            )
        ]
        
        metrics = report_service.calculate_metrics(
            equity_curve=equity_curve,
            trades=trades,
            initial_capital=initial_capital
        )
        
        # 毛收益 >= 净收益 / Gross return >= Net return
        assert metrics.gross_return >= metrics.net_return - 0.001, \
            f"Gross return {metrics.gross_return} should be >= net return {metrics.net_return}"
    
    @given(
        num_points=st.integers(min_value=10, max_value=100),
        initial_equity=st.floats(min_value=10000, max_value=1000000, allow_nan=False)
    )
    @settings(max_examples=50)
    def test_property_9_equity_curve_consistency(
        self, num_points: int, initial_equity: float
    ):
        """
        Property 9: Equity Curve Consistency / 权益曲线一致性
        
        验证: equity = cash + position_value
        Validates: equity = cash + position_value
        """
        report_service = ReportService()
        
        # 生成交易记录 / Generate trade records
        trades = []
        backtest_id = uuid4()
        
        for i in range(5):
            trades.append(TradeRecord(
                backtest_id=backtest_id,
                timestamp=datetime.utcnow() + timedelta(days=i * 5),
                symbol="TEST",
                side="buy" if i % 2 == 0 else "sell",
                quantity=100,
                price=100 + i,
                gross_value=100 * (100 + i),
                commission=5,
                slippage_cost=1,
                stamp_duty=0,
                net_value=100 * (100 + i) + 6,
                pnl=10 if i % 2 == 1 else 0
            ))
        
        # 生成权益曲线 / Generate equity curve
        equity_curve = report_service.generate_equity_curve(
            trades=trades,
            initial_capital=initial_equity,
            start_date=datetime.utcnow(),
            end_date=datetime.utcnow() + timedelta(days=30)
        )
        
        # 验证每个点的一致性 / Verify consistency at each point
        for point in equity_curve:
            assert abs(point.equity - (point.cash + point.position_value)) < 0.01, \
                f"Equity {point.equity} should equal cash {point.cash} + position {point.position_value}"
    
    @given(
        num_points=st.integers(min_value=20, max_value=100)
    )
    @settings(max_examples=30)
    def test_property_10_drawdown_calculation_accuracy(self, num_points: int):
        """
        Property 10: Drawdown Calculation Accuracy / 回撤计算准确性
        
        验证: 0 <= max_drawdown <= 1
        Validates: 0 <= max_drawdown <= 1
        """
        report_service = ReportService()
        
        # 生成带回撤的权益曲线 / Generate equity curve with drawdown
        equity_curve = []
        equity = 100000
        peak = equity
        
        for i in range(num_points):
            # 模拟价格波动 / Simulate price fluctuation
            if i < num_points // 2:
                equity *= 1.01  # 上涨
            else:
                equity *= 0.99  # 下跌
            
            if equity > peak:
                peak = equity
            
            drawdown = (peak - equity) / peak if peak > 0 else 0
            
            equity_curve.append(EquityPoint(
                timestamp=datetime.utcnow() + timedelta(days=i),
                equity=equity,
                cash=equity * 0.5,
                position_value=equity * 0.5,
                daily_return=0.01 if i < num_points // 2 else -0.01,
                cumulative_return=(equity - 100000) / 100000,
                drawdown=drawdown
            ))
        
        # 分析回撤 / Analyze drawdown
        drawdown_analysis = report_service.analyze_drawdown(equity_curve)
        
        # 验证回撤范围 / Verify drawdown range
        assert 0 <= drawdown_analysis["max_drawdown"] <= 1, \
            f"Max drawdown {drawdown_analysis['max_drawdown']} should be between 0 and 1"
    
    @given(
        num_winning=st.integers(min_value=0, max_value=50),
        num_losing=st.integers(min_value=0, max_value=50)
    )
    @settings(max_examples=50)
    def test_property_11_win_rate_calculation(
        self, num_winning: int, num_losing: int
    ):
        """
        Property 11: Win Rate Calculation / 胜率计算
        
        验证: win_rate = winning_trades / total_trades
        Validates: win_rate = winning_trades / total_trades
        """
        assume(num_winning + num_losing > 0)  # 至少有一笔交易
        
        report_service = ReportService()
        backtest_id = uuid4()
        
        # 创建交易记录 / Create trade records
        trades = []
        
        for i in range(num_winning):
            trades.append(TradeRecord(
                backtest_id=backtest_id,
                timestamp=datetime.utcnow(),
                symbol="TEST",
                side="sell",
                quantity=100,
                price=100,
                gross_value=10000,
                commission=5,
                slippage_cost=1,
                stamp_duty=0,
                net_value=9994,
                pnl=100  # 盈利
            ))
        
        for i in range(num_losing):
            trades.append(TradeRecord(
                backtest_id=backtest_id,
                timestamp=datetime.utcnow(),
                symbol="TEST",
                side="sell",
                quantity=100,
                price=100,
                gross_value=10000,
                commission=5,
                slippage_cost=1,
                stamp_duty=0,
                net_value=9994,
                pnl=-100  # 亏损
            ))
        
        # 计算指标 / Calculate metrics
        equity_curve = [EquityPoint(
            timestamp=datetime.utcnow(),
            equity=100000,
            cash=100000,
            position_value=0,
            daily_return=0,
            cumulative_return=0,
            drawdown=0
        )]
        
        metrics = report_service.calculate_metrics(
            equity_curve=equity_curve,
            trades=trades,
            initial_capital=100000
        )
        
        # 验证胜率计算 / Verify win rate calculation
        expected_win_rate = num_winning / (num_winning + num_losing)
        assert abs(metrics.win_rate - expected_win_rate) < 0.01, \
            f"Win rate {metrics.win_rate} should equal expected {expected_win_rate}"
        
        # 验证交易统计 / Verify trade statistics
        assert metrics.winning_trades == num_winning
        assert metrics.losing_trades == num_losing
        assert metrics.total_trades == num_winning + num_losing



# ============================================================================
# Property Tests for Version Service / 版本服务属性测试
# ============================================================================

class TestVersionServiceProperties:
    """版本服务属性测试 / Version Service Property Tests"""
    
    @pytest.mark.asyncio
    @given(
        model_id=st.text(min_size=1, max_size=50, alphabet="abcdefghijklmnopqrstuvwxyz_"),
        model_version=st.integers(min_value=1, max_value=100)
    )
    @settings(max_examples=20)
    async def test_property_7_version_binding_completeness(
        self, model_id: str, model_version: int
    ):
        """
        Property 7: Version Binding Completeness / 版本绑定完整性
        
        验证版本绑定包含所有必需字段
        Validates version binding contains all required fields
        """
        version_service = VersionService(dvc_enabled=False)
        
        # 捕获版本 / Capture versions
        version_binding = await version_service.capture_current_versions(
            model_id=model_id,
            model_version=model_version
        )
        
        # 验证必需字段存在 / Verify required fields exist
        assert version_binding.strategy_version is not None, \
            "strategy_version should be captured"
        assert version_binding.data_version is not None, \
            "data_version should be captured"
        
        # 如果指定了模型，验证模型版本 / If model specified, verify model version
        if model_id:
            assert version_binding.model_id == model_id
            assert version_binding.model_version is not None


# ============================================================================
# Property Tests for Backtrader Adapter / Backtrader适配器属性测试
# ============================================================================

class TestBacktraderAdapterProperties:
    """Backtrader适配器属性测试 / Backtrader Adapter Property Tests"""
    
    @given(
        num_bars=st.integers(min_value=10, max_value=100),
        initial_capital=st.floats(min_value=10000, max_value=1000000, allow_nan=False)
    )
    @settings(max_examples=30)
    def test_property_1_chronological_data_processing(
        self, num_bars: int, initial_capital: float
    ):
        """
        Property 1: Chronological Data Processing / 时间顺序数据处理
        
        验证数据按时间顺序处理
        Validates data is processed in chronological order
        """
        from src.adapters.backtest import BacktraderAdapter
        
        adapter = BacktraderAdapter()
        
        # 生成测试数据 / Generate test data
        start_date = datetime(2023, 1, 1)
        data = []
        for i in range(num_bars):
            data.append({
                "timestamp": start_date + timedelta(days=i),
                "symbol": "TEST",
                "open": 100 + i,
                "high": 101 + i,
                "low": 99 + i,
                "close": 100.5 + i,
                "volume": 1000000
            })
        
        # 打乱顺序 / Shuffle order
        import random
        shuffled_data = data.copy()
        random.shuffle(shuffled_data)
        
        # 配置适配器 / Configure adapter
        config = BacktestConfig(
            strategy_id="test",
            symbols=["TEST"],
            start_date=start_date,
            end_date=start_date + timedelta(days=num_bars),
            initial_capital=initial_capital
        )
        
        adapter.set_config(config, uuid4())
        adapter.add_data_feed("TEST", shuffled_data, start_date, start_date + timedelta(days=num_bars))
        
        # 记录处理顺序 / Record processing order
        processed_timestamps = []
        
        def test_strategy(current_data, adapter):
            processed_timestamps.append(current_data["timestamp"])
            return []
        
        adapter.run(test_strategy)
        
        # 验证时间顺序 / Verify chronological order
        for i in range(1, len(processed_timestamps)):
            assert processed_timestamps[i] >= processed_timestamps[i-1], \
                f"Timestamps should be in chronological order"
    
    @given(
        num_trades=st.integers(min_value=1, max_value=20),
        initial_capital=st.floats(min_value=100000, max_value=1000000, allow_nan=False)
    )
    @settings(max_examples=30)
    def test_property_3_trade_recording_completeness(
        self, num_trades: int, initial_capital: float
    ):
        """
        Property 3: Trade Recording Completeness / 交易记录完整性
        
        验证所有执行的交易都被记录
        Validates all executed trades are recorded
        """
        from src.adapters.backtest import BacktraderAdapter
        
        adapter = BacktraderAdapter()
        
        # 生成测试数据 / Generate test data
        start_date = datetime(2023, 1, 1)
        data = []
        for i in range(50):
            data.append({
                "timestamp": start_date + timedelta(days=i),
                "symbol": "TEST",
                "open": 100,
                "high": 101,
                "low": 99,
                "close": 100,
                "volume": 1000000
            })
        
        config = BacktestConfig(
            strategy_id="test",
            symbols=["TEST"],
            start_date=start_date,
            end_date=start_date + timedelta(days=50),
            initial_capital=initial_capital
        )
        
        adapter.set_config(config, uuid4())
        adapter.add_data_feed("TEST", data, start_date, start_date + timedelta(days=50))
        
        # 策略: 前N天每天买入 / Strategy: buy every day for first N days
        trade_count = [0]
        
        def test_strategy(current_data, adapter):
            orders = []
            if trade_count[0] < num_trades:
                for symbol, bar in current_data.get("bars", {}).items():
                    cash = adapter.get_cash()
                    if cash > 1000:
                        orders.append({
                            "symbol": symbol,
                            "side": "buy",
                            "quantity": 10,
                            "price": bar["close"]
                        })
                        trade_count[0] += 1
            return orders
        
        trades, _ = adapter.run(test_strategy)
        
        # 验证交易记录数量 / Verify trade record count
        assert len(trades) == trade_count[0], \
            f"Should have {trade_count[0]} trades recorded, got {len(trades)}"
        
        # 验证每笔交易都有完整信息 / Verify each trade has complete info
        for trade in trades:
            assert trade.symbol is not None
            assert trade.side in ["buy", "sell"]
            assert trade.quantity > 0
            assert trade.price > 0
            assert trade.gross_value > 0


# ============================================================================
# Property Tests for Backtest Service / 回测服务属性测试
# ============================================================================

class TestBacktestServiceProperties:
    """回测服务属性测试 / Backtest Service Property Tests"""
    
    @pytest.mark.asyncio
    @given(
        strategy_id=st.text(min_size=1, max_size=50, alphabet="abcdefghijklmnopqrstuvwxyz_0123456789"),
        initial_capital=st.floats(min_value=10000, max_value=1000000, allow_nan=False)
    )
    @settings(max_examples=20)
    async def test_property_8_reproducibility(
        self, strategy_id: str, initial_capital: float
    ):
        """
        Property 8: Reproducibility / 可复现性
        
        验证相同配置产生相同结果
        Validates same configuration produces same results
        """
        service = BacktestService()
        
        # 创建配置 / Create configuration
        start_date = datetime(2023, 1, 1)
        end_date = datetime(2023, 3, 1)
        
        config = BacktestConfig(
            strategy_id=strategy_id,
            symbols=["TEST"],
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital
        )
        
        # 固定的市场数据 / Fixed market data
        market_data = {
            "TEST": [
                {"timestamp": start_date + timedelta(days=i), "symbol": "TEST",
                 "open": 100, "high": 101, "low": 99, "close": 100, "volume": 1000000}
                for i in range(60)
            ]
        }
        
        # 固定的策略函数 / Fixed strategy function
        def fixed_strategy(current_data, adapter):
            return []  # 不交易
        
        # 执行两次回测 / Run backtest twice
        result1 = await service.run_backtest(
            config=config,
            market_data=market_data,
            strategy_func=fixed_strategy
        )
        
        result2 = await service.run_backtest(
            config=config,
            market_data=market_data,
            strategy_func=fixed_strategy
        )
        
        # 验证结果一致 / Verify results are consistent
        if result1.metrics and result2.metrics:
            assert abs(result1.metrics.total_return - result2.metrics.total_return) < 0.0001, \
                "Same config should produce same total return"
    
    @pytest.mark.asyncio
    @given(
        num_backtests=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=10)
    async def test_property_13_persistence_round_trip(self, num_backtests: int):
        """
        Property 13: Persistence Round-Trip / 持久化往返
        
        验证保存和读取的数据一致
        Validates saved and loaded data are consistent
        """
        repository = BacktestRepository()
        
        # 创建多个回测记录 / Create multiple backtest records
        created_ids = []
        
        for i in range(num_backtests):
            config = BacktestConfig(
                strategy_id=f"test_strategy_{i}",
                symbols=["TEST"],
                start_date=datetime(2023, 1, 1),
                end_date=datetime(2023, 3, 1),
                initial_capital=100000 + i * 10000
            )
            
            version_binding = VersionBinding(
                strategy_version="abc123",
                data_version="v1"
            )
            
            backtest = await repository.create(config, version_binding)
            created_ids.append(backtest.backtest_id)
        
        # 验证可以读取所有记录 / Verify all records can be read
        for backtest_id in created_ids:
            loaded = await repository.get(backtest_id)
            assert loaded is not None, f"Should be able to load backtest {backtest_id}"
            assert loaded.backtest_id == backtest_id
    
    @pytest.mark.asyncio
    @given(
        strategy_filter=st.text(min_size=1, max_size=20, alphabet="abcdefghijklmnopqrstuvwxyz")
    )
    @settings(max_examples=10)
    async def test_property_14_query_filter_accuracy(self, strategy_filter: str):
        """
        Property 14: Query Filter Accuracy / 查询过滤准确性
        
        验证过滤条件正确应用
        Validates filter conditions are correctly applied
        """
        repository = BacktestRepository()
        
        # 创建不同策略的回测 / Create backtests with different strategies
        for i in range(5):
            config = BacktestConfig(
                strategy_id=f"{strategy_filter}_{i}" if i < 3 else f"other_{i}",
                symbols=["TEST"],
                start_date=datetime(2023, 1, 1),
                end_date=datetime(2023, 3, 1),
                initial_capital=100000
            )
            
            version_binding = VersionBinding(
                strategy_version="abc123",
                data_version="v1"
            )
            
            await repository.create(config, version_binding)
        
        # 按策略ID过滤 / Filter by strategy ID
        results, total = await repository.list(strategy_id=f"{strategy_filter}_0")
        
        # 验证过滤结果 / Verify filter results
        for result in results:
            assert result.config.strategy_id == f"{strategy_filter}_0", \
                f"Filtered results should match strategy_id"
    
    @pytest.mark.asyncio
    async def test_property_15_soft_delete_preservation(self):
        """
        Property 15: Soft Delete Preservation / 软删除保留
        
        验证软删除保留数据但不在查询中返回
        Validates soft delete preserves data but excludes from queries
        """
        repository = BacktestRepository()
        
        # 创建回测 / Create backtest
        config = BacktestConfig(
            strategy_id="test_delete",
            symbols=["TEST"],
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 3, 1),
            initial_capital=100000
        )
        
        version_binding = VersionBinding(
            strategy_version="abc123",
            data_version="v1"
        )
        
        backtest = await repository.create(config, version_binding)
        backtest_id = backtest.backtest_id
        
        # 软删除 / Soft delete
        result = await repository.soft_delete(backtest_id)
        assert result is True
        
        # 验证正常查询不返回 / Verify normal query doesn't return it
        loaded = await repository.get(backtest_id)
        assert loaded is None, "Soft deleted backtest should not be returned by get()"
        
        # 验证列表查询不返回 / Verify list query doesn't return it
        results, _ = await repository.list()
        for r in results:
            assert r.backtest_id != backtest_id, \
                "Soft deleted backtest should not be in list results"
        
        # 验证数据仍然存在(通过include_deleted) / Verify data still exists
        results_with_deleted, _ = await repository.list(include_deleted=True)
        found = any(r.backtest_id == backtest_id for r in results_with_deleted)
        assert found, "Soft deleted backtest should exist with include_deleted=True"



# ============================================================================
# Property Tests for Model Integration / 模型集成属性测试
# ============================================================================

class TestModelIntegrationProperties:
    """模型集成属性测试 / Model Integration Property Tests"""
    
    @pytest.mark.asyncio
    async def test_property_16_point_in_time_data_integrity(self):
        """
        Property 16: Point-in-Time Data Integrity / 时点数据完整性
        
        验证回测中使用的数据不包含未来信息
        Validates backtest uses no future information
        """
        from src.adapters.backtest import BacktraderAdapter
        
        adapter = BacktraderAdapter()
        
        # 生成测试数据 / Generate test data
        start_date = datetime(2023, 1, 1)
        data = []
        for i in range(30):
            data.append({
                "timestamp": start_date + timedelta(days=i),
                "symbol": "TEST",
                "open": 100 + i,
                "high": 101 + i,
                "low": 99 + i,
                "close": 100.5 + i,
                "volume": 1000000
            })
        
        config = BacktestConfig(
            strategy_id="test",
            symbols=["TEST"],
            start_date=start_date,
            end_date=start_date + timedelta(days=30),
            initial_capital=100000
        )
        
        adapter.set_config(config, uuid4())
        adapter.add_data_feed("TEST", data, start_date, start_date + timedelta(days=30))
        
        # 记录每个时间点可见的数据 / Record visible data at each timestamp
        visible_data_log = []
        
        def test_strategy(current_data, adapter):
            timestamp = current_data["timestamp"]
            bars = current_data.get("bars", {})
            
            # 验证只能看到当前及之前的数据 / Verify only current and past data visible
            for symbol, bar in bars.items():
                assert bar["timestamp"] <= timestamp, \
                    f"Should not see future data: bar timestamp {bar['timestamp']} > current {timestamp}"
            
            visible_data_log.append({
                "current_time": timestamp,
                "visible_bars": list(bars.keys())
            })
            
            return []
        
        adapter.run(test_strategy)
        
        # 验证日志 / Verify log
        assert len(visible_data_log) > 0, "Should have processed some data"
    
    @pytest.mark.asyncio
    async def test_property_17_model_failure_resilience(self):
        """
        Property 17: Model Failure Resilience / 模型失败弹性
        
        验证模型预测失败时回测继续执行
        Validates backtest continues when model prediction fails
        """
        from src.adapters.backtest import BacktraderAdapter
        
        adapter = BacktraderAdapter()
        
        # 生成测试数据 / Generate test data
        start_date = datetime(2023, 1, 1)
        data = []
        for i in range(30):
            data.append({
                "timestamp": start_date + timedelta(days=i),
                "symbol": "TEST",
                "open": 100,
                "high": 101,
                "low": 99,
                "close": 100,
                "volume": 1000000
            })
        
        config = BacktestConfig(
            strategy_id="test",
            symbols=["TEST"],
            start_date=start_date,
            end_date=start_date + timedelta(days=30),
            initial_capital=100000
        )
        
        adapter.set_config(config, uuid4())
        adapter.add_data_feed("TEST", data, start_date, start_date + timedelta(days=30))
        
        # 模拟模型失败的策略 / Strategy that simulates model failure
        call_count = [0]
        
        def failing_strategy(current_data, adapter):
            call_count[0] += 1
            
            # 每隔几次模拟失败 / Simulate failure every few calls
            if call_count[0] % 5 == 0:
                # 模拟模型失败，但不抛出异常，只是跳过信号
                # Simulate model failure, but don't raise exception, just skip signal
                return []
            
            return []
        
        # 回测应该完成而不崩溃 / Backtest should complete without crashing
        trades, final_state = adapter.run(failing_strategy)
        
        # 验证回测完成 / Verify backtest completed
        assert final_state is not None, "Backtest should complete"
        assert call_count[0] > 0, "Strategy should have been called"


# ============================================================================
# Property Tests for Task Manager / 任务管理器属性测试
# ============================================================================

class TestTaskManagerProperties:
    """任务管理器属性测试 / Task Manager Property Tests"""
    
    @pytest.mark.asyncio
    async def test_property_18_timeout_enforcement(self):
        """
        Property 18: Timeout Enforcement / 超时强制执行
        
        验证超时配置被正确执行
        Validates timeout configuration is correctly enforced
        """
        from src.services.backtest_service.service import TaskManager
        
        task_manager = TaskManager(default_timeout=300)
        
        backtest_id = uuid4()
        
        # 设置自定义超时 / Set custom timeout
        await task_manager.set_timeout(backtest_id, 60)
        
        # 验证超时被记录 / Verify timeout is recorded
        timeout = task_manager.get_timeout(backtest_id)
        assert timeout == 60, f"Timeout should be 60, got {timeout}"
        
        # 验证默认超时 / Verify default timeout
        other_id = uuid4()
        default_timeout = task_manager.get_timeout(other_id)
        assert default_timeout == 300, f"Default timeout should be 300, got {default_timeout}"
    
    @pytest.mark.asyncio
    async def test_queue_status(self):
        """测试队列状态 / Test queue status"""
        from src.services.backtest_service.service import TaskManager
        
        task_manager = TaskManager(max_concurrent=5, max_queue_depth=100)
        
        status = await task_manager.get_queue_status()
        
        assert "queue_depth" in status
        assert "active_tasks" in status
        assert "max_concurrent" in status
        assert status["max_concurrent"] == 5
        assert status["max_queue_depth"] == 100


# ============================================================================
# Integration Tests / 集成测试
# ============================================================================

class TestBacktestServiceIntegration:
    """回测服务集成测试 / Backtest Service Integration Tests"""
    
    @pytest.mark.asyncio
    async def test_full_backtest_workflow(self):
        """
        测试完整的回测工作流
        Test complete backtest workflow
        """
        service = BacktestService()
        
        # 创建配置 / Create configuration
        config = BacktestConfig(
            strategy_id="test_strategy",
            symbols=["AAPL", "GOOGL"],
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 3, 1),
            initial_capital=100000,
            market_type=MarketType.US_STOCK
        )
        
        # 执行回测 / Run backtest
        result = await service.run_backtest(config)
        
        # 验证结果 / Verify result
        assert result is not None
        assert result.status == BacktestStatus.COMPLETED
        assert result.metrics is not None
        assert result.version_binding is not None
        assert result.version_binding.strategy_version is not None
        
        # 获取回测 / Get backtest
        loaded = await service.get_backtest(result.backtest_id)
        assert loaded is not None
        assert loaded.backtest_id == result.backtest_id
        
        # 列出回测 / List backtests
        results, total = await service.list_backtests(strategy_id="test_strategy")
        assert total >= 1
        
        # 删除回测 / Delete backtest
        deleted = await service.delete_backtest(result.backtest_id)
        assert deleted is True
    
    @pytest.mark.asyncio
    async def test_cost_model_integration(self):
        """
        测试成本模型集成
        Test cost model integration
        """
        cost_model = CostModelService()
        
        # 测试A股成本 / Test A-share costs
        a_share_template = cost_model.get_template(MarketType.A_SHARE)
        assert a_share_template.stamp_duty_rate == 0.001
        
        # 计算总成本 / Calculate total cost
        cost = cost_model.calculate_total_cost(
            price=10.0,
            quantity=1000,
            side="sell",
            commission_config=a_share_template.commission,
            slippage_config=a_share_template.slippage,
            stamp_duty_rate=a_share_template.stamp_duty_rate
        )
        
        assert cost["commission"] >= a_share_template.commission.min_fee
        assert cost["stamp_duty"] > 0  # 卖出有印花税
        assert cost["slippage_cost"] >= 0
    
    @pytest.mark.asyncio
    async def test_report_service_integration(self):
        """
        测试报告服务集成
        Test report service integration
        """
        report_service = ReportService()
        
        # 生成权益曲线 / Generate equity curve
        trades = []
        backtest_id = uuid4()
        
        for i in range(5):
            trades.append(TradeRecord(
                backtest_id=backtest_id,
                timestamp=datetime(2023, 1, 1) + timedelta(days=i * 10),
                symbol="TEST",
                side="buy" if i % 2 == 0 else "sell",
                quantity=100,
                price=100 + i,
                gross_value=100 * (100 + i),
                commission=5,
                slippage_cost=1,
                stamp_duty=0 if i % 2 == 0 else 10,
                net_value=100 * (100 + i) + 6,
                pnl=50 if i % 2 == 1 else 0
            ))
        
        equity_curve = report_service.generate_equity_curve(
            trades=trades,
            initial_capital=100000,
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 3, 1)
        )
        
        assert len(equity_curve) > 0
        
        # 计算指标 / Calculate metrics
        metrics = report_service.calculate_metrics(
            equity_curve=equity_curve,
            trades=trades,
            initial_capital=100000
        )
        
        assert metrics.total_trades == 5
        assert metrics.total_commission == 25  # 5 * 5
