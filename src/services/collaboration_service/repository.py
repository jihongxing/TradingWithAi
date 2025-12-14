"""
团队协作数据访问层 / Team Collaboration Repository

提供团队、工作空间、权限策略等数据的CRUD操作。
Provides CRUD operations for teams, workspaces, permission policies, etc.
"""
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
from uuid import UUID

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
from src.services.collaboration_service.exceptions import (
    WorkspaceNotFoundError,
    WorkflowNotFoundError,
    ShareNotFoundError,
)

logger = logging.getLogger(__name__)


class TeamRepository:
    """
    团队数据访问 / Team Repository
    
    管理团队数据的持久化操作。
    Manages persistence operations for team data.
    """
    
    def __init__(self):
        # 内存存储（生产环境应使用数据库）
        # In-memory storage (use database in production)
        self._teams: Dict[str, Team] = {}
    
    async def create(self, team: Team) -> str:
        """
        创建团队 / Create team
        
        Args:
            team: 团队对象 / Team object
            
        Returns:
            str: 团队ID / Team ID
        """
        self._teams[team.team_id] = team
        logger.info(f"Created team: {team.team_id}")
        return team.team_id
    
    async def get(self, team_id: str) -> Optional[Team]:
        """
        获取团队 / Get team
        
        Args:
            team_id: 团队ID / Team ID
            
        Returns:
            Optional[Team]: 团队对象 / Team object
        """
        team = self._teams.get(team_id)
        if team and team.deleted_at is None:
            return team
        return None
    
    async def update(self, team: Team) -> bool:
        """
        更新团队 / Update team
        
        Args:
            team: 团队对象 / Team object
            
        Returns:
            bool: 是否成功 / Success status
        """
        if team.team_id in self._teams:
            team.updated_at = datetime.utcnow()
            self._teams[team.team_id] = team
            return True
        return False
    
    async def delete(self, team_id: str) -> bool:
        """
        软删除团队 / Soft delete team
        
        Args:
            team_id: 团队ID / Team ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        if team_id in self._teams:
            self._teams[team_id].deleted_at = datetime.utcnow()
            return True
        return False
    
    async def list_by_owner(self, owner_id: str) -> List[Team]:
        """
        按所有者列出团队 / List teams by owner
        
        Args:
            owner_id: 所有者ID / Owner ID
            
        Returns:
            List[Team]: 团队列表 / List of teams
        """
        return [
            t for t in self._teams.values()
            if t.owner_id == owner_id and t.deleted_at is None
        ]


class WorkspaceRepository:
    """
    工作空间数据访问 / Workspace Repository
    
    管理工作空间数据的持久化操作。
    Manages persistence operations for workspace data.
    """
    
    def __init__(self):
        self._workspaces: Dict[str, Workspace] = {}
        self._members: Dict[str, List[TeamMember]] = {}  # workspace_id -> members
    
    async def create(self, workspace: Workspace) -> str:
        """
        创建工作空间 / Create workspace
        
        Args:
            workspace: 工作空间对象 / Workspace object
            
        Returns:
            str: 工作空间ID / Workspace ID
        """
        self._workspaces[workspace.workspace_id] = workspace
        self._members[workspace.workspace_id] = []
        logger.info(f"Created workspace: {workspace.workspace_id}")
        return workspace.workspace_id
    
    async def get(self, workspace_id: str) -> Optional[Workspace]:
        """
        获取工作空间 / Get workspace
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            
        Returns:
            Optional[Workspace]: 工作空间对象 / Workspace object
        """
        ws = self._workspaces.get(workspace_id)
        if ws and ws.deleted_at is None:
            return ws
        return None
    
    async def update(self, workspace: Workspace) -> bool:
        """
        更新工作空间 / Update workspace
        
        Args:
            workspace: 工作空间对象 / Workspace object
            
        Returns:
            bool: 是否成功 / Success status
        """
        if workspace.workspace_id in self._workspaces:
            workspace.updated_at = datetime.utcnow()
            self._workspaces[workspace.workspace_id] = workspace
            return True
        return False
    
    async def delete(self, workspace_id: str) -> bool:
        """
        软删除工作空间 / Soft delete workspace
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        if workspace_id in self._workspaces:
            self._workspaces[workspace_id].deleted_at = datetime.utcnow()
            return True
        return False
    
    async def list_by_team(self, team_id: str) -> List[Workspace]:
        """
        按团队列出工作空间 / List workspaces by team
        
        Args:
            team_id: 团队ID / Team ID
            
        Returns:
            List[Workspace]: 工作空间列表 / List of workspaces
        """
        return [
            ws for ws in self._workspaces.values()
            if ws.team_id == team_id and ws.deleted_at is None
        ]
    
    async def add_member(self, workspace_id: str, member: TeamMember) -> bool:
        """
        添加成员 / Add member
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            member: 成员对象 / Member object
            
        Returns:
            bool: 是否成功 / Success status
        """
        if workspace_id not in self._members:
            self._members[workspace_id] = []
        self._members[workspace_id].append(member)
        return True
    
    async def remove_member(self, workspace_id: str, user_id: str) -> bool:
        """
        移除成员 / Remove member
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            user_id: 用户ID / User ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        if workspace_id in self._members:
            self._members[workspace_id] = [
                m for m in self._members[workspace_id]
                if m.user_id != user_id
            ]
            return True
        return False
    
    async def get_members(self, workspace_id: str) -> List[TeamMember]:
        """
        获取成员列表 / Get members
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            
        Returns:
            List[TeamMember]: 成员列表 / List of members
        """
        return self._members.get(workspace_id, [])
    
    async def get_member(
        self, 
        workspace_id: str, 
        user_id: str
    ) -> Optional[TeamMember]:
        """
        获取成员 / Get member
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            user_id: 用户ID / User ID
            
        Returns:
            Optional[TeamMember]: 成员对象 / Member object
        """
        members = self._members.get(workspace_id, [])
        for m in members:
            if m.user_id == user_id and m.is_active:
                return m
        return None



class PermissionPolicyRepository:
    """
    权限策略数据访问 / Permission Policy Repository
    
    管理权限策略数据的持久化操作。
    Manages persistence operations for permission policy data.
    """
    
    def __init__(self):
        self._policies: Dict[str, PermissionPolicy] = {}
    
    async def create(self, policy: PermissionPolicy) -> str:
        """
        创建策略 / Create policy
        
        Args:
            policy: 策略对象 / Policy object
            
        Returns:
            str: 策略ID / Policy ID
        """
        self._policies[policy.policy_id] = policy
        logger.info(f"Created permission policy: {policy.policy_id}")
        return policy.policy_id
    
    async def get(self, policy_id: str) -> Optional[PermissionPolicy]:
        """
        获取策略 / Get policy
        
        Args:
            policy_id: 策略ID / Policy ID
            
        Returns:
            Optional[PermissionPolicy]: 策略对象 / Policy object
        """
        policy = self._policies.get(policy_id)
        if policy and policy.deleted_at is None:
            return policy
        return None
    
    async def update(self, policy: PermissionPolicy) -> bool:
        """
        更新策略 / Update policy
        
        Args:
            policy: 策略对象 / Policy object
            
        Returns:
            bool: 是否成功 / Success status
        """
        if policy.policy_id in self._policies:
            policy.updated_at = datetime.utcnow()
            self._policies[policy.policy_id] = policy
            return True
        return False
    
    async def delete(self, policy_id: str) -> bool:
        """
        软删除策略 / Soft delete policy
        
        Args:
            policy_id: 策略ID / Policy ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        if policy_id in self._policies:
            self._policies[policy_id].deleted_at = datetime.utcnow()
            return True
        return False
    
    async def list_by_principal(self, principal: str) -> List[PermissionPolicy]:
        """
        按主体列出策略 / List policies by principal
        
        Args:
            principal: 主体（用户ID或角色）/ Principal (user ID or role)
            
        Returns:
            List[PermissionPolicy]: 策略列表 / List of policies
        """
        return [
            p for p in self._policies.values()
            if principal in p.principals and p.deleted_at is None
        ]
    
    async def list_by_resource(
        self, 
        resource_type: str, 
        resource_id: Optional[str] = None
    ) -> List[PermissionPolicy]:
        """
        按资源列出策略 / List policies by resource
        
        Args:
            resource_type: 资源类型 / Resource type
            resource_id: 资源ID（可选）/ Resource ID (optional)
            
        Returns:
            List[PermissionPolicy]: 策略列表 / List of policies
        """
        result = []
        for p in self._policies.values():
            if p.deleted_at is not None:
                continue
            if p.resource_type == resource_type or p.resource_type == "*":
                if resource_id is None or p.resource_id is None or p.resource_id == resource_id:
                    result.append(p)
        return result
    
    async def list_all(self) -> List[PermissionPolicy]:
        """
        列出所有策略 / List all policies
        
        Returns:
            List[PermissionPolicy]: 策略列表 / List of policies
        """
        return [p for p in self._policies.values() if p.deleted_at is None]


