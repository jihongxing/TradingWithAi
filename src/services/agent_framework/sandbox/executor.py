"""
沙箱执行器实现 / Sandbox Executor Implementation

提供自定义智能体代码的安全执行环境。
Provides secure execution environment for custom agent code.
"""

import asyncio
import logging
import resource
import sys
from typing import Any, Callable, Dict, List, Optional, Set
import hashlib

from src.services.agent_framework.exceptions import (
    AgentErrorCode,
    SandboxError,
)

logger = logging.getLogger(__name__)


# 禁止的模块列表 / Forbidden modules list
FORBIDDEN_MODULES: Set[str] = {
    "os",
    "sys",
    "subprocess",
    "shutil",
    "socket",
    "requests",
    "urllib",
    "http",
    "ftplib",
    "smtplib",
    "pickle",
    "marshal",
    "shelve",
    "dbm",
    "sqlite3",
    "ctypes",
    "multiprocessing",
    "threading",
    "__builtins__",
}

# 禁止的内置函数 / Forbidden built-in functions
FORBIDDEN_BUILTINS: Set[str] = {
    "eval",
    "exec",
    "compile",
    "open",
    "input",
    "__import__",
    "globals",
    "locals",
    "vars",
    "dir",
    "getattr",
    "setattr",
    "delattr",
    "hasattr",
}

# 允许的模块白名单 / Allowed modules whitelist
ALLOWED_MODULES: Set[str] = {
    "math",
    "statistics",
    "datetime",
    "json",
    "re",
    "collections",
    "itertools",
    "functools",
    "operator",
    "decimal",
    "fractions",
    "random",
    "copy",
    "typing",
    "dataclasses",
    "enum",
    "uuid",
}


class SandboxConfig:
    """
    沙箱配置 / Sandbox Configuration
    
    定义沙箱执行的资源限制。
    Defines resource limits for sandbox execution.
    
    Attributes:
        max_memory_mb: 最大内存(MB) / Maximum memory in MB
        max_cpu_time_seconds: 最大CPU时间(秒) / Maximum CPU time in seconds
        max_execution_time_seconds: 最大执行时间(秒) / Maximum execution time in seconds
        allowed_modules: 允许的模块 / Allowed modules
    """
    
    def __init__(
        self,
        max_memory_mb: int = 256,
        max_cpu_time_seconds: int = 5,
        max_execution_time_seconds: int = 10,
        allowed_modules: Optional[Set[str]] = None
    ):
        self.max_memory_mb = max_memory_mb
        self.max_cpu_time_seconds = max_cpu_time_seconds
        self.max_execution_time_seconds = max_execution_time_seconds
        self.allowed_modules = allowed_modules or ALLOWED_MODULES.copy()


