"""
代码安全沙箱 / Code Security Sandbox

提供策略代码的静态分析和运行时隔离能力
Provides static analysis and runtime isolation for strategy code
"""

import ast
import asyncio
import hashlib
import re
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from pydantic import BaseModel, Field

from src.core.exceptions import QuantPlatformError


class SandboxError(QuantPlatformError):
    """沙箱异常 / Sandbox error"""
    pass


class SecurityViolation(BaseModel):
    """
    安全违规记录 / Security Violation Record
    """
    rule_id: str = Field(..., description="规则ID / Rule ID")
    severity: str = Field(..., description="严重程度 / Severity (high/medium/low)")
    message: str = Field(..., description="违规描述 / Violation description")
    line_number: Optional[int] = Field(default=None, description="行号 / Line number")
    code_snippet: Optional[str] = Field(default=None, description="代码片段 / Code snippet")


class SandboxConfig(BaseModel):
    """
    沙箱配置 / Sandbox Configuration
    """
    # 禁止的模块 / Forbidden modules
    forbidden_modules: List[str] = Field(
        default=[
            "os", "sys", "subprocess", "shutil", "socket", "requests",
            "urllib", "http", "ftplib", "smtplib", "telnetlib",
            "pickle", "marshal", "shelve", "dbm",
            "ctypes", "multiprocessing", "threading",
            "__builtins__", "builtins"
        ],
        description="禁止导入的模块 / Forbidden modules to import"
    )
    
    # 禁止的函数 / Forbidden functions
    forbidden_functions: List[str] = Field(
        default=[
            "eval", "exec", "compile", "open", "input",
            "__import__", "globals", "locals", "vars",
            "getattr", "setattr", "delattr", "hasattr",
            "exit", "quit"
        ],
        description="禁止调用的函数 / Forbidden functions to call"
    )
    
    # 禁止的模式 / Forbidden patterns
    forbidden_patterns: List[str] = Field(
        default=[
            r"__\w+__",  # 双下划线属性 / Dunder attributes
            r"\.read\s*\(",  # 文件读取 / File read
            r"\.write\s*\(",  # 文件写入 / File write
            r"\.system\s*\(",  # 系统调用 / System call
            r"\.popen\s*\(",  # 进程打开 / Process open
        ],
        description="禁止的代码模式 / Forbidden code patterns"
    )
    
    # 允许的模块 / Allowed modules
    allowed_modules: List[str] = Field(
        default=[
            "numpy", "pandas", "math", "datetime", "decimal",
            "collections", "itertools", "functools", "operator",
            "statistics", "random", "json", "typing", "dataclasses"
        ],
        description="允许导入的模块 / Allowed modules to import"
    )
    
    # 资源限制 / Resource limits
    max_execution_time: int = Field(default=60, description="最大执行时间(秒) / Max execution time in seconds")
    max_memory_mb: int = Field(default=512, description="最大内存(MB) / Max memory in MB")
    max_output_size: int = Field(default=1024 * 1024, description="最大输出大小(字节) / Max output size in bytes")
    
    # Docker配置 / Docker configuration
    use_docker: bool = Field(default=False, description="使用Docker隔离 / Use Docker isolation")
    docker_image: str = Field(default="python:3.10-slim", description="Docker镜像 / Docker image")


