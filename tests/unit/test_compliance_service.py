"""
合规审计服务单元测试 / Compliance Audit Service Unit Tests

测试审计、血缘、保留、报告等服务。
Tests audit, lineage, retention, and report services.
"""
import pytest
from datetime import datetime, timedelta
from uuid import uuid4

from src.services.compliance_service.models import (
    AuditRecord,
    AuditEventType,
    DecisionLineage,
    RetentionPolicy,
    DataCategory,
    RetentionAction,
    ComplianceReport,
)
from src.services.compliance_service.repository import (
    AuditRecordRepository,
    DecisionLineageRepository,
    RetentionPolicyRepository,
    ComplianceReportRepository,
)
from src.services.compliance_service.service import (
    AuditService,
    LineageService,
    RetentionService,
    ComplianceReportService,
)
from src.services.compliance_service.exceptions import (
    IntegrityViolationError,
    LineageNotFoundError,
    ReportNotFoundError,
)


# =============================================================================
# Repository Tests / 仓库测试
# =============================================================================

class TestAuditRecordRepository:
    """审计记录仓库测试 / Audit Record Repository Tests"""
    
    @pytest.fixture
    def repo(self):
        return AuditRecordRepository()
    
    @pytest.fixture
    def sample_record(self):
        return AuditRecord(
            record_id=str(uuid4()),
            event_type=AuditEventType.CREATE,
            resource_type="strategy",
            resource_id="strategy-1",
            user_id="user-1",
            user_ip="192.168.1.1",
            success=True,
        )
    
    @pytest.mark.asyncio
    async def test_create_record(self, repo, sample_record):
        """测试创建记录 / Test create record"""
        record_id = await repo.create(sample_record)
        assert record_id == sample_record.record_id
        assert sample_record.hash != ""  # 哈希已计算 / Hash computed
    
    @pytest.mark.asyncio
    async def test_query_by_user(self, repo, sample_record):
        """测试按用户查询 / Test query by user"""
        await repo.create(sample_record)
        
        records = await repo.query({"user_id": "user-1"})
        assert len(records) == 1
        
        records = await repo.query({"user_id": "user-2"})
        assert len(records) == 0
    
    @pytest.mark.asyncio
    async def test_query_by_event_type(self, repo, sample_record):
        """测试按事件类型查询 / Test query by event type"""
        await repo.create(sample_record)
        
        records = await repo.query({"event_type": "create"})
        assert len(records) == 1
    
    @pytest.mark.asyncio
    async def test_verify_integrity(self, repo):
        """测试完整性验证 / Test integrity verification"""
        # 创建多条记录 / Create multiple records
        records = []
        for i in range(3):
            record = AuditRecord(
                record_id=str(uuid4()),
                event_type=AuditEventType.CREATE,
                resource_type="strategy",
                resource_id=f"strategy-{i}",
                user_id="user-1",
            )
            await repo.create(record)
            records.append(record)
        
        # 验证完整性 / Verify integrity
        result = await repo.verify_integrity(
            records[0].record_id,
            records[2].record_id
        )
        assert result is True
    
    @pytest.mark.asyncio
    async def test_pagination(self, repo):
        """测试分页 / Test pagination"""
        # 创建多条记录 / Create multiple records
        for i in range(25):
            record = AuditRecord(
                record_id=str(uuid4()),
                event_type=AuditEventType.CREATE,
                resource_type="strategy",
                resource_id=f"strategy-{i}",
                user_id="user-1",
            )
            await repo.create(record)
        
        # 测试分页 / Test pagination
        page1 = await repo.query({}, page=1, page_size=10)
        assert len(page1) == 10
        
        page2 = await repo.query({}, page=2, page_size=10)
        assert len(page2) == 10
        
        page3 = await repo.query({}, page=3, page_size=10)
        assert len(page3) == 5


