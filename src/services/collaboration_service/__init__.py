"""
团队协作服务模块 / Team Collaboration Service Module

提供工作空间管理、策略分享、权限管理、审批工作流等功能。
Provides workspace management, strategy sharing, permission management, and approval workflow features.
"""
from src.services.collaboration_service.models import (
    TeamRole,
    PermissionAction,
    ApprovalStatus,
    Team,
    Workspace,
    TeamMember,
    PermissionPolicy,
    StrategyShare,
    ApprovalWorkflow,
    ApprovalRequest,
)
from src.services.collaboration_service.interfaces import (
    WorkspaceServiceInterface,
    PermissionServiceInterface,
    StrategyShareServiceInterface,
    ApprovalServiceInterface,
)
from src.services.collaboration_service.service import (
    WorkspaceService,
    PermissionService,
    StrategyShareService,
    ApprovalService,
    TeamDashboardService,
)

__all__ = [
    # Enums
    "TeamRole",
    "PermissionAction",
    "ApprovalStatus",
    # Models
    "Team",
    "Workspace",
    "TeamMember",
    "PermissionPolicy",
    "StrategyShare",
    "ApprovalWorkflow",
    "ApprovalRequest",
    # Interfaces
    "WorkspaceServiceInterface",
    "PermissionServiceInterface",
    "StrategyShareServiceInterface",
    "ApprovalServiceInterface",
    # Services
    "WorkspaceService",
    "PermissionService",
    "StrategyShareService",
    "ApprovalService",
    "TeamDashboardService",
]
