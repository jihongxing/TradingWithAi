"""
合规审计数据访问层 / Compliance Audit Repository

提供审计记录、决策血缘、保留策略等数据的CRUD操作。
Provides CRUD operations for audit records, decision lineage, retention policies, etc.
"""
import hashlib
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional

from src.services.compliance_service.models import (
    AuditRecord,
    AuditEventType,
    DecisionLineage,
    RetentionPolicy,
    DataCategory,
    ComplianceReport,
)
from src.services.compliance_service.exceptions import (
    IntegrityViolationError,
    LineageNotFoundError,
    ReportNotFoundError,
)

logger = logging.getLogger(__name__)


class AuditRecordRepository:
    """
    审计记录数据访问 / Audit Record Repository
    
    管理审计记录数据的持久化操作，支持哈希链完整性验证。
    Manages persistence operations for audit records with hash chain integrity.
    """
    
    def __init__(self):
        self._records: Dict[str, AuditRecord] = {}
        self._record_order: List[str] = []  # 保持插入顺序 / Maintain insertion order
        self._last_hash: str = ""
    
    def _compute_hash(self, record: AuditRecord) -> str:
        """
        计算记录哈希 / Compute record hash
        
        Args:
            record: 审计记录 / Audit record
            
        Returns:
            str: 哈希值 / Hash value
        """
        data = {
            "record_id": record.record_id,
            "event_type": record.event_type.value,
            "resource_type": record.resource_type,
            "resource_id": record.resource_id,
            "user_id": record.user_id,
            "timestamp": record.timestamp.isoformat() if record.timestamp else "",
            "previous_hash": record.previous_hash,
        }
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    
    async def create(self, record: AuditRecord) -> str:
        """
        创建审计记录 / Create audit record
        
        Args:
            record: 审计记录 / Audit record
            
        Returns:
            str: 记录ID / Record ID
        """
        # 设置哈希链 / Set hash chain
        record.previous_hash = self._last_hash
        record.hash = self._compute_hash(record)
        self._last_hash = record.hash
        
        self._records[record.record_id] = record
        self._record_order.append(record.record_id)
        logger.info(f"Created audit record: {record.record_id}")
        return record.record_id
    
    async def get(self, record_id: str) -> Optional[AuditRecord]:
        """
        获取审计记录 / Get audit record
        
        Args:
            record_id: 记录ID / Record ID
            
        Returns:
            Optional[AuditRecord]: 审计记录 / Audit record
        """
        return self._records.get(record_id)
    
    async def query(
        self,
        filters: Dict[str, Any],
        page: int = 1,
        page_size: int = 20
    ) -> List[AuditRecord]:
        """
        查询审计记录 / Query audit records
        
        Args:
            filters: 过滤条件 / Filter conditions
            page: 页码 / Page number
            page_size: 每页大小 / Page size
            
        Returns:
            List[AuditRecord]: 审计记录列表 / List of audit records
        """
        result = list(self._records.values())
        
        # 应用过滤器 / Apply filters
        if "user_id" in filters:
            result = [r for r in result if r.user_id == filters["user_id"]]
        if "event_type" in filters:
            event_type = filters["event_type"]
            if isinstance(event_type, str):
                event_type = AuditEventType(event_type)
            result = [r for r in result if r.event_type == event_type]
        if "resource_type" in filters:
            result = [r for r in result if r.resource_type == filters["resource_type"]]
        if "resource_id" in filters:
            result = [r for r in result if r.resource_id == filters["resource_id"]]
        if "start_time" in filters:
            result = [r for r in result if r.timestamp >= filters["start_time"]]
        if "end_time" in filters:
            result = [r for r in result if r.timestamp <= filters["end_time"]]
        if "success" in filters:
            result = [r for r in result if r.success == filters["success"]]
        
        # 按时间排序 / Sort by time
        result.sort(key=lambda x: x.timestamp, reverse=True)
        
        # 分页 / Pagination
        start = (page - 1) * page_size
        end = start + page_size
        return result[start:end]
    
    async def count(self, filters: Dict[str, Any]) -> int:
        """
        统计记录数 / Count records
        
        Args:
            filters: 过滤条件 / Filter conditions
            
        Returns:
            int: 记录数 / Record count
        """
        records = await self.query(filters, page=1, page_size=999999)
        return len(records)
    
    async def verify_integrity(self, start_id: str, end_id: str) -> bool:
        """
        验证完整性 / Verify integrity
        
        Args:
            start_id: 起始记录ID / Start record ID
            end_id: 结束记录ID / End record ID
            
        Returns:
            bool: 是否完整 / Whether integrity is verified
        """
        try:
            start_idx = self._record_order.index(start_id)
            end_idx = self._record_order.index(end_id)
        except ValueError:
            return False
        
        for i in range(start_idx, end_idx + 1):
            record_id = self._record_order[i]
            record = self._records[record_id]
            
            # 验证哈希 / Verify hash
            expected_hash = self._compute_hash(record)
            if record.hash != expected_hash:
                logger.error(f"Hash mismatch for record: {record_id}")
                return False
            
            # 验证链接 / Verify chain
            if i > start_idx:
                prev_record_id = self._record_order[i - 1]
                prev_record = self._records[prev_record_id]
                if record.previous_hash != prev_record.hash:
                    logger.error(f"Chain broken at record: {record_id}")
                    return False
        
        return True
    
    async def get_all_ordered(self) -> List[AuditRecord]:
        """
        获取所有记录（按顺序）/ Get all records (ordered)
        
        Returns:
            List[AuditRecord]: 审计记录列表 / List of audit records
        """
        return [self._records[rid] for rid in self._record_order]



