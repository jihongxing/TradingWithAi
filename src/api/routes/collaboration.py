"""
团队协作API路由 / Team Collaboration API Routes

实现团队、工作空间、权限、策略分享、审批等端点。
Implements team, workspace, permission, strategy share, and approval endpoints.
"""
from datetime import datetime
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from src.api.schemas.common import ApiResponse, PaginatedResponse
from src.services.collaboration_service.models import (
    TeamRole,
    PermissionAction,
    ApprovalStatus,
)
from src.services.collaboration_service.service import (
    WorkspaceService,
    PermissionService,
    StrategyShareService,
    ApprovalService,
)
from src.services.collaboration_service.exceptions import (
    WorkspaceNotFoundError,
    QuotaExceededError,
    PermissionDeniedError,
    WorkflowNotFoundError,
    ApprovalRequestNotFoundError,
    ShareNotFoundError,
)


# =============================================================================
# Pydantic Schemas / 请求响应模型
# =============================================================================

class TeamCreateRequest(BaseModel):
    """创建团队请求 / Create Team Request"""
    name: str = Field(..., description="团队名称 / Team name")
    description: str = Field("", description="团队描述 / Team description")
    owner_id: str = Field(..., description="所有者ID / Owner ID")


class WorkspaceCreateRequest(BaseModel):
    """创建工作空间请求 / Create Workspace Request"""
    name: str = Field(..., description="工作空间名称 / Workspace name")
    description: str = Field("", description="描述 / Description")


class WorkspaceResponse(BaseModel):
    """工作空间响应 / Workspace Response"""
    workspace_id: str
    team_id: str
    name: str
    description: str
    is_active: bool
    created_at: datetime


class MemberAddRequest(BaseModel):
    """添加成员请求 / Add Member Request"""
    user_id: str = Field(..., description="用户ID / User ID")
    role: str = Field("member", description="角色 / Role")


class QuotaResponse(BaseModel):
    """配额响应 / Quota Response"""
    storage_used_gb: float
    storage_quota_gb: float
    compute_used_hours: float
    compute_quota_hours: float


class PermissionPolicyCreateRequest(BaseModel):
    """创建权限策略请求 / Create Permission Policy Request"""
    name: str = Field(..., description="策略名称 / Policy name")
    description: str = Field("", description="描述 / Description")
    resource_type: str = Field(..., description="资源类型 / Resource type")
    resource_id: Optional[str] = Field(None, description="资源ID / Resource ID")
    actions: List[str] = Field(..., description="操作列表 / Action list")
    effect: str = Field("allow", description="效果 / Effect")
    principals: List[str] = Field(..., description="主体列表 / Principal list")


class PermissionEvaluateRequest(BaseModel):
    """权限评估请求 / Permission Evaluate Request"""
    user_id: str = Field(..., description="用户ID / User ID")
    resource_type: str = Field(..., description="资源类型 / Resource type")
    resource_id: str = Field(..., description="资源ID / Resource ID")
    action: str = Field(..., description="操作 / Action")


class PermissionEvaluateResponse(BaseModel):
    """权限评估响应 / Permission Evaluate Response"""
    allowed: bool
    user_id: str
    resource_type: str
    resource_id: str
    action: str


class StrategyShareRequest(BaseModel):
    """策略分享请求 / Strategy Share Request"""
    strategy_id: str = Field(..., description="策略ID / Strategy ID")
    shared_with: List[str] = Field(..., description="分享对象 / Share recipients")
    allow_fork: bool = Field(True, description="允许Fork / Allow fork")


class StrategyShareResponse(BaseModel):
    """策略分享响应 / Strategy Share Response"""
    share_id: str
    strategy_id: str
    owner_id: str
    shared_with: List[str]
    allow_fork: bool
    version: int
    created_at: datetime


class ApprovalWorkflowCreateRequest(BaseModel):
    """创建审批工作流请求 / Create Approval Workflow Request"""
    name: str = Field(..., description="工作流名称 / Workflow name")
    description: str = Field("", description="描述 / Description")
    stages: List[dict] = Field(..., description="审批阶段 / Approval stages")
    timeout_hours: int = Field(24, description="超时小时数 / Timeout hours")
    timeout_action: str = Field("reject", description="超时操作 / Timeout action")


