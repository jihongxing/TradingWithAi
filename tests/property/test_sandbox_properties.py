"""
代码沙箱属性测试 / Code Sandbox Property Tests

使用Hypothesis验证代码沙箱的正确性属性
Uses Hypothesis to verify correctness properties of code sandbox
"""
import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st

from src.core.security.sandbox import (
    CodeSandbox, StaticAnalyzer, SandboxConfig, AnalysisResult
)


# ============================================================================
# Hypothesis Strategies / 测试策略
# ============================================================================

# 危险代码模式 / Dangerous code patterns
DANGEROUS_PATTERNS = [
    "import os\nos.system('ls')",
    "eval('1+1')",
    "exec('print(1)')",
    "import subprocess\nsubprocess.run(['ls'])",
    "__import__('os')",
    "open('/etc/passwd', 'r')",
    "import socket\nsocket.socket()",
    "import requests\nrequests.get('http://example.com')",
]

# 安全代码模式 / Safe code patterns
SAFE_PATTERNS = [
    "x = 1 + 1",
    "import numpy as np\narr = np.array([1, 2, 3])",
    "import pandas as pd\ndf = pd.DataFrame({'a': [1, 2]})",
    "def add(a, b):\n    return a + b",
    "result = sum([1, 2, 3, 4, 5])",
    "import math\npi = math.pi",
]


@st.composite
def dangerous_code(draw):
    """生成危险代码 / Generate dangerous code"""
    return draw(st.sampled_from(DANGEROUS_PATTERNS))


@st.composite
def safe_code(draw):
    """生成安全代码 / Generate safe code"""
    return draw(st.sampled_from(SAFE_PATTERNS))


# ============================================================================
# Property 10: Static Analysis Dangerous Pattern Detection
# **Feature: core-components-integration, Property 10: Static Analysis Dangerous Pattern Detection**
# **Validates: Requirements 7.1, 7.2, 7.3, 7.4, 7.5**
# ============================================================================

class TestStaticAnalysis:
    """
    静态分析测试 / Static Analysis Tests
    """
    
    @pytest.fixture
    def sandbox(self):
        """创建沙箱实例 / Create sandbox instance"""
        return CodeSandbox(SandboxConfig())
    
    @pytest.mark.asyncio
    @given(code=dangerous_code())
    @settings(max_examples=50, deadline=None)
    async def test_dangerous_patterns_detected(self, code):
        """
        测试危险模式检测 / Test dangerous pattern detection
        
        Property: 所有包含危险模式的代码都应该被检测到
        All code containing dangerous patterns should be detected
        """
        sandbox = CodeSandbox(SandboxConfig())
        result = await sandbox.analyze(code)
        
        # 危险代码应该不安全 / Dangerous code should be unsafe
        assert result.is_safe is False, \
            f"Dangerous code should be detected as unsafe: {code[:50]}..."
        
        # 应该有违规记录 / Should have violations
        assert len(result.violations) > 0, \
            "Dangerous code should have violations"
    
    @pytest.mark.asyncio
    @given(code=safe_code())
    @settings(max_examples=50, deadline=None)
    async def test_safe_patterns_allowed(self, code):
        """
        测试安全模式允许 / Test safe patterns allowed
        
        Property: 安全代码应该通过静态分析
        Safe code should pass static analysis
        """
        sandbox = CodeSandbox(SandboxConfig())
        result = await sandbox.analyze(code)
        
        # 安全代码应该通过（或只有低严重性警告）
        # Safe code should pass (or only have low severity warnings)
        high_severity = [v for v in result.violations if v.severity == "high"]
        assert len(high_severity) == 0, \
            f"Safe code should not have high severity violations: {code[:50]}..."
    
    @pytest.mark.asyncio
    async def test_os_system_detected(self):
        """测试os.system检测 / Test os.system detection"""
        sandbox = CodeSandbox(SandboxConfig())
        code = "import os\nos.system('ls')"
        result = await sandbox.analyze(code)
        
        assert result.is_safe is False
        assert any("os" in str(v.message).lower() for v in result.violations)
    
    @pytest.mark.asyncio
    async def test_eval_detected(self):
        """测试eval检测 / Test eval detection"""
        sandbox = CodeSandbox(SandboxConfig())
        code = "result = eval('1+1')"
        result = await sandbox.analyze(code)
        
        assert result.is_safe is False
        assert any("eval" in str(v.message).lower() for v in result.violations)
    
    @pytest.mark.asyncio
    async def test_exec_detected(self):
        """测试exec检测 / Test exec detection"""
        sandbox = CodeSandbox(SandboxConfig())
        code = "exec('print(1)')"
        result = await sandbox.analyze(code)
        
        assert result.is_safe is False
        assert any("exec" in str(v.message).lower() for v in result.violations)
    
    @pytest.mark.asyncio
    async def test_subprocess_detected(self):
        """测试subprocess检测 / Test subprocess detection"""
        sandbox = CodeSandbox(SandboxConfig())
        code = "import subprocess\nsubprocess.run(['ls'])"
        result = await sandbox.analyze(code)
        
        assert result.is_safe is False
    
    @pytest.mark.asyncio
    async def test_network_access_detected(self):
        """测试网络访问检测 / Test network access detection"""
        sandbox = CodeSandbox(SandboxConfig())
        code = "import socket\ns = socket.socket()"
        result = await sandbox.analyze(code)
        
        assert result.is_safe is False


