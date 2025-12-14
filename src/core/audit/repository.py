"""
审计日志仓库 / Audit Log Repository

提供审计日志的数据访问层
Provides data access layer for audit logs
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from pydantic import BaseModel, Field

from .constants import AuditEventType, OperationType
from .models import (
    AuditEvent,
    OperationAuditEvent,
    LoginAuditEvent,
    TradeAuditEvent,
    SystemAuditEvent,
)
from .exceptions import AuditWriteError, AuditQueryError


class AuditLogRecord(BaseModel):
    """
    审计日志记录 / Audit log record
    
    数据库记录的Pydantic模型
    Pydantic model for database record
    """
    id: UUID
    event_type: str
    timestamp: datetime
    trace_id: str
    request_id: str
    service_name: str
    user_id: Optional[UUID] = None
    username: Optional[str] = None
    
    # 操作相关 / Operation related
    operation_type: Optional[str] = None
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    old_value: Optional[Dict[str, Any]] = None
    new_value: Optional[Dict[str, Any]] = None
    
    # 登录相关 / Login related
    login_method: Optional[str] = None
    is_suspicious: bool = False
    failure_reason: Optional[str] = None
    device_info: Optional[Dict[str, str]] = None
    session_duration: Optional[float] = None
    
    # 交易相关 / Trade related
    trade_type: Optional[str] = None
    order_id: Optional[str] = None
    signal_id: Optional[str] = None
    strategy_id: Optional[str] = None
    symbol: Optional[str] = None
    
    # 系统相关 / System related
    system_event_type: Optional[str] = None
    operator: Optional[str] = None
    config_key: Optional[str] = None
    target_service: Optional[str] = None
    task_name: Optional[str] = None
    status: Optional[str] = None
    
    # 通用字段 / Common fields
    success: bool = True
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    created_at: Optional[datetime] = None


class QueryParams(BaseModel):
    """
    查询参数 / Query parameters
    """
    event_type: Optional[str] = None
    user_id: Optional[UUID] = None
    resource_type: Optional[str] = None
    operation_type: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    trace_id: Optional[str] = None
    success: Optional[bool] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class AuditRepositoryInterface(ABC):
    """
    审计仓库接口 / Audit repository interface
    
    定义审计日志数据访问的抽象接口
    Defines abstract interface for audit log data access
    """
    
    @abstractmethod
    async def create(self, event: AuditEvent) -> UUID:
        """
        创建审计日志 / Create audit log
        
        Args:
            event: 审计事件 / Audit event
        
        Returns:
            UUID: 日志ID / Log ID
        """
        pass
    
    @abstractmethod
    async def batch_create(self, events: List[AuditEvent]) -> List[UUID]:
        """
        批量创建审计日志 / Batch create audit logs
        
        Args:
            events: 审计事件列表 / List of audit events
        
        Returns:
            List[UUID]: 日志ID列表 / List of log IDs
        """
        pass
    
    @abstractmethod
    async def get_by_id(self, log_id: UUID) -> Optional[AuditLogRecord]:
        """
        根据ID获取日志 / Get log by ID
        
        Args:
            log_id: 日志ID / Log ID
        
        Returns:
            Optional[AuditLogRecord]: 日志记录 / Log record
        """
        pass
    
    @abstractmethod
    async def query(
        self,
        params: QueryParams
    ) -> Tuple[List[AuditLogRecord], int]:
        """
        查询日志 / Query logs
        
        Args:
            params: 查询参数 / Query parameters
        
        Returns:
            Tuple[List[AuditLogRecord], int]: (日志列表, 总数) / (logs, total)
        """
        pass
    
    @abstractmethod
    async def get_by_trace_id(self, trace_id: str) -> List[AuditLogRecord]:
        """
        根据trace_id获取日志 / Get logs by trace_id
        
        Args:
            trace_id: 链路追踪ID / Trace ID
        
        Returns:
            List[AuditLogRecord]: 日志列表 / List of logs
        """
        pass
    
    @abstractmethod
    async def delete_before(self, before_time: datetime, event_type: Optional[str] = None) -> int:
        """
        删除指定时间之前的日志 / Delete logs before specified time
        
        Args:
            before_time: 时间点 / Time point
            event_type: 事件类型（可选） / Event type (optional)
        
        Returns:
            int: 删除数量 / Number of deleted records
        """
        pass


class InMemoryAuditRepository(AuditRepositoryInterface):
    """
    内存审计仓库 / In-memory audit repository
    
    用于测试和开发的内存实现
    In-memory implementation for testing and development
    """
    
    def __init__(self):
        """初始化内存存储 / Initialize in-memory storage"""
        self._logs: Dict[UUID, AuditLogRecord] = {}
    
    async def create(self, event: AuditEvent) -> UUID:
        """
        创建审计日志 / Create audit log
        """
        record = self._event_to_record(event)
        self._logs[record.id] = record
        return record.id
    
    async def batch_create(self, events: List[AuditEvent]) -> List[UUID]:
        """
        批量创建审计日志 / Batch create audit logs
        """
        ids = []
        for event in events:
            log_id = await self.create(event)
            ids.append(log_id)
        return ids
    
    async def get_by_id(self, log_id: UUID) -> Optional[AuditLogRecord]:
        """
        根据ID获取日志 / Get log by ID
        """
        return self._logs.get(log_id)
    
    async def query(
        self,
        params: QueryParams
    ) -> Tuple[List[AuditLogRecord], int]:
        """
        查询日志 / Query logs
        """
        # 过滤日志 / Filter logs
        filtered = list(self._logs.values())
        
        if params.event_type:
            filtered = [l for l in filtered if l.event_type == params.event_type]
        
        if params.user_id:
            filtered = [l for l in filtered if l.user_id == params.user_id]
        
        if params.resource_type:
            filtered = [l for l in filtered if l.resource_type == params.resource_type]
        
        if params.operation_type:
            filtered = [l for l in filtered if l.operation_type == params.operation_type]
        
        if params.start_time:
            filtered = [l for l in filtered if l.timestamp >= params.start_time]
        
        if params.end_time:
            filtered = [l for l in filtered if l.timestamp <= params.end_time]
        
        if params.trace_id:
            filtered = [l for l in filtered if l.trace_id == params.trace_id]
        
        if params.success is not None:
            filtered = [l for l in filtered if l.success == params.success]
        
        # 按时间排序 / Sort by time
        filtered.sort(key=lambda x: x.timestamp, reverse=True)
        
        # 分页 / Pagination
        total = len(filtered)
        start = (params.page - 1) * params.page_size
        end = start + params.page_size
        
        return filtered[start:end], total
    
    async def get_by_trace_id(self, trace_id: str) -> List[AuditLogRecord]:
        """
        根据trace_id获取日志 / Get logs by trace_id
        """
        logs = [l for l in self._logs.values() if l.trace_id == trace_id]
        logs.sort(key=lambda x: x.timestamp)
        return logs
    
    async def delete_before(self, before_time: datetime, event_type: Optional[str] = None) -> int:
        """
        删除指定时间之前的日志 / Delete logs before specified time
        """
        to_delete = []
        for log_id, log in self._logs.items():
            if log.timestamp < before_time:
                if event_type is None or log.event_type == event_type:
                    to_delete.append(log_id)
        
        for log_id in to_delete:
            del self._logs[log_id]
        
        return len(to_delete)
    
    def _event_to_record(self, event: AuditEvent) -> AuditLogRecord:
        """
        将事件转换为记录 / Convert event to record
        """
        data = {
            "id": event.id,
            "event_type": event.event_type.value,
            "timestamp": event.timestamp,
            "trace_id": event.trace_id,
            "request_id": event.request_id,
            "service_name": event.service_name,
            "created_at": event.timestamp,
        }
        
        if isinstance(event, OperationAuditEvent):
            data.update({
                "user_id": event.user_id,
                "operation_type": event.operation_type.value,
                "resource_type": event.resource_type,
                "resource_id": event.resource_id,
                "old_value": event.old_value,
                "new_value": event.new_value,
                "success": event.success,
                "error_code": event.error_code,
                "error_message": event.error_message,
                "ip_address": event.ip_address,
                "user_agent": event.user_agent,
            })
        elif isinstance(event, LoginAuditEvent):
            data.update({
                "user_id": event.user_id,
                "username": event.username,
                "login_method": event.login_method,
                "success": event.success,
                "failure_reason": event.failure_reason,
                "ip_address": event.ip_address,
                "device_info": event.device_info,
                "is_suspicious": event.is_suspicious,
                "session_duration": event.session_duration,
            })
        elif isinstance(event, TradeAuditEvent):
            data.update({
                "user_id": event.user_id,
                "trade_type": event.trade_type,
                "order_id": event.order_id,
                "signal_id": event.signal_id,
                "strategy_id": event.strategy_id,
                "symbol": event.symbol,
                "details": event.details,
                "success": True,
            })
        elif isinstance(event, SystemAuditEvent):
            data.update({
                "system_event_type": event.system_event_type,
                "operator": event.operator,
                "config_key": event.config_key,
                "old_value": event.old_value,
                "new_value": event.new_value,
                "target_service": event.target_service,
                "task_name": event.task_name,
                "status": event.status,
                "details": event.details,
                "success": True,
            })
        
        return AuditLogRecord(**data)
    
    def clear(self) -> None:
        """
        清空所有日志 / Clear all logs
        
        仅用于测试 / For testing only
        """
        self._logs.clear()
