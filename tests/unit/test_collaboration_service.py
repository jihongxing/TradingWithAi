"""
团队协作服务单元测试 / Team Collaboration Service Unit Tests

测试工作空间、权限、策略分享、审批等服务。
Tests workspace, permission, strategy share, and approval services.
"""
import pytest
from datetime import datetime, timedelta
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
from src.services.collaboration_service.repository import (
    TeamRepository,
    WorkspaceRepository,
    PermissionPolicyRepository,
    StrategyShareRepository,
    ApprovalWorkflowRepository,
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
    ShareNotFoundError,
)


# =============================================================================
# Repository Tests / 仓库测试
# =============================================================================

class TestTeamRepository:
    """团队仓库测试 / Team Repository Tests"""
    
    @pytest.fixture
    def repo(self):
        return TeamRepository()
    
    @pytest.fixture
    def sample_team(self):
        return Team(
            team_id=str(uuid4()),
            name="Test Team",
            description="A test team",
            owner_id=str(uuid4()),
        )
    
    @pytest.mark.asyncio
    async def test_create_team(self, repo, sample_team):
        """测试创建团队 / Test create team"""
        team_id = await repo.create(sample_team)
        assert team_id == sample_team.team_id
    
    @pytest.mark.asyncio
    async def test_get_team(self, repo, sample_team):
        """测试获取团队 / Test get team"""
        await repo.create(sample_team)
        team = await repo.get(sample_team.team_id)
        assert team is not None
        assert team.name == "Test Team"
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_team(self, repo):
        """测试获取不存在的团队 / Test get nonexistent team"""
        team = await repo.get("nonexistent")
        assert team is None
    
    @pytest.mark.asyncio
    async def test_update_team(self, repo, sample_team):
        """测试更新团队 / Test update team"""
        await repo.create(sample_team)
        sample_team.name = "Updated Team"
        result = await repo.update(sample_team)
        assert result is True
        
        team = await repo.get(sample_team.team_id)
        assert team.name == "Updated Team"
    
    @pytest.mark.asyncio
    async def test_delete_team(self, repo, sample_team):
        """测试删除团队 / Test delete team"""
        await repo.create(sample_team)
        result = await repo.delete(sample_team.team_id)
        assert result is True
        
        team = await repo.get(sample_team.team_id)
        assert team is None  # 软删除后不可见 / Not visible after soft delete


class TestWorkspaceRepository:
    """工作空间仓库测试 / Workspace Repository Tests"""
    
    @pytest.fixture
    def repo(self):
        return WorkspaceRepository()
    
    @pytest.fixture
    def sample_workspace(self):
        return Workspace(
            workspace_id=str(uuid4()),
            team_id="team-1",
            name="Test Workspace",
        )
    
    @pytest.mark.asyncio
    async def test_create_workspace(self, repo, sample_workspace):
        """测试创建工作空间 / Test create workspace"""
        ws_id = await repo.create(sample_workspace)
        assert ws_id == sample_workspace.workspace_id
    
    @pytest.mark.asyncio
    async def test_add_member(self, repo, sample_workspace):
        """测试添加成员 / Test add member"""
        await repo.create(sample_workspace)
        
        member = TeamMember(
            member_id=str(uuid4()),
            team_id="team-1",
            user_id="user-1",
            role=TeamRole.MEMBER,
        )
        
        result = await repo.add_member(sample_workspace.workspace_id, member)
        assert result is True
        
        members = await repo.get_members(sample_workspace.workspace_id)
        assert len(members) == 1
    
    @pytest.mark.asyncio
    async def test_remove_member(self, repo, sample_workspace):
        """测试移除成员 / Test remove member"""
        await repo.create(sample_workspace)
        
        member = TeamMember(
            member_id=str(uuid4()),
            team_id="team-1",
            user_id="user-1",
            role=TeamRole.MEMBER,
        )
        await repo.add_member(sample_workspace.workspace_id, member)
        
        result = await repo.remove_member(sample_workspace.workspace_id, "user-1")
        assert result is True
        
        members = await repo.get_members(sample_workspace.workspace_id)
        assert len(members) == 0


