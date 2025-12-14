# Design Document: Team Collaboration and Compliance Audit

## Overview

团队协作与合规审计模块是AI量化投资决策平台Phase 3的核心组件，为小型投资机构提供团队协作能力和完善的合规审计功能。该模块支持工作空间隔离、策略分享、权限管理、审批工作流，以及完整的审计追踪和合规报告生成。

### Key Design Goals

1. **团队隔离**: 工作空间级别的资源和数据隔离
2. **灵活权限**: 支持RBAC和ABAC的细粒度权限控制
3. **审批流程**: 关键操作的多级审批工作流
4. **完整审计**: 所有操作可追溯，支持合规审查
5. **数据合规**: 满足监管要求的数据保留和报告

### Integration Points

```
┌─────────────────────────────────────────────────────────────────────────────┐
│             团队协作与合规审计架构 / Team Collaboration Architecture         │
└─────────────────────────────────────────────────────────────────────────────┘

  用户层                                                 协作层
  ┌─────────────┐                                     ┌─────────────────────┐
  │ Team Admin  │──── 管理工作空间 ─────────────────▶│ Workspace Manager   │
  │             │                                     │ • 创建/删除空间      │
  │             │                                     │ • 成员管理           │
  └─────────────┘                                     └──────────┬──────────┘
                                                                 │
  ┌─────────────┐                                                ▼
  │ Researcher  │──── 分享策略 ─────────────────────▶┌─────────────────────┐
  │             │                                     │ Strategy Share      │
  │             │◀─── 访问共享策略 ─────────────────  │ • 分享/Fork         │
  └─────────────┘                                     │ • 版本追踪           │
                                                      └──────────┬──────────┘
                                                                 │
  ┌─────────────┐                                                ▼
  │ Risk Officer│──── 配置审批流程 ─────────────────▶┌─────────────────────┐
  │             │                                     │ Approval Workflow   │
  │             │◀─── 审批请求 ─────────────────────  │ • 多级审批           │
  └─────────────┘                                     │ • 超时处理           │
                                                      └──────────┬──────────┘
                                                                 │
  ┌─────────────┐                                                ▼
  │ Auditor     │──── 查询审计日志 ─────────────────▶┌─────────────────────┐
  │             │                                     │ Audit Service       │
  │             │◀─── 合规报告 ─────────────────────  │ • 操作追踪           │
  └─────────────┘                                     │ • 报告生成           │
                                                      └─────────────────────┘
```


## Architecture

### Component Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          API Layer                                          │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐                      │
│  │ REST API     │  │ WebSocket    │  │ Health API   │                      │
│  │ /api/v1/     │  │ Real-time    │  │ /health      │                      │
│  │ teams/       │  │ Notifications│  │ /metrics     │                      │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘                      │
└─────────┼─────────────────┼─────────────────┼───────────────────────────────┘
          │                 │                 │
          ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Service Layer                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ Workspace    │  │ Permission   │  │ Approval     │  │ Audit        │    │
│  │ Service      │  │ Service      │  │ Service      │  │ Service      │    │
│  │              │  │              │  │              │  │              │    │
│  │ • create()   │  │ • evaluate() │  │ • submit()   │  │ • record()   │    │
│  │ • members()  │  │ • grant()    │  │ • approve()  │  │ • query()    │    │
│  │ • quota()    │  │ • revoke()   │  │ • reject()   │  │ • export()   │    │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘    │
│         │                 │                 │                 │            │
│  ┌──────┴───────┐  ┌──────┴───────┐  ┌──────┴───────┐  ┌──────┴───────┐    │
│  │ Strategy     │  │ Compliance   │  │ Retention    │  │ Lineage      │    │
│  │ Share        │  │ Report       │  │ Manager      │  │ Tracker      │    │
│  │              │  │              │  │              │  │              │    │
│  │ • share()    │  │ • generate() │  │ • archive()  │  │ • track()    │    │
│  │ • fork()     │  │ • schedule() │  │ • delete()   │  │ • query()    │    │
│  │ • revoke()   │  │ • compare()  │  │ • hold()     │  │ • verify()   │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
          │                 │                 │                 │
          ▼                 ▼                 ▼                 ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Infrastructure Layer                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐    │
