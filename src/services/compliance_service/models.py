"""
合规审计数据模型 / Compliance Audit Data Models

定义审计记录、决策血缘、保留策略、合规报告等数据结构。
Defines data structures for audit records, decision lineage, retention policies, and compliance reports.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional
from enum import Enum
import uuid


# =============================================================================
# 枚举定义 / Enum Definitions
# =============================================================================

class AuditEventType(Enum):
    """
    审计事件类型 / Audit Event Type
    
    定义可审计的事件类型。
    Defines types of auditable events.
    """
    LOGIN = "login"        # 登录 / User login
    LOGOUT = "logout"      # 登出 / User logout
    CREATE = "create"      # 创建 / Create resource
    UPDATE = "update"      # 更新 / Update resource
    DELETE = "delete"      # 删除 / Delete resource
    SHARE = "share"        # 分享 / Share resource
    APPROVE = "approve"    # 批准 / Approve request
    REJECT = "reject"      # 拒绝 / Reject request
    EXECUTE = "execute"    # 执行 / Execute action


class RetentionAction(Enum):
    """
    保留操作 / Retention Action
    
    定义数据到期后的处理方式。
    Defines how to handle data when retention period expires.
    """
    KEEP = "keep"          # 保留 / Keep data
    ARCHIVE = "archive"    # 归档 / Archive to cold storage
    DELETE = "delete"      # 删除 / Delete permanently


class DataCategory(Enum):
    """
    数据类别 / Data Category
    
    定义数据的分类，用于保留策略。
    Defines data categories for retention policies.
    """
    AUDIT_LOG = "audit_log"        # 审计日志 / Audit logs
    TRADE_RECORD = "trade_record"  # 交易记录 / Trade records
    STRATEGY = "strategy"          # 策略 / Strategies
    MODEL = "model"                # 模型 / Models
    REPORT = "report"              # 报告 / Reports


# =============================================================================
# 数据模型 / Data Models
# =============================================================================

@dataclass
class AuditRecord:
    """
    审计记录 / Audit Record
    
    记录系统中的所有操作，支持完整性验证。
    Records all operations in the system with integrity verification support.
    """
    record_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    # 事件信息 / Event info
    event_type: AuditEventType = AuditEventType.CREATE
    resource_type: str = ""
    resource_id: str = ""
    # 操作者 / Actor
    user_id: str = ""
    user_ip: str = ""
    session_id: str = ""
    # 变更内容 / Change content
    before_state: Optional[Dict[str, Any]] = None
    after_state: Optional[Dict[str, Any]] = None
    # 结果 / Result
    success: bool = True
    error_message: Optional[str] = None
    # 时间 / Timing
    timestamp: datetime = field(default_factory=datetime.utcnow)
    # 完整性 / Integrity
    hash: str = ""
    previous_hash: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        """
        return {
            "record_id": self.record_id,
            "event_type": self.event_type.value,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "user_id": self.user_id,
            "user_ip": self.user_ip,
            "session_id": self.session_id,
            "before_state": self.before_state,
            "after_state": self.after_state,
            "success": self.success,
            "error_message": self.error_message,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "hash": self.hash,
            "previous_hash": self.previous_hash,
        }


@dataclass
class DecisionLineage:
    """
    决策血缘 / Decision Lineage
    
    记录从信号到订单的完整决策链路。
    Records the complete decision chain from signal to order.
    """
    lineage_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    trade_id: str = ""
    # 决策链 / Decision chain
    signal_id: str = ""
    signal_source: str = ""
    risk_check_id: str = ""
    approval_id: Optional[str] = None
    order_id: str = ""
    # 参与者 / Participants
    participants: List[Dict[str, Any]] = field(default_factory=list)
    # 时间线 / Timeline
    steps: List[Dict[str, Any]] = field(default_factory=list)
    # 完整性 / Integrity
    hash: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        """
        return {
            "lineage_id": self.lineage_id,
            "trade_id": self.trade_id,
            "signal_id": self.signal_id,
            "signal_source": self.signal_source,
            "risk_check_id": self.risk_check_id,
            "approval_id": self.approval_id,
            "order_id": self.order_id,
            "participants": self.participants,
            "steps": self.steps,
            "hash": self.hash,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


@dataclass
class RetentionPolicy:
    """
    保留策略 / Retention Policy
    
    定义数据的保留和归档规则。
    Defines data retention and archival rules.
    """
    policy_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    # 保留规则 / Retention rules
    data_category: DataCategory = DataCategory.AUDIT_LOG
    retention_days: int = 180
    archive_after_days: int = 90
    # 操作 / Actions
    action_on_expiry: RetentionAction = RetentionAction.ARCHIVE
    # 元数据 / Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ComplianceReport:
    """
    合规报告 / Compliance Report
    
    生成的合规审计报告。
    Generated compliance audit report.
    """
    report_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    report_type: str = ""
    template_id: str = ""
    # 报告期间 / Report period
    period_start: datetime = field(default_factory=datetime.utcnow)
    period_end: datetime = field(default_factory=datetime.utcnow)
    # 内容 / Content
    content: Dict[str, Any] = field(default_factory=dict)
    # 状态 / Status
    status: str = "draft"  # "draft", "generated", "reviewed", "published"
    # 元数据 / Metadata
    generated_at: datetime = field(default_factory=datetime.utcnow)
    generated_by: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        """
        return {
            "report_id": self.report_id,
            "report_type": self.report_type,
            "template_id": self.template_id,
            "period_start": self.period_start.isoformat() if self.period_start else None,
            "period_end": self.period_end.isoformat() if self.period_end else None,
            "content": self.content,
            "status": self.status,
            "generated_at": self.generated_at.isoformat() if self.generated_at else None,
            "generated_by": self.generated_by,
        }
