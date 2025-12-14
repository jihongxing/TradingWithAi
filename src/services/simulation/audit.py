"""
模拟交易审计集成 / Simulation Trading Audit Integration

提供模拟和影子交易的审计日志功能
Provides audit logging for simulation and shadow trading
"""
import logging
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class AuditEventType(str, Enum):
    """
    审计事件类型枚举 / Audit Event Type Enum
    """
    # 会话事件 / Session events
    SESSION_CREATED = "session_created"
    SESSION_STARTED = "session_started"
    SESSION_STOPPED = "session_stopped"
    SESSION_DELETED = "session_deleted"
    
    # 订单事件 / Order events
    ORDER_GENERATED = "order_generated"
    ORDER_FILLED = "order_filled"
    ORDER_REJECTED = "order_rejected"
    ORDER_CANCELLED = "order_cancelled"
    
    # 风控事件 / Risk events
    RISK_CHECK_PASSED = "risk_check_passed"
    RISK_CHECK_FAILED = "risk_check_failed"
    CIRCUIT_BREAKER_TRIGGERED = "circuit_breaker_triggered"
    
    # 模式切换事件 / Mode switch events
    MODE_SWITCH_INITIATED = "mode_switch_initiated"
    MODE_SWITCH_VALIDATED = "mode_switch_validated"
    MODE_SWITCH_COMPLETED = "mode_switch_completed"
    MODE_SWITCH_FAILED = "mode_switch_failed"
    
    # 录制事件 / Recording events
    RECORDING_STARTED = "recording_started"
    RECORDING_STOPPED = "recording_stopped"
    DATA_EXPORTED = "data_exported"


class AuditEvent(BaseModel):
    """
    审计事件模型 / Audit Event Model
    
    记录模拟交易系统中的审计事件
    Records audit events in simulation trading system
    """
    event_id: UUID = Field(default_factory=uuid4, description="事件ID / Event ID")
    event_type: AuditEventType = Field(..., description="事件类型 / Event type")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    
    # 资源信息 / Resource info
    resource_type: str = Field(..., description="资源类型 / Resource type")
    resource_id: str = Field(..., description="资源ID / Resource ID")
    
    # 用户信息 / User info
    user_id: Optional[UUID] = Field(None, description="用户ID / User ID")
    user_name: Optional[str] = Field(None, description="用户名 / User name")
    
    # 事件详情 / Event details
    action: str = Field(..., description="动作 / Action")
    details: Dict[str, Any] = Field(default_factory=dict, description="详情 / Details")
    
    # 结果信息 / Result info
    success: bool = Field(default=True, description="是否成功 / Success")
    error_message: Optional[str] = Field(None, description="错误信息 / Error message")
    
    # 追踪信息 / Trace info
    trace_id: Optional[str] = Field(None, description="追踪ID / Trace ID")
    request_id: Optional[str] = Field(None, description="请求ID / Request ID")


