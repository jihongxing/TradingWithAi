"""
审计服务实现 / Audit Service Implementation

提供审计日志的完整生命周期管理
Provides complete lifecycle management for audit logs
"""
import csv
import gzip
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from src.services.audit_service.models import (
    AuditLogEntry,
    AuditLogFilter,
    AuditExportConfig,
    AuditEventType,
    RetentionConfig,
)


class AuditService:
    """
    审计服务 / Audit Service
    
    提供审计日志的存储、查询、导出和归档功能
    Provides audit log storage, query, export and archival functionality
    
    使用示例 / Usage Example:
        service = AuditService()
        
        # 记录审计日志 / Log audit entry
        await service.log(AuditLogEntry(
            event_type=AuditEventType.SECRET_ACCESS,
            user_id="user_001",
            resource_type="secret",
            resource_id="api_key",
            action="read"
        ))
        
        # 查询日志 / Query logs
        logs = await service.query(AuditLogFilter(
            user_ids=["user_001"],
            start_time=datetime.utcnow() - timedelta(days=7)
        ))
        
        # 导出日志 / Export logs
        data = await service.export(AuditExportConfig(format="csv"))
    """
    
    def __init__(self, retention_config: Optional[RetentionConfig] = None):
        """
        初始化审计服务 / Initialize audit service
        
        Args:
            retention_config: 日志保留配置 / Log retention configuration
        """
        self.retention_config = retention_config or RetentionConfig()
        self._logs: List[AuditLogEntry] = []
        self._archive_path = Path(self.retention_config.archive_path)
    
    async def log(self, entry: AuditLogEntry) -> str:
        """
        记录审计日志 / Log audit entry
        
        Args:
            entry: 审计日志条目 / Audit log entry
        
        Returns:
            str: 日志ID / Log ID
        """
        if not entry.id:
            entry.id = str(uuid4())
        
        self._logs.append(entry)
        return entry.id
    
    async def query(
        self,
        filter: Optional[AuditLogFilter] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """
        查询审计日志 / Query audit logs
        
        Args:
            filter: 过滤条件 / Filter conditions
            page: 页码 / Page number
            page_size: 每页数量 / Page size
        
        Returns:
            Dict[str, Any]: 查询结果 / Query result
        """
        filtered_logs = self._apply_filter(self._logs, filter)
        
        # 按时间倒序排序 / Sort by time descending
        filtered_logs.sort(key=lambda x: x.timestamp, reverse=True)
        
        # 分页 / Pagination
        total = len(filtered_logs)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        page_logs = filtered_logs[start_idx:end_idx]
        
        return {
            "items": [log.model_dump() for log in page_logs],
            "total": total,
            "page": page,
            "page_size": page_size,
            "has_next": end_idx < total,
            "has_prev": page > 1
        }
    
    def _apply_filter(
        self, 
        logs: List[AuditLogEntry], 
        filter: Optional[AuditLogFilter]
    ) -> List[AuditLogEntry]:
        """
        应用过滤条件 / Apply filter conditions
        """
        if filter is None:
            return logs.copy()
        
        result = logs.copy()
        
        if filter.event_types:
            event_type_values = [et.value if isinstance(et, AuditEventType) else et for et in filter.event_types]
            result = [log for log in result if log.event_type in event_type_values]
        
        if filter.user_ids:
            result = [log for log in result if log.user_id in filter.user_ids]
        
        if filter.resource_types:
            result = [log for log in result if log.resource_type in filter.resource_types]
        
        if filter.start_time:
            result = [log for log in result if log.timestamp >= filter.start_time]
        
        if filter.end_time:
            result = [log for log in result if log.timestamp <= filter.end_time]
        
        if filter.result:
            result = [log for log in result if log.result == filter.result]
        
        return result
    
    async def export(self, config: AuditExportConfig) -> str:
        """
        导出审计日志 / Export audit logs
        
        Args:
            config: 导出配置 / Export configuration
        
        Returns:
            str: 导出的数据 / Exported data
        """
        filtered_logs = self._apply_filter(self._logs, config.filter)
        
        # 限制记录数 / Limit records
        if len(filtered_logs) > config.max_records:
            filtered_logs = filtered_logs[:config.max_records]
        
        if config.format == "csv":
            return self._export_csv(filtered_logs, config.include_details)
        else:
            return self._export_json(filtered_logs, config.include_details)
    
    def _export_csv(self, logs: List[AuditLogEntry], include_details: bool) -> str:
        """
        导出为CSV格式 / Export as CSV format
        """
        import io
        output = io.StringIO()
        
        fieldnames = [
            "id", "event_type", "user_id", "resource_type", 
            "resource_id", "action", "result", "ip_address", 
            "duration_ms", "timestamp"
        ]
        if include_details:
            fieldnames.append("details")
        
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        
        for log in logs:
            row = {
                "id": log.id,
                "event_type": log.event_type,
                "user_id": log.user_id,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "action": log.action,
                "result": log.result,
                "ip_address": log.ip_address,
                "duration_ms": log.duration_ms,
                "timestamp": log.timestamp.isoformat()
            }
            if include_details:
                row["details"] = json.dumps(log.details)
            writer.writerow(row)
        
        return output.getvalue()
    
    def _export_json(self, logs: List[AuditLogEntry], include_details: bool) -> str:
        """
        导出为JSON格式 / Export as JSON format
        """
        data = []
        for log in logs:
            entry = log.model_dump(mode="json")
            if not include_details:
                entry.pop("details", None)
            data.append(entry)
        
        return json.dumps(data, indent=2, default=str)
    
    async def archive_old_logs(self) -> Dict[str, Any]:
        """
        归档旧日志 / Archive old logs
        
        将超过保留期限的日志归档到冷存储
        Archive logs exceeding retention period to cold storage
        
        Returns:
            Dict[str, Any]: 归档结果 / Archive result
        """
        cutoff_date = datetime.utcnow() - timedelta(days=self.retention_config.retention_days)
        
        # 分离旧日志和新日志 / Separate old and new logs
        old_logs = [log for log in self._logs if log.timestamp < cutoff_date]
        new_logs = [log for log in self._logs if log.timestamp >= cutoff_date]
        
        if not old_logs:
            return {
                "archived_count": 0,
                "archive_file": None,
                "message": "没有需要归档的日志 / No logs to archive"
            }
        
        # 创建归档目录 / Create archive directory
        self._archive_path.mkdir(parents=True, exist_ok=True)
        
        # 生成归档文件名 / Generate archive filename
        archive_filename = f"audit_archive_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
        
        if self.retention_config.compress:
            archive_file = self._archive_path / f"{archive_filename}.json.gz"
            # 压缩归档 / Compressed archive
            with gzip.open(archive_file, "wt", encoding="utf-8") as f:
                json.dump(
                    [log.model_dump(mode="json") for log in old_logs],
                    f,
                    indent=2,
                    default=str
                )
        else:
            archive_file = self._archive_path / f"{archive_filename}.json"
            # 普通归档 / Normal archive
            with open(archive_file, "w", encoding="utf-8") as f:
                json.dump(
                    [log.model_dump(mode="json") for log in old_logs],
                    f,
                    indent=2,
                    default=str
                )
        
        # 更新内存中的日志 / Update in-memory logs
        self._logs = new_logs
        
        return {
            "archived_count": len(old_logs),
            "archive_file": str(archive_file),
            "remaining_count": len(new_logs),
            "message": f"已归档 {len(old_logs)} 条日志 / Archived {len(old_logs)} logs"
        }
    
    async def delete_old_logs(self, force: bool = False) -> Dict[str, Any]:
        """
        删除旧日志 / Delete old logs
        
        Args:
            force: 是否强制删除（不归档） / Force delete without archiving
        
        Returns:
            Dict[str, Any]: 删除结果 / Delete result
        """
        if self.retention_config.archive_before_delete and not force:
            # 先归档 / Archive first
            archive_result = await self.archive_old_logs()
            return {
                "deleted_count": archive_result["archived_count"],
                "archived": True,
                "archive_file": archive_result.get("archive_file"),
                "message": archive_result["message"]
            }
        
        # 直接删除 / Direct delete
        cutoff_date = datetime.utcnow() - timedelta(days=self.retention_config.retention_days)
        old_count = len([log for log in self._logs if log.timestamp < cutoff_date])
        self._logs = [log for log in self._logs if log.timestamp >= cutoff_date]
        
        return {
            "deleted_count": old_count,
            "archived": False,
            "archive_file": None,
            "message": f"已删除 {old_count} 条日志 / Deleted {old_count} logs"
        }
    
    async def get_stats(
        self, 
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        获取审计统计 / Get audit statistics
        
        Args:
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
        
        Returns:
            Dict[str, Any]: 统计结果 / Statistics result
        """
        filter = AuditLogFilter(start_time=start_time, end_time=end_time)
        filtered_logs = self._apply_filter(self._logs, filter)
        
        # 按事件类型统计 / Count by event type
        by_event_type: Dict[str, int] = {}
        for log in filtered_logs:
            event_type = log.event_type
            by_event_type[event_type] = by_event_type.get(event_type, 0) + 1
        
        # 按用户统计 / Count by user
        by_user: Dict[str, int] = {}
        for log in filtered_logs:
            if log.user_id:
                by_user[log.user_id] = by_user.get(log.user_id, 0) + 1
        
        # 按结果统计 / Count by result
        by_result: Dict[str, int] = {}
        for log in filtered_logs:
            by_result[log.result] = by_result.get(log.result, 0) + 1
        
        return {
            "total_events": len(filtered_logs),
            "by_event_type": by_event_type,
            "by_user": by_user,
            "by_result": by_result,
            "time_range": {
                "start": (start_time or datetime.min).isoformat(),
                "end": (end_time or datetime.utcnow()).isoformat()
            }
        }
