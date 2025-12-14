"""
团队协作服务异常 / Team Collaboration Service Exceptions

定义协作服务相关的自定义异常类。
Defines custom exception classes for collaboration services.
"""
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any


class CollaborationErrorCategory(Enum):
    """
    错误类别 / Error Category
    """
    PERMISSION = "permission"      # 权限错误 / Permission errors
    WORKSPACE = "workspace"        # 工作空间错误 / Workspace errors
    APPROVAL = "approval"          # 审批错误 / Approval errors
    VALIDATION = "validation"      # 验证错误 / Validation errors
    SYSTEM = "system"              # 系统错误 / System errors


class CollaborationErrorCode(Enum):
    """
    错误代码 / Error Code
    """
    # 权限错误 / Permission errors (1xxx)
    PERMISSION_DENIED = 1001
    POLICY_CONFLICT = 1002
    INVALID_POLICY = 1003
    POLICY_NOT_FOUND = 1004
    
    # 工作空间错误 / Workspace errors (2xxx)
    WORKSPACE_NOT_FOUND = 2001
    QUOTA_EXCEEDED = 2002
    MEMBER_NOT_FOUND = 2003
    INVALID_ROLE = 2004
    TEAM_NOT_FOUND = 2005
    WORKSPACE_ALREADY_EXISTS = 2006
    
    # 审批错误 / Approval errors (3xxx)
    WORKFLOW_NOT_FOUND = 3001
    REQUEST_EXPIRED = 3002
    ALREADY_APPROVED = 3003
    NOT_APPROVER = 3004
    REQUEST_NOT_FOUND = 3005
    INVALID_WORKFLOW = 3006
    
    # 策略分享错误 / Strategy share errors (4xxx)
    SHARE_NOT_FOUND = 4001
    STRATEGY_NOT_FOUND = 4002
    FORK_NOT_ALLOWED = 4003
    ALREADY_SHARED = 4004
    
    # 系统错误 / System errors (9xxx)
    INTERNAL_ERROR = 9001
    DATABASE_ERROR = 9002


@dataclass
class CollaborationError(Exception):
    """
    协作错误基类 / Collaboration Error Base Class
    
    所有协作服务异常的基类。
    Base class for all collaboration service exceptions.
    """
    code: CollaborationErrorCode
    message: str
    category: CollaborationErrorCategory
    details: Optional[Dict[str, Any]] = None
    
    def __str__(self) -> str:
        return f"[{self.code.name}] {self.message}"
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        """
        return {
            "code": self.code.value,
            "code_name": self.code.name,
            "message": self.message,
            "category": self.category.value,
            "details": self.details,
        }


class PermissionDeniedError(CollaborationError):
    """
    权限拒绝错误 / Permission Denied Error
    """
    def __init__(
        self, 
        message: str = "Permission denied", 
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code=CollaborationErrorCode.PERMISSION_DENIED,
            message=message,
            category=CollaborationErrorCategory.PERMISSION,
            details=details,
        )


class WorkspaceNotFoundError(CollaborationError):
    """
    工作空间未找到错误 / Workspace Not Found Error
    """
    def __init__(
        self, 
        workspace_id: str, 
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code=CollaborationErrorCode.WORKSPACE_NOT_FOUND,
            message=f"Workspace not found: {workspace_id}",
            category=CollaborationErrorCategory.WORKSPACE,
            details=details or {"workspace_id": workspace_id},
        )


class QuotaExceededError(CollaborationError):
    """
    配额超限错误 / Quota Exceeded Error
    """
    def __init__(
        self, 
        resource_type: str, 
        current: float, 
        limit: float,
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code=CollaborationErrorCode.QUOTA_EXCEEDED,
            message=f"Quota exceeded for {resource_type}: {current}/{limit}",
            category=CollaborationErrorCategory.WORKSPACE,
            details=details or {
                "resource_type": resource_type,
                "current": current,
                "limit": limit,
            },
        )


class ApprovalRequestNotFoundError(CollaborationError):
    """
    审批请求未找到错误 / Approval Request Not Found Error
    """
    def __init__(
        self, 
        request_id: str, 
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code=CollaborationErrorCode.REQUEST_NOT_FOUND,
            message=f"Approval request not found: {request_id}",
            category=CollaborationErrorCategory.APPROVAL,
            details=details or {"request_id": request_id},
        )


class WorkflowNotFoundError(CollaborationError):
    """
    工作流未找到错误 / Workflow Not Found Error
    """
    def __init__(
        self, 
        workflow_id: str, 
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code=CollaborationErrorCode.WORKFLOW_NOT_FOUND,
            message=f"Workflow not found: {workflow_id}",
            category=CollaborationErrorCategory.APPROVAL,
            details=details or {"workflow_id": workflow_id},
        )


class ShareNotFoundError(CollaborationError):
    """
    分享未找到错误 / Share Not Found Error
    """
    def __init__(
        self, 
        share_id: str, 
        details: Optional[Dict[str, Any]] = None
    ):
        super().__init__(
            code=CollaborationErrorCode.SHARE_NOT_FOUND,
            message=f"Share not found: {share_id}",
            category=CollaborationErrorCategory.VALIDATION,
            details=details or {"share_id": share_id},
        )
