"""
审计模块异常定义 / Audit Module Exceptions

定义审计模块的自定义异常类
Defines custom exception classes for audit module
"""


class AuditError(Exception):
    """
    审计模块基础异常 / Base audit exception
    
    所有审计相关异常的基类
    Base class for all audit-related exceptions
    """
    pass


class AuditWriteError(AuditError):
    """
    审计日志写入错误 / Audit log write error
    
    当审计日志写入失败时抛出
    Raised when audit log write fails
    
    Attributes:
        event_id: 事件ID / Event ID
        reason: 失败原因 / Failure reason
    """
    def __init__(self, event_id: str, reason: str):
        self.event_id = event_id
        self.reason = reason
        super().__init__(f"Failed to write audit log {event_id}: {reason}")


class AuditQueryError(AuditError):
    """
    审计日志查询错误 / Audit log query error
    
    当审计日志查询失败时抛出
    Raised when audit log query fails
    
    Attributes:
        query_params: 查询参数 / Query parameters
        reason: 失败原因 / Failure reason
    """
    def __init__(self, query_params: dict, reason: str):
        self.query_params = query_params
        self.reason = reason
        super().__init__(f"Failed to query audit logs: {reason}")


class TraceNotFoundError(AuditError):
    """
    链路追踪未找到 / Trace not found
    
    当指定的trace_id不存在时抛出
    Raised when specified trace_id does not exist
    
    Attributes:
        trace_id: 链路追踪ID / Trace ID
    """
    def __init__(self, trace_id: str):
        self.trace_id = trace_id
        super().__init__(f"Trace {trace_id} not found")


class ExportError(AuditError):
    """
    导出错误 / Export error
    
    当日志导出失败时抛出
    Raised when log export fails
    
    Attributes:
        export_id: 导出任务ID / Export task ID
        reason: 失败原因 / Failure reason
    """
    def __init__(self, export_id: str, reason: str):
        self.export_id = export_id
        self.reason = reason
        super().__init__(f"Export {export_id} failed: {reason}")


class RetentionPolicyError(AuditError):
    """
    保留策略错误 / Retention policy error
    
    当保留策略操作失败时抛出
    Raised when retention policy operation fails
    
    Attributes:
        event_type: 事件类型 / Event type
        reason: 失败原因 / Failure reason
    """
    def __init__(self, event_type: str, reason: str):
        self.event_type = event_type
        self.reason = reason
        super().__init__(f"Retention policy error for {event_type}: {reason}")


class ArchiveError(AuditError):
    """
    归档错误 / Archive error
    
    当日志归档操作失败时抛出
    Raised when log archive operation fails
    
    Attributes:
        archive_id: 归档任务ID / Archive task ID
        reason: 失败原因 / Failure reason
    """
    def __init__(self, archive_id: str, reason: str):
        self.archive_id = archive_id
        self.reason = reason
        super().__init__(f"Archive {archive_id} failed: {reason}")
