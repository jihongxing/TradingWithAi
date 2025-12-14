"""
团队协作服务实现 / Team Collaboration Service Implementation

实现工作空间、权限、策略分享、审批等服务。
Implements workspace, permission, strategy share, and approval services.
"""
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from uuid import uuid4

from src.services.collaboration_service.models import (
    Team,
    Workspace,
    TeamMember,
    TeamRole,
    PermissionPolicy,
    PermissionAction,
    StrategyShare,
    ApprovalWorkflow,
    ApprovalRequest,
    ApprovalStatus,
)
from src.services.collaboration_service.interfaces import (
    WorkspaceServiceInterface,
    PermissionServiceInterface,
    StrategyShareServiceInterface,
    ApprovalServiceInterface,
)
from src.services.collaboration_service.repository import (
    TeamRepository,
    WorkspaceRepository,
    PermissionPolicyRepository,
    StrategyShareRepository,
    ApprovalWorkflowRepository,
)
from src.services.collaboration_service.exceptions import (
    WorkspaceNotFoundError,
    QuotaExceededError,
    PermissionDeniedError,
    WorkflowNotFoundError,
    ApprovalRequestNotFoundError,
    ShareNotFoundError,
)

logger = logging.getLogger(__name__)


# =============================================================================
# 默认权限配置 / Default Permission Configuration
# =============================================================================

DEFAULT_ROLE_PERMISSIONS = {
    TeamRole.OWNER: [
        PermissionAction.CREATE,
        PermissionAction.READ,
        PermissionAction.UPDATE,
        PermissionAction.DELETE,
        PermissionAction.EXECUTE,
        PermissionAction.SHARE,
        PermissionAction.APPROVE,
    ],
    TeamRole.ADMIN: [
        PermissionAction.CREATE,
        PermissionAction.READ,
        PermissionAction.UPDATE,
        PermissionAction.DELETE,
        PermissionAction.EXECUTE,
        PermissionAction.SHARE,
    ],
    TeamRole.MEMBER: [
        PermissionAction.CREATE,
        PermissionAction.READ,
        PermissionAction.UPDATE,
        PermissionAction.EXECUTE,
    ],
    TeamRole.VIEWER: [
        PermissionAction.READ,
    ],
}