class DecisionLineageRepository:
    """
    决策血缘数据访问 / Decision Lineage Repository
    
    管理决策血缘数据的持久化操作。
    Manages persistence operations for decision lineage data.
    """
    
    def __init__(self):
        self._lineages: Dict[str, DecisionLineage] = {}
        self._by_trade: Dict[str, str] = {}  # trade_id -> lineage_id
    
    def _compute_hash(self, lineage: DecisionLineage) -> str:
        """
        计算血缘哈希 / Compute lineage hash
        
        Args:
            lineage: 决策血缘 / Decision lineage
            
        Returns:
            str: 哈希值 / Hash value
        """
        data = {
            "lineage_id": lineage.lineage_id,
            "trade_id": lineage.trade_id,
            "signal_id": lineage.signal_id,
            "order_id": lineage.order_id,
            "steps": lineage.steps,
        }
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    
    async def create(self, lineage: DecisionLineage) -> str:
        """
        创建血缘记录 / Create lineage record
        
        Args:
            lineage: 决策血缘 / Decision lineage
            
        Returns:
            str: 血缘ID / Lineage ID
        """
        lineage.hash = self._compute_hash(lineage)
        self._lineages[lineage.lineage_id] = lineage
        self._by_trade[lineage.trade_id] = lineage.lineage_id
        logger.info(f"Created decision lineage: {lineage.lineage_id}")
        return lineage.lineage_id
    
    async def get(self, lineage_id: str) -> Optional[DecisionLineage]:
        """
        获取血缘记录 / Get lineage record
        
        Args:
            lineage_id: 血缘ID / Lineage ID
            
        Returns:
            Optional[DecisionLineage]: 决策血缘 / Decision lineage
        """
        return self._lineages.get(lineage_id)
    
    async def get_by_trade(self, trade_id: str) -> Optional[DecisionLineage]:
        """
        按交易获取血缘 / Get lineage by trade
        
        Args:
            trade_id: 交易ID / Trade ID
            
        Returns:
            Optional[DecisionLineage]: 决策血缘 / Decision lineage
        """
        lineage_id = self._by_trade.get(trade_id)
        if lineage_id:
            return self._lineages.get(lineage_id)
        return None
    
    async def update(self, lineage: DecisionLineage) -> bool:
        """
        更新血缘记录 / Update lineage record
        
        Args:
            lineage: 决策血缘 / Decision lineage
            
        Returns:
            bool: 是否成功 / Success status
        """
        if lineage.lineage_id in self._lineages:
            lineage.hash = self._compute_hash(lineage)
            self._lineages[lineage.lineage_id] = lineage
            return True
        return False
    
    async def add_step(self, trade_id: str, step: Dict[str, Any]) -> bool:
        """
        添加步骤 / Add step
        
        Args:
            trade_id: 交易ID / Trade ID
            step: 步骤信息 / Step information
            
        Returns:
            bool: 是否成功 / Success status
        """
        lineage = await self.get_by_trade(trade_id)
        if lineage:
            lineage.steps.append(step)
            lineage.hash = self._compute_hash(lineage)
            return True
        return False
    
    async def verify_integrity(self, lineage_id: str) -> bool:
        """
        验证完整性 / Verify integrity
        
        Args:
            lineage_id: 血缘ID / Lineage ID
            
        Returns:
            bool: 是否完整 / Whether integrity is verified
        """
        lineage = self._lineages.get(lineage_id)
        if not lineage:
            return False
        
        expected_hash = self._compute_hash(lineage)
        return lineage.hash == expected_hash


