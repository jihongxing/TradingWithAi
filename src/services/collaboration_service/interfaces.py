"""
团队协作服务接口 / Team Collaboration Service Interfaces

定义工作空间、权限、策略分享、审批等服务的抽象接口。
Defines abstract interfaces for workspace, permission, strategy share, and approval services.
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional

from src.services.collaboration_service.models import (
    TeamRole,
    PermissionAction,
    PermissionPolicy,
    StrategyShare,
    ApprovalWorkflow,
    ApprovalRequest,
)


class WorkspaceServiceInterface(ABC):
    """
    工作空间服务接口 / Workspace Service Interface
    
    管理团队工作空间的创建、成员管理和配额控制。
    Manages team workspace creation, member management, and quota control.
    """
    
    @abstractmethod
    async def create_workspace(
        self, 
        team_id: str, 
        name: str, 
        config: Dict[str, Any]
    ) -> str:
        """
        创建工作空间 / Create workspace
        
        Args:
            team_id: 团队ID / Team ID
            name: 工作空间名称 / Workspace name
            config: 配置参数 / Configuration parameters
            
        Returns:
            str: 工作空间ID / Workspace ID
        """
        pass
    
    @abstractmethod
    async def delete_workspace(self, workspace_id: str) -> bool:
        """
        删除工作空间 / Delete workspace
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def remove_member(self, workspace_id: str, user_id: str) -> bool:
        """
        移除成员 / Remove member
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            user_id: 用户ID / User ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def get_quota_usage(self, workspace_id: str) -> Dict[str, float]:
        """
        获取配额使用情况 / Get quota usage
        
        Args:
            workspace_id: 工作空间ID / Workspace ID
            
        Returns:
            Dict[str, float]: 配额使用情况 / Quota usage
        """
        pass
    
    @abstractmethod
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
        pass


class PermissionServiceInterface(ABC):
    """
    权限服务接口 / Permission Service Interface
    
    管理权限策略的创建、评估和查询。
    Manages permission policy creation, evaluation, and querying.
    """
    
    @abstractmethod
    async def evaluate(
        self, 
        user_id: str, 
        resource_type: str, 
        resource_id: str, 
        action: PermissionAction
    ) -> bool:
        """
        评估权限 / Evaluate permission
        
        Args:
            user_id: 用户ID / User ID
            resource_type: 资源类型 / Resource type
            resource_id: 资源ID / Resource ID
            action: 操作类型 / Action type
            
        Returns:
            bool: 是否允许 / Whether allowed
        """
        pass
    
    @abstractmethod
    async def create_policy(self, policy: PermissionPolicy) -> str:
        """
        创建策略 / Create policy
        
        Args:
            policy: 权限策略 / Permission policy
            
        Returns:
            str: 策略ID / Policy ID
        """
        pass
    
    @abstractmethod
    async def update_policy(self, policy: PermissionPolicy) -> bool:
        """
        更新策略 / Update policy
        
        Args:
            policy: 权限策略 / Permission policy
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
    async def delete_policy(self, policy_id: str) -> bool:
        """
        删除策略 / Delete policy
        
        Args:
            policy_id: 策略ID / Policy ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def serialize_config(self, scope: str) -> str:
        """
        序列化配置 / Serialize configuration
        
        Args:
            scope: 范围 / Scope
            
        Returns:
            str: 序列化的配置 / Serialized configuration
        """
        pass
    
    @abstractmethod
    async def deserialize_config(self, config: str) -> bool:
        """
        反序列化配置 / Deserialize configuration
        
        Args:
            config: 序列化的配置 / Serialized configuration
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass



class StrategyShareServiceInterface(ABC):
    """
    策略分享服务接口 / Strategy Share Service Interface
    
    管理策略的分享、Fork和版本追踪。
    Manages strategy sharing, forking, and version tracking.
    """
    
    @abstractmethod
    async def share(
        self, 
        strategy_id: str, 
        owner_id: str,
        shared_with: List[str], 
        allow_fork: bool = True
    ) -> str:
        """
        分享策略 / Share strategy
        
        Args:
            strategy_id: 策略ID / Strategy ID
            owner_id: 所有者ID / Owner ID
            shared_with: 分享对象列表 / List of share recipients
            allow_fork: 是否允许Fork / Whether to allow forking
            
        Returns:
            str: 分享ID / Share ID
        """
        pass
    
    @abstractmethod
    async def fork(self, share_id: str, user_id: str) -> str:
        """
        Fork策略 / Fork strategy
        
        Args:
            share_id: 分享ID / Share ID
            user_id: 用户ID / User ID
            
        Returns:
            str: 新策略ID / New strategy ID
        """
        pass
    
    @abstractmethod
    async def revoke(self, share_id: str, user_id: str) -> bool:
        """
        撤销分享 / Revoke share
        
        Args:
            share_id: 分享ID / Share ID
            user_id: 要撤销的用户ID / User ID to revoke
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
    async def list_shared(self, user_id: str) -> List[StrategyShare]:
        """
        列出分享的策略 / List shared strategies
        
        Args:
            user_id: 用户ID / User ID
            
        Returns:
            List[StrategyShare]: 分享列表 / List of shares
        """
        pass
    
    @abstractmethod
    async def get_version_history(self, share_id: str) -> List[Dict[str, Any]]:
        """
        获取版本历史 / Get version history
        
        Args:
            share_id: 分享ID / Share ID
            
        Returns:
            List[Dict[str, Any]]: 版本历史 / Version history
        """
        pass
    
    @abstractmethod
    async def notify_update(self, strategy_id: str) -> int:
        """
        通知更新 / Notify update
        
        Args:
            strategy_id: 策略ID / Strategy ID
            
        Returns:
            int: 通知的用户数 / Number of users notified
        """
        pass


class ApprovalServiceInterface(ABC):
    """
    审批服务接口 / Approval Service Interface
    
    管理审批工作流的配置和执行。
    Manages approval workflow configuration and execution.
    """
    
    @abstractmethod
    async def create_workflow(self, workflow: ApprovalWorkflow) -> str:
        """
        创建工作流 / Create workflow
        
        Args:
            workflow: 审批工作流 / Approval workflow
            
        Returns:
            str: 工作流ID / Workflow ID
        """
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def get_pending_requests(self, approver_id: str) -> List[ApprovalRequest]:
        """
        获取待审批请求 / Get pending requests
        
        Args:
            approver_id: 审批者ID / Approver ID
            
        Returns:
            List[ApprovalRequest]: 待审批请求列表 / List of pending requests
        """
        pass
    
    @abstractmethod
    async def handle_timeout(self, request_id: str) -> bool:
        """
        处理超时 / Handle timeout
        
        Args:
            request_id: 请求ID / Request ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
