"""
合规审计服务实现 / Compliance Audit Service Implementation

实现审计、血缘、保留、报告等服务。
Implements audit, lineage, retention, and report services.
"""
import csv
import io
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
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
from src.services.compliance_service.interfaces import (
    AuditServiceInterface,
    LineageServiceInterface,
    RetentionServiceInterface,
    ComplianceReportServiceInterface,
)
from src.services.compliance_service.repository import (
    AuditRecordRepository,
    DecisionLineageRepository,
    RetentionPolicyRepository,
    ComplianceReportRepository,
)
from src.services.compliance_service.exceptions import (
    IntegrityViolationError,
    LineageNotFoundError,
    LegalHoldActiveError,
    ReportNotFoundError,
)

logger = logging.getLogger(__name__)


class AuditService(AuditServiceInterface):
    """
    审计服务 / Audit Service
    
    管理审计记录的创建、查询和导出。
    Manages audit record creation, querying, and export.
    """
    
    def __init__(
        self,
        record_repo: Optional[AuditRecordRepository] = None,
    ):
        self._record_repo = record_repo or AuditRecordRepository()
    
    async def record(self, event: AuditRecord) -> str:
        """
        记录审计事件 / Record audit event
        
        Args:
            event: 审计记录 / Audit record
            
        Returns:
            str: 记录ID / Record ID
        """
        record_id = await self._record_repo.create(event)
        logger.info(f"Recorded audit event: {event.event_type.value} for {event.resource_type}/{event.resource_id}")
        return record_id
    
    async def query(
        self, 
        filters: Dict[str, Any], 
        page: int = 1, 
        page_size: int = 20
    ) -> List[AuditRecord]:
        """
        查询审计记录 / Query audit records
        
        支持按用户、操作类型、资源、时间范围、结果过滤。
        Supports filtering by user, action type, resource, time range, and outcome.
        
        Args:
            filters: 过滤条件 / Filter conditions
            page: 页码 / Page number
            page_size: 每页大小 / Page size
            
        Returns:
            List[AuditRecord]: 审计记录列表 / List of audit records
        """
        return await self._record_repo.query(filters, page, page_size)
    
    async def export(
        self, 
        filters: Dict[str, Any], 
        format: str = "json"
    ) -> bytes:
        """
        导出审计记录 / Export audit records
        
        Args:
            filters: 过滤条件 / Filter conditions
            format: 导出格式 / Export format (json, csv)
            
        Returns:
            bytes: 导出数据 / Exported data
        """
        records = await self._record_repo.query(filters, page=1, page_size=999999)
        
        if format == "csv":
            output = io.StringIO()
            writer = csv.writer(output)
            
            # 写入表头 / Write header
            writer.writerow([
                "record_id", "event_type", "resource_type", "resource_id",
                "user_id", "user_ip", "success", "timestamp", "hash"
            ])
            
            # 写入数据 / Write data
            for record in records:
                writer.writerow([
                    record.record_id,
                    record.event_type.value,
                    record.resource_type,
                    record.resource_id,
                    record.user_id,
                    record.user_ip,
                    record.success,
                    record.timestamp.isoformat() if record.timestamp else "",
                    record.hash,
                ])
            
            return output.getvalue().encode("utf-8")
        else:
            # JSON格式 / JSON format
            data = {
                "records": [r.to_dict() for r in records],
                "exported_at": datetime.utcnow().isoformat(),
                "total": len(records),
            }
            return json.dumps(data, indent=2).encode("utf-8")
    
    async def verify_integrity(
        self, 
        start_id: str, 
        end_id: str
    ) -> bool:
        """
        验证完整性 / Verify integrity
        
        使用哈希链验证记录未被篡改。
        Verifies records have not been tampered using hash chain.
        
        Args:
            start_id: 起始记录ID / Start record ID
            end_id: 结束记录ID / End record ID
            
        Returns:
            bool: 是否完整 / Whether integrity is verified
        """
        result = await self._record_repo.verify_integrity(start_id, end_id)
        if not result:
            raise IntegrityViolationError("Audit log integrity verification failed")
        return result


