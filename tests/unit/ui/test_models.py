# -*- coding: utf-8 -*-
"""
数据模型测试
Data model tests

**Feature: Phase 1.5research-workbench, Property: Data model round trip serialization**
测试所有Pydantic模型的序列化和反序列化
Tests serialization and deserialization of all Pydantic models
"""
import json
from datetime import datetime

import pytest
from hypothesis import given, settings, strategies as st, HealthCheck

from src.ui.streamlit.models import (
    BacktestConfig,
    BacktestResult,
    BacktestStatus,
    DataStatistics,
    Experiment,
    ExperimentStatus,
    PerformanceMetrics,
    Strategy,
    StrategyConfig,
    Trade,
    TradeDirection,
    ValidationError,
    ValidationResult,
    VersionInfo,
)


class TestStrategyConfig:
    """策略配置模型测试 / Strategy config model tests"""
    
    @given(
        initial_capital=st.floats(min_value=0, max_value=1e9, allow_nan=False),
        commission_rate=st.floats(min_value=0, max_value=0.1, allow_nan=False),
    )
    @settings(max_examples=50, suppress_health_check=[HealthCheck.too_slow])
    def test_round_trip_serialization(self, initial_capital: float, commission_rate: float):
        """
        **Property: Data model round trip serialization**
        测试StrategyConfig序列化往返
        Test StrategyConfig serialization round trip
        """
        config = StrategyConfig(
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 12, 31),
            initial_capital=initial_capital,
            commission_rate=commission_rate,
            slippage=0.001,
        )
        
        # 序列化 / Serialize
        json_str = config.model_dump_json()
        
        # 反序列化 / Deserialize
        restored = StrategyConfig.model_validate_json(json_str)
        
        # 验证 / Verify
        assert restored.initial_capital == config.initial_capital
        assert restored.commission_rate == config.commission_rate
        assert restored.start_date == config.start_date
        assert restored.end_date == config.end_date


class TestTrade:
    """交易记录模型测试 / Trade model tests"""
    
    @given(
        price=st.floats(min_value=0.01, max_value=10000, allow_nan=False),
        quantity=st.floats(min_value=1, max_value=1000000, allow_nan=False),
        pnl=st.floats(min_value=-1e6, max_value=1e6, allow_nan=False),
    )
    @settings(max_examples=50)
    def test_round_trip_serialization(self, price: float, quantity: float, pnl: float):
        """
        **Property: Data model round trip serialization**
        测试Trade序列化往返
        Test Trade serialization round trip
        """
        trade = Trade(
            timestamp=datetime(2023, 6, 15, 9, 30),
            symbol="600000.SH",
            direction=TradeDirection.BUY,
            price=price,
            quantity=quantity,
            commission=price * quantity * 0.001,
            pnl=pnl,
        )
        
        # 序列化 / Serialize
        json_str = trade.model_dump_json()
        
        # 反序列化 / Deserialize
        restored = Trade.model_validate_json(json_str)
        
        # 验证 / Verify
        assert restored.price == trade.price
        assert restored.quantity == trade.quantity
        assert restored.pnl == trade.pnl
        assert restored.direction == trade.direction


class TestPerformanceMetrics:
    """绩效指标模型测试 / Performance metrics model tests"""
    
    @given(
        annual_return=st.floats(min_value=-1, max_value=10, allow_nan=False),
        sharpe_ratio=st.floats(min_value=-5, max_value=10, allow_nan=False),
        max_drawdown=st.floats(min_value=-1, max_value=0, allow_nan=False),
        win_rate=st.floats(min_value=0, max_value=1, allow_nan=False),
    )
    @settings(max_examples=50)
    def test_round_trip_serialization(
        self,
        annual_return: float,
        sharpe_ratio: float,
        max_drawdown: float,
        win_rate: float
    ):
        """
        **Property: Data model round trip serialization**
        测试PerformanceMetrics序列化往返
        Test PerformanceMetrics serialization round trip
        """
        metrics = PerformanceMetrics(
            annual_return=annual_return,
            sharpe_ratio=sharpe_ratio,
            max_drawdown=max_drawdown,
            win_rate=win_rate,
            total_trades=100,
            profit_factor=1.5,
        )
        
        # 序列化 / Serialize
        json_str = metrics.model_dump_json()
        
        # 反序列化 / Deserialize
        restored = PerformanceMetrics.model_validate_json(json_str)
        
        # 验证 / Verify
        assert abs(restored.annual_return - metrics.annual_return) < 1e-10
        assert abs(restored.sharpe_ratio - metrics.sharpe_ratio) < 1e-10
        assert abs(restored.max_drawdown - metrics.max_drawdown) < 1e-10
        assert abs(restored.win_rate - metrics.win_rate) < 1e-10


class TestValidationResult:
    """验证结果模型测试 / Validation result model tests"""
    
    def test_valid_result_serialization(self):
        """测试有效结果序列化 / Test valid result serialization"""
        result = ValidationResult(is_valid=True, errors=[], warnings=[])
        
        json_str = result.model_dump_json()
        restored = ValidationResult.model_validate_json(json_str)
        
        assert restored.is_valid == True
        assert len(restored.errors) == 0
    
    def test_invalid_result_with_errors(self):
        """测试带错误的无效结果 / Test invalid result with errors"""
        errors = [
            ValidationError(line=10, message="Syntax error", code="SYNTAX_ERROR"),
            ValidationError(line=20, message="Missing function", code="MISSING_FUNCTION"),
        ]
        result = ValidationResult(is_valid=False, errors=errors)
        
        json_str = result.model_dump_json()
        restored = ValidationResult.model_validate_json(json_str)
        
        assert restored.is_valid == False
        assert len(restored.errors) == 2
        assert restored.errors[0].line == 10


class TestDataStatistics:
    """数据统计模型测试 / Data statistics model tests"""
    
    @given(
        record_count=st.integers(min_value=0, max_value=1000000),
        missing_ratio=st.floats(min_value=0, max_value=1, allow_nan=False),
    )
    @settings(max_examples=50)
    def test_round_trip_serialization(self, record_count: int, missing_ratio: float):
        """
        **Property: Data model round trip serialization**
        测试DataStatistics序列化往返
        Test DataStatistics serialization round trip
        """
        stats = DataStatistics(
            record_count=record_count,
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 12, 31),
            missing_ratio=missing_ratio,
            symbols=["600000.SH", "000001.SZ"],
        )
        
        json_str = stats.model_dump_json()
        restored = DataStatistics.model_validate_json(json_str)
        
        assert restored.record_count == stats.record_count
        assert abs(restored.missing_ratio - stats.missing_ratio) < 1e-10
        assert restored.symbols == stats.symbols
