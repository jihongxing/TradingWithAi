"""
审计日志模块 / Audit Log Module

提供全面的操作追溯和合规审计能力
Provides comprehensive operation tracing and compliance audit capabilities
"""
from .constants import AuditEventType, OperationType, TradeEventType, SystemEventType
from .models import (
    AuditEvent,
    OperationAuditEvent,
    LoginAuditEvent,
    TradeAuditEvent,
    SystemAuditEvent,
)
from .exceptions import (
    AuditError,
    AuditWriteError,
    AuditQueryError,
    TraceNotFoundError,
    ExportError,
    RetentionPolicyError,
    ArchiveError,
)
from .trace import TraceContext
from .service import AuditService
from .query import AuditQueryService
from .repository import AuditRepositoryInterface, InMemoryAuditRepository, AuditLogRecord
from .masking import DataMaskingService, masking_service
from .retention import RetentionPolicyService, RetentionPolicy
from .archive import ArchiveService
from .export import AuditExportService
from .decorators import audit_operation, AuditContext

__all__ = [
    # Constants / 常量
    "AuditEventType",
    "OperationType",
    "TradeEventType",
    "SystemEventType",
    # Models / 模型
    "AuditEvent",
    "OperationAuditEvent",
    "LoginAuditEvent",
    "TradeAuditEvent",
    "SystemAuditEvent",
    # Exceptions / 异常
    "AuditError",
    "AuditWriteError",
    "AuditQueryError",
    "TraceNotFoundError",
    "ExportError",
    "RetentionPolicyError",
    "ArchiveError",
    # Trace / 链路追踪
    "TraceContext",
    # Services / 服务
    "AuditService",
    "AuditQueryService",
    "AuditExportService",
    "RetentionPolicyService",
    "ArchiveService",
    # Repository / 仓库
    "AuditRepositoryInterface",
    "InMemoryAuditRepository",
    "AuditLogRecord",
    # Masking / 脱敏
    "DataMaskingService",
    "masking_service",
    # Retention / 保留策略
    "RetentionPolicy",
    # Decorators / 装饰器
    "audit_operation",
    "AuditContext",
]