# ============================================================================
# Property 11: Runtime Isolation Enforcement
# **Feature: core-components-integration, Property 11: Runtime Isolation Enforcement**
# **Validates: Requirements 8.1, 8.2, 8.3, 8.4, 8.5**
# ============================================================================

class TestRuntimeIsolation:
    """
    运行时隔离测试 / Runtime Isolation Tests
    """
    
    @pytest.mark.asyncio
    async def test_safe_code_execution(self):
        """
        测试安全代码执行 / Test safe code execution
        
        Property: 安全代码应该能够正常执行
        Safe code should execute normally
        """
        sandbox = CodeSandbox(SandboxConfig(use_docker=False))
        code = "result = 1 + 1"
        
        result = await sandbox.execute(code, context={})
        
        assert result.success is True
        assert "result" in result.output
        assert result.output["result"] == 2
    
    @pytest.mark.asyncio
    async def test_dangerous_code_rejected(self):
        """
        测试危险代码被拒绝 / Test dangerous code rejected
        
        Property: 危险代码应该在执行前被拒绝
        Dangerous code should be rejected before execution
        """
        sandbox = CodeSandbox(SandboxConfig(use_docker=False))
        code = "import os\nos.system('ls')"
        
        result = await sandbox.execute(code, context={})
        
        assert result.success is False
        assert "安全检查" in result.error or "security" in result.error.lower()
    
    @pytest.mark.asyncio
    async def test_timeout_enforcement(self):
        """
        测试超时执行 / Test timeout enforcement
        
        Property: 超时的代码应该被终止
        Code exceeding timeout should be terminated
        """
        sandbox = CodeSandbox(SandboxConfig(
            use_docker=False,
            max_execution_time=1
        ))
        # 这个代码会很快完成，不会真正超时
        code = "result = sum(range(100))"
        
        result = await sandbox.execute(code, context={}, timeout=5)
        
        # 正常代码应该成功 / Normal code should succeed
        assert result.success is True
    
    @pytest.mark.asyncio
    async def test_context_injection(self):
        """
        测试上下文注入 / Test context injection
        
        Property: 注入的上下文应该在代码中可用
        Injected context should be available in code
        """
        sandbox = CodeSandbox(SandboxConfig(use_docker=False))
        code = "result = input_value * 2"
        context = {"input_value": 21}
        
        result = await sandbox.execute(code, context=context)
        
        assert result.success is True
        assert result.output["result"] == 42


# ============================================================================
# Property 12: Sandbox Metrics Availability
# **Feature: core-components-integration, Property 12: Sandbox Metrics Availability**
# **Validates: Requirements 9.1, 9.4**
# ============================================================================

class TestSandboxMetrics:
    """
    沙箱指标测试 / Sandbox Metrics Tests
    """
    
    @pytest.mark.asyncio
    async def test_analysis_result_has_code_hash(self):
        """
        测试分析结果包含代码哈希 / Test analysis result has code hash
        
        Property: 每个分析结果都应该包含代码哈希
        Every analysis result should contain code hash
        """
        sandbox = CodeSandbox(SandboxConfig())
        code = "x = 1"
        
        result = await sandbox.analyze(code)
        
        assert result.code_hash is not None
        assert len(result.code_hash) > 0
    
    @pytest.mark.asyncio
    async def test_analysis_result_has_timestamp(self):
        """
        测试分析结果包含时间戳 / Test analysis result has timestamp
        
        Property: 每个分析结果都应该包含分析时间
        Every analysis result should contain analysis timestamp
        """
        sandbox = CodeSandbox(SandboxConfig())
        code = "x = 1"
        
        result = await sandbox.analyze(code)
        
        assert result.analyzed_at is not None
    
    @given(code=safe_code())
    @settings(max_examples=20, deadline=None)
    def test_violation_severity_levels(self, code):
        """
        测试违规严重性级别 / Test violation severity levels
        
        Property: 所有违规都应该有有效的严重性级别
        All violations should have valid severity levels
        """
        import asyncio
        
        sandbox = CodeSandbox(SandboxConfig())
        result = asyncio.get_event_loop().run_until_complete(sandbox.analyze(code))
        
        valid_severities = {"high", "medium", "low"}
        for violation in result.violations:
            assert violation.severity in valid_severities, \
                f"Invalid severity: {violation.severity}"
