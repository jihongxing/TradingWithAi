"""
审计服务 / Audit Service

提供审计日志的核心业务逻辑
Provides core business logic for audit logs
"""
from abc import ABC, abstractmethod
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from .constants import (
    AuditEventType,
    OperationType,
    TradeEventType,
    SystemEventType,
    DEFAULT_SERVICE_NAME,
)
from .models import (
    OperationAuditEvent,
    LoginAuditEvent,
    TradeAuditEvent,
    SystemAuditEvent,
)
from .repository import (
    AuditRepositoryInterface,
    InMemoryAuditRepository,
    QueryParams,
    AuditLogRecord,
)
from .trace import TraceContext
from .exceptions import AuditWriteError


# 可疑登录检测配置 / Suspicious login detection config
FAILED_LOGIN_THRESHOLD = 5  # 失败次数阈值 / Failed attempts threshold
FAILED_LOGIN_WINDOW_MINUTES = 30  # 检测窗口（分钟） / Detection window (minutes)


class AuditServiceInterface(ABC):
    """
    审计服务接口 / Audit service interface
    
    定义审计服务的抽象接口
    Defines abstract interface for audit service
    """
    
    @abstractmethod
    async def record_operation(
        self,
        user_id: UUID,
        operation_type: OperationType,
        resource_type: str,
        resource_id: str,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
        success: bool = True,
        error_code: Optional[str] = None,
        error_message: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> str:
        """
        记录操作日志 / Record operation log
        
        Args:
            user_id: 用户ID / User ID
            operation_type: 操作类型 / Operation type
            resource_type: 资源类型 / Resource type
            resource_id: 资源ID / Resource ID
            old_value: 变更前值 / Value before change
            new_value: 变更后值 / Value after change
            success: 是否成功 / Whether succeeded
            error_code: 错误代码 / Error code
            error_message: 错误消息 / Error message
            ip_address: IP地址 / IP address
            user_agent: User-Agent
        
        Returns:
            str: 日志ID / Log ID
        """
        pass
    
    @abstractmethod
    async def record_login(
        self,
        username: str,
        success: bool,
        login_method: str,
        ip_address: str,
        device_info: Dict[str, str],
        user_id: Optional[UUID] = None,
        failure_reason: Optional[str] = None,
    ) -> str:
        """
        记录登录日志 / Record login log
        
        Args:
            username: 用户名 / Username
            success: 是否成功 / Whether succeeded
            login_method: 登录方式 / Login method
            ip_address: IP地址 / IP address
            device_info: 设备信息 / Device info
            user_id: 用户ID（成功时） / User ID (when succeeded)
            failure_reason: 失败原因 / Failure reason
        
        Returns:
            str: 日志ID / Log ID
        """
        pass
    
    @abstractmethod
    async def record_logout(
        self,
        user_id: UUID,
        username: str,
        ip_address: str,
        session_duration: float,
    ) -> str:
        """
        记录登出日志 / Record logout log
        
        Args:
            user_id: 用户ID / User ID
            username: 用户名 / Username
            ip_address: IP地址 / IP address
            session_duration: 会话时长（秒） / Session duration (seconds)
        
        Returns:
            str: 日志ID / Log ID
        """
        pass
    
    @abstractmethod
    async def record_trade(
        self,
        user_id: UUID,
        trade_type: str,
        details: Dict[str, Any],
        order_id: Optional[str] = None,
        signal_id: Optional[str] = None,
        strategy_id: Optional[str] = None,
        symbol: Optional[str] = None,
    ) -> str:
        """
        记录交易日志 / Record trade log
        
        Args:
            user_id: 用户ID / User ID
            trade_type: 交易事件类型 / Trade event type
            details: 详细信息 / Details
            order_id: 订单ID / Order ID
            signal_id: 信号ID / Signal ID
            strategy_id: 策略ID / Strategy ID
            symbol: 交易标的 / Trading symbol
        
        Returns:
            str: 日志ID / Log ID
        """
        pass
    
    @abstractmethod
    async def record_system(
        self,
        system_event_type: str,
        operator: Optional[str] = None,
        config_key: Optional[str] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
        target_service: Optional[str] = None,
        task_name: Optional[str] = None,
        status: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        记录系统日志 / Record system log
        
        Args:
            system_event_type: 系统事件类型 / System event type
            operator: 操作者 / Operator
            config_key: 配置键 / Config key
            old_value: 变更前值 / Value before change
            new_value: 变更后值 / Value after change
            target_service: 目标服务 / Target service
            task_name: 任务名称 / Task name
            status: 状态 / Status
            details: 详细信息 / Details
        
        Returns:
            str: 日志ID / Log ID
        """
        pass


class AuditService(AuditServiceInterface):
    """
    审计服务实现 / Audit service implementation
    
    提供审计日志记录的核心功能
    Provides core functionality for audit log recording
    """
    
    def __init__(
        self,
        repository: Optional[AuditRepositoryInterface] = None,
        service_name: str = DEFAULT_SERVICE_NAME,
    ):
        """
        初始化审计服务 / Initialize audit service
        
        Args:
            repository: 审计仓库 / Audit repository
            service_name: 服务名称 / Service name
        """
        self._repository = repository or InMemoryAuditRepository()
        self._service_name = service_name
        # 用于可疑登录检测的缓存 / Cache for suspicious login detection
        self._failed_logins: Dict[str, List[datetime]] = {}
    
    async def record_operation(
        self,
        user_id: UUID,
        operation_type: OperationType,
        resource_type: str,
        resource_id: str,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
        success: bool = True,
        error_code: Optional[str] = None,
        error_message: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> str:
        """
        记录操作日志 / Record operation log
        """
        # 从上下文获取trace信息 / Get trace info from context
        trace_id = TraceContext.get_trace_id()
        request_id = TraceContext.get_request_id()
        
        # 如果未提供IP和UA，从上下文获取 / Get IP and UA from context if not provided
        if ip_address is None:
            ip_address = TraceContext.get_ip_address() or "unknown"
        if user_agent is None:
            user_agent = TraceContext.get_user_agent()
        
        event = OperationAuditEvent(
            user_id=user_id,
            operation_type=operation_type,
            resource_type=resource_type,
            resource_id=resource_id,
            old_value=old_value,
            new_value=new_value,
            success=success,
            error_code=error_code,
            error_message=error_message,
            ip_address=ip_address,
            user_agent=user_agent,
            trace_id=trace_id,
            request_id=request_id,
            service_name=self._service_name,
        )
        
        log_id = await self._repository.create(event)
        return str(log_id)
    
    async def record_login(
        self,
        username: str,
        success: bool,
        login_method: str,
        ip_address: str,
        device_info: Dict[str, str],
        user_id: Optional[UUID] = None,
        failure_reason: Optional[str] = None,
    ) -> str:
        """
        记录登录日志 / Record login log
        """
        trace_id = TraceContext.get_trace_id()
        request_id = TraceContext.get_request_id()
        
        # 检测可疑登录 / Detect suspicious login
        is_suspicious = await self._check_suspicious_login(ip_address, success)
        
        event = LoginAuditEvent(
            event_type=AuditEventType.LOGIN,
            user_id=user_id,
            username=username,
            login_method=login_method,
            success=success,
            failure_reason=failure_reason,
            ip_address=ip_address,
            device_info=device_info,
            is_suspicious=is_suspicious,
            trace_id=trace_id,
            request_id=request_id,
            service_name=self._service_name,
        )
        
        log_id = await self._repository.create(event)
        return str(log_id)
    
    async def record_logout(
        self,
        user_id: UUID,
        username: str,
        ip_address: str,
        session_duration: float,
    ) -> str:
        """
        记录登出日志 / Record logout log
        """
        trace_id = TraceContext.get_trace_id()
        request_id = TraceContext.get_request_id()
        
        event = LoginAuditEvent(
            event_type=AuditEventType.LOGOUT,
            user_id=user_id,
            username=username,
            login_method="session",
            success=True,
            ip_address=ip_address,
            session_duration=session_duration,
            trace_id=trace_id,
            request_id=request_id,
            service_name=self._service_name,
        )
        
        log_id = await self._repository.create(event)
        return str(log_id)
    
    async def record_trade(
        self,
        user_id: UUID,
        trade_type: str,
        details: Dict[str, Any],
        order_id: Optional[str] = None,
        signal_id: Optional[str] = None,
        strategy_id: Optional[str] = None,
        symbol: Optional[str] = None,
    ) -> str:
        """
        记录交易日志 / Record trade log
        """
        trace_id = TraceContext.get_trace_id()
        request_id = TraceContext.get_request_id()
        
        event = TradeAuditEvent(
            user_id=user_id,
            trade_type=trade_type,
            order_id=order_id,
            signal_id=signal_id,
            strategy_id=strategy_id,
            symbol=symbol,
            details=details,
            trace_id=trace_id,
            request_id=request_id,
            service_name=self._service_name,
        )
        
        log_id = await self._repository.create(event)
        return str(log_id)
    
    async def record_system(
        self,
        system_event_type: str,
        operator: Optional[str] = None,
        config_key: Optional[str] = None,
        old_value: Optional[Dict[str, Any]] = None,
        new_value: Optional[Dict[str, Any]] = None,
        target_service: Optional[str] = None,
        task_name: Optional[str] = None,
        status: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        记录系统日志 / Record system log
        """
        trace_id = TraceContext.get_trace_id()
        request_id = TraceContext.get_request_id()
        
        event = SystemAuditEvent(
            system_event_type=system_event_type,
            operator=operator,
            config_key=config_key,
            old_value=old_value,
            new_value=new_value,
            target_service=target_service,
            task_name=task_name,
            status=status,
            details=details or {},
            trace_id=trace_id,
            request_id=request_id,
            service_name=self._service_name,
        )
        
        log_id = await self._repository.create(event)
        return str(log_id)
    
    async def _check_suspicious_login(self, ip_address: str, success: bool) -> bool:
        """
        检测可疑登录 / Detect suspicious login
        
        如果同一IP在指定时间窗口内有多次失败登录，标记为可疑
        Mark as suspicious if same IP has multiple failed logins in time window
        
        Args:
            ip_address: IP地址 / IP address
            success: 是否成功 / Whether succeeded
        
        Returns:
            bool: 是否可疑 / Whether suspicious
        """
        now = datetime.now(timezone.utc)
        window_start = now - timedelta(minutes=FAILED_LOGIN_WINDOW_MINUTES)
        
        # 清理过期记录 / Clean expired records
        if ip_address in self._failed_logins:
            self._failed_logins[ip_address] = [
                t for t in self._failed_logins[ip_address]
                if t > window_start
            ]
        
        # 如果登录失败，记录失败时间 / Record failure time if login failed
        if not success:
            if ip_address not in self._failed_logins:
                self._failed_logins[ip_address] = []
            self._failed_logins[ip_address].append(now)
        
        # 检查失败次数是否超过阈值 / Check if failures exceed threshold
        failed_count = len(self._failed_logins.get(ip_address, []))
        return failed_count >= FAILED_LOGIN_THRESHOLD