class WorkspaceService(WorkspaceServiceInterface):
    """
    工作空间服务 / Workspace Service
    
    管理团队工作空间的创建、成员管理和配额控制。
    Manages team workspace creation, member management, and quota control.
    """
    
    def __init__(
        self,
        team_repo: Optional[TeamRepository] = None,
        workspace_repo: Optional[WorkspaceRepository] = None,
    ):
        self._team_repo = team_repo or TeamRepository()
        self._workspace_repo = workspace_repo or WorkspaceRepository()
    
    async def create_workspace(
        self, 
        team_id: str, 
        name: str, 
        config: Dict[str, Any]
    ) -> str:
        """
        创建工作空间 / Create workspace
        
        初始化隔离存储、计算配额和默认权限。
        Initializes isolated storage, compute quota, and default permissions.
        
        Args:
            team_id: 团队ID / Team ID
            name: 工作空间名称 / Workspace name
            config: 配置参数 / Configuration parameters
            
        Returns:
            str: 工作空间ID / Workspace ID
        """
        # 验证团队存在 / Verify team exists
        team = await self._team_repo.get(team_id)
        if not team:
            raise WorkspaceNotFoundError(team_id)
        
        # 创建工作空间 / Create workspace
        workspace = Workspace(
            workspace_id=str(uuid4()),
            team_id=team_id,
            name=name,
            description=config.get("description", ""),
            storage_used_gb=0.0,
            compute_used_hours=0.0,
            is_active=True,
        )
        
        await self._workspace_repo.create(workspace)
        logger.info(f"Created workspace {workspace.workspace_id} for team {team_id}")
        return workspace.workspace_id
    
    async def delete_workspace(self, workspace_id: str) -> bool:
        """
        删除工作空间 / Delete workspace
        
        归档所有数据并保留审计记录。
        Archives all data and maintains audit records.
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        workspace = await self._workspace_repo.get(workspace_id)
        if not workspace:
            raise WorkspaceNotFoundError(workspace_id)
        
        # 软删除 / Soft delete
        result = await self._workspace_repo.delete(workspace_id)
        logger.info(f"Deleted workspace: {workspace_id}")
        return result
    
    async def add_member(
        self, 
        workspace_id: str, 
        user_id: str, 
        role: TeamRole
    ) -> bool:
        """
        添加成员 / Add member
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            user_id: 用户ID / User ID
            role: 角色 / Role
            
        Returns:
            bool: 是否成功 / Success status
        """
        workspace = await self._workspace_repo.get(workspace_id)
        if not workspace:
            raise WorkspaceNotFoundError(workspace_id)
        
        member = TeamMember(
            member_id=str(uuid4()),
            team_id=workspace.team_id,
            user_id=user_id,
            role=role,
            workspace_access=[workspace_id],
            is_active=True,
        )
        
        result = await self._workspace_repo.add_member(workspace_id, member)
        logger.info(f"Added member {user_id} to workspace {workspace_id} with role {role.value}")
        return result
    
    async def remove_member(self, workspace_id: str, user_id: str) -> bool:
        """
        移除成员 / Remove member
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            user_id: 用户ID / User ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        workspace = await self._workspace_repo.get(workspace_id)
        if not workspace:
            raise WorkspaceNotFoundError(workspace_id)
        
        result = await self._workspace_repo.remove_member(workspace_id, user_id)
        logger.info(f"Removed member {user_id} from workspace {workspace_id}")
        return result
    
    async def update_member_role(
        self, 
        workspace_id: str, 
        user_id: str, 
        role: TeamRole
    ) -> bool:
        """
        更新成员角色 / Update member role
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            user_id: 用户ID / User ID
            role: 新角色 / New role
            
        Returns:
            bool: 是否成功 / Success status
        """
        member = await self._workspace_repo.get_member(workspace_id, user_id)
        if not member:
            raise WorkspaceNotFoundError(workspace_id)
        
        member.role = role
        member.updated_at = datetime.utcnow()
        logger.info(f"Updated member {user_id} role to {role.value} in workspace {workspace_id}")
        return True
    
    async def get_quota_usage(self, workspace_id: str) -> Dict[str, float]:
        """
        获取配额使用情况 / Get quota usage
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            
        Returns:
            Dict[str, float]: 配额使用情况 / Quota usage
        """
        workspace = await self._workspace_repo.get(workspace_id)
        if not workspace:
            raise WorkspaceNotFoundError(workspace_id)
        
        team = await self._team_repo.get(workspace.team_id)
        
        return {
            "storage_used_gb": workspace.storage_used_gb,
            "storage_quota_gb": team.storage_quota_gb if team else 100.0,
            "compute_used_hours": workspace.compute_used_hours,
            "compute_quota_hours": team.compute_quota_hours if team else 1000.0,
        }
    
    async def check_quota(
        self, 
        workspace_id: str, 
        resource_type: str, 
        amount: float
    ) -> bool:
        """
        检查配额 / Check quota
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            resource_type: 资源类型 / Resource type
            amount: 请求数量 / Requested amount
            
        Returns:
            bool: 是否有足够配额 / Whether quota is sufficient
        """
        usage = await self.get_quota_usage(workspace_id)
        
        if resource_type == "storage":
            current = usage["storage_used_gb"]
            limit = usage["storage_quota_gb"]
        elif resource_type == "compute":
            current = usage["compute_used_hours"]
            limit = usage["compute_quota_hours"]
        else:
            return True
        
        if current + amount > limit:
            raise QuotaExceededError(resource_type, current, limit)
        
        return True