class StrategyShareRepository:
    """
    策略分享数据访问 / Strategy Share Repository
    
    管理策略分享数据的持久化操作。
    Manages persistence operations for strategy share data.
    """
    
    def __init__(self):
        self._shares: Dict[str, StrategyShare] = {}
        self._forks: Dict[str, List[str]] = {}  # share_id -> forked_strategy_ids
    
    async def create(self, share: StrategyShare) -> str:
        """
        创建分享 / Create share
        
        Args:
            share: 分享对象 / Share object
            
        Returns:
            str: 分享ID / Share ID
        """
        self._shares[share.share_id] = share
        self._forks[share.share_id] = []
        logger.info(f"Created strategy share: {share.share_id}")
        return share.share_id
    
    async def get(self, share_id: str) -> Optional[StrategyShare]:
        """
        获取分享 / Get share
        
        Args:
            share_id: 分享ID / Share ID
            
        Returns:
            Optional[StrategyShare]: 分享对象 / Share object
        """
        share = self._shares.get(share_id)
        if share and share.deleted_at is None:
            return share
        return None
    
    async def get_by_strategy(self, strategy_id: str) -> Optional[StrategyShare]:
        """
        按策略获取分享 / Get share by strategy
        
        Args:
            strategy_id: 策略ID / Strategy ID
            
        Returns:
            Optional[StrategyShare]: 分享对象 / Share object
        """
        for share in self._shares.values():
            if share.strategy_id == strategy_id and share.deleted_at is None:
                return share
        return None
    
    async def update(self, share: StrategyShare) -> bool:
        """
        更新分享 / Update share
        
        Args:
            share: 分享对象 / Share object
            
        Returns:
            bool: 是否成功 / Success status
        """
        if share.share_id in self._shares:
            share.updated_at = datetime.utcnow()
            self._shares[share.share_id] = share
            return True
        return False
    
    async def delete(self, share_id: str) -> bool:
        """
        软删除分享 / Soft delete share
        
        Args:
            share_id: 分享ID / Share ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        if share_id in self._shares:
            self._shares[share_id].deleted_at = datetime.utcnow()
            return True
        return False
    
    async def add_fork(self, share_id: str, forked_strategy_id: str) -> bool:
        """
        添加Fork记录 / Add fork record
        
        Args:
            share_id: 分享ID / Share ID
            forked_strategy_id: Fork的策略ID / Forked strategy ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        if share_id in self._forks:
            self._forks[share_id].append(forked_strategy_id)
            return True
        return False
    
    async def get_forks(self, share_id: str) -> List[str]:
        """
        获取Fork列表 / Get forks
        
        Args:
            share_id: 分享ID / Share ID
            
        Returns:
            List[str]: Fork的策略ID列表 / List of forked strategy IDs
        """
        return self._forks.get(share_id, [])
    
    async def list_by_owner(self, owner_id: str) -> List[StrategyShare]:
        """
        按所有者列出分享 / List shares by owner
        
        Args:
            owner_id: 所有者ID / Owner ID
            
        Returns:
            List[StrategyShare]: 分享列表 / List of shares
        """
        return [
            s for s in self._shares.values()
            if s.owner_id == owner_id and s.deleted_at is None
        ]
    
    async def list_shared_with(self, user_id: str) -> List[StrategyShare]:
        """
        列出分享给用户的策略 / List strategies shared with user
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            List[StrategyShare]: 分享列表 / List of shares
        """
        return [
            s for s in self._shares.values()
            if (user_id in s.shared_with or s.is_public) and s.deleted_at is None
        ]