class TestDecisionLineageRepository:
    """决策血缘仓库测试 / Decision Lineage Repository Tests"""
    
    @pytest.fixture
    def repo(self):
        return DecisionLineageRepository()
    
    @pytest.fixture
    def sample_lineage(self):
        return DecisionLineage(
            lineage_id=str(uuid4()),
            trade_id="trade-1",
            signal_id="signal-1",
            signal_source="model-1",
            order_id="order-1",
            steps=[
                {"step_type": "signal", "timestamp": datetime.utcnow().isoformat()},
            ],
        )
    
    @pytest.mark.asyncio
    async def test_create_lineage(self, repo, sample_lineage):
        """测试创建血缘 / Test create lineage"""
        lineage_id = await repo.create(sample_lineage)
        assert lineage_id == sample_lineage.lineage_id
        assert sample_lineage.hash != ""
    
    @pytest.mark.asyncio
    async def test_get_by_trade(self, repo, sample_lineage):
        """测试按交易获取 / Test get by trade"""
        await repo.create(sample_lineage)
        
        lineage = await repo.get_by_trade("trade-1")
        assert lineage is not None
        assert lineage.signal_id == "signal-1"
    
    @pytest.mark.asyncio
    async def test_add_step(self, repo, sample_lineage):
        """测试添加步骤 / Test add step"""
        await repo.create(sample_lineage)
        
        result = await repo.add_step("trade-1", {
            "step_type": "risk_check",
            "result": "passed",
        })
        assert result is True
        
        lineage = await repo.get_by_trade("trade-1")
        assert len(lineage.steps) == 2
    
    @pytest.mark.asyncio
    async def test_verify_integrity(self, repo, sample_lineage):
        """测试完整性验证 / Test integrity verification"""
        await repo.create(sample_lineage)
        
        result = await repo.verify_integrity(sample_lineage.lineage_id)
        assert result is True


class TestRetentionPolicyRepository:
    """保留策略仓库测试 / Retention Policy Repository Tests"""
    
    @pytest.fixture
    def repo(self):
        return RetentionPolicyRepository()
    
    @pytest.fixture
    def sample_policy(self):
        return RetentionPolicy(
            policy_id=str(uuid4()),
            name="Audit Log Retention",
            data_category=DataCategory.AUDIT_LOG,
            retention_days=180,
            archive_after_days=90,
            action_on_expiry=RetentionAction.ARCHIVE,
        )
    
    @pytest.mark.asyncio
    async def test_create_policy(self, repo, sample_policy):
        """测试创建策略 / Test create policy"""
        policy_id = await repo.create(sample_policy)
        assert policy_id == sample_policy.policy_id
    
    @pytest.mark.asyncio
    async def test_get_by_category(self, repo, sample_policy):
        """测试按类别获取 / Test get by category"""
        await repo.create(sample_policy)
        
        policy = await repo.get_by_category(DataCategory.AUDIT_LOG)
        assert policy is not None
        assert policy.retention_days == 180
    
    @pytest.mark.asyncio
    async def test_legal_hold(self, repo):
        """测试法律保留 / Test legal hold"""
        await repo.set_legal_hold("resource-1", True)
        
        is_held = await repo.is_under_legal_hold("resource-1")
        assert is_held is True
        
        await repo.set_legal_hold("resource-1", False)
        is_held = await repo.is_under_legal_hold("resource-1")
        assert is_held is False


class TestComplianceReportRepository:
    """合规报告仓库测试 / Compliance Report Repository Tests"""
    
    @pytest.fixture
    def repo(self):
        return ComplianceReportRepository()
    
    @pytest.fixture
    def sample_report(self):
        return ComplianceReport(
            report_id=str(uuid4()),
            report_type="Daily Audit Report",
            template_id="daily_audit",
            period_start=datetime.utcnow() - timedelta(days=1),
            period_end=datetime.utcnow(),
            content={"total_events": 100},
            status="generated",
        )
    
    @pytest.mark.asyncio
    async def test_create_report(self, repo, sample_report):
        """测试创建报告 / Test create report"""
        report_id = await repo.create(sample_report)
        assert report_id == sample_report.report_id
    
    @pytest.mark.asyncio
    async def test_list_by_type(self, repo, sample_report):
        """测试按类型列出 / Test list by type"""
        await repo.create(sample_report)
        
        reports = await repo.list_by_type("Daily Audit Report")
        assert len(reports) == 1


