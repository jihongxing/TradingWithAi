"""
风控服务实现 / Risk Service Implementation

处理风险检查和规则管理
Handles risk checking and rule management
"""

import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from src.services.trading.base import BaseTradingService, get_trace_id
from src.services.trading.risk_service.interfaces import (
    IRiskService,
    IRiskRuleRepository,
    IRiskStateManager,
    IRuleEngine,
)
from src.services.trading.risk_service.models import (
    RiskRule,
    RiskRuleType,
    RiskRuleStatus,
    RiskCheckResult,
    RiskAlert,
)
from src.services.trading.risk_service.repository import InMemoryRiskRuleRepository
from src.services.trading.risk_service.state_manager import InMemoryRiskStateManager
from src.services.trading.risk_service.rule_engine import RiskRuleEngine, validate_rule_expression
from src.services.trading.risk_service.exceptions import (
    RuleNotFoundError,
    RuleValidationError,
    CircuitBreakerTriggeredError,
)
from src.core.messaging.redis_stream import RedisStreamBus

logger = logging.getLogger(__name__)


class RiskService(BaseTradingService, IRiskService):
    """
    风控服务 / Risk Service
    
    提供风险检查、规则管理、告警发布等功能
    Provides risk checking, rule management, alert publishing
    
    Features:
        - 多种风控规则类型 / Multiple risk rule types
        - 规则热重载 / Rule hot reload
        - 熔断器机制 / Circuit breaker mechanism
        - 告警发布 / Alert publishing
        
    Example:
        >>> service = RiskService()
        >>> await service.start()
        >>> result = await service.check_risk(
        ...     account_id="acc-001",
        ...     symbol="AAPL",
        ...     side="buy",
        ...     quantity=100,
        ...     price=150.0
        ... )
        >>> if not result.passed:
        ...     print(f"Risk check failed: {result.rejected_rules}")
    """
    
    def __init__(
        self,
        repository: Optional[IRiskRuleRepository] = None,
        state_manager: Optional[IRiskStateManager] = None,
        message_bus: Optional[RedisStreamBus] = None,
        version: str = "1.0.0"
    ):
        """
        初始化风控服务 / Initialize risk service
        
        Args:
            repository: 规则仓库 / Rule repository
            state_manager: 状态管理器 / State manager
            message_bus: 消息总线 / Message bus
            version: 服务版本 / Service version
        """
        super().__init__(version=version)
        
        self._repository = repository or InMemoryRiskRuleRepository()
        self._state_manager = state_manager or InMemoryRiskStateManager()
        self._message_bus = message_bus
        self._rule_engine = RiskRuleEngine(self._state_manager)
        
        # 规则缓存 / Rule cache
        self._rule_cache: Dict[str, List[RiskRule]] = {}
        self._cache_ttl = 60  # 缓存有效期(秒) / Cache TTL in seconds
        self._last_cache_update: Optional[datetime] = None
        
        # 熔断器配置 / Circuit breaker config
        self._circuit_breaker_threshold = 0.1  # 10%累计亏损触发熔断
    
    @property
    def service_name(self) -> str:
        """服务名称 / Service name"""
        return "risk-service"
    
    async def _check_dependencies(self) -> Dict[str, Dict[str, Any]]:
        """
        检查依赖服务 / Check dependency services
        """
        checks = {}
        
        # 检查状态管理器 / Check state manager
        try:
            await self._state_manager.get_trade_count("health-check")
            checks["state_manager"] = {"status": "healthy"}
        except Exception as e:
            checks["state_manager"] = {"status": "unhealthy", "error": str(e)}
        
        # 检查消息总线 / Check message bus
        if self._message_bus:
            try:
                await self._message_bus.publish("health-check", {"ping": True})
                checks["message_bus"] = {"status": "healthy"}
            except Exception as e:
                checks["message_bus"] = {"status": "unhealthy", "error": str(e)}
        else:
            checks["message_bus"] = {"status": "not_configured"}
        
        return checks
    
    async def _on_start(self) -> None:
        """启动时的钩子 / Hook on start"""
        # 预加载规则缓存 / Preload rule cache
        await self._refresh_rule_cache()
        
        # 连接消息总线 / Connect message bus
        if self._message_bus:
            await self._message_bus.connect()
    
    async def _on_stop(self) -> None:
        """停止时的钩子 / Hook on stop"""
        if self._message_bus:
            await self._message_bus.disconnect()
    
    async def check_risk(
        self,
        account_id: str,
        symbol: str,
        side: str,
        quantity: float,
        price: float
    ) -> RiskCheckResult:
        """
        执行风控检查 / Execute risk check
        
        Args:
            account_id: 账户ID / Account ID
            symbol: 标的代码 / Symbol code
            side: 买卖方向 / Side (buy/sell)
            quantity: 数量 / Quantity
            price: 价格 / Price
            
        Returns:
            RiskCheckResult: 风控检查结果 / Risk check result
            
        Raises:
            CircuitBreakerTriggeredError: 熔断器已触发 / Circuit breaker triggered
        """
        start_time = time.time()
        trace_id = get_trace_id()
        
        logger.info(
            f"Starting risk check for account {account_id}",
            extra={"trace_id": trace_id, "symbol": symbol, "side": side}
        )
        
        # 检查熔断器 / Check circuit breaker
        if await self._state_manager.is_circuit_breaker_active(account_id):
            cb_info = await self._state_manager.get_circuit_breaker_info(account_id)
            raise CircuitBreakerTriggeredError(
                account_id=account_id,
                reason=cb_info.get("reason", "Unknown"),
                cumulative_loss=await self._state_manager.get_cumulative_loss(account_id)
            )
        
        # 获取适用的规则 / Get applicable rules
        rules = await self._get_applicable_rules(account_id)
        
        # 构建执行上下文 / Build execution context
        context = {
            "account_id": account_id,
            "symbol": symbol,
            "side": side,
            "quantity": quantity,
            "price": price,
            "trace_id": trace_id,
        }
        
        # 执行规则检查 / Execute rule check
        result = await self._rule_engine.execute_rules(rules, context)
        
        # 处理检查结果 / Process check result
        if not result.passed:
            # 发布告警 / Publish alert
            await self._publish_rejection_alert(result)
            
            # 检查是否需要触发熔断器 / Check if circuit breaker should be triggered
            await self._check_circuit_breaker_trigger(account_id)
        
        latency_ms = (time.time() - start_time) * 1000
        result.latency_ms = latency_ms
        
        logger.info(
            f"Risk check completed: passed={result.passed}, latency={latency_ms:.2f}ms",
            extra={"trace_id": trace_id, "account_id": account_id}
        )
        
        return result
    
    async def get_account_status(self, account_id: str) -> Dict[str, Any]:
        """
        获取账户风控状态 / Get account risk status
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            Dict[str, Any]: 账户风控状态 / Account risk status
        """
        return await self._state_manager.get_account_status(account_id)
    
    # ==================== 规则管理 / Rule Management ====================
    
    async def create_rule(self, rule: RiskRule) -> RiskRule:
        """
        创建风控规则 / Create risk rule
        
        Args:
            rule: 风控规则 / Risk rule
            
        Returns:
            RiskRule: 创建的规则 / Created rule
        """
        # 验证规则表达式 / Validate rule expression
        if rule.rule_type == RiskRuleType.CUSTOM and rule.expression:
            is_valid, error = validate_rule_expression(rule.expression)
            if not is_valid:
                raise RuleValidationError(f"Invalid expression: {error}")
        
        created = await self._repository.create(rule)
        
        # 刷新缓存 / Refresh cache
        await self._refresh_rule_cache()
        
        logger.info(f"Created risk rule: {created.rule_id} ({created.name})")
        return created
    
    async def get_rule(self, rule_id: str) -> Optional[RiskRule]:
        """
        获取风控规则 / Get risk rule
        
        Args:
            rule_id: 规则ID / Rule ID
            
        Returns:
            Optional[RiskRule]: 规则或None / Rule or None
        """
        return await self._repository.get(rule_id)
    
    async def update_rule(self, rule: RiskRule) -> RiskRule:
        """
        更新风控规则 / Update risk rule
        
        Args:
            rule: 风控规则 / Risk rule
            
        Returns:
            RiskRule: 更新后的规则 / Updated rule
        """
        # 验证规则表达式 / Validate rule expression
        if rule.rule_type == RiskRuleType.CUSTOM and rule.expression:
            is_valid, error = validate_rule_expression(rule.expression)
            if not is_valid:
                raise RuleValidationError(f"Invalid expression: {error}")
        
        updated = await self._repository.update(rule)
        
        # 刷新缓存 / Refresh cache
        await self._refresh_rule_cache()
        
        logger.info(f"Updated risk rule: {updated.rule_id}")
        return updated
    
    async def delete_rule(self, rule_id: str) -> bool:
        """
        删除风控规则 / Delete risk rule
        
        Args:
            rule_id: 规则ID / Rule ID
            
        Returns:
            bool: 是否成功删除 / Whether deleted successfully
        """
        result = await self._repository.delete(rule_id)
        
        if result:
            # 刷新缓存 / Refresh cache
            await self._refresh_rule_cache()
            logger.info(f"Deleted risk rule: {rule_id}")
        
        return result
    
    async def list_rules(
        self,
        account_id: Optional[str] = None,
        rule_type: Optional[RiskRuleType] = None,
        enabled_only: bool = True
    ) -> List[RiskRule]:
        """
        列出风控规则 / List risk rules
        
        Args:
            account_id: 账户ID过滤 / Account ID filter
            rule_type: 规则类型过滤 / Rule type filter
            enabled_only: 仅启用的规则 / Only enabled rules
            
        Returns:
            List[RiskRule]: 规则列表 / Rule list
        """
        return await self._repository.list_all(
            account_id=account_id,
            rule_type=rule_type,
            enabled_only=enabled_only
        )
    
    async def reload_rules(self) -> int:
        """
        热重载规则 / Hot reload rules
        
        Returns:
            int: 重载的规则数量 / Number of reloaded rules
        """
        await self._refresh_rule_cache()
        total = sum(len(rules) for rules in self._rule_cache.values())
        logger.info(f"Hot reloaded {total} risk rules")
        return total
    
    # ==================== 内部方法 / Internal Methods ====================
    
    async def _get_applicable_rules(self, account_id: str) -> List[RiskRule]:
        """
        获取适用的规则 / Get applicable rules
        
        合并全局规则和账户规则
        Merges global rules and account rules
        """
        # 检查缓存是否过期 / Check if cache is expired
        if self._is_cache_expired():
            await self._refresh_rule_cache()
        
        # 获取全局规则 / Get global rules
        global_rules = self._rule_cache.get("global", [])
        
        # 获取账户规则 / Get account rules
        account_rules = self._rule_cache.get(account_id, [])
        
        # 合并并按优先级排序 / Merge and sort by priority
        all_rules = global_rules + account_rules
        return sorted(all_rules, key=lambda r: r.priority)
    
    async def _refresh_rule_cache(self) -> None:
        """
        刷新规则缓存 / Refresh rule cache
        """
        # 加载全局规则 / Load global rules
        global_rules = await self._repository.list_global_rules(enabled_only=True)
        self._rule_cache["global"] = global_rules
        
        # 加载所有账户规则 / Load all account rules
        all_rules = await self._repository.list_all(enabled_only=True)
        
        # 按账户分组 / Group by account
        account_rules: Dict[str, List[RiskRule]] = {}
        for rule in all_rules:
            if rule.account_id:
                if rule.account_id not in account_rules:
                    account_rules[rule.account_id] = []
                account_rules[rule.account_id].append(rule)
        
        self._rule_cache.update(account_rules)
        self._last_cache_update = datetime.now(timezone.utc)
        
        logger.debug(f"Refreshed rule cache: {len(global_rules)} global rules")
    
    def _is_cache_expired(self) -> bool:
        """
        检查缓存是否过期 / Check if cache is expired
        """
        if not self._last_cache_update:
            return True
        
        elapsed = (datetime.now(timezone.utc) - self._last_cache_update).total_seconds()
        return elapsed > self._cache_ttl
    
    async def _publish_rejection_alert(self, result: RiskCheckResult) -> None:
        """
        发布拒绝告警 / Publish rejection alert
        """
        if not self._message_bus:
            return
        
        for detail in result.rule_details:
            if not detail.passed:
                alert = RiskAlert(
                    account_id=result.account_id,
                    alert_type="rejection",
                    severity="high",
                    rule_id=detail.rule_id,
                    rule_name=detail.rule_name,
                    message=detail.message,
                    details={
                        "check_id": result.check_id,
                        "symbol": result.symbol,
                        "side": result.side,
                        "quantity": result.quantity,
                        "price": result.price,
                        "current_value": detail.current_value,
                        "limit_value": detail.limit_value,
                    }
                )
                
                await self._message_bus.publish(
                    "risk_alerts",
                    alert.to_dict(),
                    trace_id=get_trace_id()
                )
    
    async def _check_circuit_breaker_trigger(self, account_id: str) -> None:
        """
        检查是否需要触发熔断器 / Check if circuit breaker should be triggered
        """
        cumulative_loss = await self._state_manager.get_cumulative_loss(account_id)
        
        # 这里可以根据账户配置获取阈值 / Can get threshold from account config
        threshold = self._circuit_breaker_threshold
        
        # 简化逻辑：累计亏损超过阈值触发熔断
        # Simplified: trigger circuit breaker if cumulative loss exceeds threshold
        if cumulative_loss > threshold:
            await self._state_manager.activate_circuit_breaker(
                account_id,
                f"Cumulative loss {cumulative_loss} exceeded threshold {threshold}"
            )
            
            # 发布熔断告警 / Publish circuit breaker alert
            if self._message_bus:
                alert = RiskAlert(
                    account_id=account_id,
                    alert_type="circuit_breaker",
                    severity="critical",
                    message=f"Circuit breaker activated for account {account_id}",
                    details={"cumulative_loss": cumulative_loss, "threshold": threshold}
                )
                await self._message_bus.publish(
                    "risk_alerts",
                    alert.to_dict(),
                    trace_id=get_trace_id()
                )
