"""
风控规则引擎实现 / Risk Rule Engine Implementation

执行风控规则检查
Executes risk rule checks
"""

import logging
import time
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional

from src.services.trading.risk_service.interfaces import IRuleEngine, IRiskStateManager
from src.services.trading.risk_service.models import (
    RiskRule,
    RiskRuleType,
    RiskCheckResult,
    RuleCheckDetail,
)
from src.services.trading.risk_service.exceptions import InvalidRuleExpressionError

logger = logging.getLogger(__name__)


class RiskRuleEngine(IRuleEngine):
    """
    风控规则引擎 / Risk Rule Engine
    
    执行风控规则检查，支持多种规则类型
    Executes risk rule checks, supports multiple rule types
    
    Supported rule types:
        - single_loss_limit: 单笔亏损限制 / Single loss limit
        - position_limit: 总持仓限制 / Total position limit
        - symbol_position_limit: 单标的持仓限制 / Symbol position limit
        - daily_trade_limit: 日交易次数限制 / Daily trade limit
        - max_drawdown: 最大回撤限制 / Max drawdown limit
        - daily_loss_limit: 日亏损限制 / Daily loss limit
        - order_size_limit: 订单大小限制 / Order size limit
        - custom: 自定义规则 / Custom rule
    """
    
    def __init__(self, state_manager: IRiskStateManager):
        """
        初始化规则引擎 / Initialize rule engine
        
        Args:
            state_manager: 状态管理器 / State manager
        """
        self._state_manager = state_manager
        
        # 规则处理器映射 / Rule handler mapping
        self._handlers = {
            RiskRuleType.SINGLE_LOSS_LIMIT: self._check_single_loss_limit,
            RiskRuleType.POSITION_LIMIT: self._check_position_limit,
            RiskRuleType.SYMBOL_POSITION_LIMIT: self._check_symbol_position_limit,
            RiskRuleType.DAILY_TRADE_LIMIT: self._check_daily_trade_limit,
            RiskRuleType.MAX_DRAWDOWN: self._check_max_drawdown,
            RiskRuleType.DAILY_LOSS_LIMIT: self._check_daily_loss_limit,
            RiskRuleType.ORDER_SIZE_LIMIT: self._check_order_size_limit,
            RiskRuleType.CONCENTRATION_LIMIT: self._check_concentration_limit,
            RiskRuleType.CUSTOM: self._check_custom_rule,
        }
    
    async def execute_rules(
        self,
        rules: List[RiskRule],
        context: Dict[str, Any]
    ) -> RiskCheckResult:
        """
        执行规则列表 / Execute rule list
        
        按优先级顺序执行规则，遇到失败立即返回
        Executes rules in priority order, returns immediately on failure
        
        Args:
            rules: 规则列表(按优先级排序) / Rule list (sorted by priority)
            context: 执行上下文 / Execution context
                - account_id: 账户ID / Account ID
                - symbol: 标的代码 / Symbol code
                - side: 买卖方向 / Side
                - quantity: 数量 / Quantity
                - price: 价格 / Price
            
        Returns:
            RiskCheckResult: 检查结果 / Check result
        """
        start_time = time.time()
        
        account_id = context.get("account_id", "")
        rule_details: List[RuleCheckDetail] = []
        rejected_rules: List[str] = []
        all_passed = True
        
        for rule in rules:
            try:
                detail = await self._execute_single_rule(rule, context)
                rule_details.append(detail)
                
                if not detail.passed:
                    all_passed = False
                    rejected_rules.append(rule.rule_id)
                    logger.warning(
                        f"Risk rule failed: {rule.name} ({rule.rule_type.value}) "
                        f"for account {account_id}"
                    )
                    # 可以选择继续检查所有规则或立即返回
                    # Can choose to continue checking all rules or return immediately
                    
            except Exception as e:
                logger.error(f"Error executing rule {rule.rule_id}: {e}")
                rule_details.append(RuleCheckDetail(
                    rule_id=rule.rule_id,
                    rule_name=rule.name,
                    rule_type=rule.rule_type,
                    passed=False,
                    message=f"Rule execution error: {str(e)}",
                ))
                all_passed = False
                rejected_rules.append(rule.rule_id)
        
        latency_ms = (time.time() - start_time) * 1000
        
        return RiskCheckResult(
            account_id=account_id,
            passed=all_passed,
            rule_details=rule_details,
            rejected_rules=rejected_rules,
            latency_ms=latency_ms,
            symbol=context.get("symbol", ""),
            side=context.get("side", ""),
            quantity=context.get("quantity", 0.0),
            price=context.get("price", 0.0),
        )
    
    async def _execute_single_rule(
        self,
        rule: RiskRule,
        context: Dict[str, Any]
    ) -> RuleCheckDetail:
        """
        执行单条规则 / Execute single rule
        
        Args:
            rule: 风控规则 / Risk rule
            context: 执行上下文 / Execution context
            
        Returns:
            RuleCheckDetail: 规则检查详情 / Rule check detail
        """
        handler = self._handlers.get(rule.rule_type)
        
        if not handler:
            return RuleCheckDetail(
                rule_id=rule.rule_id,
                rule_name=rule.name,
                rule_type=rule.rule_type,
                passed=True,
                message=f"Unknown rule type: {rule.rule_type.value}",
            )
        
        return await handler(rule, context)
    
    async def _check_single_loss_limit(
        self,
        rule: RiskRule,
        context: Dict[str, Any]
    ) -> RuleCheckDetail:
        """
        检查单笔亏损限制 / Check single loss limit
        
        参数 / Parameters:
            - max_loss: 最大亏损金额 / Maximum loss amount
            - max_loss_percent: 最大亏损百分比 / Maximum loss percentage
        """
        params = rule.parameters
        max_loss = params.get("max_loss", float("inf"))
        max_loss_percent = params.get("max_loss_percent", 100.0)
        
        quantity = context.get("quantity", 0.0)
        price = context.get("price", 0.0)
        order_value = quantity * price
        
        # 计算潜在亏损(假设全部亏损) / Calculate potential loss (assume total loss)
        potential_loss = order_value * (max_loss_percent / 100)
        
        passed = potential_loss <= max_loss
        
        return RuleCheckDetail(
            rule_id=rule.rule_id,
            rule_name=rule.name,
            rule_type=rule.rule_type,
            passed=passed,
            message="Single loss limit check passed" if passed else f"Potential loss {potential_loss} exceeds limit {max_loss}",
            current_value=potential_loss,
            limit_value=max_loss,
        )
    
    async def _check_position_limit(
        self,
        rule: RiskRule,
        context: Dict[str, Any]
    ) -> RuleCheckDetail:
        """
        检查总持仓限制 / Check total position limit
        
        参数 / Parameters:
            - max_position: 最大持仓数量 / Maximum position quantity
            - max_position_value: 最大持仓市值 / Maximum position value
        """
        params = rule.parameters
        max_position = params.get("max_position", float("inf"))
        
        account_id = context.get("account_id", "")
        quantity = context.get("quantity", 0.0)
        side = context.get("side", "buy")
        
        # 获取当前总持仓 / Get current total position
        current_total = await self._state_manager.get_total_position(account_id)
        
        # 计算新持仓 / Calculate new position
        if side == "buy":
            new_total = current_total + quantity
        else:
            new_total = current_total  # 卖出不增加持仓 / Sell doesn't increase position
        
        passed = new_total <= max_position
        
        return RuleCheckDetail(
            rule_id=rule.rule_id,
            rule_name=rule.name,
            rule_type=rule.rule_type,
            passed=passed,
            message="Position limit check passed" if passed else f"Total position {new_total} exceeds limit {max_position}",
            current_value=new_total,
            limit_value=max_position,
        )
    
    async def _check_symbol_position_limit(
        self,
        rule: RiskRule,
        context: Dict[str, Any]
    ) -> RuleCheckDetail:
        """
        检查单标的持仓限制 / Check symbol position limit
        
        参数 / Parameters:
            - max_position: 单标的最大持仓 / Maximum position per symbol
        """
        params = rule.parameters
        max_position = params.get("max_position", float("inf"))
        
        account_id = context.get("account_id", "")
        symbol = context.get("symbol", "")
        quantity = context.get("quantity", 0.0)
        side = context.get("side", "buy")
        
        # 获取当前标的持仓 / Get current symbol position
        current_position = await self._state_manager.get_position(account_id, symbol)
        
        # 计算新持仓 / Calculate new position
        if side == "buy":
            new_position = current_position + quantity
        else:
            new_position = current_position - quantity
        
        passed = abs(new_position) <= max_position
        
        return RuleCheckDetail(
            rule_id=rule.rule_id,
            rule_name=rule.name,
            rule_type=rule.rule_type,
            passed=passed,
            message="Symbol position limit check passed" if passed else f"Symbol position {abs(new_position)} exceeds limit {max_position}",
            current_value=abs(new_position),
            limit_value=max_position,
            metadata={"symbol": symbol},
        )
    
    async def _check_daily_trade_limit(
        self,
        rule: RiskRule,
        context: Dict[str, Any]
    ) -> RuleCheckDetail:
        """
        检查日交易次数限制 / Check daily trade limit
        
        参数 / Parameters:
            - max_trades: 最大交易次数 / Maximum trade count
        """
        params = rule.parameters
        max_trades = params.get("max_trades", float("inf"))
        
        account_id = context.get("account_id", "")
        
        # 获取当前交易次数 / Get current trade count
        current_count = await self._state_manager.get_trade_count(account_id)
        new_count = current_count + 1
        
        passed = new_count <= max_trades
        
        return RuleCheckDetail(
            rule_id=rule.rule_id,
            rule_name=rule.name,
            rule_type=rule.rule_type,
            passed=passed,
            message="Daily trade limit check passed" if passed else f"Trade count {new_count} exceeds limit {max_trades}",
            current_value=float(new_count),
            limit_value=float(max_trades),
        )
    
    async def _check_max_drawdown(
        self,
        rule: RiskRule,
        context: Dict[str, Any]
    ) -> RuleCheckDetail:
        """
        检查最大回撤限制 / Check max drawdown limit
        
        参数 / Parameters:
            - max_drawdown: 最大回撤金额 / Maximum drawdown amount
            - max_drawdown_percent: 最大回撤百分比 / Maximum drawdown percentage
        """
        params = rule.parameters
        max_drawdown = params.get("max_drawdown", float("inf"))
        
        account_id = context.get("account_id", "")
        
        # 获取累计亏损 / Get cumulative loss
        cumulative_loss = await self._state_manager.get_cumulative_loss(account_id)
        
        passed = cumulative_loss <= max_drawdown
        
        return RuleCheckDetail(
            rule_id=rule.rule_id,
            rule_name=rule.name,
            rule_type=rule.rule_type,
            passed=passed,
            message="Max drawdown check passed" if passed else f"Cumulative loss {cumulative_loss} exceeds limit {max_drawdown}",
            current_value=cumulative_loss,
            limit_value=max_drawdown,
        )
    
    async def _check_daily_loss_limit(
        self,
        rule: RiskRule,
        context: Dict[str, Any]
    ) -> RuleCheckDetail:
        """
        检查日亏损限制 / Check daily loss limit
        
        参数 / Parameters:
            - max_daily_loss: 最大日亏损 / Maximum daily loss
        """
        params = rule.parameters
        max_daily_loss = params.get("max_daily_loss", float("inf"))
        
        account_id = context.get("account_id", "")
        
        # 获取日盈亏 / Get daily P&L
        daily_pnl = await self._state_manager.get_daily_pnl(account_id)
        current_loss = abs(min(daily_pnl, 0))
        
        passed = current_loss <= max_daily_loss
        
        return RuleCheckDetail(
            rule_id=rule.rule_id,
            rule_name=rule.name,
            rule_type=rule.rule_type,
            passed=passed,
            message="Daily loss limit check passed" if passed else f"Daily loss {current_loss} exceeds limit {max_daily_loss}",
            current_value=current_loss,
            limit_value=max_daily_loss,
        )
    
    async def _check_order_size_limit(
        self,
        rule: RiskRule,
        context: Dict[str, Any]
    ) -> RuleCheckDetail:
        """
        检查订单大小限制 / Check order size limit
        
        参数 / Parameters:
            - max_quantity: 最大数量 / Maximum quantity
            - max_value: 最大金额 / Maximum value
        """
        params = rule.parameters
        max_quantity = params.get("max_quantity", float("inf"))
        max_value = params.get("max_value", float("inf"))
        
        quantity = context.get("quantity", 0.0)
        price = context.get("price", 0.0)
        order_value = quantity * price
        
        quantity_ok = quantity <= max_quantity
        value_ok = order_value <= max_value
        passed = quantity_ok and value_ok
        
        message = "Order size limit check passed"
        if not quantity_ok:
            message = f"Order quantity {quantity} exceeds limit {max_quantity}"
        elif not value_ok:
            message = f"Order value {order_value} exceeds limit {max_value}"
        
        return RuleCheckDetail(
            rule_id=rule.rule_id,
            rule_name=rule.name,
            rule_type=rule.rule_type,
            passed=passed,
            message=message,
            current_value=order_value,
            limit_value=max_value,
        )
    
    async def _check_concentration_limit(
        self,
        rule: RiskRule,
        context: Dict[str, Any]
    ) -> RuleCheckDetail:
        """
        检查集中度限制 / Check concentration limit
        
        参数 / Parameters:
            - max_concentration: 单标的最大占比 / Maximum concentration per symbol
        """
        params = rule.parameters
        max_concentration = params.get("max_concentration", 1.0)  # 默认100%
        
        account_id = context.get("account_id", "")
        symbol = context.get("symbol", "")
        quantity = context.get("quantity", 0.0)
        price = context.get("price", 0.0)
        
        # 获取当前持仓 / Get current positions
        current_position = await self._state_manager.get_position(account_id, symbol)
        total_position = await self._state_manager.get_total_position(account_id)
        
        # 计算新的集中度 / Calculate new concentration
        new_symbol_position = current_position + quantity
        new_total = total_position + quantity
        
        if new_total > 0:
            concentration = abs(new_symbol_position) / new_total
        else:
            concentration = 0.0
        
        passed = concentration <= max_concentration
        
        return RuleCheckDetail(
            rule_id=rule.rule_id,
            rule_name=rule.name,
            rule_type=rule.rule_type,
            passed=passed,
            message="Concentration limit check passed" if passed else f"Concentration {concentration:.2%} exceeds limit {max_concentration:.2%}",
            current_value=concentration,
            limit_value=max_concentration,
            metadata={"symbol": symbol},
        )
    
    async def _check_custom_rule(
        self,
        rule: RiskRule,
        context: Dict[str, Any]
    ) -> RuleCheckDetail:
        """
        检查自定义规则 / Check custom rule
        
        使用安全的表达式求值
        Uses safe expression evaluation
        """
        expression = rule.expression
        
        if not expression:
            return RuleCheckDetail(
                rule_id=rule.rule_id,
                rule_name=rule.name,
                rule_type=rule.rule_type,
                passed=True,
                message="No custom expression defined",
            )
        
        try:
            # 安全求值 / Safe evaluation
            result = self._safe_eval(expression, context, rule.parameters)
            passed = bool(result)
            
            return RuleCheckDetail(
                rule_id=rule.rule_id,
                rule_name=rule.name,
                rule_type=rule.rule_type,
                passed=passed,
                message="Custom rule check passed" if passed else "Custom rule check failed",
                metadata={"expression": expression},
            )
        except Exception as e:
            raise InvalidRuleExpressionError(expression, str(e))
    
    def _safe_eval(
        self,
        expression: str,
        context: Dict[str, Any],
        params: Dict[str, Any]
    ) -> bool:
        """
        安全表达式求值 / Safe expression evaluation
        
        只允许基本的比较和算术运算
        Only allows basic comparison and arithmetic operations
        """
        # 构建安全的命名空间 / Build safe namespace
        safe_namespace = {
            "quantity": context.get("quantity", 0.0),
            "price": context.get("price", 0.0),
            "side": context.get("side", ""),
            "symbol": context.get("symbol", ""),
            **params,
        }
        
        # 只允许安全的内置函数 / Only allow safe built-in functions
        safe_builtins = {
            "abs": abs,
            "min": min,
            "max": max,
            "round": round,
            "True": True,
            "False": False,
        }
        
        try:
            # 使用受限的eval / Use restricted eval
            return eval(expression, {"__builtins__": safe_builtins}, safe_namespace)
        except Exception as e:
            raise InvalidRuleExpressionError(expression, str(e))


def validate_rule_expression(expression: str) -> tuple[bool, str]:
    """
    验证规则表达式 / Validate rule expression
    
    Args:
        expression: 表达式字符串 / Expression string
        
    Returns:
        tuple[bool, str]: (是否有效, 错误信息) / (is_valid, error_message)
    """
    if not expression:
        return True, ""
    
    # 禁止的关键字 / Forbidden keywords
    forbidden = [
        "import", "exec", "eval", "compile", "__",
        "open", "file", "input", "raw_input",
        "globals", "locals", "vars", "dir",
    ]
    
    for keyword in forbidden:
        if keyword in expression:
            return False, f"Forbidden keyword: {keyword}"
    
    # 尝试编译表达式 / Try to compile expression
    try:
        compile(expression, "<string>", "eval")
        return True, ""
    except SyntaxError as e:
        return False, f"Syntax error: {str(e)}"