class StaticAnalyzer:
    """
    静态代码分析器 / Static Code Analyzer
    
    使用AST分析代码，检测潜在的安全问题
    Uses AST to analyze code and detect potential security issues
    """
    
    def __init__(self, config: SandboxConfig):
        """
        初始化分析器 / Initialize analyzer
        
        Args:
            config: 沙箱配置 / Sandbox configuration
        """
        self.config = config
        self._forbidden_modules = set(config.forbidden_modules)
        self._forbidden_functions = set(config.forbidden_functions)
        self._allowed_modules = set(config.allowed_modules)
    
    def analyze(self, code: str) -> List[SecurityViolation]:
        """
        分析代码 / Analyze code
        
        Args:
            code: 源代码 / Source code
        
        Returns:
            List[SecurityViolation]: 违规列表 / Violation list
        """
        violations = []
        
        # AST分析 / AST analysis
        try:
            tree = ast.parse(code)
            violations.extend(self._analyze_ast(tree, code))
        except SyntaxError as e:
            violations.append(SecurityViolation(
                rule_id="SYNTAX_ERROR",
                severity="high",
                message=f"语法错误 / Syntax error: {e}",
                line_number=e.lineno
            ))
            return violations
        
        # 模式匹配分析 / Pattern matching analysis
        violations.extend(self._analyze_patterns(code))
        
        return violations
    
    def _analyze_ast(self, tree: ast.AST, code: str) -> List[SecurityViolation]:
        """
        AST分析 / AST analysis
        """
        violations = []
        lines = code.split("\n")
        
        for node in ast.walk(tree):
            # 检查导入 / Check imports
            if isinstance(node, ast.Import):
                for alias in node.names:
                    module_name = alias.name.split(".")[0]
                    if module_name in self._forbidden_modules:
                        violations.append(SecurityViolation(
                            rule_id="FORBIDDEN_IMPORT",
                            severity="high",
                            message=f"禁止导入模块 / Forbidden module import: {alias.name}",
                            line_number=node.lineno,
                            code_snippet=lines[node.lineno - 1] if node.lineno <= len(lines) else None
                        ))
                    elif module_name not in self._allowed_modules:
                        violations.append(SecurityViolation(
                            rule_id="UNKNOWN_IMPORT",
                            severity="medium",
                            message=f"未知模块导入 / Unknown module import: {alias.name}",
                            line_number=node.lineno,
                            code_snippet=lines[node.lineno - 1] if node.lineno <= len(lines) else None
                        ))
            
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    module_name = node.module.split(".")[0]
                    if module_name in self._forbidden_modules:
                        violations.append(SecurityViolation(
                            rule_id="FORBIDDEN_IMPORT",
                            severity="high",
                            message=f"禁止导入模块 / Forbidden module import: {node.module}",
                            line_number=node.lineno,
                            code_snippet=lines[node.lineno - 1] if node.lineno <= len(lines) else None
                        ))
            
            # 检查函数调用 / Check function calls
            elif isinstance(node, ast.Call):
                func_name = self._get_func_name(node.func)
                if func_name in self._forbidden_functions:
                    violations.append(SecurityViolation(
                        rule_id="FORBIDDEN_FUNCTION",
                        severity="high",
                        message=f"禁止调用函数 / Forbidden function call: {func_name}",
                        line_number=node.lineno,
                        code_snippet=lines[node.lineno - 1] if node.lineno <= len(lines) else None
                    ))
            
            # 检查属性访问 / Check attribute access
            elif isinstance(node, ast.Attribute):
                if node.attr.startswith("__") and node.attr.endswith("__"):
                    violations.append(SecurityViolation(
                        rule_id="DUNDER_ACCESS",
                        severity="medium",
                        message=f"访问双下划线属性 / Dunder attribute access: {node.attr}",
                        line_number=node.lineno,
                        code_snippet=lines[node.lineno - 1] if node.lineno <= len(lines) else None
                    ))
        
        return violations
    
    def _get_func_name(self, node: ast.expr) -> str:
        """
        获取函数名 / Get function name
        """
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return node.attr
        return ""
    
    def _analyze_patterns(self, code: str) -> List[SecurityViolation]:
        """
        模式匹配分析 / Pattern matching analysis
        """
        violations = []
        lines = code.split("\n")
        
        for pattern in self.config.forbidden_patterns:
            for i, line in enumerate(lines, 1):
                if re.search(pattern, line):
                    violations.append(SecurityViolation(
                        rule_id="FORBIDDEN_PATTERN",
                        severity="medium",
                        message=f"匹配禁止模式 / Matched forbidden pattern: {pattern}",
                        line_number=i,
                        code_snippet=line.strip()
                    ))
        
        return violations


