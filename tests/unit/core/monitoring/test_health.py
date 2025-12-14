"""
健康检查模块属性测试 / Health Check Module Property Tests

使用Hypothesis进行属性测试，验证健康检查的核心行为
Uses Hypothesis for property-based testing to verify health check core behaviors

测试属性 / Test Properties:
1. 健康检查响应格式一致性 / Health check response format consistency
2. 依赖失败传播 / Dependency failure propagation
3. 连续失败状态转换 / Consecutive failure state transition
4. 健康恢复状态转换 / Health recovery state transition
"""

import asyncio
from datetime import datetime
from typing import List
from unittest.mock import AsyncMock, MagicMock

import pytest
from hypothesis import given, settings, strategies as st, assume

from src.core.monitoring.interfaces import HealthStatus, DependencyInfo
from src.core.monitoring.health import (
    HealthChecker,
    PostgresHealthChecker,
    RedisHealthChecker,
    HealthAggregator,
)


# ============================================================================
# 测试用健康检查器 / Test Health Checker
# ============================================================================

class MockHealthChecker(HealthChecker):
    """
    模拟健康检查器 / Mock Health Checker
    
    用于测试的可控健康检查器
    Controllable health checker for testing
    """
    
    def __init__(
        self,
        name: str = "mock",
        should_succeed: bool = True,
        latency_ms: float = 1.0,
        critical: bool = True
    ):
        super().__init__(name=name, timeout=5.0, critical=critical)
        self._should_succeed = should_succeed
        self._latency_ms = latency_ms
    
    def set_success(self, should_succeed: bool) -> None:
        """设置是否成功 / Set whether to succeed"""
        self._should_succeed = should_succeed
    
    async def _do_check(self) -> DependencyInfo:
        """执行模拟检查 / Execute mock check"""
        if self._should_succeed:
            return DependencyInfo(
                name=self._name,
                status=HealthStatus.HEALTHY,
                latency_ms=self._latency_ms,
                message="Mock check successful"
            )
        else:
            return DependencyInfo(
                name=self._name,
                status=HealthStatus.UNHEALTHY,
                latency_ms=self._latency_ms,
                message="Mock check failed"
            )


# ============================================================================
# Property 1: 健康检查响应格式一致性 / Health Check Response Format Consistency
# Validates: Requirements 1.1
# ============================================================================

class TestHealthCheckResponseFormat:
    """
    测试健康检查响应格式 / Test Health Check Response Format
    
    验证所有健康检查响应都包含必需字段
    Verifies all health check responses contain required fields
    """
    
    @given(
        name=st.text(min_size=1, max_size=50).filter(lambda x: x.strip()),
        should_succeed=st.booleans(),
        latency=st.floats(min_value=0.1, max_value=100.0)
    )
    @settings(max_examples=50)
    @pytest.mark.asyncio
    async def test_response_contains_required_fields(
        self,
        name: str,
        should_succeed: bool,
        latency: float
    ):
        """
        测试响应包含必需字段 / Test response contains required fields
        
        Property: 任何健康检查响应都必须包含name, status, latency_ms, message字段
        Property: Any health check response must contain name, status, latency_ms, message fields
        """
        checker = MockHealthChecker(
            name=name.strip(),
            should_succeed=should_succeed,
            latency_ms=latency
        )
        
        result = await checker.check()
        
        # 验证必需字段存在 / Verify required fields exist
        assert result.name is not None
        assert result.status is not None
        assert result.latency_ms is not None
        assert result.message is not None
        assert result.last_check is not None
        assert result.consecutive_failures is not None
        
        # 验证字段类型 / Verify field types
        assert isinstance(result.name, str)
        assert isinstance(result.status, HealthStatus)
        assert isinstance(result.latency_ms, float)
        assert isinstance(result.message, str)
        assert isinstance(result.last_check, datetime)
        assert isinstance(result.consecutive_failures, int)
    
    @given(
        name=st.text(min_size=1, max_size=50).filter(lambda x: x.strip())
    )
    @settings(max_examples=20)
    @pytest.mark.asyncio
    async def test_response_to_dict_format(self, name: str):
        """
        测试to_dict格式 / Test to_dict format
        
        Property: to_dict()返回的字典必须包含所有必需键
        Property: to_dict() must return dict with all required keys
        """
        checker = MockHealthChecker(name=name.strip())
        result = await checker.check()
        
        result_dict = result.to_dict()
        
        required_keys = {
            "name", "status", "latency_ms", "message",
            "details", "last_check", "consecutive_failures"
        }
        
        assert required_keys.issubset(result_dict.keys())
        assert result_dict["status"] in ["healthy", "degraded", "unhealthy"]


# ============================================================================
# Property 2: 依赖失败传播 / Dependency Failure Propagation
# Validates: Requirements 1.3
# ============================================================================

