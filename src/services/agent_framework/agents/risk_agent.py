"""
风控智能体实现 / Risk Agent Implementation

负责对交易信号进行风控规则检查。
Responsible for risk rule checking on trading signals.
"""

import logging
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional
import uuid

from src.services.agent_framework.agents.base import BaseAgent
from src.services.agent_framework.agents.circuit_breaker import CircuitBreaker
from src.services.agent_framework.exceptions import (
    AgentErrorCode,
    CircuitBreakerError,
    ProcessingError,
)
from src.services.agent_framework.models import (
    AgentConfig,
    AgentMessage,
    AgentType,
    CircuitBreakerConfig,
    CircuitState,
    DecisionState,
)

logger = logging.getLogger(__name__)


class RiskAgent(BaseAgent):
    """
    风控智能体 / Risk Agent
    
    执行风控规则检查，包含熔断机制。
    Execute risk rule checks with circuit breaker mechanism.
    
    Attributes:
        config: 智能体配置 / Agent configuration
        circuit_breaker: 熔断器 / Circuit breaker
        risk_rules: 风控规则列表 / List of risk rules
    """
    
    def __init__(
        self,
        config: AgentConfig,
        risk_service: Any = None,
        on_circuit_open: Optional[Callable[[str], Any]] = None
    ):
        """
        初始化风控智能体 / Initialize risk agent
        
        Args:
            config: 智能体配置 / Agent configuration
            risk_service: 风控服务实例 / Risk service instance
            on_circuit_open: 熔断触发回调 / Circuit open callback
        """
        super().__init__(config)
        self._risk_service = risk_service
        
        # 初始化熔断器 / Initialize circuit breaker
        cb_config = CircuitBreakerConfig(
            confidence_threshold=config.parameters.get("confidence_threshold", 0.3),
            failure_threshold=config.parameters.get("failure_threshold", 5),
            recovery_timeout_seconds=config.parameters.get("recovery_timeout_seconds", 60),
            half_open_requests=config.parameters.get("half_open_requests", 3),
        )
        self._circuit_breaker = CircuitBreaker(
            config=cb_config,
            on_circuit_open=on_circuit_open or self._default_circuit_open_handler,
        )
        
        # 加载风控规则 / Load risk rules
        self._risk_rules = self._load_risk_rules(config.parameters.get("risk_rules", []))
    
    async def _process_impl(self, message: AgentMessage) -> AgentMessage:
        """
        处理实现 / Processing implementation
        
        执行风控检查。
        Execute risk checks.
        
        Args:
            message: 输入消息 / Input message
            
        Returns:
            处理后的消息 / Processed message
        """
        payload = message.payload
        confidence = payload.get("confidence", 0)
        
        # 检查熔断器 / Check circuit breaker
        allowed = await self._circuit_breaker.check(confidence)
        if not allowed:
            cb_state = await self._circuit_breaker.get_state()
            raise CircuitBreakerError(
                message="Circuit breaker is open, rejecting signal",
                code=AgentErrorCode.CIRCUIT_OPEN,
                agent_id=self.agent_id,
                details={
                    "circuit_state": cb_state.state.value,
                    "symbol": payload.get("symbol"),
                },
            )
        
        # 执行风控规则检查 / Execute risk rule checks
        check_result = await self._check_risk_rules(payload)
        
        # 记录结果到熔断器 / Record result to circuit breaker
        if check_result["passed"]:
            await self._circuit_breaker.record_success()
        else:
            await self._circuit_breaker.record_failure(check_result["reason"])
        
        # 构建输出消息 / Build output message
        output_payload = {
            "signal": payload,
            "passed": check_result["passed"],
            "checked_rules": check_result["checked_rules"],
            "violated_rules": check_result["violated_rules"],
            "adjusted_size": check_result.get("adjusted_size", payload.get("position_size", 0)),
            "reason": check_result["reason"],
            "risk_score": check_result.get("risk_score", 0),
            "metadata": {
                "risk_agent_id": self.agent_id,
                "check_time": datetime.utcnow().isoformat(),
            },
        }
        
        # 确定下一个目标 / Determine next target
        if check_result["passed"]:
            target_agent = self._get_next_agent()
            message_type = "execution"
        else:
            target_agent = message.source_agent
            message_type = "risk_rejected"
        
        output_message = AgentMessage(
            message_id=str(uuid.uuid4()),
            source_agent=self.agent_id,
            target_agent=target_agent,
            message_type=message_type,
            payload=output_payload,
            correlation_id=message.correlation_id,
            timestamp=datetime.utcnow(),
            metadata={
                "processed_by": self.agent_id,
                "decision": "passed" if check_result["passed"] else "rejected",
            },
        )
        
        logger.info(
            f"Risk check for {payload.get('symbol')}: "
            f"{'PASSED' if check_result['passed'] else 'REJECTED'} "
            f"(rules: {len(check_result['checked_rules'])}, "
            f"violations: {len(check_result['violated_rules'])})"
        )
        
        return output_message
    
    async def _check_risk_rules(self, signal: Dict[str, Any]) -> Dict[str, Any]:
        """
        检查风控规则 / Check risk rules
        
        对信号执行所有配置的风控规则。
        Execute all configured risk rules on signal.
        
        Args:
            signal: 信号数据 / Signal data
            
        Returns:
            检查结果 / Check result
        """
        checked_rules = []
        violated_rules = []
        reasons = []
        risk_score = 0.0
        adjusted_size = signal.get("position_size", signal.get("adjusted_strength", 1.0))
        
        for rule in self._risk_rules:
            rule_id = rule.get("rule_id", "unknown")
            checked_rules.append(rule_id)
            
            try:
                result = await self._evaluate_rule(rule, signal)
                
                if not result["passed"]:
                    violated_rules.append(rule_id)
                    reasons.append(result.get("reason", f"Rule {rule_id} violated"))
                    risk_score += result.get("risk_weight", 1.0)
                
                # 调整仓位大小 / Adjust position size
                if "adjusted_size" in result:
                    adjusted_size = min(adjusted_size, result["adjusted_size"])
                    
            except Exception as e:
                logger.error(f"Error evaluating rule {rule_id}: {e}")
                # 规则评估失败视为通过 / Rule evaluation failure treated as pass
        
        # 如果使用风控服务，执行额外检查 / Execute additional checks if risk service available
        if self._risk_service:
            try:
                service_result = await self._risk_service.check(signal)
                if not service_result.get("passed", True):
                    violated_rules.append("risk_service")
                    reasons.append(service_result.get("reason", "Risk service rejected"))
            except Exception as e:
                logger.warning(f"Risk service check failed: {e}")
        
        passed = len(violated_rules) == 0
        reason = "; ".join(reasons) if reasons else "All rules passed"
        
        return {
            "passed": passed,
            "checked_rules": checked_rules,
            "violated_rules": violated_rules,
            "reason": reason,
            "risk_score": risk_score,
            "adjusted_size": adjusted_size,
        }
    
    async def _evaluate_rule(
        self,
        rule: Dict[str, Any],
        signal: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        评估单个规则 / Evaluate single rule
        
        评估单个风控规则。
        Evaluate a single risk rule.
        
        Args:
            rule: 规则配置 / Rule configuration
            signal: 信号数据 / Signal data
            
        Returns:
            评估结果 / Evaluation result
        """
        rule_type = rule.get("rule_type", "")
        threshold = rule.get("threshold", 0)
        
        if rule_type == "position_limit":
            # 仓位限制规则 / Position limit rule
            position_size = signal.get("position_size", signal.get("adjusted_strength", 0))
            if position_size > threshold:
                return {
                    "passed": False,
                    "reason": f"Position size {position_size} exceeds limit {threshold}",
                    "adjusted_size": threshold,
                    "risk_weight": 1.0,
                }
        
        elif rule_type == "confidence_limit":
            # 置信度限制规则 / Confidence limit rule
            confidence = signal.get("confidence", 0)
            if confidence < threshold:
                return {
                    "passed": False,
                    "reason": f"Confidence {confidence} below threshold {threshold}",
                    "risk_weight": 0.5,
                }
        
        elif rule_type == "loss_limit":
            # 损失限制规则 / Loss limit rule
            daily_pnl = signal.get("daily_pnl", 0)
            if daily_pnl < -threshold:
                return {
                    "passed": False,
                    "reason": f"Daily loss {daily_pnl} exceeds limit {threshold}",
                    "risk_weight": 2.0,
                }
        
        elif rule_type == "frequency_limit":
            # 频率限制规则 / Frequency limit rule
            trade_count = signal.get("trade_count", 0)
            if trade_count > threshold:
                return {
                    "passed": False,
                    "reason": f"Trade count {trade_count} exceeds limit {threshold}",
                    "risk_weight": 0.5,
                }
        
        elif rule_type == "volatility_limit":
            # 波动率限制规则 / Volatility limit rule
            volatility = signal.get("volatility", 0)
            if volatility > threshold:
                return {
                    "passed": False,
                    "reason": f"Volatility {volatility} exceeds limit {threshold}",
                    "adjusted_size": signal.get("position_size", 1.0) * (threshold / volatility),
                    "risk_weight": 1.0,
                }
        
        return {"passed": True}
    
    def _load_risk_rules(self, rules_config: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        加载风控规则 / Load risk rules
        
        从配置加载风控规则。
        Load risk rules from configuration.
        
        Args:
            rules_config: 规则配置列表 / List of rule configurations
            
        Returns:
            风控规则列表 / List of risk rules
        """
        if rules_config:
            return rules_config
        
        # 默认规则 / Default rules
        return [
            {"rule_id": "position_limit", "rule_type": "position_limit", "threshold": 0.1},
            {"rule_id": "confidence_limit", "rule_type": "confidence_limit", "threshold": 0.3},
            {"rule_id": "loss_limit", "rule_type": "loss_limit", "threshold": 0.02},
        ]
    
    def _get_next_agent(self) -> str:
        """
        获取下一个智能体 / Get next agent
        
        获取决策链中的下一个智能体ID。
        Get next agent ID in decision chain.
        
        Returns:
            下一个智能体ID / Next agent ID
        """
        output_channels = self._config.output_channels
        if output_channels:
            return output_channels[0]
        return "execution_agent"
    
    async def _default_circuit_open_handler(self, reason: str) -> None:
        """
        默认熔断处理器 / Default circuit open handler
        
        熔断触发时的默认处理。
        Default handling when circuit breaker trips.
        
        Args:
            reason: 熔断原因 / Trip reason
        """
        logger.warning(f"Circuit breaker opened for agent {self.agent_id}: {reason}")
        # 这里可以添加通知逻辑 / Notification logic can be added here
    
    async def get_circuit_breaker_state(self) -> Dict[str, Any]:
        """
        获取熔断器状态 / Get circuit breaker state
        
        Returns:
            熔断器状态信息 / Circuit breaker state information
        """
        state = await self._circuit_breaker.get_state()
        return {
            "state": state.state.value,
            "failure_count": state.failure_count,
            "last_failure_time": (
                state.last_failure_time.isoformat()
                if state.last_failure_time else None
            ),
            "metrics": self._circuit_breaker.get_metrics(),
        }
    
    async def reset_circuit_breaker(self) -> None:
        """
        重置熔断器 / Reset circuit breaker
        """
        await self._circuit_breaker.reset()
        logger.info(f"Circuit breaker reset for agent {self.agent_id}")