│  │ PostgreSQL   │  │ Redis        │  │ S3/Cold      │  │ Prometheus   │    │
│  │ Data Store   │  │ Cache/Notify │  │ Storage      │  │ Metrics      │    │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘    │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Permission Evaluation Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                 权限评估流程 / Permission Evaluation Flow                    │
└─────────────────────────────────────────────────────────────────────────────┘

  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │ User        │────▶│ Load        │────▶│ Evaluate    │────▶│ Return      │
  │ Request     │     │ Policies    │     │ Rules       │     │ Decision    │
  └─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
        │                   │                   │                   │
        ▼                   ▼                   ▼                   ▼
  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │ Context     │     │ User Roles  │     │ Rule Match  │     │ Allow/Deny  │
  │ • user_id   │     │ Team Roles  │     │ • Resource  │     │ + Reason    │
  │ • resource  │     │ Policies    │     │ • Action    │     │ + Audit Log │
  │ • action    │     │ Conditions  │     │ • Condition │     │             │
  └─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘

权限规则优先级 / Permission Rule Priority:
  1. Explicit Deny (最高优先级)
  2. Explicit Allow
  3. Resource-specific rules > General rules
  4. Team-level > Workspace-level > Global-level
```

### Approval Workflow Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                 审批工作流 / Approval Workflow Flow                          │
└─────────────────────────────────────────────────────────────────────────────┘

  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │ User        │────▶│ Create      │────▶│ Stage 1     │────▶│ Stage 2     │
  │ Request     │     │ Request     │     │ Approval    │     │ Approval    │
  └─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
                            │                   │                   │
                            ▼                   ▼                   ▼
                      ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
                      │ Notify      │     │ Approve/    │     │ Execute     │
                      │ Approvers   │     │ Reject      │     │ Action      │
                      └─────────────┘     └─────────────┘     └─────────────┘
                                                │
                                                ▼
                                          ┌─────────────┐
                                          │ Timeout?    │
                                          │ • Escalate  │
                                          │ • Auto-Reject│
                                          └─────────────┘

审批状态 / Approval States:
  • PENDING: 等待审批 / Waiting for approval
  • APPROVED: 已批准 / Approved
  • REJECTED: 已拒绝 / Rejected
  • ESCALATED: 已升级 / Escalated
  • EXPIRED: 已过期 / Expired
```


## Components and Interfaces

### Core Interfaces

