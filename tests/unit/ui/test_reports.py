# -*- coding: utf-8 -*-
"""
报告生成器测试
Report generator tests

**Feature: Phase 1.5research-workbench, Property 10: Report Generation Validity**
测试报告生成的有效性
Tests validity of report generation
"""
from datetime import datetime

import pytest
from hypothesis import given, settings, strategies as st

from src.ui.streamlit.models import (
    BacktestConfig,
    BacktestResult,
    BacktestStatus,
    PerformanceMetrics,
    StrategyConfig,
    VersionInfo,
)
from src.ui.streamlit.utils.reports import ReportGenerator


class TestReportGenerator:
    """报告生成器测试 / Report generator tests"""
    
    @pytest.fixture
    def sample_backtest_result(self):
        """创建示例回测结果 / Create sample backtest result"""
        return BacktestResult(
            backtest_id="test-backtest-001",
            strategy_id="test-strategy-001",
            status=BacktestStatus.COMPLETED,
            config=BacktestConfig(
                strategy_id="test-strategy-001",
                strategy_config=StrategyConfig(
                    start_date=datetime(2023, 1, 1),
                    end_date=datetime(2023, 12, 31),
                    initial_capital=100000.0,
                    commission_rate=0.001,
                ),
            ),
            metrics=PerformanceMetrics(
                annual_return=0.15,
                sharpe_ratio=1.5,
                max_drawdown=-0.10,
                win_rate=0.55,
                total_trades=120,
                profit_factor=1.8,
            ),
            version_info=VersionInfo(
                git_hash="abc123def456",
                data_version="v1.0.0",
                model_version="model-v1",
            ),
            created_at=datetime(2023, 12, 1),
            completed_at=datetime(2023, 12, 1),
        )
    
    def test_generate_html_report_basic(self, sample_backtest_result):
        """测试基本HTML报告生成 / Test basic HTML report generation"""
        html = ReportGenerator.generate_html_report(sample_backtest_result)
        
        assert isinstance(html, str)
        assert len(html) > 0
        assert "<!DOCTYPE html>" in html
        assert "</html>" in html
    
    def test_generate_html_report_contains_metrics(self, sample_backtest_result):
        """
        **Property 10: Report Generation Validity**
        测试HTML报告包含指标部分
        Test that HTML report contains metrics section
        """
        html = ReportGenerator.generate_html_report(sample_backtest_result)
        
        # 检查包含指标 / Check contains metrics
        assert "年化收益率" in html or "Annual Return" in html
        assert "夏普比率" in html or "Sharpe Ratio" in html
        assert "最大回撤" in html or "Max Drawdown" in html
    
    def test_generate_html_report_contains_config(self, sample_backtest_result):
        """测试HTML报告包含配置部分 / Test HTML report contains config section"""
        html = ReportGenerator.generate_html_report(sample_backtest_result)
        
        # 检查包含配置 / Check contains config
        assert "回测配置" in html or "Backtest Configuration" in html
        assert "test-strategy-001" in html
    
    def test_generate_html_report_contains_version_info(self, sample_backtest_result):
        """测试HTML报告包含版本信息 / Test HTML report contains version info"""
        html = ReportGenerator.generate_html_report(sample_backtest_result)
        
        # 检查包含版本信息 / Check contains version info
        assert "版本信息" in html or "Version" in html
        assert "abc123" in html  # Git hash前缀 / Git hash prefix
    
    def test_generate_html_report_valid_structure(self, sample_backtest_result):
        """
        **Property 10: Report Generation Validity**
        测试HTML报告结构有效
        Test that HTML report has valid structure
        """
        html = ReportGenerator.generate_html_report(sample_backtest_result)
        
        # 检查HTML结构 / Check HTML structure
        assert "<html" in html
        assert "<head>" in html
        assert "</head>" in html
        assert "<body>" in html
        assert "</body>" in html
        assert "<style>" in html  # 包含样式 / Contains styles
    
    def test_generate_html_report_without_metrics(self):
        """测试无指标的报告生成 / Test report generation without metrics"""
        result = BacktestResult(
            backtest_id="test-001",
            strategy_id="strategy-001",
            status=BacktestStatus.COMPLETED,
            config=BacktestConfig(
                strategy_id="strategy-001",
                strategy_config=StrategyConfig(
                    start_date=datetime(2023, 1, 1),
                    end_date=datetime(2023, 12, 31),
                ),
            ),
            metrics=None,
            created_at=datetime.now(),
        )
        
        html = ReportGenerator.generate_html_report(result)
        
        assert isinstance(html, str)
        assert len(html) > 0
    
    @given(
        annual_return=st.floats(min_value=-1, max_value=5, allow_nan=False),
        sharpe_ratio=st.floats(min_value=-5, max_value=10, allow_nan=False),
    )
    @settings(max_examples=20)
    def test_html_report_contains_required_sections_property(
        self,
        annual_return: float,
        sharpe_ratio: float
    ):
        """
        **Property 10: Report Generation Validity**
        测试HTML报告包含必要部分
        Test that HTML report contains required sections
        """
        result = BacktestResult(
            backtest_id="test-001",
            strategy_id="strategy-001",
            status=BacktestStatus.COMPLETED,
            config=BacktestConfig(
                strategy_id="strategy-001",
                strategy_config=StrategyConfig(
                    start_date=datetime(2023, 1, 1),
                    end_date=datetime(2023, 12, 31),
                ),
            ),
            metrics=PerformanceMetrics(
                annual_return=annual_return,
                sharpe_ratio=sharpe_ratio,
                max_drawdown=-0.1,
                win_rate=0.5,
                total_trades=100,
                profit_factor=1.5,
            ),
            created_at=datetime.now(),
        )
        
        html = ReportGenerator.generate_html_report(result)
        
        # 验证非空 / Verify non-empty
        assert len(html) > 0
        
        # 验证包含HTML结构 / Verify contains HTML structure
        assert "<!DOCTYPE html>" in html
        assert "<html" in html
        assert "</html>" in html
        
        # 验证包含指标部分 / Verify contains metrics section
        assert "绩效指标" in html or "Performance Metrics" in html