class ApprovalRequestSubmitRequest(BaseModel):
    """提交审批请求 / Submit Approval Request"""
    workflow_id: str = Field(..., description="工作流ID / Workflow ID")
    action_type: str = Field(..., description="操作类型 / Action type")
    action_data: dict = Field(..., description="操作数据 / Action data")


class ApprovalActionRequest(BaseModel):
    """审批操作请求 / Approval Action Request"""
    comments: str = Field("", description="备注 / Comments")


class ApprovalRejectRequest(BaseModel):
    """拒绝请求 / Reject Request"""
    reason: str = Field(..., description="拒绝原因 / Rejection reason")


# =============================================================================
# Routers / 路由器
# =============================================================================

teams_router = APIRouter(prefix="/api/v1/teams", tags=["团队管理 / Team Management"])
workspaces_router = APIRouter(prefix="/api/v1/workspaces", tags=["工作空间 / Workspaces"])
permissions_router = APIRouter(prefix="/api/v1/permissions", tags=["权限管理 / Permissions"])
shares_router = APIRouter(prefix="/api/v1/strategies", tags=["策略分享 / Strategy Sharing"])
approvals_router = APIRouter(prefix="/api/v1/approvals", tags=["审批工作流 / Approvals"])


# =============================================================================
# Service Dependencies / 服务依赖
# =============================================================================

_workspace_service: Optional[WorkspaceService] = None
_permission_service: Optional[PermissionService] = None
_share_service: Optional[StrategyShareService] = None
_approval_service: Optional[ApprovalService] = None


def get_workspace_service() -> WorkspaceService:
    """获取工作空间服务 / Get workspace service"""
    global _workspace_service
    if _workspace_service is None:
        _workspace_service = WorkspaceService()
    return _workspace_service


def get_permission_service() -> PermissionService:
    """获取权限服务 / Get permission service"""
    global _permission_service
    if _permission_service is None:
        _permission_service = PermissionService()
    return _permission_service


def get_share_service() -> StrategyShareService:
    """获取分享服务 / Get share service"""
    global _share_service
    if _share_service is None:
        _share_service = StrategyShareService()
    return _share_service


def get_approval_service() -> ApprovalService:
    """获取审批服务 / Get approval service"""
    global _approval_service
    if _approval_service is None:
        _approval_service = ApprovalService()
    return _approval_service


# =============================================================================
# Team & Workspace Routes / 团队和工作空间路由
# =============================================================================

@teams_router.post(
    "/{team_id}/workspaces",
    response_model=ApiResponse[WorkspaceResponse],
    status_code=201,
    summary="创建工作空间 / Create Workspace",
)
async def create_workspace(
    team_id: str,
    request: WorkspaceCreateRequest,
    service: WorkspaceService = Depends(get_workspace_service),
):
    """
    创建工作空间 / Create Workspace
    
    在指定团队下创建新的工作空间。
    Creates a new workspace under the specified team.
    """
    try:
        workspace_id = await service.create_workspace(
            team_id=team_id,
            name=request.name,
            config={"description": request.description},
        )
        
        return ApiResponse.success_response(
            data=WorkspaceResponse(
                workspace_id=workspace_id,
                team_id=team_id,
                name=request.name,
                description=request.description,
                is_active=True,
                created_at=datetime.utcnow(),
            ),
            message="工作空间创建成功 / Workspace created successfully",
            code=201,
        )
    except WorkspaceNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@workspaces_router.post(
    "/{workspace_id}/members",
    response_model=ApiResponse[None],
    status_code=201,
    summary="添加成员 / Add Member",
)
async def add_member(
    workspace_id: str,
    request: MemberAddRequest,
    service: WorkspaceService = Depends(get_workspace_service),
):
    """
    添加成员 / Add Member
    
    向工作空间添加新成员。
    Adds a new member to the workspace.
    """
    try:
        role = TeamRole(request.role)
        await service.add_member(workspace_id, request.user_id, role)
        
        return ApiResponse.success_response(
            data=None,
            message="成员添加成功 / Member added successfully",
            code=201,
        )
    except WorkspaceNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid role")