# =============================================================================
# Service Tests / 服务测试
# =============================================================================

class TestAuditService:
    """审计服务测试 / Audit Service Tests"""
    
    @pytest.fixture
    def service(self):
        return AuditService()
    
    @pytest.mark.asyncio
    async def test_record_event(self, service):
        """测试记录事件 / Test record event"""
        record = AuditRecord(
            record_id=str(uuid4()),
            event_type=AuditEventType.CREATE,
            resource_type="strategy",
            resource_id="strategy-1",
            user_id="user-1",
        )
        
        record_id = await service.record(record)
        assert record_id is not None
    
    @pytest.mark.asyncio
    async def test_export_json(self, service):
        """测试JSON导出 / Test JSON export"""
        record = AuditRecord(
            record_id=str(uuid4()),
            event_type=AuditEventType.CREATE,
            resource_type="strategy",
            resource_id="strategy-1",
            user_id="user-1",
        )
        await service.record(record)
        
        data = await service.export({}, format="json")
        assert b"records" in data
    
    @pytest.mark.asyncio
    async def test_export_csv(self, service):
        """测试CSV导出 / Test CSV export"""
        record = AuditRecord(
            record_id=str(uuid4()),
            event_type=AuditEventType.CREATE,
            resource_type="strategy",
            resource_id="strategy-1",
            user_id="user-1",
        )
        await service.record(record)
        
        data = await service.export({}, format="csv")
        assert b"record_id" in data


class TestLineageService:
    """血缘服务测试 / Lineage Service Tests"""
    
    @pytest.fixture
    def service(self):
        return LineageService()
    
    @pytest.mark.asyncio
    async def test_track_step(self, service):
        """测试追踪步骤 / Test track step"""
        result = await service.track("trade-1", {
            "step_type": "signal",
            "signal_id": "signal-1",
            "signal_source": "model-1",
            "order_id": "order-1",
        })
        assert result is True
    
    @pytest.mark.asyncio
    async def test_get_lineage(self, service):
        """测试获取血缘 / Test get lineage"""
        await service.track("trade-1", {
            "step_type": "signal",
            "signal_id": "signal-1",
            "signal_source": "model-1",
            "order_id": "order-1",
        })
        
        lineage = await service.get_lineage("trade-1")
        assert lineage is not None
    
    @pytest.mark.asyncio
    async def test_get_nonexistent_lineage(self, service):
        """测试获取不存在的血缘 / Test get nonexistent lineage"""
        with pytest.raises(LineageNotFoundError):
            await service.get_lineage("nonexistent")


class TestComplianceReportService:
    """合规报告服务测试 / Compliance Report Service Tests"""
    
    @pytest.fixture
    def service(self):
        return ComplianceReportService()
    
    @pytest.mark.asyncio
    async def test_generate_report(self, service):
        """测试生成报告 / Test generate report"""
        report_id = await service.generate(
            template_id="daily_audit",
            period_start=datetime.utcnow() - timedelta(days=1),
            period_end=datetime.utcnow(),
        )
        assert report_id is not None
    
    @pytest.mark.asyncio
    async def test_compare_reports(self, service):
        """测试比较报告 / Test compare reports"""
        # 生成两个报告 / Generate two reports
        report1_id = await service.generate(
            template_id="daily_audit",
            period_start=datetime.utcnow() - timedelta(days=2),
            period_end=datetime.utcnow() - timedelta(days=1),
        )
        
        report2_id = await service.generate(
            template_id="daily_audit",
            period_start=datetime.utcnow() - timedelta(days=1),
            period_end=datetime.utcnow(),
        )
        
        comparison = await service.compare(report1_id, report2_id)
        assert "changes" in comparison
        assert "anomalies" in comparison