class TestDependencyFailurePropagation:
    """
    测试依赖失败传播 / Test Dependency Failure Propagation
    
    验证关键依赖失败会正确传播到整体状态
    Verifies critical dependency failures propagate correctly to overall status
    """
    
    @given(
        num_healthy=st.integers(min_value=0, max_value=5),
        num_unhealthy_critical=st.integers(min_value=1, max_value=3)
    )
    @settings(max_examples=30)
    @pytest.mark.asyncio
    async def test_critical_dependency_failure_propagates(
        self,
        num_healthy: int,
        num_unhealthy_critical: int
    ):
        """
        测试关键依赖失败传播 / Test critical dependency failure propagation
        
        Property: 任何关键依赖UNHEALTHY时，整体状态必须为UNHEALTHY
        Property: When any critical dependency is UNHEALTHY, overall status must be UNHEALTHY
        """
        aggregator = HealthAggregator(version="test")
        
        # 添加健康的检查器 / Add healthy checkers
        for i in range(num_healthy):
            checker = MockHealthChecker(
                name=f"healthy_{i}",
                should_succeed=True,
                critical=True
            )
            aggregator.register(checker)
        
        # 添加不健康的关键检查器 / Add unhealthy critical checkers
        for i in range(num_unhealthy_critical):
            checker = MockHealthChecker(
                name=f"unhealthy_critical_{i}",
                should_succeed=False,
                critical=True
            )
            # 模拟连续失败达到阈值 / Simulate consecutive failures reaching threshold
            for _ in range(HealthChecker.FAILURE_THRESHOLD):
                await checker.check()
            aggregator.register(checker)
        
        result = await aggregator.check_all()
        
        # 关键依赖失败必须导致整体UNHEALTHY / Critical failure must cause overall UNHEALTHY
        assert result["status"] == "unhealthy"
    
    @given(
        num_healthy=st.integers(min_value=1, max_value=5),
        num_unhealthy_non_critical=st.integers(min_value=1, max_value=3)
    )
    @settings(max_examples=30)
    @pytest.mark.asyncio
    async def test_non_critical_dependency_failure_degrades(
        self,
        num_healthy: int,
        num_unhealthy_non_critical: int
    ):
        """
        测试非关键依赖失败降级 / Test non-critical dependency failure degradation
        
        Property: 非关键依赖UNHEALTHY时，整体状态应为DEGRADED而非UNHEALTHY
        Property: When non-critical dependency is UNHEALTHY, overall status should be DEGRADED not UNHEALTHY
        """
        aggregator = HealthAggregator(version="test")
        
        # 添加健康的关键检查器 / Add healthy critical checkers
        for i in range(num_healthy):
            checker = MockHealthChecker(
                name=f"healthy_{i}",
                should_succeed=True,
                critical=True
            )
            aggregator.register(checker)
        
        # 添加不健康的非关键检查器 / Add unhealthy non-critical checkers
        for i in range(num_unhealthy_non_critical):
            checker = MockHealthChecker(
                name=f"unhealthy_non_critical_{i}",
                should_succeed=False,
                critical=False
            )
            # 模拟连续失败达到阈值 / Simulate consecutive failures reaching threshold
            for _ in range(HealthChecker.FAILURE_THRESHOLD):
                await checker.check()
            aggregator.register(checker)
        
        result = await aggregator.check_all()
        
        # 非关键依赖失败应导致DEGRADED / Non-critical failure should cause DEGRADED
        assert result["status"] == "degraded"


# ============================================================================
# Property 3: 连续失败状态转换 / Consecutive Failure State Transition
# Validates: Requirements 1.4
# ============================================================================

class TestConsecutiveFailureStateTransition:
    """
    测试连续失败状态转换 / Test Consecutive Failure State Transition
    
    验证连续失败次数正确触发状态转换
    Verifies consecutive failure count correctly triggers state transitions
    """
    
    @given(
        failure_count=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=30)
    @pytest.mark.asyncio
    async def test_failure_threshold_triggers_unhealthy(self, failure_count: int):
        """
        测试失败阈值触发UNHEALTHY / Test failure threshold triggers UNHEALTHY
        
        Property: 连续失败次数>=FAILURE_THRESHOLD时，状态必须为UNHEALTHY
        Property: When consecutive failures >= FAILURE_THRESHOLD, status must be UNHEALTHY
        """
        checker = MockHealthChecker(name="test", should_succeed=False)
        
        # 执行指定次数的失败检查 / Execute specified number of failed checks
        for _ in range(failure_count):
            result = await checker.check()
        
        if failure_count >= HealthChecker.FAILURE_THRESHOLD:
            assert result.status == HealthStatus.UNHEALTHY
        else:
            assert result.status == HealthStatus.DEGRADED
    
    @pytest.mark.asyncio
    async def test_single_failure_causes_degraded(self):
        """
        测试单次失败导致DEGRADED / Test single failure causes DEGRADED
        
        Property: 首次失败后状态应为DEGRADED而非UNHEALTHY
        Property: After first failure, status should be DEGRADED not UNHEALTHY
        """
        checker = MockHealthChecker(name="test", should_succeed=False)
        
        result = await checker.check()
        
        assert result.status == HealthStatus.DEGRADED
        assert result.consecutive_failures == 1
    
    @pytest.mark.asyncio
    async def test_consecutive_failures_increment(self):
        """
        测试连续失败计数递增 / Test consecutive failure count increments
        
        Property: 每次失败后consecutive_failures应递增
        Property: consecutive_failures should increment after each failure
        """
        checker = MockHealthChecker(name="test", should_succeed=False)
        
        for expected_count in range(1, 6):
            result = await checker.check()
            assert result.consecutive_failures == expected_count