class SandboxExecutor:
    """
    沙箱执行器 / Sandbox Executor
    
    在受限环境中执行自定义代码。
    Execute custom code in a restricted environment.
    
    Attributes:
        config: 沙箱配置 / Sandbox configuration
    """
    
    def __init__(self, config: Optional[SandboxConfig] = None):
        """
        初始化沙箱执行器 / Initialize sandbox executor
        
        Args:
            config: 沙箱配置 / Sandbox configuration
        """
        self._config = config or SandboxConfig()
        self._safe_builtins = self._create_safe_builtins()
    
    def validate_code(self, code: str) -> List[str]:
        """
        验证代码 / Validate code
        
        检查代码是否包含禁止的模式。
        Check if code contains forbidden patterns.
        
        Args:
            code: 要验证的代码 / Code to validate
            
        Returns:
            错误消息列表 / List of error messages
        """
        errors = []
        
        # 检查禁止的导入 / Check forbidden imports
        for module in FORBIDDEN_MODULES:
            if f"import {module}" in code or f"from {module}" in code:
                errors.append(f"Forbidden module import: {module}")
        
        # 检查禁止的内置函数 / Check forbidden built-in functions
        for builtin in FORBIDDEN_BUILTINS:
            if f"{builtin}(" in code:
                errors.append(f"Forbidden built-in function: {builtin}")
        
        # 检查危险模式 / Check dangerous patterns
        dangerous_patterns = [
            ("__", "Double underscore access"),
            ("subprocess", "Subprocess access"),
            ("os.system", "System command execution"),
            ("eval(", "Eval function"),
            ("exec(", "Exec function"),
            ("open(", "File open"),
            ("socket", "Socket access"),
        ]
        
        for pattern, description in dangerous_patterns:
            if pattern in code:
                errors.append(f"Dangerous pattern detected: {description}")
        
        return errors
    
    def compute_checksum(self, code: str) -> str:
        """
        计算代码校验和 / Compute code checksum
        
        Args:
            code: 代码字符串 / Code string
            
        Returns:
            SHA256校验和 / SHA256 checksum
        """
        return hashlib.sha256(code.encode()).hexdigest()
    
    def validate_checksum(self, code: str, expected_checksum: str) -> bool:
        """
        验证代码校验和 / Validate code checksum
        
        Args:
            code: 代码字符串 / Code string
            expected_checksum: 期望的校验和 / Expected checksum
            
        Returns:
            校验和是否匹配 / Whether checksum matches
        """
        return self.compute_checksum(code) == expected_checksum
    
    async def execute(
        self,
        code: str,
        function_name: str,
        args: tuple = (),
        kwargs: Optional[Dict[str, Any]] = None
    ) -> Any:
        """
        执行代码 / Execute code
        
        在沙箱环境中执行代码。
        Execute code in sandbox environment.
        
        Args:
            code: 要执行的代码 / Code to execute
            function_name: 要调用的函数名 / Function name to call
            args: 位置参数 / Positional arguments
            kwargs: 关键字参数 / Keyword arguments
            
        Returns:
            执行结果 / Execution result
            
        Raises:
            SandboxError: 执行失败 / Execution failed
        """
        kwargs = kwargs or {}
        
        # 验证代码 / Validate code
        errors = self.validate_code(code)
        if errors:
            raise SandboxError(
                message=f"Code validation failed: {'; '.join(errors)}",
                code=AgentErrorCode.CODE_VALIDATION_FAILED,
                details={"errors": errors},
            )
        
        # 创建受限执行环境 / Create restricted execution environment
        restricted_globals = self._create_restricted_globals()
        
        try:
            # 编译代码 / Compile code
            compiled = compile(code, "<sandbox>", "exec")
            
            # 执行代码定义 / Execute code definition
            exec(compiled, restricted_globals)
            
            # 获取目标函数 / Get target function
            if function_name not in restricted_globals:
                raise SandboxError(
                    message=f"Function '{function_name}' not found in code",
                    code=AgentErrorCode.CODE_VALIDATION_FAILED,
                    details={"function_name": function_name},
                )
            
            func = restricted_globals[function_name]
            
            # 带超时执行 / Execute with timeout
            result = await asyncio.wait_for(
                self._execute_with_limits(func, args, kwargs),
                timeout=self._config.max_execution_time_seconds
            )
            
            return result
            
        except asyncio.TimeoutError:
            raise SandboxError(
                message=f"Execution timeout after {self._config.max_execution_time_seconds}s",
                code=AgentErrorCode.EXECUTION_TIMEOUT,
            )
        except MemoryError:
            raise SandboxError(
                message="Memory limit exceeded",
                code=AgentErrorCode.MEMORY_LIMIT_EXCEEDED,
            )
        except SandboxError:
            raise
        except Exception as e:
            raise SandboxError(
                message=f"Execution failed: {str(e)}",
                code=AgentErrorCode.SANDBOX_VIOLATION,
                details={"error": str(e), "error_type": type(e).__name__},
            )
    
    async def _execute_with_limits(
        self,
        func: Callable,
        args: tuple,
        kwargs: Dict[str, Any]
    ) -> Any:
        """
        带资源限制执行 / Execute with resource limits
        
        Args:
            func: 要执行的函数 / Function to execute
            args: 位置参数 / Positional arguments
            kwargs: 关键字参数 / Keyword arguments
            
        Returns:
            执行结果 / Execution result
        """
        # 在非Windows系统上设置资源限制 / Set resource limits on non-Windows systems
        if sys.platform != "win32":
            try:
                # 设置内存限制 / Set memory limit
                memory_limit = self._config.max_memory_mb * 1024 * 1024
                resource.setrlimit(resource.RLIMIT_AS, (memory_limit, memory_limit))
                
                # 设置CPU时间限制 / Set CPU time limit
                resource.setrlimit(
                    resource.RLIMIT_CPU,
                    (self._config.max_cpu_time_seconds, self._config.max_cpu_time_seconds)
                )
            except Exception as e:
                logger.warning(f"Failed to set resource limits: {e}")
        
        # 执行函数 / Execute function
        if asyncio.iscoroutinefunction(func):
            return await func(*args, **kwargs)
        else:
            return func(*args, **kwargs)
    
    def _create_safe_builtins(self) -> Dict[str, Any]:
        """
        创建安全的内置函数 / Create safe built-in functions
        
        Returns:
            安全的内置函数字典 / Safe built-in functions dictionary
        """
        import builtins
        
        safe_builtins = {}
        
        # 允许的内置函数 / Allowed built-in functions
        allowed = {
            "abs", "all", "any", "bin", "bool", "bytes", "callable",
            "chr", "complex", "dict", "divmod", "enumerate", "filter",
            "float", "format", "frozenset", "hash", "hex", "id", "int",
            "isinstance", "issubclass", "iter", "len", "list", "map",
            "max", "min", "next", "object", "oct", "ord", "pow", "print",
            "range", "repr", "reversed", "round", "set", "slice", "sorted",
            "str", "sum", "tuple", "type", "zip",
        }
        
        for name in allowed:
            if hasattr(builtins, name):
                safe_builtins[name] = getattr(builtins, name)
        
        # 添加安全的异常类 / Add safe exception classes
        safe_builtins["Exception"] = Exception
        safe_builtins["ValueError"] = ValueError
        safe_builtins["TypeError"] = TypeError
        safe_builtins["KeyError"] = KeyError
        safe_builtins["IndexError"] = IndexError
        safe_builtins["AttributeError"] = AttributeError
        
        return safe_builtins
    
    def _create_restricted_globals(self) -> Dict[str, Any]:
        """
        创建受限的全局命名空间 / Create restricted global namespace
        
        Returns:
            受限的全局命名空间 / Restricted global namespace
        """
        restricted = {
            "__builtins__": self._safe_builtins,
            "__name__": "__sandbox__",
            "__doc__": None,
        }
        
        # 导入允许的模块 / Import allowed modules
        for module_name in self._config.allowed_modules:
            try:
                module = __import__(module_name)
                restricted[module_name] = module
            except ImportError:
                pass
        
        return restricted