class LineageService(LineageServiceInterface):
    """
    血缘服务 / Lineage Service
    
    管理决策血缘的追踪和查询。
    Manages decision lineage tracking and querying.
    """
    
    def __init__(
        self,
        lineage_repo: Optional[DecisionLineageRepository] = None,
    ):
        self._lineage_repo = lineage_repo or DecisionLineageRepository()
    
    async def track(self, trade_id: str, step: Dict[str, Any]) -> bool:
        """
        追踪决策步骤 / Track decision step
        
        Args:
            trade_id: 交易ID / Trade ID
            step: 步骤信息 / Step information
            
        Returns:
            bool: 是否成功 / Success status
        """
        # 添加时间戳 / Add timestamp
        step["timestamp"] = datetime.utcnow().isoformat()
        
        # 检查是否已存在血缘记录 / Check if lineage exists
        lineage = await self._lineage_repo.get_by_trade(trade_id)
        
        if lineage:
            # 添加步骤 / Add step
            result = await self._lineage_repo.add_step(trade_id, step)
        else:
            # 创建新血缘记录 / Create new lineage
            lineage = DecisionLineage(
                lineage_id=str(uuid4()),
                trade_id=trade_id,
                signal_id=step.get("signal_id", ""),
                signal_source=step.get("signal_source", ""),
                risk_check_id=step.get("risk_check_id", ""),
                approval_id=step.get("approval_id"),
                order_id=step.get("order_id", ""),
                steps=[step],
            )
            await self._lineage_repo.create(lineage)
            result = True
        
        logger.info(f"Tracked step for trade {trade_id}: {step.get('step_type', 'unknown')}")
        return result
    
    async def get_lineage(self, trade_id: str) -> Optional[DecisionLineage]:
        """
        获取决策血缘 / Get decision lineage
        
        Args:
            trade_id: 交易ID / Trade ID
            
        Returns:
            Optional[DecisionLineage]: 决策血缘 / Decision lineage
        """
        lineage = await self._lineage_repo.get_by_trade(trade_id)
        if not lineage:
            raise LineageNotFoundError(trade_id)
        return lineage
    
    async def export_lineage(
        self, 
        trade_id: str, 
        format: str = "json"
    ) -> bytes:
        """
        导出血缘数据 / Export lineage data
        
        Args:
            trade_id: 交易ID / Trade ID
            format: 导出格式 / Export format
            
        Returns:
            bytes: 导出数据 / Exported data
        """
        lineage = await self.get_lineage(trade_id)
        
        data = {
            "lineage": lineage.to_dict(),
            "exported_at": datetime.utcnow().isoformat(),
        }
        return json.dumps(data, indent=2).encode("utf-8")
    
    async def verify_lineage(self, lineage_id: str) -> bool:
        """
        验证血缘完整性 / Verify lineage integrity
        
        Args:
            lineage_id: 血缘ID / Lineage ID
            
        Returns:
            bool: 是否完整 / Whether integrity is verified
        """
        return await self._lineage_repo.verify_integrity(lineage_id)