class TestPermissionPolicyRepository:
    """权限策略仓库测试 / Permission Policy Repository Tests"""
    
    @pytest.fixture
    def repo(self):
        return PermissionPolicyRepository()
    
    @pytest.fixture
    def sample_policy(self):
        return PermissionPolicy(
            policy_id=str(uuid4()),
            name="Test Policy",
            resource_type="strategy",
            actions=[PermissionAction.READ, PermissionAction.UPDATE],
            effect="allow",
            principals=["user-1"],
        )
    
    @pytest.mark.asyncio
    async def test_create_policy(self, repo, sample_policy):
        """测试创建策略 / Test create policy"""
        policy_id = await repo.create(sample_policy)
        assert policy_id == sample_policy.policy_id
    
    @pytest.mark.asyncio
    async def test_list_by_principal(self, repo, sample_policy):
        """测试按主体列出策略 / Test list by principal"""
        await repo.create(sample_policy)
        
        policies = await repo.list_by_principal("user-1")
        assert len(policies) == 1
        
        policies = await repo.list_by_principal("user-2")
        assert len(policies) == 0
    
    @pytest.mark.asyncio
    async def test_list_by_resource(self, repo, sample_policy):
        """测试按资源列出策略 / Test list by resource"""
        await repo.create(sample_policy)
        
        policies = await repo.list_by_resource("strategy")
        assert len(policies) == 1
        
        policies = await repo.list_by_resource("model")
        assert len(policies) == 0


class TestStrategyShareRepository:
    """策略分享仓库测试 / Strategy Share Repository Tests"""
    
    @pytest.fixture
    def repo(self):
        return StrategyShareRepository()
    
    @pytest.fixture
    def sample_share(self):
        return StrategyShare(
            share_id=str(uuid4()),
            strategy_id="strategy-1",
            owner_id="user-1",
            shared_with=["user-2", "user-3"],
            allow_fork=True,
        )
    
    @pytest.mark.asyncio
    async def test_create_share(self, repo, sample_share):
        """测试创建分享 / Test create share"""
        share_id = await repo.create(sample_share)
        assert share_id == sample_share.share_id
    
    @pytest.mark.asyncio
    async def test_add_fork(self, repo, sample_share):
        """测试添加Fork / Test add fork"""
        await repo.create(sample_share)
        
        result = await repo.add_fork(sample_share.share_id, "forked-strategy-1")
        assert result is True
        
        forks = await repo.get_forks(sample_share.share_id)
        assert len(forks) == 1
    
    @pytest.mark.asyncio
    async def test_list_shared_with(self, repo, sample_share):
        """测试列出分享给用户的策略 / Test list shared with user"""
        await repo.create(sample_share)
        
        shares = await repo.list_shared_with("user-2")
        assert len(shares) == 1
        
        shares = await repo.list_shared_with("user-4")
        assert len(shares) == 0


class TestApprovalWorkflowRepository:
    """审批工作流仓库测试 / Approval Workflow Repository Tests"""
    
    @pytest.fixture
    def repo(self):
        return ApprovalWorkflowRepository()
    
    @pytest.fixture
    def sample_workflow(self):
        return ApprovalWorkflow(
            workflow_id=str(uuid4()),
            name="Test Workflow",
            stages=[
                {"name": "Stage 1", "approvers": ["approver-1"]},
                {"name": "Stage 2", "approvers": ["approver-2"]},
            ],
            timeout_hours=24,
        )
    
    @pytest.mark.asyncio
    async def test_create_workflow(self, repo, sample_workflow):
        """测试创建工作流 / Test create workflow"""
        wf_id = await repo.create_workflow(sample_workflow)
        assert wf_id == sample_workflow.workflow_id
    
    @pytest.mark.asyncio
    async def test_create_request(self, repo, sample_workflow):
        """测试创建请求 / Test create request"""
        await repo.create_workflow(sample_workflow)
        
        request = ApprovalRequest(
            request_id=str(uuid4()),
            workflow_id=sample_workflow.workflow_id,
            action_type="deploy",
            requester_id="user-1",
        )
        
        req_id = await repo.create_request(request)
        assert req_id == request.request_id
    
    @pytest.mark.asyncio
    async def test_list_pending_by_approver(self, repo, sample_workflow):
        """测试列出待审批请求 / Test list pending by approver"""
        await repo.create_workflow(sample_workflow)
        
        request = ApprovalRequest(
            request_id=str(uuid4()),
            workflow_id=sample_workflow.workflow_id,
            action_type="deploy",
            requester_id="user-1",
            current_stage=0,
        )
        await repo.create_request(request)
        
        pending = await repo.list_pending_by_approver("approver-1")
        assert len(pending) == 1
        
        pending = await repo.list_pending_by_approver("approver-2")
        assert len(pending) == 0  # 不在当前阶段 / Not in current stage