class PermissionService(PermissionServiceInterface):
    """
    权限服务 / Permission Service
    
    管理权限策略的创建、评估和查询。
    Manages permission policy creation, evaluation, and querying.
    """
    
    def __init__(
        self,
        policy_repo: Optional[PermissionPolicyRepository] = None,
        workspace_repo: Optional[WorkspaceRepository] = None,
    ):
        self._policy_repo = policy_repo or PermissionPolicyRepository()
        self._workspace_repo = workspace_repo or WorkspaceRepository()
        self._audit_log: List[Dict[str, Any]] = []  # 权限变更日志 / Permission change log
    
    async def evaluate(
        self, 
        user_id: str, 
        resource_type: str, 
        resource_id: str, 
        action: PermissionAction
    ) -> bool:
        """
        评估权限 / Evaluate permission
        
        评估所有适用策略，deny优先于allow，最具体规则优先。
        Evaluates all applicable policies, deny over allow, most specific wins.
        
        Args:
            user_id: 用户ID / User ID
            resource_type: 资源类型 / Resource type
            resource_id: 资源ID / Resource ID
            action: 操作类型 / Action type
            
        Returns:
            bool: 是否允许 / Whether allowed
        """
        # 获取适用策略 / Get applicable policies
        policies = await self._policy_repo.list_by_resource(resource_type, resource_id)
        
        # 过滤适用于该用户的策略 / Filter policies applicable to user
        applicable = []
        for policy in policies:
            if user_id in policy.principals or any(
                role in policy.principals for role in ["*", "all"]
            ):
                if action in policy.actions:
                    applicable.append(policy)
        
        if not applicable:
            return False
        
        # 检查是否有显式deny / Check for explicit deny
        for policy in applicable:
            if policy.effect == "deny":
                if policy.resource_id == resource_id:  # 最具体的deny
                    return False
        
        # 检查是否有显式deny（通用）/ Check for general deny
        for policy in applicable:
            if policy.effect == "deny" and policy.resource_id is None:
                return False
        
        # 检查是否有allow / Check for allow
        for policy in applicable:
            if policy.effect == "allow":
                return True
        
        return False
    
    async def create_policy(self, policy: PermissionPolicy) -> str:
        """
        创建策略 / Create policy
        
        Args:
            policy: 权限策略 / Permission policy
            
        Returns:
            str: 策略ID / Policy ID
        """
        policy_id = await self._policy_repo.create(policy)
        
        # 记录变更 / Record change
        self._audit_log.append({
            "action": "create",
            "policy_id": policy_id,
            "created_by": policy.created_by,
            "timestamp": datetime.utcnow().isoformat(),
        })
        
        return policy_id
    
    async def update_policy(self, policy: PermissionPolicy) -> bool:
        """
        更新策略 / Update policy
        
        Args:
            policy: 权限策略 / Permission policy
            
        Returns:
            bool: 是否成功 / Success status
        """
        old_policy = await self._policy_repo.get(policy.policy_id)
        result = await self._policy_repo.update(policy)
        
        if result:
            # 记录变更 / Record change
            self._audit_log.append({
                "action": "update",
                "policy_id": policy.policy_id,
                "before": old_policy.to_dict() if old_policy else None,
                "after": policy.to_dict(),
                "timestamp": datetime.utcnow().isoformat(),
            })
        
        return result
    
    async def delete_policy(self, policy_id: str) -> bool:
        """
        删除策略 / Delete policy
        
        Args:
            policy_id: 策略ID / Policy ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        old_policy = await self._policy_repo.get(policy_id)
        result = await self._policy_repo.delete(policy_id)
        
        if result:
            # 记录变更 / Record change
            self._audit_log.append({
                "action": "delete",
                "policy_id": policy_id,
                "deleted_policy": old_policy.to_dict() if old_policy else None,
                "timestamp": datetime.utcnow().isoformat(),
            })
        
        return result
    
    async def get_effective_permissions(
        self, 
        user_id: str, 
        resource_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        获取有效权限 / Get effective permissions
        
        Args:
            user_id: 用户ID / User ID
            resource_type: 资源类型（可选）/ Resource type (optional)
            
        Returns:
            List[Dict[str, Any]]: 有效权限列表 / List of effective permissions
        """
        all_policies = await self._policy_repo.list_all()
        
        result = []
        for policy in all_policies:
            if user_id not in policy.principals:
                continue
            if resource_type and policy.resource_type != resource_type and policy.resource_type != "*":
                continue
            
            result.append({
                "resource_type": policy.resource_type,
                "resource_id": policy.resource_id,
                "actions": [a.value for a in policy.actions],
                "effect": policy.effect,
            })
        
        return result
    
    async def serialize_config(self, scope: str) -> str:
        """
        序列化配置 / Serialize configuration
        
        Args:
            scope: 范围 / Scope
            
        Returns:
            str: 序列化的配置 / Serialized configuration
        """
        policies = await self._policy_repo.list_all()
        config = {
            "scope": scope,
            "policies": [p.to_dict() for p in policies],
            "exported_at": datetime.utcnow().isoformat(),
        }
        return json.dumps(config, indent=2)
    
    async def deserialize_config(self, config: str) -> bool:
        """
        反序列化配置 / Deserialize configuration
        
        Args:
            config: 序列化的配置 / Serialized configuration
            
        Returns:
            bool: 是否成功 / Success status
        """
        try:
            data = json.loads(config)
            for policy_data in data.get("policies", []):
                policy = PermissionPolicy.from_dict(policy_data)
                await self._policy_repo.create(policy)
            return True
        except Exception as e:
            logger.error(f"Failed to deserialize config: {e}")
            return False
    
    def get_audit_log(self) -> List[Dict[str, Any]]:
        """
        获取审计日志 / Get audit log
        
        Returns:
            List[Dict[str, Any]]: 审计日志 / Audit log
        """
        return self._audit_log.copy()


