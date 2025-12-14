"""
熔断器实现 / Circuit Breaker Implementation

实现熔断机制，防止系统过载。
Implements circuit breaker mechanism to prevent system overload.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Callable, Dict, Optional

from src.services.agent_framework.interfaces import CircuitBreakerInterface
from src.services.agent_framework.models import (
    CircuitBreakerConfig,
    CircuitBreakerState,
    CircuitState,
)

logger = logging.getLogger(__name__)


class CircuitBreaker(CircuitBreakerInterface):
    """
    熔断器 / Circuit Breaker
    
    实现三态熔断机制：CLOSED -> OPEN -> HALF_OPEN -> CLOSED。
    Implements three-state circuit breaker: CLOSED -> OPEN -> HALF_OPEN -> CLOSED.
    
    Attributes:
        config: 熔断器配置 / Circuit breaker configuration
        state: 当前状态 / Current state
        on_state_change: 状态变化回调 / State change callback
    """
    
    def __init__(
        self,
        config: Optional[CircuitBreakerConfig] = None,
        on_state_change: Optional[Callable[[CircuitState, CircuitState], Any]] = None,
        on_circuit_open: Optional[Callable[[str], Any]] = None
    ):
        """
        初始化熔断器 / Initialize circuit breaker
        
        Args:
            config: 熔断器配置 / Circuit breaker configuration
            on_state_change: 状态变化回调 / State change callback
            on_circuit_open: 熔断触发回调 / Circuit open callback
        """
        self._config = config or CircuitBreakerConfig()
        self._state = CircuitBreakerState()
        self._on_state_change = on_state_change
        self._on_circuit_open = on_circuit_open
        self._lock = asyncio.Lock()
        self._low_confidence_count = 0
    
    async def check(self, confidence: float) -> bool:
        """
        检查是否允许通过 / Check if allowed to pass
        
        检查当前请求是否允许通过熔断器。
        Check if current request is allowed to pass through circuit breaker.
        
        Args:
            confidence: 置信度 / Confidence score
            
        Returns:
            是否允许通过 / Whether allowed to pass
        """
        async with self._lock:
            current_state = self._state.state
            
            if current_state == CircuitState.OPEN:
                # 检查是否可以转换到半开状态 / Check if can transition to half-open
                if self._should_attempt_reset():
                    await self._transition_to(CircuitState.HALF_OPEN)
                    return True
                return False
            
            if current_state == CircuitState.HALF_OPEN:
                # 半开状态允许有限请求 / Half-open allows limited requests
                if self._state.half_open_success_count < self._config.half_open_requests:
                    return True
                return False
            
            # CLOSED状态，检查置信度 / CLOSED state, check confidence
            if confidence < self._config.confidence_threshold:
                self._low_confidence_count += 1
                
                if self._low_confidence_count >= self._config.failure_threshold:
                    await self._trip("Low confidence threshold exceeded")
                    return False
            else:
                # 重置低置信度计数 / Reset low confidence count
                self._low_confidence_count = 0
            
            return True
    
    async def record_success(self) -> None:
        """
        记录成功 / Record success
        
        记录一次成功的请求。
        Record a successful request.
        """
        async with self._lock:
            self._state.last_success_time = datetime.utcnow()
            
            if self._state.state == CircuitState.HALF_OPEN:
                self._state.half_open_success_count += 1
                
                # 检查是否可以恢复 / Check if can recover
                if self._state.half_open_success_count >= self._config.half_open_requests:
                    await self._transition_to(CircuitState.CLOSED)
                    logger.info("Circuit breaker recovered to CLOSED state")
            
            # 重置失败计数 / Reset failure count
            self._state.failure_count = 0
            self._low_confidence_count = 0
    
    async def record_failure(self, reason: str) -> None:
        """
        记录失败 / Record failure
        
        记录一次失败的请求。
        Record a failed request.
        
        Args:
            reason: 失败原因 / Failure reason
        """
        async with self._lock:
            self._state.failure_count += 1
            self._state.last_failure_time = datetime.utcnow()
            
            if self._state.state == CircuitState.HALF_OPEN:
                # 半开状态失败，立即熔断 / Half-open failure, trip immediately
                await self._trip(f"Half-open failure: {reason}")
            elif self._state.state == CircuitState.CLOSED:
                # 检查是否达到失败阈值 / Check if failure threshold reached
                if self._state.failure_count >= self._config.failure_threshold:
                    await self._trip(reason)
    
    async def get_state(self) -> CircuitBreakerState:
        """
        获取熔断器状态 / Get circuit breaker state
        
        Returns:
            熔断器状态 / Circuit breaker state
        """
        return self._state
    
    async def reset(self) -> None:
        """
        重置熔断器 / Reset circuit breaker
        
        将熔断器重置为初始状态。
        Reset circuit breaker to initial state.
        """
        async with self._lock:
            old_state = self._state.state
            self._state = CircuitBreakerState()
            self._low_confidence_count = 0
            
            if old_state != CircuitState.CLOSED:
                await self._notify_state_change(old_state, CircuitState.CLOSED)
            
            logger.info("Circuit breaker reset to initial state")
    
    async def _trip(self, reason: str) -> None:
        """
        触发熔断 / Trip circuit breaker
        
        将熔断器转换到OPEN状态。
        Transition circuit breaker to OPEN state.
        
        Args:
            reason: 熔断原因 / Trip reason
        """
        await self._transition_to(CircuitState.OPEN)
        
        logger.warning(f"Circuit breaker tripped: {reason}")
        
        # 触发熔断回调 / Trigger circuit open callback
        if self._on_circuit_open:
            try:
                await self._on_circuit_open(reason)
            except Exception as e:
                logger.error(f"Circuit open callback error: {e}")
    
    async def _transition_to(self, new_state: CircuitState) -> None:
        """
        状态转换 / State transition
        
        转换到新状态。
        Transition to new state.
        
        Args:
            new_state: 新状态 / New state
        """
        old_state = self._state.state
        
        if old_state == new_state:
            return
        
        self._state.state = new_state
        
        # 重置半开状态计数 / Reset half-open state count
        if new_state == CircuitState.HALF_OPEN:
            self._state.half_open_success_count = 0
        
        # 重置失败计数 / Reset failure count
        if new_state == CircuitState.CLOSED:
            self._state.failure_count = 0
            self._low_confidence_count = 0
        
        await self._notify_state_change(old_state, new_state)
        
        logger.info(f"Circuit breaker state changed: {old_state.value} -> {new_state.value}")
    
    async def _notify_state_change(
        self,
        old_state: CircuitState,
        new_state: CircuitState
    ) -> None:
        """
        通知状态变化 / Notify state change
        
        调用状态变化回调。
        Call state change callback.
        
        Args:
            old_state: 旧状态 / Old state
            new_state: 新状态 / New state
        """
        if self._on_state_change:
            try:
                await self._on_state_change(old_state, new_state)
            except Exception as e:
                logger.error(f"State change callback error: {e}")
    
    def _should_attempt_reset(self) -> bool:
        """
        是否应该尝试重置 / Should attempt reset
        
        检查是否应该从OPEN状态尝试恢复。
        Check if should attempt recovery from OPEN state.
        
        Returns:
            是否应该尝试重置 / Whether should attempt reset
        """
        if not self._state.last_failure_time:
            return True
        
        elapsed = datetime.utcnow() - self._state.last_failure_time
        timeout = timedelta(seconds=self._config.recovery_timeout_seconds)
        
        return elapsed >= timeout
    
    def get_metrics(self) -> Dict[str, Any]:
        """
        获取指标 / Get metrics
        
        获取熔断器的当前指标。
        Get current metrics of circuit breaker.
        
        Returns:
            指标字典 / Metrics dictionary
        """
        return {
            "state": self._state.state.value,
            "failure_count": self._state.failure_count,
            "low_confidence_count": self._low_confidence_count,
            "half_open_success_count": self._state.half_open_success_count,
            "last_failure_time": (
                self._state.last_failure_time.isoformat()
                if self._state.last_failure_time else None
            ),
            "last_success_time": (
                self._state.last_success_time.isoformat()
                if self._state.last_success_time else None
            ),
        }