# ============================================================================
# Property 4: 健康恢复状态转换 / Health Recovery State Transition
# Validates: Requirements 1.5
# ============================================================================

class TestHealthRecoveryStateTransition:
    """
    测试健康恢复状态转换 / Test Health Recovery State Transition
    
    验证从UNHEALTHY恢复到HEALTHY的状态转换
    Verifies state transition from UNHEALTHY back to HEALTHY
    """
    
    @pytest.mark.asyncio
    async def test_recovery_requires_consecutive_successes(self):
        """
        测试恢复需要连续成功 / Test recovery requires consecutive successes
        
        Property: 从UNHEALTHY恢复需要RECOVERY_THRESHOLD次连续成功
        Property: Recovery from UNHEALTHY requires RECOVERY_THRESHOLD consecutive successes
        """
        checker = MockHealthChecker(name="test", should_succeed=False)
        
        # 先达到UNHEALTHY状态 / First reach UNHEALTHY state
        for _ in range(HealthChecker.FAILURE_THRESHOLD):
            await checker.check()
        
        result = await checker.check()
        assert result.status == HealthStatus.UNHEALTHY
        
        # 切换到成功 / Switch to success
        checker.set_success(True)
        
        # 第一次成功后应该是DEGRADED / After first success should be DEGRADED
        result = await checker.check()
        assert result.status == HealthStatus.DEGRADED
        
        # 继续成功直到恢复 / Continue success until recovery
        for i in range(1, HealthChecker.RECOVERY_THRESHOLD):
            result = await checker.check()
        
        # 达到恢复阈值后应该是HEALTHY / After reaching recovery threshold should be HEALTHY
        assert result.status == HealthStatus.HEALTHY
    
    @pytest.mark.asyncio
    async def test_success_resets_failure_count(self):
        """
        测试成功重置失败计数 / Test success resets failure count
        
        Property: 成功检查后consecutive_failures应重置为0
        Property: After successful check, consecutive_failures should reset to 0
        """
        checker = MockHealthChecker(name="test", should_succeed=False)
        
        # 累积一些失败 / Accumulate some failures
        for _ in range(2):
            await checker.check()
        
        # 切换到成功 / Switch to success
        checker.set_success(True)
        result = await checker.check()
        
        assert result.consecutive_failures == 0
    
    @given(
        failures_before_recovery=st.integers(
            min_value=HealthChecker.FAILURE_THRESHOLD,
            max_value=10
        )
    )
    @settings(max_examples=20)
    @pytest.mark.asyncio
    async def test_recovery_from_any_failure_count(self, failures_before_recovery: int):
        """
        测试从任意失败次数恢复 / Test recovery from any failure count
        
        Property: 无论之前失败多少次，恢复逻辑应一致
        Property: Recovery logic should be consistent regardless of previous failure count
        """
        checker = MockHealthChecker(name="test", should_succeed=False)
        
        # 累积失败 / Accumulate failures
        for _ in range(failures_before_recovery):
            await checker.check()
        
        # 切换到成功并恢复 / Switch to success and recover
        checker.set_success(True)
        
        for _ in range(HealthChecker.RECOVERY_THRESHOLD):
            result = await checker.check()
        
        assert result.status == HealthStatus.HEALTHY
        assert result.consecutive_failures == 0


# ============================================================================
# 聚合器测试 / Aggregator Tests
# ============================================================================

class TestHealthAggregator:
    """
    测试健康聚合器 / Test Health Aggregator
    """
    
    @pytest.mark.asyncio
    async def test_all_healthy_returns_healthy(self):
        """
        测试全部健康返回HEALTHY / Test all healthy returns HEALTHY
        """
        aggregator = HealthAggregator(version="1.0.0")
        
        for i in range(3):
            aggregator.register(MockHealthChecker(
                name=f"service_{i}",
                should_succeed=True
            ))
        
        result = await aggregator.check_all()
        
        assert result["status"] == "healthy"
        assert result["version"] == "1.0.0"
        assert len(result["dependencies"]) == 3
    
    @pytest.mark.asyncio
    async def test_empty_aggregator_returns_healthy(self):
        """
        测试空聚合器返回HEALTHY / Test empty aggregator returns HEALTHY
        """
        aggregator = HealthAggregator(version="1.0.0")
        
        result = await aggregator.check_all()
        
        assert result["status"] == "healthy"
        assert len(result["dependencies"]) == 0
    
    @pytest.mark.asyncio
    async def test_uptime_increases(self):
        """
        测试运行时间递增 / Test uptime increases
        """
        aggregator = HealthAggregator(version="1.0.0")
        
        uptime1 = aggregator.get_uptime_seconds()
        await asyncio.sleep(0.1)
        uptime2 = aggregator.get_uptime_seconds()
        
        assert uptime2 > uptime1