class SimulationAuditLogger:
    """
    模拟交易审计日志器 / Simulation Trading Audit Logger
    
    记录模拟和影子交易的所有审计事件
    Logs all audit events for simulation and shadow trading
    
    Features:
        - 会话生命周期审计 / Session lifecycle audit
        - 订单审计 / Order audit
        - 风控事件审计 / Risk event audit
        - 模式切换审计 / Mode switch audit
        
    Example:
        >>> logger = SimulationAuditLogger()
        >>> await logger.log_session_created(session_id, user_id, details)
        >>> events = await logger.query_events(session_id=session_id)
    """
    
    def __init__(
        self,
        audit_repository: Optional[Any] = None,
        event_bus: Optional[Any] = None
    ):
        """
        初始化审计日志器 / Initialize audit logger
        
        Args:
            audit_repository: 审计仓库 / Audit repository
            event_bus: 事件总线 / Event bus
        """
        self._repository = audit_repository
        self._event_bus = event_bus
        self._events: List[AuditEvent] = []
    
    async def log_event(self, event: AuditEvent) -> AuditEvent:
        """
        记录审计事件 / Log audit event
        
        Args:
            event: 审计事件 / Audit event
            
        Returns:
            AuditEvent: 记录的事件 / Logged event
        """
        # 存储到内存 / Store in memory
        self._events.append(event)
        
        # 持久化到仓库 / Persist to repository
        if self._repository:
            try:
                await self._repository.save(event)
            except Exception as e:
                logger.error(f"Failed to persist audit event: {e}")
        
        # 发布到事件总线 / Publish to event bus
        if self._event_bus:
            try:
                await self._event_bus.publish(
                    "audit_events",
                    event.model_dump()
                )
            except Exception as e:
                logger.error(f"Failed to publish audit event: {e}")
        
        logger.info(
            f"Audit event logged: {event.event_type.value} "
            f"resource={event.resource_type}:{event.resource_id}"
        )
        
        return event
    
    # ==================== 会话审计 / Session Audit ====================
    
    async def log_session_created(
        self,
        session_id: UUID,
        session_type: str,
        user_id: Optional[UUID] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> AuditEvent:
        """
        记录会话创建 / Log session creation
        
        Args:
            session_id: 会话ID / Session ID
            session_type: 会话类型 / Session type (simulation/shadow/recording)
            user_id: 用户ID / User ID
            details: 详情 / Details
        """
        event = AuditEvent(
            event_type=AuditEventType.SESSION_CREATED,
            resource_type=f"{session_type}_session",
            resource_id=str(session_id),
            user_id=user_id,
            action="create",
            details=details or {},
        )
        return await self.log_event(event)
    
    async def log_session_started(
        self,
        session_id: UUID,
        session_type: str,
        user_id: Optional[UUID] = None
    ) -> AuditEvent:
        """记录会话启动 / Log session start"""
        event = AuditEvent(
            event_type=AuditEventType.SESSION_STARTED,
            resource_type=f"{session_type}_session",
            resource_id=str(session_id),
            user_id=user_id,
            action="start",
        )
        return await self.log_event(event)
    
    async def log_session_stopped(
        self,
        session_id: UUID,
        session_type: str,
        user_id: Optional[UUID] = None,
        reason: Optional[str] = None
    ) -> AuditEvent:
        """记录会话停止 / Log session stop"""
        event = AuditEvent(
            event_type=AuditEventType.SESSION_STOPPED,
            resource_type=f"{session_type}_session",
            resource_id=str(session_id),
            user_id=user_id,
            action="stop",
            details={"reason": reason} if reason else {},
        )
        return await self.log_event(event)
    
    # ==================== 订单审计 / Order Audit ====================
    
    async def log_order_generated(
        self,
        session_id: UUID,
        order_id: UUID,
        order_details: Dict[str, Any]
    ) -> AuditEvent:
        """
        记录订单生成 / Log order generation
        
        Args:
            session_id: 会话ID / Session ID
            order_id: 订单ID / Order ID
            order_details: 订单详情 / Order details
        """
        event = AuditEvent(
            event_type=AuditEventType.ORDER_GENERATED,
            resource_type="order",
            resource_id=str(order_id),
            action="generate",
            details={
                "session_id": str(session_id),
                **order_details,
            },
        )
        return await self.log_event(event)
    
    async def log_order_filled(
        self,
        order_id: UUID,
        fill_details: Dict[str, Any]
    ) -> AuditEvent:
        """记录订单成交 / Log order fill"""
        event = AuditEvent(
            event_type=AuditEventType.ORDER_FILLED,
            resource_type="order",
            resource_id=str(order_id),
            action="fill",
            details=fill_details,
        )
        return await self.log_event(event)
    
    async def log_order_rejected(
        self,
        order_id: UUID,
        reason: str,
        details: Optional[Dict[str, Any]] = None
    ) -> AuditEvent:
        """记录订单拒绝 / Log order rejection"""
        event = AuditEvent(
            event_type=AuditEventType.ORDER_REJECTED,
            resource_type="order",
            resource_id=str(order_id),
            action="reject",
            success=False,
            error_message=reason,
            details=details or {},
        )
        return await self.log_event(event)
    
    # ==================== 风控审计 / Risk Audit ====================
    
    async def log_risk_check(
        self,
        session_id: UUID,
        order_id: UUID,
        passed: bool,
        check_result: Dict[str, Any]
    ) -> AuditEvent:
        """
        记录风控检查 / Log risk check
        
        Args:
            session_id: 会话ID / Session ID
            order_id: 订单ID / Order ID
            passed: 是否通过 / Passed
            check_result: 检查结果 / Check result
        """
        event_type = AuditEventType.RISK_CHECK_PASSED if passed else AuditEventType.RISK_CHECK_FAILED
        
        event = AuditEvent(
            event_type=event_type,
            resource_type="risk_check",
            resource_id=str(order_id),
            action="check",
            success=passed,
            details={
                "session_id": str(session_id),
                **check_result,
            },
        )
        return await self.log_event(event)
    
    # ==================== 模式切换审计 / Mode Switch Audit ====================
    
    async def log_mode_switch(
        self,
        session_id: UUID,
        target_account_id: str,
        action: str,
        success: bool,
        user_id: Optional[UUID] = None,
        details: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None
    ) -> AuditEvent:
        """
        记录模式切换 / Log mode switch
        
        Args:
            session_id: 会话ID / Session ID
            target_account_id: 目标账户ID / Target account ID
            action: 动作 / Action (initiated/validated/completed/failed)
            success: 是否成功 / Success
            user_id: 用户ID / User ID
            details: 详情 / Details
            error: 错误信息 / Error message
        """
        event_type_map = {
            "initiated": AuditEventType.MODE_SWITCH_INITIATED,
            "validated": AuditEventType.MODE_SWITCH_VALIDATED,
            "completed": AuditEventType.MODE_SWITCH_COMPLETED,
            "failed": AuditEventType.MODE_SWITCH_FAILED,
        }
        
        event = AuditEvent(
            event_type=event_type_map.get(action, AuditEventType.MODE_SWITCH_INITIATED),
            resource_type="mode_switch",
            resource_id=str(session_id),
            user_id=user_id,
            action=action,
            success=success,
            error_message=error,
            details={
                "target_account_id": target_account_id,
                **(details or {}),
            },
        )
        return await self.log_event(event)
    
    # ==================== 查询 / Query ====================
    
    async def query_events(
        self,
        session_id: Optional[UUID] = None,
        strategy_id: Optional[str] = None,
        event_type: Optional[AuditEventType] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 50
    ) -> List[AuditEvent]:
        """
        查询审计事件 / Query audit events
        
        Args:
            session_id: 会话ID过滤 / Session ID filter
            strategy_id: 策略ID过滤 / Strategy ID filter
            event_type: 事件类型过滤 / Event type filter
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            page: 页码 / Page number
            page_size: 每页大小 / Page size
            
        Returns:
            List[AuditEvent]: 事件列表 / Event list
        """
        # 从仓库查询 / Query from repository
        if self._repository:
            try:
                return await self._repository.query(
                    session_id=session_id,
                    strategy_id=strategy_id,
                    event_type=event_type,
                    start_time=start_time,
                    end_time=end_time,
                    page=page,
                    page_size=page_size
                )
            except Exception as e:
                logger.error(f"Failed to query from repository: {e}")
        
        # 从内存查询 / Query from memory
        events = self._events
        
        if session_id:
            events = [e for e in events if str(session_id) in e.resource_id or str(session_id) in str(e.details.get("session_id", ""))]
        
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        
        if start_time:
            events = [e for e in events if e.timestamp >= start_time]
        
        if end_time:
            events = [e for e in events if e.timestamp <= end_time]
        
        # 排序和分页 / Sort and paginate
        events.sort(key=lambda e: e.timestamp, reverse=True)
        start = (page - 1) * page_size
        end = start + page_size
        
        return events[start:end]
    
    async def get_session_audit_trail(
        self,
        session_id: UUID
    ) -> List[AuditEvent]:
        """
        获取会话的完整审计轨迹 / Get complete audit trail for session
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            List[AuditEvent]: 审计事件列表 / Audit event list
        """
        return await self.query_events(session_id=session_id, page_size=1000)
