"""
模式切换验证器 / Mode Switch Validator

验证和执行从影子交易到实盘交易的切换
Validates and executes switch from shadow trading to live trading
"""
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from uuid import UUID

from src.services.simulation.shadow_engine.models import (
    ShadowSession,
    ShadowSessionStatus,
    ModeSwitchRequest,
    ModeSwitchValidation,
    ModeSwitchResult,
)

logger = logging.getLogger(__name__)


# 默认验证配置 / Default validation config
DEFAULT_MIN_SHADOW_HOURS = 24  # 最小影子运行时长(小时) / Min shadow duration
DEFAULT_MIN_ORDER_COUNT = 10   # 最小订单数 / Min order count
DEFAULT_MAX_LOSS_RATE = 0.1    # 最大亏损率 / Max loss rate


class ModeSwitchValidator:
    """
    模式切换验证器 / Mode Switch Validator
    
    验证影子交易是否满足切换到实盘的条件
    Validates if shadow trading meets conditions for live switch
    
    Features:
        - 策略配置验证 / Strategy config validation
        - 风控配置验证 / Risk config validation
        - 账户验证 / Account validation
        - 最小运行时长检查 / Min duration check
        - 性能检查 / Performance check
        - 审计日志 / Audit logging
        
    Example:
        >>> validator = ModeSwitchValidator()
        >>> validation = await validator.validate(session)
        >>> if validation.can_switch:
        ...     result = await validator.execute_switch(request)
    """
    
    def __init__(
        self,
        min_shadow_hours: float = DEFAULT_MIN_SHADOW_HOURS,
        min_order_count: int = DEFAULT_MIN_ORDER_COUNT,
        max_loss_rate: float = DEFAULT_MAX_LOSS_RATE,
        audit_service: Optional[Any] = None,
        account_service: Optional[Any] = None
    ):
        """
        初始化模式切换验证器 / Initialize mode switch validator
        
        Args:
            min_shadow_hours: 最小影子运行时长(小时) / Min shadow hours
            min_order_count: 最小订单数 / Min order count
            max_loss_rate: 最大亏损率 / Max loss rate
            audit_service: 审计服务 / Audit service
            account_service: 账户服务 / Account service
        """
        self._min_shadow_hours = min_shadow_hours
        self._min_order_count = min_order_count
        self._max_loss_rate = max_loss_rate
        self._audit_service = audit_service
        self._account_service = account_service
    
    async def validate(
        self,
        session: ShadowSession,
        target_account_id: Optional[str] = None
    ) -> ModeSwitchValidation:
        """
        验证是否可以切换到实盘 / Validate if can switch to live
        
        Args:
            session: 影子会话 / Shadow session
            target_account_id: 目标账户ID / Target account ID
            
        Returns:
            ModeSwitchValidation: 验证结果 / Validation result
        """
        validation = ModeSwitchValidation(
            session_id=session.session_id,
            shadow_pnl=session.total_pnl,
            shadow_order_count=session.order_count,
        )
        
        errors = []
        warnings = []
        
        # 1. 检查会话状态 / Check session status
        if session.status not in [ShadowSessionStatus.RUNNING, ShadowSessionStatus.STOPPED]:
            errors.append(f"Invalid session status: {session.status}")
        
        # 2. 验证策略配置 / Validate strategy config
        strategy_valid = await self._validate_strategy_config(session)
        validation.strategy_config_valid = strategy_valid
        if not strategy_valid:
            errors.append("Strategy configuration is incomplete or invalid")
        
        # 3. 验证风控配置 / Validate risk config
        risk_valid = await self._validate_risk_config(session)
        validation.risk_config_valid = risk_valid
        if not risk_valid:
            errors.append("Risk configuration is incomplete or invalid")
        
        # 4. 验证目标账户 / Validate target account
        account_id = target_account_id or session.account_id
        if account_id:
            account_valid = await self._validate_account(account_id)
            validation.account_valid = account_valid
            if not account_valid:
                errors.append(f"Target account {account_id} is invalid or not found")
        else:
            validation.account_valid = False
            errors.append("No target account specified")
        
        # 5. 检查最小运行时长 / Check min duration
        if session.started_at:
            duration = datetime.utcnow() - session.started_at
            duration_hours = duration.total_seconds() / 3600
            validation.shadow_duration_hours = duration_hours
            
            if duration_hours >= self._min_shadow_hours:
                validation.min_shadow_duration_met = True
            else:
                validation.min_shadow_duration_met = False
                errors.append(
                    f"Shadow duration {duration_hours:.1f}h is less than "
                    f"minimum {self._min_shadow_hours}h"
                )
        else:
            validation.min_shadow_duration_met = False
            errors.append("Shadow session has not been started")
        
        # 6. 检查性能 / Check performance
        performance_ok = await self._validate_performance(session)
        validation.performance_acceptable = performance_ok
        if not performance_ok:
            loss_rate = -session.total_pnl / session.initial_capital if session.initial_capital > 0 else 0
            if loss_rate > self._max_loss_rate:
                errors.append(
                    f"Loss rate {loss_rate:.2%} exceeds maximum {self._max_loss_rate:.2%}"
                )
        
        # 7. 检查订单数量 / Check order count
        if session.order_count < self._min_order_count:
            warnings.append(
                f"Order count {session.order_count} is less than "
                f"recommended minimum {self._min_order_count}"
            )
        
        # 8. 检查风控拒绝率 / Check risk rejection rate
        if session.risk_check_count > 0:
            reject_rate = session.risk_reject_count / session.risk_check_count
            if reject_rate > 0.3:
                warnings.append(
                    f"High risk rejection rate: {reject_rate:.2%}"
                )
        
        # 设置最终结果 / Set final result
        validation.validation_errors = errors
        validation.validation_warnings = warnings
        validation.can_switch = len(errors) == 0
        
        logger.info(
            f"Mode switch validation for session {session.session_id}: "
            f"can_switch={validation.can_switch}, errors={len(errors)}, warnings={len(warnings)}"
        )
        
        return validation
    
    async def _validate_strategy_config(self, session: ShadowSession) -> bool:
        """
        验证策略配置 / Validate strategy configuration
        
        Args:
            session: 影子会话 / Shadow session
            
        Returns:
            bool: 是否有效 / Is valid
        """
        # 检查必要字段 / Check required fields
        if not session.strategy_id:
            return False
        
        if not session.symbols:
            return False
        
        # 可以添加更多策略配置验证 / Can add more strategy config validation
        return True
    
    async def _validate_risk_config(self, session: ShadowSession) -> bool:
        """
        验证风控配置 / Validate risk configuration
        
        Args:
            session: 影子会话 / Shadow session
            
        Returns:
            bool: 是否有效 / Is valid
        """
        # 检查是否有风控检查记录 / Check if has risk check records
        if session.risk_check_count == 0:
            return False
        
        # 可以添加更多风控配置验证 / Can add more risk config validation
        return True
    
    async def _validate_account(self, account_id: str) -> bool:
        """
        验证目标账户 / Validate target account
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            bool: 是否有效 / Is valid
        """
        if not self._account_service:
            # 无账户服务时默认通过 / Default pass if no account service
            return True
        
        try:
            account = await self._account_service.get_account(account_id)
            if not account:
                return False
            
            # 检查账户状态 / Check account status
            if hasattr(account, "status") and account.status != "active":
                return False
            
            return True
        except Exception as e:
            logger.error(f"Account validation error: {e}")
            return False
    
    async def _validate_performance(self, session: ShadowSession) -> bool:
        """
        验证性能 / Validate performance
        
        Args:
            session: 影子会话 / Shadow session
            
        Returns:
            bool: 是否可接受 / Is acceptable
        """
        if session.initial_capital <= 0:
            return False
        
        # 检查亏损率 / Check loss rate
        if session.total_pnl < 0:
            loss_rate = -session.total_pnl / session.initial_capital
            if loss_rate > self._max_loss_rate:
                return False
        
        return True
    
    async def execute_switch(
        self,
        request: ModeSwitchRequest,
        session: ShadowSession
    ) -> ModeSwitchResult:
        """
        执行模式切换 / Execute mode switch
        
        Args:
            request: 切换请求 / Switch request
            session: 影子会话 / Shadow session
            
        Returns:
            ModeSwitchResult: 切换结果 / Switch result
        """
        result = ModeSwitchResult(
            session_id=session.session_id,
            target_account_id=request.target_account_id,
            pre_switch_pnl=session.total_pnl,
            pre_switch_positions={
                symbol: {
                    "quantity": pos.quantity,
                    "avg_cost": pos.avg_cost,
                    "unrealized_pnl": pos.unrealized_pnl,
                }
                for symbol, pos in session.positions.items()
            },
            approved_by=request.approval_user_id,
            approval_note=request.approval_note,
        )
        
        try:
            # 1. 再次验证 / Validate again
            validation = await self.validate(session, request.target_account_id)
            if not validation.can_switch:
                result.success = False
                result.error_message = "; ".join(validation.validation_errors)
                return result
            
            # 2. 记录审计日志 / Log audit
            await self._log_switch_audit(request, session, "initiated")
            
            # 3. 更新会话状态 / Update session status
            session.status = ShadowSessionStatus.SWITCHED
            session.switched_at = datetime.utcnow()
            
            # 4. 如果需要保留持仓，同步到实盘账户 / Sync positions if preserve
            if request.preserve_positions and self._account_service:
                await self._sync_positions_to_live(
                    session=session,
                    target_account_id=request.target_account_id
                )
            
            # 5. 记录成功审计 / Log success audit
            await self._log_switch_audit(request, session, "completed")
            
            result.success = True
            
            logger.info(
                f"Mode switch completed: session {session.session_id} -> "
                f"account {request.target_account_id}"
            )
            
        except Exception as e:
            result.success = False
            result.error_message = str(e)
            
            # 记录失败审计 / Log failure audit
            await self._log_switch_audit(request, session, "failed", str(e))
            
            logger.error(f"Mode switch failed: {e}")
        
        return result
    
    async def _sync_positions_to_live(
        self,
        session: ShadowSession,
        target_account_id: str
    ) -> None:
        """
        同步持仓到实盘账户 / Sync positions to live account
        
        Args:
            session: 影子会话 / Shadow session
            target_account_id: 目标账户ID / Target account ID
        """
        if not self._account_service:
            return
        
        for symbol, position in session.positions.items():
            if position.quantity > 0:
                # 这里应该调用实盘交易服务创建订单
                # Should call live trading service to create orders
                logger.info(
                    f"Would sync position: {symbol} qty={position.quantity} "
                    f"to account {target_account_id}"
                )
    
    async def _log_switch_audit(
        self,
        request: ModeSwitchRequest,
        session: ShadowSession,
        action: str,
        error: Optional[str] = None
    ) -> None:
        """
        记录切换审计日志 / Log switch audit
        
        Args:
            request: 切换请求 / Switch request
            session: 影子会话 / Shadow session
            action: 动作 / Action
            error: 错误信息 / Error message
        """
        if not self._audit_service:
            return
        
        try:
            await self._audit_service.log(
                event_type="mode_switch",
                action=action,
                resource_type="shadow_session",
                resource_id=str(session.session_id),
                details={
                    "target_account_id": request.target_account_id,
                    "preserve_positions": request.preserve_positions,
                    "approval_user_id": str(request.approval_user_id) if request.approval_user_id else None,
                    "approval_note": request.approval_note,
                    "pre_switch_pnl": session.total_pnl,
                    "order_count": session.order_count,
                    "error": error,
                },
                user_id=request.approval_user_id,
            )
        except Exception as e:
            logger.error(f"Failed to log switch audit: {e}")
