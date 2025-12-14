# -*- coding: utf-8 -*-
"""
策略编辑器测试
Strategy editor tests

**Feature: Phase 1.5research-workbench, Property 3: Strategy Template Structure**
**Feature: Phase 1.5research-workbench, Property 4: Strategy Save-Load Round Trip**
测试策略模板和保存加载功能
Tests strategy templates and save-load functionality
"""
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from hypothesis import given, settings, strategies as st

from src.ui.streamlit.models import StrategyConfig
from src.ui.streamlit.pages.strategy_editor import STRATEGY_TEMPLATES, StrategyEditorPage


class TestStrategyTemplates:
    """策略模板测试 / Strategy template tests"""
    
    def test_templates_exist(self):
        """测试模板存在 / Test templates exist"""
        assert len(STRATEGY_TEMPLATES) > 0
    
    def test_template_contains_execute_strategy(self):
        """
        **Property 3: Strategy Template Structure**
        测试模板包含execute_strategy函数
        Test that templates contain execute_strategy function
        """
        for name, code in STRATEGY_TEMPLATES.items():
            assert "def execute_strategy" in code, f"Template '{name}' missing execute_strategy"
    
    def test_template_contains_imports(self):
        """
        **Property 3: Strategy Template Structure**
        测试模板包含必要导入
        Test that templates contain required imports
        """
        for name, code in STRATEGY_TEMPLATES.items():
            # 至少包含pandas或numpy导入 / At least contains pandas or numpy import
            has_import = "import pandas" in code or "import numpy" in code
            assert has_import, f"Template '{name}' missing required imports"
    
    def test_ma_crossover_template_structure(self):
        """测试均线交叉模板结构 / Test MA crossover template structure"""
        template = STRATEGY_TEMPLATES.get("均线交叉 / MA Crossover")
        
        assert template is not None
        assert "def execute_strategy" in template
        assert "ma_short" in template or "short_window" in template
        assert "signal" in template
    
    def test_signal_based_template_structure(self):
        """测试信号驱动模板结构 / Test signal-based template structure"""
        template = STRATEGY_TEMPLATES.get("信号驱动 / Signal-Based")
        
        assert template is not None
        assert "def execute_strategy" in template
        assert "signal" in template


class TestStrategyEditorPage:
    """策略编辑器页面测试 / Strategy editor page tests"""
    
    @pytest.fixture
    def mock_streamlit(self):
        """模拟Streamlit / Mock Streamlit"""
        with patch("src.ui.streamlit.pages.strategy_editor.st") as mock_st:
            mock_st.session_state = {}
            yield mock_st
    
    @pytest.fixture
    def editor_page(self, mock_streamlit):
        """创建编辑器页面实例 / Create editor page instance"""
        return StrategyEditorPage()
    
    def test_validate_strategy_code_valid(self, editor_page):
        """测试验证有效策略代码 / Test validating valid strategy code"""
        code = """
import pandas as pd
import numpy as np

def execute_strategy(data, params):
    data['signal'] = 0
    return data
"""
        result = editor_page.validate_strategy_code(code)
        
        assert result.is_valid == True
    
    def test_validate_strategy_code_invalid_syntax(self, editor_page):
        """测试验证无效语法 / Test validating invalid syntax"""
        code = """
def broken(
    pass
"""
        result = editor_page.validate_strategy_code(code)
        
        assert result.is_valid == False
    
    def test_validate_strategy_code_missing_function(self, editor_page):
        """测试验证缺少函数 / Test validating missing function"""
        code = """
import pandas as pd

def some_other_function():
    pass
"""
        result = editor_page.validate_strategy_code(code)
        
        assert result.is_valid == False
    
    def test_save_strategy(self, editor_page, mock_streamlit):
        """测试保存策略 / Test saving strategy"""
        code = "def execute_strategy(data, params): return data"
        config = StrategyConfig(
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 12, 31),
            initial_capital=100000.0,
        )
        
        strategy_id = editor_page.save_strategy(code, config)
        
        assert strategy_id is not None
        assert len(strategy_id) > 0
    
    def test_save_load_round_trip(self, editor_page, mock_streamlit):
        """
        **Property 4: Strategy Save-Load Round Trip**
        测试策略保存加载往返
        Test strategy save-load round trip
        """
        original_code = """
import pandas as pd

def execute_strategy(data, params):
    data['signal'] = 0
    return data
"""
        original_config = StrategyConfig(
            start_date=datetime(2023, 1, 1),
            end_date=datetime(2023, 12, 31),
            initial_capital=100000.0,
            commission_rate=0.001,
        )
        
        # 保存 / Save
        strategy_id = editor_page.save_strategy(original_code, original_config)
        
        # 加载 / Load
        loaded_code, loaded_config = editor_page.load_strategy(strategy_id)
        
        # 验证 / Verify
        assert loaded_code == original_code
        assert loaded_config.initial_capital == original_config.initial_capital
        assert loaded_config.commission_rate == original_config.commission_rate
    
    def test_load_nonexistent_strategy(self, editor_page, mock_streamlit):
        """测试加载不存在的策略 / Test loading nonexistent strategy"""
        with pytest.raises(ValueError):
            editor_page.load_strategy("nonexistent-id")
    
    @given(
        capital=st.floats(min_value=1000, max_value=1000000, allow_nan=False),
        commission=st.floats(min_value=0, max_value=0.1, allow_nan=False),
    )
    @settings(max_examples=20)
    def test_save_load_preserves_config_property(
        self,
        mock_streamlit,
        capital: float,
        commission: float
    ):
        """
        **Property 4: Strategy Save-Load Round Trip**
        测试保存加载保持配置不变
        Test that save-load preserves configuration
        """
        with patch("src.ui.streamlit.pages.strategy_editor.st") as mock_st:
            mock_st.session_state = {}
            editor = StrategyEditorPage()
            
            code = "def execute_strategy(data, params): return data"
            config = StrategyConfig(
                start_date=datetime(2023, 1, 1),
                end_date=datetime(2023, 12, 31),
                initial_capital=capital,
                commission_rate=commission,
            )
            
            strategy_id = editor.save_strategy(code, config)
            loaded_code, loaded_config = editor.load_strategy(strategy_id)
            
            assert loaded_code == code
            assert loaded_config.initial_capital == capital
            assert loaded_config.commission_rate == commission