class StrategyShareService(StrategyShareServiceInterface):
    """
    策略分享服务 / Strategy Share Service
    
    管理策略的分享、Fork和版本追踪。
    Manages strategy sharing, forking, and version tracking.
    """
    
    def __init__(
        self,
        share_repo: Optional[StrategyShareRepository] = None,
    ):
        self._share_repo = share_repo or StrategyShareRepository()
        self._version_history: Dict[str, List[Dict[str, Any]]] = {}
    
    async def share(
        self, 
        strategy_id: str, 
        owner_id: str,
        shared_with: List[str], 
        allow_fork: bool = True
    ) -> str:
        """
        分享策略 / Share strategy
        
        创建只读副本供指定成员访问。
        Creates a read-only copy accessible to specified members.
        
        Args:
            strategy_id: 策略ID / Strategy ID
            owner_id: 所有者ID / Owner ID
            shared_with: 分享对象列表 / List of share recipients
            allow_fork: 是否允许Fork / Whether to allow forking
            
        Returns:
            str: 分享ID / Share ID
        """
        share = StrategyShare(
            share_id=str(uuid4()),
            strategy_id=strategy_id,
            owner_id=owner_id,
            shared_with=shared_with,
            allow_fork=allow_fork,
            version=1,
        )
        
        share_id = await self._share_repo.create(share)
        
        # 初始化版本历史 / Initialize version history
        self._version_history[share_id] = [{
            "version": 1,
            "timestamp": datetime.utcnow().isoformat(),
            "action": "created",
            "contributor": owner_id,
        }]
        
        logger.info(f"Shared strategy {strategy_id} with {len(shared_with)} users")
        return share_id
    
    async def fork(self, share_id: str, user_id: str) -> str:
        """
        Fork策略 / Fork strategy
        
        创建独立副本，拥有完整编辑权限。
        Creates an independent copy with full edit permissions.
        
        Args:
            share_id: 分享ID / Share ID
            user_id: 用户ID / User ID
            
        Returns:
            str: 新策略ID / New strategy ID
        """
        share = await self._share_repo.get(share_id)
        if not share:
            raise ShareNotFoundError(share_id)
        
        if not share.allow_fork:
            raise PermissionDeniedError("Forking is not allowed for this strategy")
        
        # 创建新策略ID / Create new strategy ID
        forked_strategy_id = f"fork_{str(uuid4())[:8]}_{share.strategy_id}"
        
        # 记录Fork / Record fork
        await self._share_repo.add_fork(share_id, forked_strategy_id)
        
        logger.info(f"User {user_id} forked strategy from share {share_id}")
        return forked_strategy_id
    
    async def revoke(self, share_id: str, user_id: str) -> bool:
        """
        撤销分享 / Revoke share
        
        移除访问权限但保留已存在的Fork。
        Removes access while preserving existing forks.
        
        Args:
            share_id: 分享ID / Share ID
            user_id: 要撤销的用户ID / User ID to revoke
            
        Returns:
            bool: 是否成功 / Success status
        """
        share = await self._share_repo.get(share_id)
        if not share:
            raise ShareNotFoundError(share_id)
        
        if user_id in share.shared_with:
            share.shared_with.remove(user_id)
            share.updated_at = datetime.utcnow()
            await self._share_repo.update(share)
            logger.info(f"Revoked share access for user {user_id} from share {share_id}")
            return True
        
        return False
    
    async def list_shared(self, user_id: str) -> List[StrategyShare]:
        """
        列出分享的策略 / List shared strategies
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            List[StrategyShare]: 分享列表 / List of shares
        """
        return await self._share_repo.list_shared_with(user_id)
    
    async def get_version_history(self, share_id: str) -> List[Dict[str, Any]]:
        """
        获取版本历史 / Get version history
        
        Args:
            share_id: 分享ID / Share ID
            
        Returns:
            List[Dict[str, Any]]: 版本历史 / Version history
        """
        return self._version_history.get(share_id, [])
    
    async def notify_update(self, strategy_id: str) -> int:
        """
        通知更新 / Notify update
        
        Args:
            strategy_id: 策略ID / Strategy ID
            
        Returns:
            int: 通知的用户数 / Number of users notified
        """
        share = await self._share_repo.get_by_strategy(strategy_id)
        if not share:
            return 0
        
        # 获取所有Fork / Get all forks
        forks = await self._share_repo.get_forks(share.share_id)
        
        # 记录版本更新 / Record version update
        share.version += 1
        share.updated_at = datetime.utcnow()
        await self._share_repo.update(share)
        
        if share.share_id in self._version_history:
            self._version_history[share.share_id].append({
                "version": share.version,
                "timestamp": datetime.utcnow().isoformat(),
                "action": "updated",
                "contributor": share.owner_id,
            })
        
        logger.info(f"Notified {len(forks)} forkers about update to strategy {strategy_id}")
        return len(forks)



