"""
审计服务实现 / Audit Service Implementation

负责记录和查询审计日志。
Responsible for recording and querying audit logs.
"""

import csv
import io
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from src.services.agent_framework.interfaces import AuditServiceInterface
from src.services.agent_framework.models import DecisionRecord, DecisionState

logger = logging.getLogger(__name__)


class AuditService(AuditServiceInterface):
    """
    审计服务 / Audit Service
    
    记录和查询智能体决策的审计日志。
    Record and query audit logs for agent decisions.
    
    Attributes:
        repository: 数据存储库 / Data repository
    """
    
    def __init__(self, repository: Any = None):
        """
        初始化审计服务 / Initialize audit service
        
        Args:
            repository: 数据存储库实例 / Data repository instance
        """
        self._repository = repository
        self._memory_records: List[DecisionRecord] = []
        self._max_memory_records = 10000
    
    async def record(self, record: DecisionRecord) -> bool:
        """
        记录审计 / Record audit
        
        记录决策审计日志。
        Record decision audit log.
        
        Args:
            record: 决策记录 / Decision record
            
        Returns:
            是否成功记录 / Whether recording was successful
        """
        try:
            # 添加到内存 / Add to memory
            self._memory_records.append(record)
            
            # 清理旧记录 / Clean up old records
            if len(self._memory_records) > self._max_memory_records:
                self._memory_records = self._memory_records[-self._max_memory_records:]
            
            # 持久化 / Persist
            if self._repository:
                await self._repository.save_audit_log(record)
            
            logger.debug(
                f"Recorded audit: agent={record.agent_id}, "
                f"decision={record.decision_id}, state={record.state.value}"
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to record audit: {e}")
            return False
    
    async def query(
        self,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        decision_type: Optional[str] = None,
        outcome: Optional[DecisionState] = None
    ) -> List[DecisionRecord]:
        """
        查询审计记录 / Query audit records
        
        根据条件查询审计记录。
        Query audit records based on conditions.
        
        Args:
            agent_id: 智能体ID(可选) / Agent ID (optional)
            start_time: 开始时间(可选) / Start time (optional)
            end_time: 结束时间(可选) / End time (optional)
            decision_type: 决策类型(可选) / Decision type (optional)
            outcome: 决策结果(可选) / Decision outcome (optional)
            
        Returns:
            审计记录列表 / List of audit records
        """
        if self._repository:
            return await self._repository.query_audit_logs(
                agent_id=agent_id,
                start_time=start_time,
                end_time=end_time,
                decision_type=decision_type,
                outcome=outcome
            )
        
        # 内存查询 / In-memory query
        results = []
        for record in self._memory_records:
            # 过滤智能体 / Filter by agent
            if agent_id and record.agent_id != agent_id:
                continue
            
            # 过滤时间 / Filter by time
            if start_time and record.started_at < start_time:
                continue
            if end_time and record.started_at > end_time:
                continue
            
            # 过滤决策类型 / Filter by decision type
            if decision_type and record.agent_type.value != decision_type:
                continue
            
            # 过滤结果 / Filter by outcome
            if outcome and record.state != outcome:
                continue
            
            results.append(record)
        
        return results
    
    async def export(
        self,
        records: List[DecisionRecord],
        format: str = "csv"
    ) -> bytes:
        """
        导出审计记录 / Export audit records
        
        将审计记录导出为指定格式。
        Export audit records to specified format.
        
        Args:
            records: 审计记录列表 / List of audit records
            format: 导出格式(csv/json) / Export format (csv/json)
            
        Returns:
            导出的字节数据 / Exported byte data
        """
        if format == "json":
            return self._export_json(records)
        else:
            return self._export_csv(records)
    
    def _export_csv(self, records: List[DecisionRecord]) -> bytes:
        """
        导出为CSV / Export to CSV
        
        Args:
            records: 审计记录列表 / List of audit records
            
        Returns:
            CSV字节数据 / CSV byte data
        """
        output = io.StringIO()
        
        fieldnames = [
            "decision_id",
            "correlation_id",
            "agent_id",
            "agent_type",
            "state",
            "confidence",
            "reason",
            "applied_rules",
            "started_at",
            "completed_at",
            "duration_ms",
            "order_id",
        ]
        
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        
        for record in records:
            writer.writerow({
                "decision_id": record.decision_id,
                "correlation_id": record.correlation_id,
                "agent_id": record.agent_id,
                "agent_type": record.agent_type.value,
                "state": record.state.value,
                "confidence": record.confidence,
                "reason": record.reason,
                "applied_rules": ";".join(record.applied_rules),
                "started_at": record.started_at.isoformat(),
                "completed_at": record.completed_at.isoformat() if record.completed_at else "",
                "duration_ms": record.duration_ms,
                "order_id": record.order_id or "",
            })
        
        return output.getvalue().encode("utf-8")
    
    def _export_json(self, records: List[DecisionRecord]) -> bytes:
        """
        导出为JSON / Export to JSON
        
        Args:
            records: 审计记录列表 / List of audit records
            
        Returns:
            JSON字节数据 / JSON byte data
        """
        data = [record.to_dict() for record in records]
        return json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")
    
    async def get_statistics(
        self,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        获取统计信息 / Get statistics
        
        获取审计记录的统计信息。
        Get statistics for audit records.
        
        Args:
            agent_id: 智能体ID(可选) / Agent ID (optional)
            start_time: 开始时间(可选) / Start time (optional)
            end_time: 结束时间(可选) / End time (optional)
            
        Returns:
            统计信息 / Statistics
        """
        records = await self.query(
            agent_id=agent_id,
            start_time=start_time,
            end_time=end_time
        )
        
        if not records:
            return {
                "total": 0,
                "by_state": {},
                "by_agent": {},
                "avg_duration_ms": 0,
                "avg_confidence": 0,
            }
        
        # 按状态统计 / Statistics by state
        by_state: Dict[str, int] = {}
        for record in records:
            state = record.state.value
            by_state[state] = by_state.get(state, 0) + 1
        
        # 按智能体统计 / Statistics by agent
        by_agent: Dict[str, int] = {}
        for record in records:
            agent = record.agent_id
            by_agent[agent] = by_agent.get(agent, 0) + 1
        
        # 计算平均值 / Calculate averages
        total_duration = sum(r.duration_ms for r in records)
        total_confidence = sum(r.confidence for r in records)
        
        return {
            "total": len(records),
            "by_state": by_state,
            "by_agent": by_agent,
            "avg_duration_ms": total_duration / len(records),
            "avg_confidence": total_confidence / len(records),
        }