```python
"""
团队协作与合规审计核心接口 / Team Collaboration and Compliance Core Interfaces
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Set
from enum import Enum
import uuid

# =============================================================================
# 枚举定义 / Enum Definitions
# =============================================================================

class TeamRole(Enum):
    """团队角色 / Team Role"""
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"

class PermissionAction(Enum):
    """权限操作 / Permission Action"""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    EXECUTE = "execute"
    SHARE = "share"
    APPROVE = "approve"

class ApprovalStatus(Enum):
    """审批状态 / Approval Status"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ESCALATED = "escalated"
    EXPIRED = "expired"

class AuditEventType(Enum):
    """审计事件类型 / Audit Event Type"""
    LOGIN = "login"
    LOGOUT = "logout"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    SHARE = "share"
    APPROVE = "approve"
    REJECT = "reject"
    EXECUTE = "execute"

class RetentionAction(Enum):
    """保留操作 / Retention Action"""
    KEEP = "keep"
    ARCHIVE = "archive"
    DELETE = "delete"

class DataCategory(Enum):
    """数据类别 / Data Category"""
    AUDIT_LOG = "audit_log"
    TRADE_RECORD = "trade_record"
    STRATEGY = "strategy"
    MODEL = "model"
    REPORT = "report"


# =============================================================================
# 数据模型 / Data Models
# =============================================================================

@dataclass
class Team:
    """
    团队 / Team
    """
    team_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    owner_id: str = ""
    # 配额 / Quota
    storage_quota_gb: float = 100.0
    compute_quota_hours: float = 1000.0
    # 状态 / Status
    is_active: bool = True
    # 元数据 / Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""


@dataclass
class Workspace:
    """
    工作空间 / Workspace
    """
    workspace_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    team_id: str = ""
    name: str = ""
    description: str = ""
    # 资源使用 / Resource usage
    storage_used_gb: float = 0.0
    compute_used_hours: float = 0.0
    # 状态 / Status
    is_active: bool = True
    # 元数据 / Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class TeamMember:
    """
    团队成员 / Team Member
    """
    member_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    team_id: str = ""
    user_id: str = ""
    role: TeamRole = TeamRole.MEMBER
    # 权限 / Permissions
    workspace_access: List[str] = field(default_factory=list)
    # 状态 / Status
    is_active: bool = True
    joined_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class PermissionPolicy:
    """
    权限策略 / Permission Policy
    """
    policy_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    # 规则 / Rules
    resource_type: str = ""  # "strategy", "model", "workspace", "*"
    resource_id: Optional[str] = None  # None = all resources of type
    actions: List[PermissionAction] = field(default_factory=list)
    effect: str = "allow"  # "allow" or "deny"
    # 条件 / Conditions
    conditions: Dict[str, Any] = field(default_factory=dict)
    # 适用范围 / Scope
    principals: List[str] = field(default_factory=list)  # user_ids or role names
    # 元数据 / Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""


@dataclass
class StrategyShare:
    """
    策略分享 / Strategy Share
    """
    share_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    strategy_id: str = ""
    owner_id: str = ""
    # 分享设置 / Share settings
    shared_with: List[str] = field(default_factory=list)  # user_ids or team_ids
    is_public: bool = False
    allow_fork: bool = True
    # 版本 / Version
    version: int = 1
    # 元数据 / Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ApprovalWorkflow:
    """
    审批工作流 / Approval Workflow
    """
    workflow_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    # 触发条件 / Trigger conditions
    trigger_actions: List[str] = field(default_factory=list)
    trigger_conditions: Dict[str, Any] = field(default_factory=dict)
    # 审批阶段 / Approval stages
    stages: List[Dict[str, Any]] = field(default_factory=list)
    # 超时设置 / Timeout settings
    timeout_hours: int = 24
    timeout_action: str = "reject"  # "reject", "escalate", "auto_approve"
    # 元数据 / Metadata
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ApprovalRequest:
    """
    审批请求 / Approval Request
    """
    request_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    workflow_id: str = ""
    # 请求内容 / Request content
    action_type: str = ""
    action_data: Dict[str, Any] = field(default_factory=dict)
    requester_id: str = ""
    # 审批状态 / Approval status
    status: ApprovalStatus = ApprovalStatus.PENDING
    current_stage: int = 0
    approvals: List[Dict[str, Any]] = field(default_factory=list)
    # 时间 / Timing
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


@dataclass
class AuditRecord:
    """
    审计记录 / Audit Record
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


@dataclass
class DecisionLineage:
    """
    决策血缘 / Decision Lineage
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


@dataclass
class RetentionPolicy:
    """
    保留策略 / Retention Policy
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


@dataclass
class ComplianceReport:
    """
    合规报告 / Compliance Report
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


# =============================================================================
# 服务接口 / Service Interfaces
# =============================================================================

class WorkspaceServiceInterface(ABC):
    """
    工作空间服务接口 / Workspace Service Interface
    """
    
    @abstractmethod
    async def create_workspace(self, team_id: str, name: str, config: Dict[str, Any]) -> str:
        """创建工作空间 / Create workspace"""
        pass
    
    @abstractmethod
    async def delete_workspace(self, workspace_id: str) -> bool:
        """删除工作空间 / Delete workspace"""
        pass
    
    @abstractmethod
    async def add_member(self, workspace_id: str, user_id: str, role: TeamRole) -> bool:
        """添加成员 / Add member"""
        pass
    
    @abstractmethod
    async def remove_member(self, workspace_id: str, user_id: str) -> bool:
        """移除成员 / Remove member"""
        pass
    
    @abstractmethod
    async def get_quota_usage(self, workspace_id: str) -> Dict[str, float]:
        """获取配额使用情况 / Get quota usage"""
        pass
    
    @abstractmethod
    async def check_quota(self, workspace_id: str, resource_type: str, amount: float) -> bool:
        """检查配额 / Check quota"""
        pass


class PermissionServiceInterface(ABC):
    """
    权限服务接口 / Permission Service Interface
    """
    
    @abstractmethod
    async def evaluate(self, user_id: str, resource_type: str, resource_id: str, action: PermissionAction) -> bool:
        """评估权限 / Evaluate permission"""
        pass
    
    @abstractmethod
    async def create_policy(self, policy: PermissionPolicy) -> str:
        """创建策略 / Create policy"""
        pass
    
    @abstractmethod
    async def delete_policy(self, policy_id: str) -> bool:
        """删除策略 / Delete policy"""
        pass
    
    @abstractmethod
    async def get_effective_permissions(self, user_id: str, resource_type: str) -> List[Dict[str, Any]]:
        """获取有效权限 / Get effective permissions"""
        pass
    
    @abstractmethod
    async def serialize_config(self, scope: str) -> str:
        """序列化配置 / Serialize configuration"""
        pass
    
    @abstractmethod
    async def deserialize_config(self, config: str) -> bool:
        """反序列化配置 / Deserialize configuration"""
        pass


class StrategyShareServiceInterface(ABC):
    """
    策略分享服务接口 / Strategy Share Service Interface
    """
    
    @abstractmethod
    async def share(self, strategy_id: str, shared_with: List[str], allow_fork: bool) -> str:
        """分享策略 / Share strategy"""
        pass
    
    @abstractmethod
    async def fork(self, share_id: str, user_id: str) -> str:
        """Fork策略 / Fork strategy"""
        pass
    
    @abstractmethod
    async def revoke(self, share_id: str, user_id: str) -> bool:
        """撤销分享 / Revoke share"""
        pass
    
    @abstractmethod
    async def list_shared(self, user_id: str) -> List[StrategyShare]:
        """列出分享的策略 / List shared strategies"""
        pass
    
    @abstractmethod
    async def get_version_history(self, share_id: str) -> List[Dict[str, Any]]:
        """获取版本历史 / Get version history"""
        pass


class ApprovalServiceInterface(ABC):
    """
    审批服务接口 / Approval Service Interface
    """
    
    @abstractmethod
    async def create_workflow(self, workflow: ApprovalWorkflow) -> str:
        """创建工作流 / Create workflow"""
        pass
    
    @abstractmethod
    async def submit_request(self, workflow_id: str, action_type: str, action_data: Dict[str, Any], requester_id: str) -> str:
        """提交审批请求 / Submit approval request"""
        pass
    
    @abstractmethod
    async def approve(self, request_id: str, approver_id: str, comments: str) -> bool:
        """批准请求 / Approve request"""
        pass
    
    @abstractmethod
    async def reject(self, request_id: str, approver_id: str, reason: str) -> bool:
        """拒绝请求 / Reject request"""
        pass
    
    @abstractmethod
    async def get_pending_requests(self, approver_id: str) -> List[ApprovalRequest]:
        """获取待审批请求 / Get pending requests"""
        pass


class AuditServiceInterface(ABC):
    """
    审计服务接口 / Audit Service Interface
    """
    
    @abstractmethod
    async def record(self, event: AuditRecord) -> str:
        """记录审计事件 / Record audit event"""
        pass
    
    @abstractmethod
    async def query(self, filters: Dict[str, Any], page: int, page_size: int) -> List[AuditRecord]:
        """查询审计记录 / Query audit records"""
        pass
    
    @abstractmethod
    async def export(self, filters: Dict[str, Any], format: str) -> bytes:
        """导出审计记录 / Export audit records"""
        pass
    
    @abstractmethod
    async def verify_integrity(self, start_id: str, end_id: str) -> bool:
        """验证完整性 / Verify integrity"""
        pass


class LineageServiceInterface(ABC):
    """
    血缘服务接口 / Lineage Service Interface
    """
    
    @abstractmethod
    async def track(self, trade_id: str, step: Dict[str, Any]) -> bool:
        """追踪决策步骤 / Track decision step"""
        pass
    
    @abstractmethod
    async def get_lineage(self, trade_id: str) -> DecisionLineage:
        """获取决策血缘 / Get decision lineage"""
        pass
    
    @abstractmethod
    async def export_lineage(self, trade_id: str, format: str) -> bytes:
        """导出血缘数据 / Export lineage data"""
        pass
    
    @abstractmethod
    async def verify_lineage(self, lineage_id: str) -> bool:
        """验证血缘完整性 / Verify lineage integrity"""
        pass


class RetentionServiceInterface(ABC):
    """
    保留服务接口 / Retention Service Interface
    """
    
    @abstractmethod
    async def create_policy(self, policy: RetentionPolicy) -> str:
        """创建保留策略 / Create retention policy"""
        pass
    
    @abstractmethod
    async def apply_retention(self, data_category: DataCategory) -> int:
        """应用保留策略 / Apply retention policy"""
        pass
    
    @abstractmethod
    async def set_legal_hold(self, resource_ids: List[str], hold: bool) -> bool:
        """设置法律保留 / Set legal hold"""
        pass
    
    @abstractmethod
    async def get_retention_status(self, resource_id: str) -> Dict[str, Any]:
        """获取保留状态 / Get retention status"""
        pass


class ComplianceReportServiceInterface(ABC):
    """
    合规报告服务接口 / Compliance Report Service Interface
    """
    
    @abstractmethod
    async def generate(self, template_id: str, period_start: datetime, period_end: datetime) -> str:
        """生成报告 / Generate report"""
        pass
    
    @abstractmethod
    async def schedule(self, template_id: str, cron_expression: str, recipients: List[str]) -> str:
        """调度报告 / Schedule report"""
        pass
    
    @abstractmethod
    async def compare(self, report_id_1: str, report_id_2: str) -> Dict[str, Any]:
        """比较报告 / Compare reports"""
        pass
    
    @abstractmethod
    async def export(self, report_id: str, format: str) -> bytes:
        """导出报告 / Export report"""
        pass
```


