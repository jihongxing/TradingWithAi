# -*- coding: utf-8 -*-
"""
代码验证器
Code validator

验证Python策略代码的语法和结构
Validates Python strategy code syntax and structure
"""
import ast
from typing import List, Set

from src.ui.streamlit.models import ValidationError, ValidationResult


class CodeValidator:
    """
    代码验证器
    Code validator
    """
    
    # 策略代码必须包含的函数 / Required functions in strategy code
    REQUIRED_FUNCTIONS = {"execute_strategy"}
    
    # 策略代码必须包含的导入 / Required imports in strategy code
    REQUIRED_IMPORTS = {"pandas", "numpy"}
    
    @staticmethod
    def validate_syntax(code: str) -> ValidationResult:
        """
        验证Python语法
        Validate Python syntax
        
        Args:
            code: Python代码 / Python code
            
        Returns:
            ValidationResult: 验证结果 / Validation result
        """
        errors: List[ValidationError] = []
        
        try:
            ast.parse(code)
            return ValidationResult(is_valid=True, errors=[])
        except SyntaxError as e:
            errors.append(ValidationError(
                line=e.lineno,
                column=e.offset,
                message=str(e.msg) if e.msg else "语法错误 / Syntax error",
                code="SYNTAX_ERROR"
            ))
            return ValidationResult(is_valid=False, errors=errors)
    
    @staticmethod
    def validate_strategy_structure(code: str) -> ValidationResult:
        """
        验证策略代码结构
        Validate strategy code structure
        
        检查是否包含必要的函数签名
        Checks if required function signatures are present
        
        Args:
            code: Python代码 / Python code
            
        Returns:
            ValidationResult: 验证结果 / Validation result
        """
        errors: List[ValidationError] = []
        warnings: List[ValidationError] = []
        
        # 首先检查语法 / First check syntax
        syntax_result = CodeValidator.validate_syntax(code)
        if not syntax_result.is_valid:
            return syntax_result
        
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return ValidationResult(is_valid=False, errors=errors)
        
        # 收集定义的函数 / Collect defined functions
        defined_functions: Set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                defined_functions.add(node.name)
        
        # 检查必要函数 / Check required functions
        missing_functions = CodeValidator.REQUIRED_FUNCTIONS - defined_functions
        for func in missing_functions:
            errors.append(ValidationError(
                message=f"缺少必要函数: {func} / Missing required function: {func}",
                code="MISSING_FUNCTION"
            ))
        
        # 收集导入的模块 / Collect imported modules
        imported_modules: Set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported_modules.add(alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imported_modules.add(node.module.split(".")[0])
        
        # 检查建议的导入(作为警告) / Check recommended imports (as warnings)
        missing_imports = CodeValidator.REQUIRED_IMPORTS - imported_modules
        for module in missing_imports:
            warnings.append(ValidationError(
                message=f"建议导入模块: {module} / Recommended import: {module}",
                code="MISSING_IMPORT"
            ))
        
        return ValidationResult(
            is_valid=len(errors) == 0,
            errors=errors,
            warnings=warnings
        )
    
    @staticmethod
    def validate_strategy(code: str) -> ValidationResult:
        """
        完整验证策略代码
        Fully validate strategy code
        
        包括语法检查和结构检查
        Includes syntax check and structure check
        
        Args:
            code: Python代码 / Python code
            
        Returns:
            ValidationResult: 验证结果 / Validation result
        """
        # 语法验证 / Syntax validation
        syntax_result = CodeValidator.validate_syntax(code)
        if not syntax_result.is_valid:
            return syntax_result
        
        # 结构验证 / Structure validation
        return CodeValidator.validate_strategy_structure(code)