class CodeSandbox:
    """
    代码安全沙箱 / Code Security Sandbox
    
    提供策略代码的安全执行环境
    Provides secure execution environment for strategy code
    
    使用示例 / Usage Example:
        sandbox = CodeSandbox()
        
        # 静态分析 / Static analysis
        result = await sandbox.analyze(code)
        if result.is_safe:
            # 执行代码 / Execute code
            exec_result = await sandbox.execute(code, context)
    """
    
    def __init__(self, config: Optional[SandboxConfig] = None):
        """
        初始化沙箱 / Initialize sandbox
        
        Args:
            config: 沙箱配置 / Sandbox configuration
        """
        self.config = config or SandboxConfig()
        self._analyzer = StaticAnalyzer(self.config)
    
    async def analyze(self, code: str) -> "AnalysisResult":
        """
        分析代码安全性 / Analyze code security
        
        Args:
            code: 源代码 / Source code
        
        Returns:
            AnalysisResult: 分析结果 / Analysis result
        """
        violations = self._analyzer.analyze(code)
        
        # 计算代码哈希 / Calculate code hash
        code_hash = hashlib.sha256(code.encode()).hexdigest()
        
        # 判断是否安全 / Determine if safe
        high_severity = [v for v in violations if v.severity == "high"]
        is_safe = len(high_severity) == 0
        
        return AnalysisResult(
            is_safe=is_safe,
            violations=violations,
            code_hash=code_hash,
            analyzed_at=datetime.utcnow()
        )
    
    async def execute(
        self,
        code: str,
        context: Optional[Dict[str, Any]] = None,
        timeout: Optional[int] = None
    ) -> "ExecutionResult":
        """
        在沙箱中执行代码 / Execute code in sandbox
        
        Args:
            code: 源代码 / Source code
            context: 执行上下文 / Execution context
            timeout: 超时时间(秒) / Timeout in seconds
        
        Returns:
            ExecutionResult: 执行结果 / Execution result
        """
        # 先进行静态分析 / First perform static analysis
        analysis = await self.analyze(code)
        if not analysis.is_safe:
            return ExecutionResult(
                success=False,
                error="代码未通过安全检查 / Code failed security check",
                violations=analysis.violations
            )
        
        timeout = timeout or self.config.max_execution_time
        
        if self.config.use_docker:
            return await self._execute_in_docker(code, context, timeout)
        else:
            return await self._execute_in_process(code, context, timeout)
    
    async def _execute_in_process(
        self,
        code: str,
        context: Optional[Dict[str, Any]],
        timeout: int
    ) -> "ExecutionResult":
        """
        在受限进程中执行 / Execute in restricted process
        """
        # 创建受限的全局命名空间 / Create restricted global namespace
        restricted_globals = {
            "__builtins__": {
                "print": print,
                "len": len,
                "range": range,
                "enumerate": enumerate,
                "zip": zip,
                "map": map,
                "filter": filter,
                "sum": sum,
                "min": min,
                "max": max,
                "abs": abs,
                "round": round,
                "sorted": sorted,
                "list": list,
                "dict": dict,
                "set": set,
                "tuple": tuple,
                "str": str,
                "int": int,
                "float": float,
                "bool": bool,
                "True": True,
                "False": False,
                "None": None,
            }
        }
        
        # 添加允许的模块 / Add allowed modules
        for module_name in self.config.allowed_modules:
            try:
                module = __import__(module_name)
                restricted_globals[module_name] = module
            except ImportError:
                pass
        
        # 添加上下文 / Add context
        if context:
            restricted_globals.update(context)
        
        # 执行代码 / Execute code
        local_vars: Dict[str, Any] = {}
        
        def _exec():
            exec(code, restricted_globals, local_vars)
            return local_vars
        
        try:
            loop = asyncio.get_event_loop()
            result = await asyncio.wait_for(
                loop.run_in_executor(None, _exec),
                timeout=timeout
            )
            
            return ExecutionResult(
                success=True,
                output=result,
                execution_time=0.0  # TODO: 实际计时 / TODO: actual timing
            )
            
        except asyncio.TimeoutError:
            return ExecutionResult(
                success=False,
                error=f"执行超时 / Execution timeout: {timeout}s"
            )
        except Exception as e:
            return ExecutionResult(
                success=False,
                error=f"执行错误 / Execution error: {str(e)}"
            )
    
    async def _execute_in_docker(
        self,
        code: str,
        context: Optional[Dict[str, Any]],
        timeout: int
    ) -> "ExecutionResult":
        """
        在Docker容器中执行 / Execute in Docker container
        """
        # 创建临时文件 / Create temporary file
        with tempfile.NamedTemporaryFile(
            mode="w",
            suffix=".py",
            delete=False
        ) as f:
            # 写入上下文 / Write context
            if context:
                f.write("# Context\n")
                for key, value in context.items():
                    f.write(f"{key} = {repr(value)}\n")
                f.write("\n")
            
            # 写入代码 / Write code
            f.write(code)
            temp_file = f.name
        
        try:
            # 构建Docker命令 / Build Docker command
            cmd = [
                "docker", "run",
                "--rm",
                "--network", "none",  # 禁用网络 / Disable network
                "--memory", f"{self.config.max_memory_mb}m",
                "--cpus", "1",
                "-v", f"{temp_file}:/code.py:ro",
                self.config.docker_image,
                "python", "/code.py"
            ]
            
            # 执行 / Execute
            def _run():
                return subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=timeout
                )
            
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(None, _run)
            
            if result.returncode == 0:
                return ExecutionResult(
                    success=True,
                    output={"stdout": result.stdout},
                    execution_time=0.0
                )
            else:
                return ExecutionResult(
                    success=False,
                    error=result.stderr or "Unknown error"
                )
                
        except subprocess.TimeoutExpired:
            return ExecutionResult(
                success=False,
                error=f"Docker执行超时 / Docker execution timeout: {timeout}s"
            )
        except Exception as e:
            return ExecutionResult(
                success=False,
                error=f"Docker执行错误 / Docker execution error: {str(e)}"
            )
        finally:
            # 清理临时文件 / Cleanup temporary file
            Path(temp_file).unlink(missing_ok=True)


