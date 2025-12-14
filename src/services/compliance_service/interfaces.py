"""
合规审计服务接口 / Compliance Audit Service Interfaces

定义审计、血缘、保留、报告等服务的抽象接口。
Defines abstract interfaces for audit, lineage, retention, and report services.
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Any, Optional

from src.services.compliance_service.models import (
    DataCategory,
    AuditRecord,
    DecisionLineage,
    RetentionPolicy,
    ComplianceReport,
)


class AuditServiceInterface(ABC):
    """
    审计服务接口 / Audit Service Interface
    
    管理审计记录的创建、查询和导出。
    Manages audit record creation, querying, and export.
    """
    
    @abstractmethod
    async def record(self, event: AuditRecord) -> str:
        """
        记录审计事件 / Record audit event
        
        Args:
            event: 审计记录 / Audit record
            
        Returns:
            str: 记录ID / Record ID
        """
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def verify_integrity(
        self, 
        start_id: str, 
        end_id: str
    ) -> bool:
        """
        验证完整性 / Verify integrity
        
        Args:
            start_id: 起始记录ID / Start record ID
            end_id: 结束记录ID / End record ID
            
        Returns:
            bool: 是否完整 / Whether integrity is verified
        """
        pass


class LineageServiceInterface(ABC):
    """
    血缘服务接口 / Lineage Service Interface
    
    管理决策血缘的追踪和查询。
    Manages decision lineage tracking and querying.
    """
    
    @abstractmethod
    async def track(self, trade_id: str, step: Dict[str, Any]) -> bool:
        """
        追踪决策步骤 / Track decision step
        
        Args:
            trade_id: 交易ID / Trade ID
            step: 步骤信息 / Step information
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
    async def get_lineage(self, trade_id: str) -> Optional[DecisionLineage]:
        """
        获取决策血缘 / Get decision lineage
        
        Args:
            trade_id: 交易ID / Trade ID
            
        Returns:
            Optional[DecisionLineage]: 决策血缘 / Decision lineage
        """
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def verify_lineage(self, lineage_id: str) -> bool:
        """
        验证血缘完整性 / Verify lineage integrity
        
        Args:
            lineage_id: 血缘ID / Lineage ID
            
        Returns:
            bool: 是否完整 / Whether integrity is verified
        """
        pass


class RetentionServiceInterface(ABC):
    """
    保留服务接口 / Retention Service Interface
    
    管理数据保留策略的配置和执行。
    Manages data retention policy configuration and execution.
    """
    
    @abstractmethod
    async def create_policy(self, policy: RetentionPolicy) -> str:
        """
        创建保留策略 / Create retention policy
        
        Args:
            policy: 保留策略 / Retention policy
            
        Returns:
            str: 策略ID / Policy ID
        """
        pass
    
    @abstractmethod
    async def update_policy(self, policy: RetentionPolicy) -> bool:
        """
        更新保留策略 / Update retention policy
        
        Args:
            policy: 保留策略 / Retention policy
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
    async def delete_policy(self, policy_id: str) -> bool:
        """
        删除保留策略 / Delete retention policy
        
        Args:
            policy_id: 策略ID / Policy ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
    async def apply_retention(self, data_category: DataCategory) -> int:
        """
        应用保留策略 / Apply retention policy
        
        Args:
            data_category: 数据类别 / Data category
            
        Returns:
            int: 处理的记录数 / Number of records processed
        """
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass


class ComplianceReportServiceInterface(ABC):
    """
    合规报告服务接口 / Compliance Report Service Interface
    
    管理合规报告的生成、调度和导出。
    Manages compliance report generation, scheduling, and export.
    """
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def get_report(self, report_id: str) -> Optional[ComplianceReport]:
        """
        获取报告 / Get report
        
        Args:
            report_id: 报告ID / Report ID
            
        Returns:
            Optional[ComplianceReport]: 合规报告 / Compliance report
        """
        pass