class RetentionPolicyRepository:
    """
    保留策略数据访问 / Retention Policy Repository
    
    管理保留策略数据的持久化操作。
    Manages persistence operations for retention policy data.
    """
    
    def __init__(self):
        self._policies: Dict[str, RetentionPolicy] = {}
        self._legal_holds: Dict[str, bool] = {}  # resource_id -> is_held
    
    async def create(self, policy: RetentionPolicy) -> str:
        """
        创建保留策略 / Create retention policy
        
        Args:
            policy: 保留策略 / Retention policy
            
        Returns:
            str: 策略ID / Policy ID
        """
        self._policies[policy.policy_id] = policy
        logger.info(f"Created retention policy: {policy.policy_id}")
        return policy.policy_id
    
    async def get(self, policy_id: str) -> Optional[RetentionPolicy]:
        """
        获取保留策略 / Get retention policy
        
        Args:
            policy_id: 策略ID / Policy ID
            
        Returns:
            Optional[RetentionPolicy]: 保留策略 / Retention policy
        """
        return self._policies.get(policy_id)
    
    async def get_by_category(self, category: DataCategory) -> Optional[RetentionPolicy]:
        """
        按类别获取策略 / Get policy by category
        
        Args:
            category: 数据类别 / Data category
            
        Returns:
            Optional[RetentionPolicy]: 保留策略 / Retention policy
        """
        for policy in self._policies.values():
            if policy.data_category == category:
                return policy
        return None
    
    async def update(self, policy: RetentionPolicy) -> bool:
        """
        更新保留策略 / Update retention policy
        
        Args:
            policy: 保留策略 / Retention policy
            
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
        删除保留策略 / Delete retention policy
        
        Args:
            policy_id: 策略ID / Policy ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        if policy_id in self._policies:
            del self._policies[policy_id]
            return True
        return False
    
    async def list_all(self) -> List[RetentionPolicy]:
        """
        列出所有策略 / List all policies
        
        Returns:
            List[RetentionPolicy]: 策略列表 / List of policies
        """
        return list(self._policies.values())
    
    async def set_legal_hold(self, resource_id: str, hold: bool) -> bool:
        """
        设置法律保留 / Set legal hold
        
        Args:
            resource_id: 资源ID / Resource ID
            hold: 是否保留 / Whether to hold
            
        Returns:
            bool: 是否成功 / Success status
        """
        self._legal_holds[resource_id] = hold
        return True
    
    async def is_under_legal_hold(self, resource_id: str) -> bool:
        """
        检查是否在法律保留下 / Check if under legal hold
        
        Args:
            resource_id: 资源ID / Resource ID
            
        Returns:
            bool: 是否在保留下 / Whether under hold
        """
        return self._legal_holds.get(resource_id, False)


class ComplianceReportRepository:
    """
    合规报告数据访问 / Compliance Report Repository
    
    管理合规报告数据的持久化操作。
    Manages persistence operations for compliance report data.
    """
    
    def __init__(self):
        self._reports: Dict[str, ComplianceReport] = {}
    
    async def create(self, report: ComplianceReport) -> str:
        """
        创建报告 / Create report
        
        Args:
            report: 合规报告 / Compliance report
            
        Returns:
            str: 报告ID / Report ID
        """
        self._reports[report.report_id] = report
        logger.info(f"Created compliance report: {report.report_id}")
        return report.report_id
    
    async def get(self, report_id: str) -> Optional[ComplianceReport]:
        """
        获取报告 / Get report
        
        Args:
            report_id: 报告ID / Report ID
            
        Returns:
            Optional[ComplianceReport]: 合规报告 / Compliance report
        """
        return self._reports.get(report_id)
    
    async def update(self, report: ComplianceReport) -> bool:
        """
        更新报告 / Update report
        
        Args:
            report: 合规报告 / Compliance report
            
        Returns:
            bool: 是否成功 / Success status
        """
        if report.report_id in self._reports:
            self._reports[report.report_id] = report
            return True
        return False
    
    async def list_by_type(self, report_type: str) -> List[ComplianceReport]:
        """
        按类型列出报告 / List reports by type
        
        Args:
            report_type: 报告类型 / Report type
            
        Returns:
            List[ComplianceReport]: 报告列表 / List of reports
        """
        return [r for r in self._reports.values() if r.report_type == report_type]
    
    async def list_by_period(
        self, 
        start: datetime, 
        end: datetime
    ) -> List[ComplianceReport]:
        """
        按期间列出报告 / List reports by period
        
        Args:
            start: 开始时间 / Start time
            end: 结束时间 / End time
            
        Returns:
            List[ComplianceReport]: 报告列表 / List of reports
        """
        return [
            r for r in self._reports.values()
            if r.period_start >= start and r.period_end <= end
        ]