@workspaces_router.get(
    "/{workspace_id}/quota",
    response_model=ApiResponse[QuotaResponse],
    summary="获取配额使用情况 / Get Quota Usage",
)
async def get_quota_usage(
    workspace_id: str,
    service: WorkspaceService = Depends(get_workspace_service),
):
    """
    获取配额使用情况 / Get Quota Usage
    """
    try:
        usage = await service.get_quota_usage(workspace_id)
        
        return ApiResponse.success_response(
            data=QuotaResponse(**usage),
            message="获取成功 / Retrieved successfully",
        )
    except WorkspaceNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))



# =============================================================================
# Permission Routes / 权限路由
# =============================================================================

@permissions_router.post(
    "/policies",
    response_model=ApiResponse[dict],
    status_code=201,
    summary="创建权限策略 / Create Permission Policy",
)
async def create_policy(
    request: PermissionPolicyCreateRequest,
    service: PermissionService = Depends(get_permission_service),
):
    """
    创建权限策略 / Create Permission Policy
    """
    from src.services.collaboration_service.models import PermissionPolicy, PermissionAction
    
    policy = PermissionPolicy(
        name=request.name,
        description=request.description,
        resource_type=request.resource_type,
        resource_id=request.resource_id,
        actions=[PermissionAction(a) for a in request.actions],
        effect=request.effect,
        principals=request.principals,
    )
    
    policy_id = await service.create_policy(policy)
    
    return ApiResponse.success_response(
        data={"policy_id": policy_id},
        message="策略创建成功 / Policy created successfully",
        code=201,
    )


@permissions_router.post(
    "/evaluate",
    response_model=ApiResponse[PermissionEvaluateResponse],
    summary="评估权限 / Evaluate Permission",
)
async def evaluate_permission(
    request: PermissionEvaluateRequest,
    service: PermissionService = Depends(get_permission_service),
):
    """
    评估权限 / Evaluate Permission
    
    评估用户对资源的操作权限。
    Evaluates user's permission for an action on a resource.
    """
    action = PermissionAction(request.action)
    allowed = await service.evaluate(
        user_id=request.user_id,
        resource_type=request.resource_type,
        resource_id=request.resource_id,
        action=action,
    )
    
    return ApiResponse.success_response(
        data=PermissionEvaluateResponse(
            allowed=allowed,
            user_id=request.user_id,
            resource_type=request.resource_type,
            resource_id=request.resource_id,
            action=request.action,
        ),
        message="评估完成 / Evaluation complete",
    )


@permissions_router.get(
    "/effective/{user_id}",
    response_model=ApiResponse[List[dict]],
    summary="获取有效权限 / Get Effective Permissions",
)
async def get_effective_permissions(
    user_id: str,
    resource_type: Optional[str] = Query(None, description="资源类型 / Resource type"),
    service: PermissionService = Depends(get_permission_service),
):
    """
    获取有效权限 / Get Effective Permissions
    
    获取用户的所有有效权限。
    Gets all effective permissions for a user.
    """
    permissions = await service.get_effective_permissions(user_id, resource_type)
    
    return ApiResponse.success_response(
        data=permissions,
        message="获取成功 / Retrieved successfully",
    )


# =============================================================================
# Strategy Share Routes / 策略分享路由
# =============================================================================

@shares_router.post(
    "/{strategy_id}/share",
    response_model=ApiResponse[StrategyShareResponse],
    status_code=201,
    summary="分享策略 / Share Strategy",
)
async def share_strategy(
    strategy_id: str,
    request: StrategyShareRequest,
    owner_id: str = Query(..., description="所有者ID / Owner ID"),
    service: StrategyShareService = Depends(get_share_service),
):
    """
    分享策略 / Share Strategy
    
    创建策略的只读分享。
    Creates a read-only share of the strategy.
    """
    share_id = await service.share(
        strategy_id=strategy_id,
        owner_id=owner_id,
        shared_with=request.shared_with,
        allow_fork=request.allow_fork,
    )
    
    return ApiResponse.success_response(
        data=StrategyShareResponse(
            share_id=share_id,
            strategy_id=strategy_id,
            owner_id=owner_id,
            shared_with=request.shared_with,
            allow_fork=request.allow_fork,
            version=1,
            created_at=datetime.utcnow(),
        ),
        message="策略分享成功 / Strategy shared successfully",
        code=201,
    )