class ApprovalWorkflowRepository:
    """
    审批工作流数据访问 / Approval Workflow Repository
    
    管理审批工作流数据的持久化操作。
    Manages persistence operations for approval workflow data.
    """
    
    def __init__(self):
        self._workflows: Dict[str, ApprovalWorkflow] = {}
        self._requests: Dict[str, ApprovalRequest] = {}
    
    async def create_workflow(self, workflow: ApprovalWorkflow) -> str:
        """
        创建工作流 / Create workflow
        
        Args:
            workflow: 工作流对象 / Workflow object
            
        Returns:
            str: 工作流ID / Workflow ID
        """
        self._workflows[workflow.workflow_id] = workflow
        logger.info(f"Created approval workflow: {workflow.workflow_id}")
        return workflow.workflow_id
    
    async def get_workflow(self, workflow_id: str) -> Optional[ApprovalWorkflow]:
        """
        获取工作流 / Get workflow
        
        Args:
            workflow_id: 工作流ID / Workflow ID
            
        Returns:
            Optional[ApprovalWorkflow]: 工作流对象 / Workflow object
        """
        wf = self._workflows.get(workflow_id)
        if wf and wf.deleted_at is None:
            return wf
        return None
    
    async def create_request(self, request: ApprovalRequest) -> str:
        """
        创建请求 / Create request
        
        Args:
            request: 请求对象 / Request object
            
        Returns:
            str: 请求ID / Request ID
        """
        self._requests[request.request_id] = request
        logger.info(f"Created approval request: {request.request_id}")
        return request.request_id
    
    async def get_request(self, request_id: str) -> Optional[ApprovalRequest]:
        """
        获取请求 / Get request
        
        Args:
            request_id: 请求ID / Request ID
            
        Returns:
            Optional[ApprovalRequest]: 请求对象 / Request object
        """
        return self._requests.get(request_id)
    
    async def update_request(self, request: ApprovalRequest) -> bool:
        """
        更新请求 / Update request
        
        Args:
            request: 请求对象 / Request object
            
        Returns:
            bool: 是否成功 / Success status
        """
        if request.request_id in self._requests:
            self._requests[request.request_id] = request
            return True
        return False
    
    async def list_pending_by_approver(self, approver_id: str) -> List[ApprovalRequest]:
        """
        列出待审批请求 / List pending requests by approver
        
        Args:
            approver_id: 审批者ID / Approver ID
            
        Returns:
            List[ApprovalRequest]: 请求列表 / List of requests
        """
        result = []
        for req in self._requests.values():
            if req.status != ApprovalStatus.PENDING:
                continue
            workflow = self._workflows.get(req.workflow_id)
            if workflow and req.current_stage < len(workflow.stages):
                stage = workflow.stages[req.current_stage]
                if approver_id in stage.get("approvers", []):
                    result.append(req)
        return result
    
    async def list_expired_requests(self) -> List[ApprovalRequest]:
        """
        列出过期请求 / List expired requests
        
        Returns:
            List[ApprovalRequest]: 请求列表 / List of requests
        """
        now = datetime.utcnow()
        return [
            r for r in self._requests.values()
            if r.status == ApprovalStatus.PENDING 
            and r.expires_at is not None 
            and r.expires_at < now
        ]