class AnalysisResult(BaseModel):
    """
    分析结果 / Analysis Result
    """
    is_safe: bool = Field(..., description="是否安全 / Whether safe")
    violations: List[SecurityViolation] = Field(default_factory=list, description="违规列表 / Violation list")
    code_hash: str = Field(default="", description="代码哈希 / Code hash")
    analyzed_at: datetime = Field(default_factory=datetime.utcnow, description="分析时间 / Analyzed at")
    
    @property
    def high_severity_count(self) -> int:
        """高严重性违规数量 / High severity violation count"""
        return len([v for v in self.violations if v.severity == "high"])
    
    @property
    def medium_severity_count(self) -> int:
        """中等严重性违规数量 / Medium severity violation count"""
        return len([v for v in self.violations if v.severity == "medium"])
    
    @property
    def low_severity_count(self) -> int:
        """低严重性违规数量 / Low severity violation count"""
        return len([v for v in self.violations if v.severity == "low"])


class ExecutionResult(BaseModel):
    """
    执行结果 / Execution Result
    """
    success: bool = Field(..., description="是否成功 / Whether successful")
    output: Optional[Dict[str, Any]] = Field(default=None, description="输出结果 / Output result")
    error: Optional[str] = Field(default=None, description="错误信息 / Error message")
    execution_time: float = Field(default=0.0, description="执行时间(秒) / Execution time in seconds")
    violations: List[SecurityViolation] = Field(default_factory=list, description="违规列表 / Violation list")