## Data Models

### Database Schema

```sql
-- =============================================================================
-- 团队表 / Team Table
-- =============================================================================
CREATE TABLE teams (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_id VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    owner_id UUID NOT NULL REFERENCES users(id),
    storage_quota_gb DECIMAL(10, 2) NOT NULL DEFAULT 100,
    compute_quota_hours DECIMAL(10, 2) NOT NULL DEFAULT 1000,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    deleted_at TIMESTAMPTZ
);

CREATE INDEX idx_teams_owner ON teams(owner_id);
CREATE INDEX idx_teams_active ON teams(is_active) WHERE deleted_at IS NULL;


-- =============================================================================
-- 工作空间表 / Workspace Table
-- =============================================================================
CREATE TABLE workspaces (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id VARCHAR(100) NOT NULL UNIQUE,
    team_id VARCHAR(100) NOT NULL REFERENCES teams(team_id),
    name VARCHAR(200) NOT NULL,
    description TEXT,
    storage_used_gb DECIMAL(10, 2) NOT NULL DEFAULT 0,
    compute_used_hours DECIMAL(10, 2) NOT NULL DEFAULT 0,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

CREATE INDEX idx_workspaces_team ON workspaces(team_id);


-- =============================================================================
-- 团队成员表 / Team Member Table
-- =============================================================================
CREATE TABLE team_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    member_id VARCHAR(100) NOT NULL UNIQUE,
    team_id VARCHAR(100) NOT NULL REFERENCES teams(team_id),
    user_id UUID NOT NULL REFERENCES users(id),
    role VARCHAR(20) NOT NULL DEFAULT 'member',
    workspace_access JSONB NOT NULL DEFAULT '[]',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_member_role CHECK (role IN ('owner', 'admin', 'member', 'viewer'))
);

CREATE INDEX idx_team_members_team ON team_members(team_id);
CREATE INDEX idx_team_members_user ON team_members(user_id);


-- =============================================================================
-- 权限策略表 / Permission Policy Table
-- =============================================================================
CREATE TABLE permission_policies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    policy_id VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    resource_type VARCHAR(50) NOT NULL,
    resource_id VARCHAR(100),
    actions JSONB NOT NULL DEFAULT '[]',
    effect VARCHAR(10) NOT NULL DEFAULT 'allow',
    conditions JSONB NOT NULL DEFAULT '{}',
    principals JSONB NOT NULL DEFAULT '[]',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    deleted_at TIMESTAMPTZ,
    CONSTRAINT chk_policy_effect CHECK (effect IN ('allow', 'deny'))
);

CREATE INDEX idx_policies_resource ON permission_policies(resource_type, resource_id);


-- =============================================================================
-- 策略分享表 / Strategy Share Table
-- =============================================================================
CREATE TABLE strategy_shares (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    share_id VARCHAR(100) NOT NULL UNIQUE,
    strategy_id VARCHAR(100) NOT NULL,
    owner_id UUID NOT NULL REFERENCES users(id),
    shared_with JSONB NOT NULL DEFAULT '[]',
    is_public BOOLEAN NOT NULL DEFAULT FALSE,
    allow_fork BOOLEAN NOT NULL DEFAULT TRUE,
    version INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ
);

CREATE INDEX idx_shares_strategy ON strategy_shares(strategy_id);
CREATE INDEX idx_shares_owner ON strategy_shares(owner_id);


-- =============================================================================
-- 审批工作流表 / Approval Workflow Table
-- =============================================================================
CREATE TABLE approval_workflows (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workflow_id VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    trigger_actions JSONB NOT NULL DEFAULT '[]',
    trigger_conditions JSONB NOT NULL DEFAULT '{}',
    stages JSONB NOT NULL DEFAULT '[]',
    timeout_hours INTEGER NOT NULL DEFAULT 24,
    timeout_action VARCHAR(20) NOT NULL DEFAULT 'reject',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by UUID REFERENCES users(id),
    deleted_at TIMESTAMPTZ,
    CONSTRAINT chk_timeout_action CHECK (timeout_action IN ('reject', 'escalate', 'auto_approve'))
);


-- =============================================================================
-- 审批请求表 / Approval Request Table
-- =============================================================================
CREATE TABLE approval_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id VARCHAR(100) NOT NULL UNIQUE,
    workflow_id VARCHAR(100) NOT NULL REFERENCES approval_workflows(workflow_id),
    action_type VARCHAR(50) NOT NULL,
    action_data JSONB NOT NULL DEFAULT '{}',
    requester_id UUID NOT NULL REFERENCES users(id),
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    current_stage INTEGER NOT NULL DEFAULT 0,
    approvals JSONB NOT NULL DEFAULT '[]',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    CONSTRAINT chk_request_status CHECK (status IN ('pending', 'approved', 'rejected', 'escalated', 'expired'))
);

CREATE INDEX idx_requests_workflow ON approval_requests(workflow_id);
CREATE INDEX idx_requests_status ON approval_requests(status);
CREATE INDEX idx_requests_requester ON approval_requests(requester_id);


-- =============================================================================
-- 审计记录表 / Audit Record Table
-- =============================================================================
CREATE TABLE audit_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    record_id VARCHAR(100) NOT NULL UNIQUE,
    event_type VARCHAR(50) NOT NULL,
    resource_type VARCHAR(50) NOT NULL,
    resource_id VARCHAR(100) NOT NULL,
    user_id UUID REFERENCES users(id),
    user_ip VARCHAR(50),
    session_id VARCHAR(100),
    before_state JSONB,
    after_state JSONB,
    success BOOLEAN NOT NULL DEFAULT TRUE,
    error_message TEXT,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    hash VARCHAR(64) NOT NULL,
    previous_hash VARCHAR(64),
    CONSTRAINT chk_event_type CHECK (event_type IN ('login', 'logout', 'create', 'update', 'delete', 'share', 'approve', 'reject', 'execute'))
);

CREATE INDEX idx_audit_user ON audit_records(user_id);
CREATE INDEX idx_audit_resource ON audit_records(resource_type, resource_id);
CREATE INDEX idx_audit_time ON audit_records(timestamp DESC);
CREATE INDEX idx_audit_event ON audit_records(event_type);


-- =============================================================================
-- 决策血缘表 / Decision Lineage Table
-- =============================================================================
CREATE TABLE decision_lineage (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lineage_id VARCHAR(100) NOT NULL UNIQUE,
    trade_id VARCHAR(100) NOT NULL,
    signal_id VARCHAR(100) NOT NULL,
    signal_source VARCHAR(100) NOT NULL,
    risk_check_id VARCHAR(100),
    approval_id VARCHAR(100),
    order_id VARCHAR(100) NOT NULL,
    participants JSONB NOT NULL DEFAULT '[]',
    steps JSONB NOT NULL DEFAULT '[]',
    hash VARCHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_lineage_trade ON decision_lineage(trade_id);
CREATE INDEX idx_lineage_order ON decision_lineage(order_id);


-- =============================================================================
-- 保留策略表 / Retention Policy Table
-- =============================================================================
CREATE TABLE retention_policies (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    policy_id VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(200) NOT NULL,
    data_category VARCHAR(50) NOT NULL,
    retention_days INTEGER NOT NULL DEFAULT 180,
    archive_after_days INTEGER NOT NULL DEFAULT 90,
    action_on_expiry VARCHAR(20) NOT NULL DEFAULT 'archive',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_data_category CHECK (data_category IN ('audit_log', 'trade_record', 'strategy', 'model', 'report')),
    CONSTRAINT chk_retention_action CHECK (action_on_expiry IN ('keep', 'archive', 'delete'))
);


-- =============================================================================
-- 合规报告表 / Compliance Report Table
-- =============================================================================
CREATE TABLE compliance_reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id VARCHAR(100) NOT NULL UNIQUE,
    report_type VARCHAR(50) NOT NULL,
    template_id VARCHAR(100) NOT NULL,
    period_start TIMESTAMPTZ NOT NULL,
    period_end TIMESTAMPTZ NOT NULL,
    content JSONB NOT NULL DEFAULT '{}',
    status VARCHAR(20) NOT NULL DEFAULT 'draft',
    generated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    generated_by UUID REFERENCES users(id),
    CONSTRAINT chk_report_status CHECK (status IN ('draft', 'generated', 'reviewed', 'published'))
);

CREATE INDEX idx_reports_type ON compliance_reports(report_type);
CREATE INDEX idx_reports_period ON compliance_reports(period_start, period_end);
```


## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. 
Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

Based on the prework analysis, the following correctness properties have been identified for property-based testing:

### Property 1: Workspace Initialization Completeness

*For any* workspace creation, the workspace SHALL be initialized with: isolated storage, compute quota, and default permissions. All components SHALL be present and correctly configured.

**Validates: Requirements 1.1**

### Property 2: Role-Based Access Control Enforcement

*For any* resource access attempt, the system SHALL enforce role-based access control such that: (1) users with appropriate roles can access, (2) users without appropriate roles are denied, and (3) the decision is logged.

**Validates: Requirements 1.2, 1.3**

### Property 3: Quota Enforcement

*For any* workspace where resource usage exceeds quota, the system SHALL: (1) notify admins, and (2) optionally restrict new resource creation based on configuration.

**Validates: Requirements 1.4**

### Property 4: Strategy Share Read-Only Enforcement

*For any* shared strategy, the shared copy SHALL be read-only for recipients. Modifications SHALL only be possible through forking.

**Validates: Requirements 2.1**

### Property 5: Fork Independence

*For any* forked strategy, the fork SHALL be independent from the original such that: (1) changes to the fork do not affect the original, and (2) changes to the original do not affect the fork.

**Validates: Requirements 2.2**

### Property 6: Share Revocation Preservation

*For any* share revocation, the system SHALL: (1) remove access for the revoked user, and (2) preserve any existing forks created by that user.

