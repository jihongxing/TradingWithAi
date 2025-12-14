"""
风控网关服务 / Risk Gateway Service

处理订单的风控检查和熔断机制
Handles risk checks and circuit breaker for orders
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from src.services.trading_gateway.interfaces import RiskGatewayInterface
from src.services.trading_gateway.models import (
    RiskLimit,
    RiskCheckRequest,
    RiskCheckResponse,
    RiskCheckResultType,
    OrderSide,
)
from src.services.trading_gateway.repository import IRiskLimitRepository
from src.services.trading_gateway.exceptions import (
    RiskCheckFailedError,
    CircuitBreakerOpenError,
    RiskLimitBreachedError,
)

logger = logging.getLogger(__name__)


class RiskGateway(RiskGatewayInterface):
    """
    风控网关实现 / Risk Gateway Implementation
    
    提供订单风控检查功能:
    - 持仓限制检查 / Position limit check
    - 订单大小限制 / Order size limit
    - 日亏损限制 / Daily loss limit
    - 熔断器机制 / Circuit breaker mechanism
    - 规则热加载 / Rule hot reload
    
    Example:
        >>> gateway = RiskGateway(risk_limit_repo)
        >>> request = RiskCheckRequest(...)
        >>> response = await gateway.check_order(request)
        >>> if response.passed:
        ...     # Proceed with order
    """
    
    def __init__(
        self,
        risk_limit_repository: IRiskLimitRepository,
        circuit_breaker_threshold: int = 3
    ):
        """
        初始化风控网关 / Initialize risk gateway
        
        Args:
            risk_limit_repository: 风控限制仓库 / Risk limit repository
            circuit_breaker_threshold: 熔断阈值 / Circuit breaker threshold
        """
        self._risk_repo = risk_limit_repository
        self._circuit_breaker_threshold = circuit_breaker_threshold
        
        # Circuit breaker state / 熔断器状态
        self._circuit_breaker_open = False
        self._circuit_breaker_reason = ""
        self._circuit_breaker_opened_at: Optional[datetime] = None
        self._violation_count = 0
        
        # Cached limits for hot reload / 缓存限制用于热加载
        self._cached_limits: Dict[str, RiskLimit] = {}
        self._last_reload_at: Optional[datetime] = None
        
        # Rejection records / 拒绝记录
        self._rejections: List[Dict[str, Any]] = []

    
    # ========================================================================
    # Risk Check / 风控检查
    # ========================================================================
    
    async def check_order(self, request: RiskCheckRequest) -> RiskCheckResponse:
        """
        检查订单风控 / Check order risk
        
        执行所有适用的风控检查
        Executes all applicable risk checks
        
        Args:
            request: 风控检查请求 / Risk check request
            
        Returns:
            RiskCheckResponse: 检查结果 / Check result
        """
        start_time = datetime.now(timezone.utc)
        violations = []
        warnings = []
        
        # Check circuit breaker first / 首先检查熔断器
        if self._circuit_breaker_open:
            return RiskCheckResponse(
                passed=False,
                result_type=RiskCheckResultType.REJECTED,
                violations=[{
                    "type": "circuit_breaker",
                    "message": f"熔断器已打开 / Circuit breaker open: {self._circuit_breaker_reason}",
                    "reason": self._circuit_breaker_reason
                }],
                latency_ms=(datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            )
        
        # Get applicable limits / 获取适用的限制
        limits = await self._risk_repo.get_applicable_limits(
            account_id=request.account_id,
            symbol=request.symbol,
            broker_id=request.broker_id
        )
        
        # Calculate order value / 计算订单价值
        order_value = request.quantity * (request.price or 0)
        
        # Check each limit / 检查每个限制
        for limit in limits:
            check_result = await self._check_limit(limit, request, order_value)
            
            if check_result.get("violated"):
                violations.append(check_result)
            elif check_result.get("warning"):
                warnings.append(check_result)
        
        # Determine result / 确定结果
        passed = len(violations) == 0
        
        if violations:
            result_type = RiskCheckResultType.REJECTED
            self._violation_count += 1
            
            # Check if should trigger circuit breaker / 检查是否触发熔断
            if self._violation_count >= self._circuit_breaker_threshold:
                await self.trigger_circuit_breaker(
                    f"连续{self._violation_count}次风控违规 / {self._violation_count} consecutive violations"
                )
        else:
            result_type = RiskCheckResultType.WARNING if warnings else RiskCheckResultType.PASSED
            self._violation_count = 0  # Reset on success
        
        latency_ms = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
        
        response = RiskCheckResponse(
            passed=passed,
            result_type=result_type,
            violations=violations,
            warnings=warnings,
            latency_ms=latency_ms
        )
        
        # Record rejection if failed / 如果失败则记录拒绝
        if not passed:
            await self.record_rejection(request, response)
        
        return response
    
    async def _check_limit(
        self,
        limit: RiskLimit,
        request: RiskCheckRequest,
        order_value: float
    ) -> Dict[str, Any]:
        """
        检查单个限制 / Check single limit
        
        Args:
            limit: 风控限制 / Risk limit
            request: 检查请求 / Check request
            order_value: 订单价值 / Order value
            
        Returns:
            Dict[str, Any]: 检查结果 / Check result
        """
        result = {
            "limit_id": limit.limit_id,
            "limit_type": limit.limit_type,
            "limit_name": limit.name,
            "violated": False,
            "warning": False,
        }
        
        # Determine check value based on limit type / 根据限制类型确定检查值
        check_value = 0.0
        
        if limit.limit_type == "position_limit":
            check_value = request.quantity
        elif limit.limit_type == "order_size_limit":
            check_value = request.quantity
        elif limit.limit_type == "order_value_limit":
            check_value = order_value
        elif limit.limit_type == "daily_loss_limit":
            # Would need to calculate from positions/fills
            check_value = 0.0
        else:
            check_value = request.quantity
        
        # Check if limit would be breached / 检查是否会突破限制
        new_value = limit.current_value + check_value
        
        if new_value > limit.max_value:
            result["violated"] = True
            result["message"] = (
                f"超出{limit.name}限制 / Exceeds {limit.name}: "
                f"{new_value:.2f} > {limit.max_value:.2f}"
            )
            result["current_value"] = limit.current_value
            result["requested_value"] = check_value
            result["max_value"] = limit.max_value
        elif new_value / limit.max_value >= limit.warning_threshold:
            result["warning"] = True
            result["message"] = (
                f"接近{limit.name}限制 / Approaching {limit.name}: "
                f"{new_value:.2f} / {limit.max_value:.2f}"
            )
            result["usage_ratio"] = new_value / limit.max_value
        
        return result
    
    # ========================================================================
    # Circuit Breaker / 熔断器
    # ========================================================================
    
    async def trigger_circuit_breaker(self, reason: str) -> None:
        """
        触发熔断器 / Trigger circuit breaker
        
        Args:
            reason: 触发原因 / Trigger reason
        """
        self._circuit_breaker_open = True
        self._circuit_breaker_reason = reason
        self._circuit_breaker_opened_at = datetime.now(timezone.utc)
        
        logger.warning(f"Circuit breaker triggered: {reason}")
    
    async def reset_circuit_breaker(self) -> None:
        """
        重置熔断器 / Reset circuit breaker
        """
        self._circuit_breaker_open = False
        self._circuit_breaker_reason = ""
        self._circuit_breaker_opened_at = None
        self._violation_count = 0
        
        logger.info("Circuit breaker reset")
    
    def is_circuit_breaker_open(self) -> bool:
        """
        检查熔断器是否打开 / Check if circuit breaker is open
        
        Returns:
            bool: 是否打开 / Whether open
        """
        return self._circuit_breaker_open
    
    # ========================================================================
    # Risk Limits Management / 风控限制管理
    # ========================================================================
    
    async def update_limits(self, limits: List[RiskLimit]) -> None:
        """
        更新风控限制 / Update risk limits
        
        Args:
            limits: 风控限制列表 / Risk limit list
        """
        for limit in limits:
            await self._risk_repo.update(limit)
            self._cached_limits[limit.limit_id] = limit
        
        logger.info(f"Updated {len(limits)} risk limits")
    
    async def reload_rules(self) -> None:
        """
        热加载风控规则 / Hot reload risk rules
        
        从仓库重新加载所有启用的规则
        Reloads all enabled rules from repository
        """
        limits = await self._risk_repo.list(is_enabled=True, limit=1000)
        
        self._cached_limits.clear()
        for limit in limits:
            self._cached_limits[limit.limit_id] = limit
        
        self._last_reload_at = datetime.now(timezone.utc)
        
        logger.info(f"Reloaded {len(limits)} risk rules")
    
    # ========================================================================
    # Rejection Recording / 拒绝记录
    # ========================================================================
    
    async def record_rejection(
        self,
        request: RiskCheckRequest,
        response: RiskCheckResponse
    ) -> None:
        """
        记录拒绝 / Record rejection
        
        Args:
            request: 风控检查请求 / Risk check request
            response: 检查结果 / Check result
        """
        rejection = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "check_id": response.check_id,
            "account_id": request.account_id,
            "symbol": request.symbol,
            "side": request.side.value,
            "quantity": request.quantity,
            "price": request.price,
            "violations": response.violations,
            "latency_ms": response.latency_ms,
        }
        
        self._rejections.append(rejection)
        
        # Keep only last 1000 rejections / 只保留最近1000条拒绝记录
        if len(self._rejections) > 1000:
            self._rejections = self._rejections[-1000:]
        
        logger.info(f"Recorded risk rejection: {response.check_id}")
    
    # ========================================================================
    # Risk Status / 风控状态
    # ========================================================================
    
    async def get_risk_status(
        self,
        account_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取风控状态 / Get risk status
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            Dict[str, Any]: 风控状态 / Risk status
        """
        # Get limits / 获取限制
        limits = await self._risk_repo.get_applicable_limits(
            account_id=account_id or ""
        )
        
        # Calculate exposure and usage / 计算敞口和使用率
        limit_status = []
        for limit in limits:
            limit_status.append({
                "limit_id": limit.limit_id,
                "name": limit.name,
                "type": limit.limit_type,
                "current_value": limit.current_value,
                "max_value": limit.max_value,
                "usage_ratio": limit.usage_ratio,
                "is_warning": limit.is_warning,
                "is_breached": limit.is_breached,
            })
        
        # Get recent violations / 获取最近违规
        recent_rejections = [
            r for r in self._rejections[-10:]
            if account_id is None or r.get("account_id") == account_id
        ]
        
        return {
            "circuit_breaker": {
                "is_open": self._circuit_breaker_open,
                "reason": self._circuit_breaker_reason,
                "opened_at": self._circuit_breaker_opened_at.isoformat() if self._circuit_breaker_opened_at else None,
            },
            "violation_count": self._violation_count,
            "limits": limit_status,
            "recent_rejections": recent_rejections,
            "last_reload_at": self._last_reload_at.isoformat() if self._last_reload_at else None,
        }
