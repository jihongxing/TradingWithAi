"""
团队协作数据模型 / Team Collaboration Data Models

定义团队、工作空间、成员、权限策略、策略分享、审批工作流等数据结构。
Defines data structures for teams, workspaces, members, permission policies, strategy shares, and approval workflows.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional
from enum import Enum
import uuid


# =============================================================================
# 枚举定义 / Enum Definitions
# =============================================================================

class TeamRole(Enum):
    """
    团队角色 / Team Role
    
    定义团队成员的角色级别。
    Defines role levels for team members.
    """
    OWNER = "owner"      # 所有者 / Owner - full control
    ADMIN = "admin"      # 管理员 / Admin - manage members and settings
    MEMBER = "member"    # 成员 / Member - create and edit own resources
    VIEWER = "viewer"    # 观察者 / Viewer - read-only access


class PermissionAction(Enum):
    """
    权限操作 / Permission Action
    
    定义可执行的操作类型。
    Defines types of actions that can be performed.
    """
    CREATE = "create"    # 创建 / Create new resources
    READ = "read"        # 读取 / Read resources
    UPDATE = "update"    # 更新 / Update resources
    DELETE = "delete"    # 删除 / Delete resources
    EXECUTE = "execute"  # 执行 / Execute strategies/models
    SHARE = "share"      # 分享 / Share resources
    APPROVE = "approve"  # 审批 / Approve requests


class ApprovalStatus(Enum):
    """
    审批状态 / Approval Status
    
    定义审批请求的状态。
    Defines status of approval requests.
    """
    PENDING = "pending"      # 待审批 / Waiting for approval
    APPROVED = "approved"    # 已批准 / Approved
    REJECTED = "rejected"    # 已拒绝 / Rejected
    ESCALATED = "escalated"  # 已升级 / Escalated to higher level
    EXPIRED = "expired"      # 已过期 / Expired due to timeout


# =============================================================================
# 数据模型 / Data Models
# =============================================================================

@dataclass
class Team:
    """
    团队 / Team
    
    团队是协作的基本单元，包含多个成员和工作空间。
    Team is the basic unit of collaboration, containing multiple members and workspaces.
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
    updated_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""
    deleted_at: Optional[datetime] = None


@dataclass
class Workspace:
    """
    工作空间 / Workspace
    
    工作空间提供资源隔离，每个团队可以有多个工作空间。
    Workspace provides resource isolation, each team can have multiple workspaces.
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
    updated_at: datetime = field(default_factory=datetime.utcnow)
    deleted_at: Optional[datetime] = None


@dataclass
class TeamMember:
    """
    团队成员 / Team Member
    
    表示用户在团队中的成员身份和角色。
    Represents a user's membership and role in a team.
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
    updated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class PermissionPolicy:
    """
    权限策略 / Permission Policy
    
    定义对资源的访问控制规则。
    Defines access control rules for resources.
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
    updated_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""
    deleted_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        """
        return {
            "policy_id": self.policy_id,
            "name": self.name,
            "description": self.description,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "actions": [a.value for a in self.actions],
            "effect": self.effect,
            "conditions": self.conditions,
            "principals": self.principals,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "created_by": self.created_by,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PermissionPolicy":
        """
        从字典创建 / Create from dictionary
        """
        actions = [PermissionAction(a) for a in data.get("actions", [])]
        created_at = data.get("created_at")
        if isinstance(created_at, str):
            created_at = datetime.fromisoformat(created_at)
        return cls(
            policy_id=data.get("policy_id", str(uuid.uuid4())),
            name=data.get("name", ""),
            description=data.get("description", ""),
            resource_type=data.get("resource_type", ""),
            resource_id=data.get("resource_id"),
            actions=actions,
            effect=data.get("effect", "allow"),
            conditions=data.get("conditions", {}),
            principals=data.get("principals", []),
            created_at=created_at or datetime.utcnow(),
            created_by=data.get("created_by", ""),
        )


@dataclass
class StrategyShare:
    """
    策略分享 / Strategy Share
    
    表示策略的分享配置。
    Represents sharing configuration for a strategy.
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
    updated_at: datetime = field(default_factory=datetime.utcnow)
    deleted_at: Optional[datetime] = None


@dataclass
class ApprovalWorkflow:
    """
    审批工作流 / Approval Workflow
    
    定义审批流程的配置。
    Defines configuration for approval workflows.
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
    updated_at: datetime = field(default_factory=datetime.utcnow)
    created_by: str = ""
    deleted_at: Optional[datetime] = None


@dataclass
class ApprovalRequest:
    """
    审批请求 / Approval Request
    
    表示一个待审批的请求。
    Represents a pending approval request.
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