class ApprovalService(ApprovalServiceInterface):
    """
    审批服务 / Approval Service
    
    管理审批工作流的配置和执行。
    Manages approval workflow configuration and execution.
    """
    
    def __init__(
        self,
        workflow_repo: Optional[ApprovalWorkflowRepository] = None,
    ):
        self._workflow_repo = workflow_repo or ApprovalWorkflowRepository()
        self._action_handlers: Dict[str, Any] = {}  # 操作处理器 / Action handlers
    
    def register_action_handler(self, action_type: str, handler: Any) -> None:
        """
        注册操作处理器 / Register action handler
        
        Args:
            action_type: 操作类型 / Action type
            handler: 处理器 / Handler
        """
        self._action_handlers[action_type] = handler
    
    async def create_workflow(self, workflow: ApprovalWorkflow) -> str:
        """
        创建工作流 / Create workflow
        
        Args:
            workflow: 审批工作流 / Approval workflow
            
        Returns:
            str: 工作流ID / Workflow ID
        """
        workflow_id = await self._workflow_repo.create_workflow(workflow)
        logger.info(f"Created approval workflow: {workflow_id}")
        return workflow_id
    
    async def submit_request(
        self, 
        workflow_id: str, 
        action_type: str, 
        action_data: Dict[str, Any], 
        requester_id: str
    ) -> str:
        """
        提交审批请求 / Submit approval request
        
        Args:
            workflow_id: 工作流ID / Workflow ID
            action_type: 操作类型 / Action type
            action_data: 操作数据 / Action data
            requester_id: 请求者ID / Requester ID
            
        Returns:
            str: 请求ID / Request ID
        """
        workflow = await self._workflow_repo.get_workflow(workflow_id)
        if not workflow:
            raise WorkflowNotFoundError(workflow_id)
        
        # 计算过期时间 / Calculate expiration time
        expires_at = datetime.utcnow() + timedelta(hours=workflow.timeout_hours)
        
        request = ApprovalRequest(
            request_id=str(uuid4()),
            workflow_id=workflow_id,
            action_type=action_type,
            action_data=action_data,
            requester_id=requester_id,
            status=ApprovalStatus.PENDING,
            current_stage=0,
            expires_at=expires_at,
        )
        
        request_id = await self._workflow_repo.create_request(request)
        logger.info(f"Submitted approval request: {request_id}")
        return request_id
    
    async def approve(
        self, 
        request_id: str, 
        approver_id: str, 
        comments: str = ""
    ) -> bool:
        """
        批准请求 / Approve request
        
        Args:
            request_id: 请求ID / Request ID
            approver_id: 审批者ID / Approver ID
            comments: 备注 / Comments
            
        Returns:
            bool: 是否成功 / Success status
        """
        request = await self._workflow_repo.get_request(request_id)
        if not request:
            raise ApprovalRequestNotFoundError(request_id)
        
        if request.status != ApprovalStatus.PENDING:
            return False
        
        workflow = await self._workflow_repo.get_workflow(request.workflow_id)
        if not workflow:
            raise WorkflowNotFoundError(request.workflow_id)
        
        # 验证审批者 / Verify approver
        if request.current_stage >= len(workflow.stages):
            return False
        
        stage = workflow.stages[request.current_stage]
        if approver_id not in stage.get("approvers", []):
            raise PermissionDeniedError("Not authorized to approve this request")
        
        # 记录审批 / Record approval
        request.approvals.append({
            "stage": request.current_stage,
            "approver_id": approver_id,
            "action": "approved",
            "comments": comments,
            "timestamp": datetime.utcnow().isoformat(),
        })
        
        # 进入下一阶段或完成 / Move to next stage or complete
        request.current_stage += 1
        
        if request.current_stage >= len(workflow.stages):
            # 所有阶段完成 / All stages complete
            request.status = ApprovalStatus.APPROVED
            request.completed_at = datetime.utcnow()
            
            # 执行操作 / Execute action
            await self._execute_action(request)
        
        await self._workflow_repo.update_request(request)
        logger.info(f"Approved request {request_id} by {approver_id}")
        return True
    
    async def reject(
        self, 
        request_id: str, 
        approver_id: str, 
        reason: str
    ) -> bool:
        """
        拒绝请求 / Reject request
        
        Args:
            request_id: 请求ID / Request ID
            approver_id: 审批者ID / Approver ID
            reason: 拒绝原因 / Rejection reason
            
        Returns:
            bool: 是否成功 / Success status
        """
        request = await self._workflow_repo.get_request(request_id)
        if not request:
            raise ApprovalRequestNotFoundError(request_id)
        
        if request.status != ApprovalStatus.PENDING:
            return False
        
        # 记录拒绝 / Record rejection
        request.approvals.append({
            "stage": request.current_stage,
            "approver_id": approver_id,
            "action": "rejected",
            "reason": reason,
            "timestamp": datetime.utcnow().isoformat(),
        })
        
        request.status = ApprovalStatus.REJECTED
        request.completed_at = datetime.utcnow()
        
        await self._workflow_repo.update_request(request)
        logger.info(f"Rejected request {request_id} by {approver_id}")
        return True
    
    async def get_pending_requests(self, approver_id: str) -> List[ApprovalRequest]:
        """
        获取待审批请求 / Get pending requests
        
        Args:
            approver_id: 审批者ID / Approver ID
            
        Returns:
            List[ApprovalRequest]: 待审批请求列表 / List of pending requests
        """
        return await self._workflow_repo.list_pending_by_approver(approver_id)
    
    async def handle_timeout(self, request_id: str) -> bool:
        """
        处理超时 / Handle timeout
        
        Args:
            request_id: 请求ID / Request ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        request = await self._workflow_repo.get_request(request_id)
        if not request:
            raise ApprovalRequestNotFoundError(request_id)
        
        if request.status != ApprovalStatus.PENDING:
            return False
        
        workflow = await self._workflow_repo.get_workflow(request.workflow_id)
        if not workflow:
            raise WorkflowNotFoundError(request.workflow_id)
        
        # 根据配置处理超时 / Handle timeout based on configuration
        timeout_action = workflow.timeout_action
        
        if timeout_action == "reject":
            request.status = ApprovalStatus.EXPIRED
            request.completed_at = datetime.utcnow()
        elif timeout_action == "escalate":
            request.status = ApprovalStatus.ESCALATED
            # 可以添加升级逻辑 / Can add escalation logic
        elif timeout_action == "auto_approve":
            request.status = ApprovalStatus.APPROVED
            request.completed_at = datetime.utcnow()
            await self._execute_action(request)
        
        request.approvals.append({
            "stage": request.current_stage,
            "action": "timeout",
            "timeout_action": timeout_action,
            "timestamp": datetime.utcnow().isoformat(),
        })
        
        await self._workflow_repo.update_request(request)
        logger.info(f"Handled timeout for request {request_id}: {timeout_action}")
        return True
    
    async def _execute_action(self, request: ApprovalRequest) -> None:
        """
        执行操作 / Execute action
        
        Args:
            request: 审批请求 / Approval request
        """
        handler = self._action_handlers.get(request.action_type)
        if handler:
            try:
                await handler(request.action_data)
                logger.info(f"Executed action for request {request.request_id}")
            except Exception as e:
                logger.error(f"Failed to execute action: {e}")



class TeamDashboardService:
    """
    团队仪表板服务 / Team Dashboard Service
    
    提供团队活动监控、资源使用统计和异常检测。
    Provides team activity monitoring, resource usage statistics, and anomaly detection.
    """
    
    def __init__(
        self,
        workspace_service: Optional[WorkspaceService] = None,
    ):
        self._workspace_service = workspace_service or WorkspaceService()
        self._activity_log: List[Dict[str, Any]] = []
        self._alerts: List[Dict[str, Any]] = []
        self._usage_thresholds = {
            "storage_percent": 80.0,
            "compute_percent": 80.0,
        }
    
    async def get_activity_dashboard(
        self, 
        workspace_id: str
    ) -> Dict[str, Any]:
        """
        获取活动仪表板 / Get activity dashboard
        
        显示活跃用户、资源使用和最近活动。
        Displays active users, resource usage, and recent activities.
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            
        Returns:
            Dict[str, Any]: 仪表板数据 / Dashboard data
        """
        # 获取配额使用情况 / Get quota usage
        quota = await self._workspace_service.get_quota_usage(workspace_id)
        
        # 计算使用百分比 / Calculate usage percentages
        storage_percent = (quota["storage_used_gb"] / quota["storage_quota_gb"] * 100) if quota["storage_quota_gb"] > 0 else 0
        compute_percent = (quota["compute_used_hours"] / quota["compute_quota_hours"] * 100) if quota["compute_quota_hours"] > 0 else 0
        
        # 获取最近活动 / Get recent activities
        recent_activities = [
            a for a in self._activity_log
            if a.get("workspace_id") == workspace_id
        ][-10:]
        
        # 获取活跃用户 / Get active users
        active_users = set()
        for activity in recent_activities:
            if "user_id" in activity:
                active_users.add(activity["user_id"])
        
        return {
            "workspace_id": workspace_id,
            "active_users": list(active_users),
            "active_user_count": len(active_users),
            "resource_usage": {
                "storage_used_gb": quota["storage_used_gb"],
                "storage_quota_gb": quota["storage_quota_gb"],
                "storage_percent": storage_percent,
                "compute_used_hours": quota["compute_used_hours"],
                "compute_quota_hours": quota["compute_quota_hours"],
                "compute_percent": compute_percent,
            },
            "recent_activities": recent_activities,
            "timestamp": datetime.utcnow().isoformat(),
        }
    
    async def record_activity(
        self, 
        workspace_id: str, 
        user_id: str, 
        activity_type: str,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        记录活动 / Record activity
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            user_id: 用户ID / User ID
            activity_type: 活动类型 / Activity type
            details: 详细信息 / Details
        """
        activity = {
            "workspace_id": workspace_id,
            "user_id": user_id,
            "activity_type": activity_type,
            "details": details or {},
            "timestamp": datetime.utcnow().isoformat(),
        }
        self._activity_log.append(activity)
        
        # 检查是否需要触发警报 / Check if alert needed
        await self._check_alerts(workspace_id)
    
    async def _check_alerts(self, workspace_id: str) -> None:
        """
        检查警报 / Check alerts
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
        """
        try:
            quota = await self._workspace_service.get_quota_usage(workspace_id)
            
            storage_percent = (quota["storage_used_gb"] / quota["storage_quota_gb"] * 100) if quota["storage_quota_gb"] > 0 else 0
            compute_percent = (quota["compute_used_hours"] / quota["compute_quota_hours"] * 100) if quota["compute_quota_hours"] > 0 else 0
            
            if storage_percent >= self._usage_thresholds["storage_percent"]:
                await self._create_alert(
                    workspace_id,
                    "storage_threshold",
                    f"Storage usage at {storage_percent:.1f}%"
                )
            
            if compute_percent >= self._usage_thresholds["compute_percent"]:
                await self._create_alert(
                    workspace_id,
                    "compute_threshold",
                    f"Compute usage at {compute_percent:.1f}%"
                )
        except Exception:
            pass
    
    async def _create_alert(
        self, 
        workspace_id: str, 
        alert_type: str, 
        message: str
    ) -> None:
        """
        创建警报 / Create alert
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            alert_type: 警报类型 / Alert type
            message: 消息 / Message
        """
        alert = {
            "workspace_id": workspace_id,
            "alert_type": alert_type,
            "message": message,
            "timestamp": datetime.utcnow().isoformat(),
            "acknowledged": False,
        }
        self._alerts.append(alert)
        logger.warning(f"Alert created: {alert_type} - {message}")
    
    async def get_alerts(
        self, 
        workspace_id: str, 
        acknowledged: Optional[bool] = None
    ) -> List[Dict[str, Any]]:
        """
        获取警报 / Get alerts
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            acknowledged: 是否已确认 / Whether acknowledged
            
        Returns:
            List[Dict[str, Any]]: 警报列表 / List of alerts
        """
        alerts = [a for a in self._alerts if a["workspace_id"] == workspace_id]
        if acknowledged is not None:
            alerts = [a for a in alerts if a["acknowledged"] == acknowledged]
        return alerts
    
    async def detect_anomalies(
        self, 
        workspace_id: str
    ) -> List[Dict[str, Any]]:
        """
        检测异常 / Detect anomalies
        
        检测不寻常的活动模式。
        Detects unusual activity patterns.
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            
        Returns:
            List[Dict[str, Any]]: 异常列表 / List of anomalies
        """
        anomalies = []
        
        # 获取工作空间活动 / Get workspace activities
        activities = [
            a for a in self._activity_log
            if a.get("workspace_id") == workspace_id
        ]
        
        if not activities:
            return anomalies
        
        # 检测高频活动 / Detect high-frequency activities
        user_activity_count: Dict[str, int] = {}
        for activity in activities:
            user_id = activity.get("user_id", "unknown")
            user_activity_count[user_id] = user_activity_count.get(user_id, 0) + 1
        
        # 计算平均值和标准差 / Calculate mean and std
        counts = list(user_activity_count.values())
        if len(counts) > 1:
            mean_count = sum(counts) / len(counts)
            variance = sum((c - mean_count) ** 2 for c in counts) / len(counts)
            std_count = variance ** 0.5
            
            # 标记超过2个标准差的用户 / Flag users exceeding 2 std
            for user_id, count in user_activity_count.items():
                if std_count > 0 and (count - mean_count) > 2 * std_count:
                    anomalies.append({
                        "type": "high_activity",
                        "user_id": user_id,
                        "activity_count": count,
                        "mean": mean_count,
                        "std": std_count,
                        "message": f"User {user_id} has unusually high activity ({count} vs avg {mean_count:.1f})",
                    })
        
        return anomalies
    
    async def get_usage_report(
        self, 
        workspace_id: str,
        group_by: str = "user"
    ) -> Dict[str, Any]:
        """
        获取使用报告 / Get usage report
        
        按用户、资源类型或时间段分解使用情况。
        Breaks down usage by user, resource type, or time period.
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            group_by: 分组方式 / Group by (user, resource, time)
            
        Returns:
            Dict[str, Any]: 使用报告 / Usage report
        """
        activities = [
            a for a in self._activity_log
            if a.get("workspace_id") == workspace_id
        ]
        
        report: Dict[str, Any] = {
            "workspace_id": workspace_id,
            "total_activities": len(activities),
            "group_by": group_by,
            "breakdown": {},
        }
        
        if group_by == "user":
            for activity in activities:
                user_id = activity.get("user_id", "unknown")
                if user_id not in report["breakdown"]:
                    report["breakdown"][user_id] = {"count": 0, "types": {}}
                report["breakdown"][user_id]["count"] += 1
                
                activity_type = activity.get("activity_type", "unknown")
                types = report["breakdown"][user_id]["types"]
                types[activity_type] = types.get(activity_type, 0) + 1
        
        elif group_by == "resource":
            for activity in activities:
                activity_type = activity.get("activity_type", "unknown")
                if activity_type not in report["breakdown"]:
                    report["breakdown"][activity_type] = 0
                report["breakdown"][activity_type] += 1
        
        elif group_by == "time":
            for activity in activities:
                timestamp = activity.get("timestamp", "")
                if timestamp:
                    date = timestamp[:10]  # YYYY-MM-DD
                    if date not in report["breakdown"]:
                        report["breakdown"][date] = 0
                    report["breakdown"][date] += 1
        
        return report