class RetentionService(RetentionServiceInterface):
    """
    保留服务 / Retention Service
    
    管理数据保留策略的配置和执行。
    Manages data retention policy configuration and execution.
    """
    
    def __init__(
        self,
        retention_repo: Optional[RetentionPolicyRepository] = None,
    ):
        self._retention_repo = retention_repo or RetentionPolicyRepository()
        self._archived_data: Dict[str, Dict[str, Any]] = {}  # 归档数据 / Archived data
    
    async def create_policy(self, policy: RetentionPolicy) -> str:
        """
        创建保留策略 / Create retention policy
        
        Args:
            policy: 保留策略 / Retention policy
            
        Returns:
            str: 策略ID / Policy ID
        """
        policy_id = await self._retention_repo.create(policy)
        logger.info(f"Created retention policy: {policy_id} for {policy.data_category.value}")
        return policy_id
    
    async def update_policy(self, policy: RetentionPolicy) -> bool:
        """
        更新保留策略 / Update retention policy
        
        Args:
            policy: 保留策略 / Retention policy
            
        Returns:
            bool: 是否成功 / Success status
        """
        return await self._retention_repo.update(policy)
    
    async def delete_policy(self, policy_id: str) -> bool:
        """
        删除保留策略 / Delete retention policy
        
        Args:
            policy_id: 策略ID / Policy ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        return await self._retention_repo.delete(policy_id)
    
    async def apply_retention(self, data_category: DataCategory) -> int:
        """
        应用保留策略 / Apply retention policy
        
        Args:
            data_category: 数据类别 / Data category
            
        Returns:
            int: 处理的记录数 / Number of records processed
        """
        policy = await self._retention_repo.get_by_category(data_category)
        if not policy:
            return 0
        
        # 这里应该实现实际的数据处理逻辑
        # Here should implement actual data processing logic
        processed = 0
        
        logger.info(f"Applied retention policy for {data_category.value}: {processed} records processed")
        return processed
    
    async def set_legal_hold(
        self, 
        resource_ids: List[str], 
        hold: bool
    ) -> bool:
        """
        设置法律保留 / Set legal hold
        
        Args:
            resource_ids: 资源ID列表 / List of resource IDs
            hold: 是否保留 / Whether to hold
            
        Returns:
            bool: 是否成功 / Success status
        """
        for resource_id in resource_ids:
            await self._retention_repo.set_legal_hold(resource_id, hold)
        
        action = "set" if hold else "released"
        logger.info(f"Legal hold {action} for {len(resource_ids)} resources")
        return True
    
    async def get_retention_status(
        self, 
        resource_id: str
    ) -> Dict[str, Any]:
        """
        获取保留状态 / Get retention status
        
        Args:
            resource_id: 资源ID / Resource ID
            
        Returns:
            Dict[str, Any]: 保留状态 / Retention status
        """
        is_held = await self._retention_repo.is_under_legal_hold(resource_id)
        
        return {
            "resource_id": resource_id,
            "legal_hold": is_held,
            "archived": resource_id in self._archived_data,
            "scheduled_actions": [],
        }


class ComplianceReportService(ComplianceReportServiceInterface):
    """
    合规报告服务 / Compliance Report Service
    
    管理合规报告的生成、调度和导出。
    Manages compliance report generation, scheduling, and export.
    """
    
    def __init__(
        self,
        report_repo: Optional[ComplianceReportRepository] = None,
        audit_service: Optional[AuditService] = None,
    ):
        self._report_repo = report_repo or ComplianceReportRepository()
        self._audit_service = audit_service or AuditService()
        self._templates: Dict[str, Dict[str, Any]] = {
            "daily_audit": {
                "name": "Daily Audit Report",
                "fields": ["total_events", "events_by_type", "failed_events", "top_users"],
            },
            "monthly_compliance": {
                "name": "Monthly Compliance Report",
                "fields": ["total_trades", "approval_stats", "risk_violations", "audit_summary"],
            },
        }
        self._schedules: Dict[str, Dict[str, Any]] = {}
    
    async def generate(
        self, 
        template_id: str, 
        period_start: datetime, 
        period_end: datetime,
        generated_by: str = ""
    ) -> str:
        """
        生成报告 / Generate report
        
        Args:
            template_id: 模板ID / Template ID
            period_start: 开始时间 / Start time
            period_end: 结束时间 / End time
            generated_by: 生成者ID / Generator ID
            
        Returns:
            str: 报告ID / Report ID
        """
        template = self._templates.get(template_id)
        if not template:
            raise ReportNotFoundError(f"Template not found: {template_id}")
        
        # 收集报告数据 / Collect report data
        content = await self._collect_report_data(template, period_start, period_end)
        
        report = ComplianceReport(
            report_id=str(uuid4()),
            report_type=template["name"],
            template_id=template_id,
            period_start=period_start,
            period_end=period_end,
            content=content,
            status="generated",
            generated_by=generated_by,
        )
        
        report_id = await self._report_repo.create(report)
        logger.info(f"Generated compliance report: {report_id}")
        return report_id
    
    async def _collect_report_data(
        self, 
        template: Dict[str, Any], 
        period_start: datetime, 
        period_end: datetime
    ) -> Dict[str, Any]:
        """
        收集报告数据 / Collect report data
        
        Args:
            template: 模板 / Template
            period_start: 开始时间 / Start time
            period_end: 结束时间 / End time
            
        Returns:
            Dict[str, Any]: 报告内容 / Report content
        """
        content = {}
        
        # 查询审计记录 / Query audit records
        filters = {
            "start_time": period_start,
            "end_time": period_end,
        }
        records = await self._audit_service.query(filters, page=1, page_size=999999)
        
        for field in template.get("fields", []):
            if field == "total_events":
                content[field] = len(records)
            elif field == "events_by_type":
                by_type: Dict[str, int] = {}
                for r in records:
                    event_type = r.event_type.value
                    by_type[event_type] = by_type.get(event_type, 0) + 1
                content[field] = by_type
            elif field == "failed_events":
                content[field] = len([r for r in records if not r.success])
            elif field == "top_users":
                by_user: Dict[str, int] = {}
                for r in records:
                    by_user[r.user_id] = by_user.get(r.user_id, 0) + 1
                sorted_users = sorted(by_user.items(), key=lambda x: x[1], reverse=True)
                content[field] = sorted_users[:10]
            else:
                content[field] = None
        
        return content
    
    async def schedule(
        self, 
        template_id: str, 
        cron_expression: str, 
        recipients: List[str]
    ) -> str:
        """
        调度报告 / Schedule report
        
        Args:
            template_id: 模板ID / Template ID
            cron_expression: Cron表达式 / Cron expression
            recipients: 接收者列表 / List of recipients
            
        Returns:
            str: 调度ID / Schedule ID
        """
        schedule_id = str(uuid4())
        self._schedules[schedule_id] = {
            "template_id": template_id,
            "cron_expression": cron_expression,
            "recipients": recipients,
            "created_at": datetime.utcnow().isoformat(),
        }
        
        logger.info(f"Scheduled report: {schedule_id}")
        return schedule_id
    
    async def compare(
        self, 
        report_id_1: str, 
        report_id_2: str
    ) -> Dict[str, Any]:
        """
        比较报告 / Compare reports
        
        Args:
            report_id_1: 报告1 ID / Report 1 ID
            report_id_2: 报告2 ID / Report 2 ID
            
        Returns:
            Dict[str, Any]: 比较结果 / Comparison result
        """
        report1 = await self._report_repo.get(report_id_1)
        report2 = await self._report_repo.get(report_id_2)
        
        if not report1:
            raise ReportNotFoundError(report_id_1)
        if not report2:
            raise ReportNotFoundError(report_id_2)
        
        # 比较内容 / Compare content
        changes = []
        anomalies = []
        
        for key in set(report1.content.keys()) | set(report2.content.keys()):
            val1 = report1.content.get(key)
            val2 = report2.content.get(key)
            
            if val1 != val2:
                change = {
                    "field": key,
                    "report_1_value": val1,
                    "report_2_value": val2,
                }
                
                # 检测异常变化 / Detect anomalies
                if isinstance(val1, (int, float)) and isinstance(val2, (int, float)):
                    if val1 > 0:
                        change_pct = abs(val2 - val1) / val1 * 100
                        change["change_percent"] = change_pct
                        if change_pct > 50:  # 超过50%视为异常 / Over 50% is anomaly
                            anomalies.append(change)
                
                changes.append(change)
        
        return {
            "report_1_id": report_id_1,
            "report_2_id": report_id_2,
            "changes": changes,
            "anomalies": anomalies,
            "compared_at": datetime.utcnow().isoformat(),
        }
    
    async def export(
        self, 
        report_id: str, 
        format: str = "json"
    ) -> bytes:
        """
        导出报告 / Export report
        
        Args:
            report_id: 报告ID / Report ID
            format: 导出格式 / Export format (json, csv, pdf)
            
        Returns:
            bytes: 导出数据 / Exported data
        """
        report = await self._report_repo.get(report_id)
        if not report:
            raise ReportNotFoundError(report_id)
        
        if format == "csv":
            output = io.StringIO()
            writer = csv.writer(output)
            
            # 写入元数据 / Write metadata
            writer.writerow(["Report ID", report.report_id])
            writer.writerow(["Report Type", report.report_type])
            writer.writerow(["Period", f"{report.period_start} - {report.period_end}"])
            writer.writerow([])
            
            # 写入内容 / Write content
            for key, value in report.content.items():
                writer.writerow([key, str(value)])
            
            return output.getvalue().encode("utf-8")
        else:
            # JSON格式 / JSON format
            return json.dumps(report.to_dict(), indent=2).encode("utf-8")
    
    async def get_report(self, report_id: str) -> Optional[ComplianceReport]:
        """
        获取报告 / Get report
        
        Args:
            report_id: 报告ID / Report ID
            
        Returns:
            Optional[ComplianceReport]: 合规报告 / Compliance report
        """
        return await self._report_repo.get(report_id)