**Validates: Requirements 2.5**

### Property 7: Permission Policy Evaluation

*For any* permission evaluation, the system SHALL: (1) evaluate all applicable policies, (2) apply explicit deny over allow, and (3) apply most specific rule when rules conflict.

**Validates: Requirements 3.2, 3.3**

### Property 8: Effective Permissions Completeness

*For any* effective permissions query, the response SHALL include all permissions for all accessible resources, with no omissions.

**Validates: Requirements 3.4**

### Property 9: Permission Change Audit

*For any* permission policy change, the audit log SHALL record: who made the change, what was changed, and when it was changed.

**Validates: Requirements 3.5**

### Property 10: Approval Workflow Execution

*For any* approval workflow with N stages, the action SHALL only execute after all N stages have been approved. Partial approval SHALL NOT trigger execution.

**Validates: Requirements 4.4**

### Property 11: Approval Timeout Handling

*For any* approval request that exceeds the timeout period, the system SHALL: (1) escalate or reject based on configuration, and (2) record the timeout event.

**Validates: Requirements 4.5**

### Property 12: Decision Lineage Completeness

*For any* executed trade, the decision lineage SHALL include: signal source, risk check, approval (if required), and order execution, with timestamps for each step.

**Validates: Requirements 5.1, 5.2**

