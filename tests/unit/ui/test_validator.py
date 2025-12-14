# -*- coding: utf-8 -*-
"""
代码验证器测试
Code validator tests

**Feature: Phase 1.5research-workbench, Property 5: Syntax Validation Detection**
测试代码语法和结构验证
Tests code syntax and structure validation
"""
import pytest
from hypothesis import given, settings, strategies as st

from src.ui.streamlit.utils.validator import CodeValidator


class TestCodeValidator:
    """代码验证器测试 / Code validator tests"""
    
    def test_validate_syntax_valid_code(self):
        """测试有效代码语法验证 / Test valid code syntax validation"""
        code = """
def hello():
    print("Hello, World!")
"""
        result = CodeValidator.validate_syntax(code)
        
        assert result.is_valid == True
        assert len(result.errors) == 0
    
    def test_validate_syntax_invalid_code(self):
        """测试无效代码语法验证 / Test invalid code syntax validation"""
        code = """
def hello(
    print("Hello, World!")
"""
        result = CodeValidator.validate_syntax(code)
        
        assert result.is_valid == False
        assert len(result.errors) > 0
    
    def test_validate_syntax_error_has_line_number(self):
        """
        **Property 5: Syntax Validation Detection**
        测试语法错误包含行号
        Test that syntax errors include line numbers
        """
        code = """line1 = 1
line2 = 2
def broken(
line4 = 4
"""
        result = CodeValidator.validate_syntax(code)
        
        assert result.is_valid == False
        assert len(result.errors) > 0
        assert result.errors[0].line is not None
    
    def test_validate_strategy_structure_valid(self):
        """测试有效策略结构 / Test valid strategy structure"""
        code = """
import pandas as pd
import numpy as np

def execute_strategy(data, params):
    return data
"""
        result = CodeValidator.validate_strategy_structure(code)
        
        assert result.is_valid == True
    
    def test_validate_strategy_structure_missing_function(self):
        """测试缺少必要函数 / Test missing required function"""
        code = """
import pandas as pd

def some_other_function():
    pass
"""
        result = CodeValidator.validate_strategy_structure(code)
        
        assert result.is_valid == False
        assert any("execute_strategy" in e.message for e in result.errors)
    
    def test_validate_strategy_structure_missing_imports_warning(self):
        """测试缺少建议导入产生警告 / Test missing recommended imports produce warnings"""
        code = """
def execute_strategy(data, params):
    return data
"""
        result = CodeValidator.validate_strategy_structure(code)
        
        # 缺少导入应该产生警告而非错误 / Missing imports should produce warnings not errors
        assert result.is_valid == True
        assert len(result.warnings) > 0
    
    @given(
        invalid_syntax=st.sampled_from([
            "def broken(",
            "if True",
            "for i in",
            "class Test",
            "def func() return",
        ])
    )
    @settings(max_examples=10)
    def test_syntax_error_detection_property(self, invalid_syntax: str):
        """
        **Property 5: Syntax Validation Detection**
        测试语法错误被检测到
        Test that syntax errors are detected
        """
        result = CodeValidator.validate_syntax(invalid_syntax)
        
        assert result.is_valid == False
        assert len(result.errors) > 0
        # 错误包含描述 / Error contains description
        assert result.errors[0].message is not None
        assert len(result.errors[0].message) > 0
    
    def test_validate_strategy_full(self):
        """测试完整策略验证 / Test full strategy validation"""
        code = """
import pandas as pd
import numpy as np

def execute_strategy(data: pd.DataFrame, params: dict) -> pd.DataFrame:
    '''Execute trading strategy'''
    data['signal'] = 0
    return data
"""
        result = CodeValidator.validate_strategy(code)
        
        assert result.is_valid == True
        assert len(result.errors) == 0