@shares_router.post(
    "/shares/{share_id}/fork",
    response_model=ApiResponse[dict],
    status_code=201,
    summary="Fork策略 / Fork Strategy",
)
async def fork_strategy(
    share_id: str,
    user_id: str = Query(..., description="用户ID / User ID"),
    service: StrategyShareService = Depends(get_share_service),
):
    """
    Fork策略 / Fork Strategy
    
    创建策略的独立副本。
    Creates an independent copy of the strategy.
    """
    try:
        forked_strategy_id = await service.fork(share_id, user_id)
        
        return ApiResponse.success_response(
            data={"forked_strategy_id": forked_strategy_id},
            message="Fork成功 / Fork successful",
            code=201,
        )
    except ShareNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except PermissionDeniedError as e:
        raise HTTPException(status_code=403, detail=str(e))


@shares_router.delete(
    "/shares/{share_id}",
    response_model=ApiResponse[None],
    summary="撤销分享 / Revoke Share",
)
async def revoke_share(
    share_id: str,
    user_id: str = Query(..., description="要撤销的用户ID / User ID to revoke"),
    service: StrategyShareService = Depends(get_share_service),
):
    """
    撤销分享 / Revoke Share
    
    撤销用户的分享访问权限。
    Revokes share access for a user.
    """
    try:
        await service.revoke(share_id, user_id)
        
        return ApiResponse.success_response(
            data=None,
            message="撤销成功 / Revoked successfully",
        )
    except ShareNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


# =============================================================================
# Approval Routes / 审批路由
# =============================================================================

@approvals_router.post(
    "/workflows",
    response_model=ApiResponse[dict],
    status_code=201,
    summary="创建审批工作流 / Create Approval Workflow",
)
async def create_workflow(
    request: ApprovalWorkflowCreateRequest,
    service: ApprovalService = Depends(get_approval_service),
):
    """
    创建审批工作流 / Create Approval Workflow
    """
    from src.services.collaboration_service.models import ApprovalWorkflow
    
    workflow = ApprovalWorkflow(
        name=request.name,
        description=request.description,
        stages=request.stages,
        timeout_hours=request.timeout_hours,
        timeout_action=request.timeout_action,
    )
    
    workflow_id = await service.create_workflow(workflow)
    
    return ApiResponse.success_response(
        data={"workflow_id": workflow_id},
        message="工作流创建成功 / Workflow created successfully",
        code=201,
    )


@approvals_router.post(
    "/requests",
    response_model=ApiResponse[dict],
    status_code=201,
    summary="提交审批请求 / Submit Approval Request",
)
async def submit_request(
    request: ApprovalRequestSubmitRequest,
    requester_id: str = Query(..., description="请求者ID / Requester ID"),
    service: ApprovalService = Depends(get_approval_service),
):
    """
    提交审批请求 / Submit Approval Request
    """
    try:
        request_id = await service.submit_request(
            workflow_id=request.workflow_id,
            action_type=request.action_type,
            action_data=request.action_data,
            requester_id=requester_id,
        )
        
        return ApiResponse.success_response(
            data={"request_id": request_id},
            message="请求提交成功 / Request submitted successfully",
            code=201,
        )
    except WorkflowNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@approvals_router.post(
    "/requests/{request_id}/approve",
    response_model=ApiResponse[None],
    summary="批准请求 / Approve Request",
)
async def approve_request(
    request_id: str,
    request: ApprovalActionRequest,
    approver_id: str = Query(..., description="审批者ID / Approver ID"),
    service: ApprovalService = Depends(get_approval_service),
):
    """
    批准请求 / Approve Request
    """
    try:
        await service.approve(request_id, approver_id, request.comments)
        
        return ApiResponse.success_response(
            data=None,
            message="批准成功 / Approved successfully",
        )
    except ApprovalRequestNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except PermissionDeniedError as e:
        raise HTTPException(status_code=403, detail=str(e))


@approvals_router.post(
    "/requests/{request_id}/reject",
    response_model=ApiResponse[None],
    summary="拒绝请求 / Reject Request",
)
async def reject_request(
    request_id: str,
    request: ApprovalRejectRequest,
    approver_id: str = Query(..., description="审批者ID / Approver ID"),
    service: ApprovalService = Depends(get_approval_service),
):
    """
    拒绝请求 / Reject Request
    """
    try:
        await service.reject(request_id, approver_id, request.reason)
        
        return ApiResponse.success_response(
            data=None,
            message="拒绝成功 / Rejected successfully",
        )
    except ApprovalRequestNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