### Property 13: Lineage Tamper Evidence

*For any* decision lineage, the integrity verification SHALL detect any tampering with the recorded data using hash chains.

**Validates: Requirements 5.4**

### Property 14: Compliance Report Field Completeness

*For any* compliance report generated from a template, the report SHALL include all required fields specified in the template.

**Validates: Requirements 6.1**

### Property 15: Report Comparison Accuracy

*For any* report comparison, the system SHALL correctly identify and highlight all significant changes between the two reports.

**Validates: Requirements 6.4**

### Property 16: Retention Policy Enforcement

*For any* data that reaches its retention limit, the system SHALL apply the configured action (archive or delete) within 24 hours.

**Validates: Requirements 7.2**

### Property 17: Legal Hold Override

*For any* data under legal hold, the system SHALL NOT delete the data regardless of retention policy until the hold is released.

**Validates: Requirements 7.4**

### Property 18: Audit Query Filtering

*For any* audit log query with filters, the results SHALL include only records matching all specified filters (user, action type, resource, time range, outcome).

**Validates: Requirements 8.1**

### Property 19: Audit Log Integrity

*For any* audit log integrity verification, the system SHALL confirm no tampering has occurred by validating the hash chain from start to end.

**Validates: Requirements 8.4**

### Property 20: Permission Serialization Round-Trip

*For any* permission configuration, serializing then deserializing SHALL produce a configuration that: (1) passes validation, and (2) behaves identically to the original when evaluating permissions.

