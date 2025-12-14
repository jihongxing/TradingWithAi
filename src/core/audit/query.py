"""
审计日志查询服务 / Audit Log Query Service

提供审计日志的查询功能
Provides query functionality for audit logs
"""
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from .repository import (
    AuditRepositoryInterface,
    InMemoryAuditRepository,
    QueryParams,
    AuditLogRecord,
)
from .exceptions import AuditQueryError, TraceNotFoundError


# 最大分页大小 / Maximum page size
MAX_PAGE_SIZE = 100


class AuditQueryService:
    """
    审计日志查询服务 / Audit log query service
    
    提供多条件查询、分页、链路追踪查询等功能
    Provides multi-condition query, pagination, trace query, etc.
    """
    
    def __init__(
        self,
        repository: Optional[AuditRepositoryInterface] = None,
    ):
        """
        初始化查询服务 / Initialize query service
        
        Args:
            repository: 审计仓库 / Audit repository
        """
        self._repository = repository or InMemoryAuditRepository()
    
    async def query_logs(
        self,
        event_type: Optional[str] = None,
        user_id: Optional[UUID] = None,
        resource_type: Optional[str] = None,
        operation_type: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        trace_id: Optional[str] = None,
        success: Optional[bool] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[AuditLogRecord], int]:
        """
        查询日志 / Query logs
        
        支持多条件组合查询，结果按时间降序排列
        Supports multi-condition query, results sorted by time descending
        
        Args:
            event_type: 事件类型 / Event type
            user_id: 用户ID / User ID
            resource_type: 资源类型 / Resource type
            operation_type: 操作类型 / Operation type
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            trace_id: 链路追踪ID / Trace ID
            success: 是否成功 / Whether succeeded
            page: 页码 / Page number
            page_size: 每页数量 / Page size
        
        Returns:
            Tuple[List[AuditLogRecord], int]: (日志列表, 总数) / (logs, total)
        """
        # 限制分页大小 / Limit page size
        if page_size > MAX_PAGE_SIZE:
            page_size = MAX_PAGE_SIZE
        
        params = QueryParams(
            event_type=event_type,
            user_id=user_id,
            resource_type=resource_type,
            operation_type=operation_type,
            start_time=start_time,
            end_time=end_time,
            trace_id=trace_id,
            success=success,
            page=page,
            page_size=page_size,
        )
        
        return await self._repository.query(params)
    
    async def get_log_by_id(self, log_id: UUID) -> Optional[AuditLogRecord]:
        """
        根据ID获取日志 / Get log by ID
        
        Args:
            log_id: 日志ID / Log ID
        
        Returns:
            Optional[AuditLogRecord]: 日志记录 / Log record
        """
        return await self._repository.get_by_id(log_id)
    
    async def get_trace_logs(self, trace_id: str) -> List[AuditLogRecord]:
        """
        获取链路日志 / Get trace logs
        
        返回指定trace_id的所有日志，按时间升序排列
        Returns all logs for specified trace_id, sorted by time ascending
        
        Args:
            trace_id: 链路追踪ID / Trace ID
        
        Returns:
            List[AuditLogRecord]: 日志列表 / List of logs
        
        Raises:
            TraceNotFoundError: 链路不存在 / Trace not found
        """
        logs = await self._repository.get_by_trace_id(trace_id)
        
        if not logs:
            raise TraceNotFoundError(trace_id)
        
        return logs
    
    async def get_trace_summary(self, trace_id: str) -> Dict[str, Any]:
        """
        获取链路摘要 / Get trace summary
        
        返回链路的统计信息
        Returns statistics for the trace
        
        Args:
            trace_id: 链路追踪ID / Trace ID
        
        Returns:
            Dict[str, Any]: 链路摘要 / Trace summary
        """
        logs = await self.get_trace_logs(trace_id)
        
        if not logs:
            raise TraceNotFoundError(trace_id)
        
        # 计算统计信息 / Calculate statistics
        start_time = min(log.timestamp for log in logs)
        end_time = max(log.timestamp for log in logs)
        duration_ms = (end_time - start_time).total_seconds() * 1000
        
        services = list(set(log.service_name for log in logs if log.service_name))
        event_types = list(set(log.event_type for log in logs))
        
        return {
            "trace_id": trace_id,
            "log_count": len(logs),
            "start_time": start_time,
            "end_time": end_time,
            "duration_ms": duration_ms,
            "services": services,
            "event_types": event_types,
        }
    
    async def count_logs(
        self,
        event_type: Optional[str] = None,
        user_id: Optional[UUID] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> int:
        """
        统计日志数量 / Count logs
        
        Args:
            event_type: 事件类型 / Event type
            user_id: 用户ID / User ID
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
        
        Returns:
            int: 日志数量 / Log count
        """
        _, total = await self.query_logs(
            event_type=event_type,
            user_id=user_id,
            start_time=start_time,
            end_time=end_time,
            page=1,
            page_size=1,
        )
        return total
