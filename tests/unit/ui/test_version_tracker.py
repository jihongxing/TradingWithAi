# -*- coding: utf-8 -*-
"""
版本追踪器测试
Version tracker tests

**Feature: Phase 1.5research-workbench, Property 13: Version Information Capture**
**Feature: Phase 1.5research-workbench, Property 14: Backtest Reproducibility**
测试版本信息捕获和可复现性验证
Tests version information capture and reproducibility validation
"""
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from src.ui.streamlit.components.version_tracker import VersionTracker
from src.ui.streamlit.models import (
    BacktestConfig,
    BacktestResult,
    BacktestStatus,
    PerformanceMetrics,
    StrategyConfig,
    VersionInfo,
)


class TestVersionTracker:
    """版本追踪器测试 / Version tracker tests"""
    
    @pytest.fixture
    def mock_session_state(self):
        """模拟会话状态 / Mock session state"""
        with patch("src.ui.streamlit.components.version_tracker.SessionStateManager") as mock:
            mock_state = MagicMock()
            mock_state.selected_model_version = "model-v1.0"
            mock.get_state.return_value = mock_state
            yield mock
    
    def test_capture_version_info_with_params(self, mock_session_state):
        """测试带参数捕获版本信息 / Test capturing version info with params"""
        version_info = VersionTracker.capture_version_info(
            data_version="data-v1.0",
            model_version="model-v2.0"
        )
        
        assert version_info.data_version == "data-v1.0"
        assert version_info.model_version == "model-v2.0"
        assert version_info.git_hash is not None
    
    def test_capture_version_info_from_state(self, mock_session_state):
        """测试从状态捕获版本信息 / Test capturing version info from state"""
        version_info = VersionTracker.capture_version_info(
            data_version="data-v1.0"
        )
        
        assert version_info.data_version == "data-v1.0"
        assert version_info.model_version == "model-v1.0"  # 从状态获取 / From state
    
    def test_capture_version_info_all_fields_present(self, mock_session_state):
        """
        **Property 13: Version Information Capture**
        测试所有版本字段都被捕获
        Test that all version fields are captured
        """
        version_info = VersionTracker.capture_version_info(
            data_version="data-v1.0",
            model_version="model-v1.0"
        )
        
        # 验证所有字段非空 / Verify all fields are non-empty
        assert version_info.git_hash is not None
        assert len(version_info.git_hash) > 0
        assert version_info.data_version is not None
        assert len(version_info.data_version) > 0
        assert version_info.model_version is not None
        assert len(version_info.model_version) > 0
    
    def test_validate_reproducibility_identical(self):
        """
        **Property 14: Backtest Reproducibility**
        测试相同结果验证为可复现
        Test that identical results validate as reproducible
        """
        metrics = PerformanceMetrics(
            annual_return=0.15,
            sharpe_ratio=1.5,
            max_drawdown=-0.10,
            win_rate=0.55,
            total_trades=100,
            profit_factor=1.8,
        )
        
        config = BacktestConfig(
            strategy_id="test-strategy",
            strategy_config=StrategyConfig(
                start_date=datetime(2023, 1, 1),
                end_date=datetime(2023, 12, 31),
            ),
        )
        
        original = BacktestResult(
            backtest_id="original-001",
            strategy_id="test-strategy",
            status=BacktestStatus.COMPLETED,
            config=config,
            metrics=metrics,
            created_at=datetime.now(),
        )
        
        reproduced = BacktestResult(
            backtest_id="reproduced-001",
            strategy_id="test-strategy",
            status=BacktestStatus.COMPLETED,
            config=config,
            metrics=metrics,
            created_at=datetime.now(),
        )
        
        is_reproducible = VersionTracker.validate_reproducibility(original, reproduced)
        
        assert is_reproducible == True
    
    def test_validate_reproducibility_different_metrics(self):
        """测试不同指标验证为不可复现 / Test different metrics validate as not reproducible"""
        config = BacktestConfig(
            strategy_id="test-strategy",
            strategy_config=StrategyConfig(
                start_date=datetime(2023, 1, 1),
                end_date=datetime(2023, 12, 31),
            ),
        )
        
        original = BacktestResult(
            backtest_id="original-001",
            strategy_id="test-strategy",
            status=BacktestStatus.COMPLETED,
            config=config,
            metrics=PerformanceMetrics(
                annual_return=0.15,
                sharpe_ratio=1.5,
                max_drawdown=-0.10,
                win_rate=0.55,
                total_trades=100,
                profit_factor=1.8,
            ),
            created_at=datetime.now(),
        )
        
        reproduced = BacktestResult(
            backtest_id="reproduced-001",
            strategy_id="test-strategy",
            status=BacktestStatus.COMPLETED,
            config=config,
            metrics=PerformanceMetrics(
                annual_return=0.20,  # 不同 / Different
                sharpe_ratio=1.5,
                max_drawdown=-0.10,
                win_rate=0.55,
                total_trades=100,
                profit_factor=1.8,
            ),
            created_at=datetime.now(),
        )
        
        is_reproducible = VersionTracker.validate_reproducibility(original, reproduced)
        
        assert is_reproducible == False
    
    def test_validate_reproducibility_different_trade_count(self):
        """测试不同交易数验证为不可复现 / Test different trade count validates as not reproducible"""
        config = BacktestConfig(
            strategy_id="test-strategy",
            strategy_config=StrategyConfig(
                start_date=datetime(2023, 1, 1),
                end_date=datetime(2023, 12, 31),
            ),
        )
        
        original = BacktestResult(
            backtest_id="original-001",
            strategy_id="test-strategy",
            status=BacktestStatus.COMPLETED,
            config=config,
            metrics=PerformanceMetrics(
                annual_return=0.15,
                sharpe_ratio=1.5,
                max_drawdown=-0.10,
                win_rate=0.55,
                total_trades=100,
                profit_factor=1.8,
            ),
            created_at=datetime.now(),
        )
        
        reproduced = BacktestResult(
            backtest_id="reproduced-001",
            strategy_id="test-strategy",
            status=BacktestStatus.COMPLETED,
            config=config,
            metrics=PerformanceMetrics(
                annual_return=0.15,
                sharpe_ratio=1.5,
                max_drawdown=-0.10,
                win_rate=0.55,
                total_trades=110,  # 不同 / Different
                profit_factor=1.8,
            ),
            created_at=datetime.now(),
        )
        
        is_reproducible = VersionTracker.validate_reproducibility(original, reproduced)
        
        assert is_reproducible == False
    
    def test_validate_reproducibility_no_metrics(self):
        """测试无指标验证为不可复现 / Test no metrics validates as not reproducible"""
        config = BacktestConfig(
            strategy_id="test-strategy",
            strategy_config=StrategyConfig(
                start_date=datetime(2023, 1, 1),
                end_date=datetime(2023, 12, 31),
            ),
        )
        
        original = BacktestResult(
            backtest_id="original-001",
            strategy_id="test-strategy",
            status=BacktestStatus.COMPLETED,
            config=config,
            metrics=None,
            created_at=datetime.now(),
        )
        
        reproduced = BacktestResult(
            backtest_id="reproduced-001",
            strategy_id="test-strategy",
            status=BacktestStatus.COMPLETED,
            config=config,
            metrics=None,
            created_at=datetime.now(),
        )
        
        is_reproducible = VersionTracker.validate_reproducibility(original, reproduced)
        
        assert is_reproducible == False