**Validates: Requirements 10.3**


## Error Handling

### Error Categories

```python
"""
错误处理设计 / Error Handling Design
"""
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any

class CollaborationErrorCategory(Enum):
    """错误类别 / Error Category"""
    PERMISSION = "permission"          # 权限错误
    WORKSPACE = "workspace"            # 工作空间错误
    APPROVAL = "approval"              # 审批错误
    AUDIT = "audit"                    # 审计错误
    RETENTION = "retention"            # 保留错误
    VALIDATION = "validation"          # 验证错误
    SYSTEM = "system"                  # 系统错误


class CollaborationErrorCode(Enum):
    """错误代码 / Error Code"""
    # 权限错误 / Permission errors (1xxx)
    PERMISSION_DENIED = 1001
    POLICY_CONFLICT = 1002
    INVALID_POLICY = 1003
    
    # 工作空间错误 / Workspace errors (2xxx)
    WORKSPACE_NOT_FOUND = 2001
    QUOTA_EXCEEDED = 2002
    MEMBER_NOT_FOUND = 2003
    INVALID_ROLE = 2004
    
    # 审批错误 / Approval errors (3xxx)
    WORKFLOW_NOT_FOUND = 3001
    REQUEST_EXPIRED = 3002
    ALREADY_APPROVED = 3003
    NOT_APPROVER = 3004
    
    # 审计错误 / Audit errors (4xxx)
    INTEGRITY_VIOLATION = 4001
    EXPORT_FAILED = 4002
    
    # 保留错误 / Retention errors (5xxx)
    LEGAL_HOLD_ACTIVE = 5001
    ARCHIVE_FAILED = 5002
    
    # 系统错误 / System errors (9xxx)
    INTERNAL_ERROR = 9001


@dataclass
class CollaborationError(Exception):
    """
    协作错误基类 / Collaboration Error Base Class
    """
    code: CollaborationErrorCode
    message: str
    category: CollaborationErrorCategory
    details: Optional[Dict[str, Any]] = None
```


## Testing Strategy

### Property-Based Testing Framework

**选用框架**: `hypothesis` (Python)

```python
"""
属性测试示例 / Property-Based Test Example
"""
from hypothesis import given, strategies as st

# **Feature: team-collaboration-compliance, Property 7: Permission Policy Evaluation**
# **Validates: Requirements 3.2, 3.3**
@given(
    user_role=st.sampled_from(["owner", "admin", "member", "viewer"]),
    resource_type=st.sampled_from(["strategy", "model", "workspace"]),
    action=st.sampled_from(["read", "update", "delete", "execute"])
)
def test_permission_policy_evaluation(user_role, resource_type, action):
    """
    测试权限策略评估
    Test permission policy evaluation
    """
    # 创建测试策略 / Create test policies
    allow_policy = PermissionPolicy(
        resource_type=resource_type,
        actions=[PermissionAction(action)],
        effect="allow",
        principals=[user_role]
    )
    
    deny_policy = PermissionPolicy(
        resource_type=resource_type,
        actions=[PermissionAction(action)],
        effect="deny",
        principals=[user_role]
    )
    
    # 验证deny优先于allow / Verify deny takes precedence over allow
    service = PermissionService([allow_policy, deny_policy])
    result = service.evaluate(user_role, resource_type, "test_id", PermissionAction(action))
    
    assert result == False  # Deny should win


# **Feature: team-collaboration-compliance, Property 20: Permission Serialization Round-Trip**
# **Validates: Requirements 10.3**
@given(
    policy_name=st.text(min_size=1, max_size=50),
    resource_type=st.sampled_from(["strategy", "model", "workspace", "*"]),
    effect=st.sampled_from(["allow", "deny"])
)
def test_permission_serialization_round_trip(policy_name, resource_type, effect):
    """
    测试权限配置序列化往返
    Test permission configuration serialization round-trip
    """
    original = PermissionPolicy(
        name=policy_name,
        resource_type=resource_type,
        effect=effect,
        actions=[PermissionAction.READ, PermissionAction.UPDATE]
    )
    
    # 序列化然后反序列化 / Serialize then deserialize
    serialized = original.serialize()
    restored = PermissionPolicy.deserialize(serialized)
    
    # 验证一致性 / Verify consistency
    assert restored.name == original.name
    assert restored.resource_type == original.resource_type
    assert restored.effect == original.effect
    assert restored.actions == original.actions
```
