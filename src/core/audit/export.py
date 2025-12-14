"""
审计日志导出服务 / Audit Log Export Service

提供审计日志的导出功能
Provides export functionality for audit logs
"""
import csv
import io
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from .repository import AuditRepositoryInterface, AuditLogRecord, QueryParams
from .masking import DataMaskingService, masking_service
from .exceptions import ExportError


class ExportTask:
    """
    导出任务 / Export task
    
    表示一个导出任务的状态
    Represents the state of an export task
    """
    
    def __init__(
        self,
        export_id: str,
        format: str,
        query_params: Dict[str, Any],
    ):
        """
        初始化导出任务 / Initialize export task
        
        Args:
            export_id: 导出任务ID / Export task ID
            format: 导出格式 / Export format
            query_params: 查询参数 / Query parameters
        """
        self.export_id = export_id
        self.format = format
        self.query_params = query_params
        self.status = "pending"
        self.progress = 0
        self.result_path: Optional[str] = None
        self.error: Optional[str] = None
        self.created_at = datetime.utcnow()
        self.completed_at: Optional[datetime] = None


class AuditExportService:
    """
    审计日志导出服务 / Audit log export service
    
    提供CSV和Excel格式的导出功能
    Provides CSV and Excel format export functionality
    """
    
    def __init__(
        self,
        repository: AuditRepositoryInterface,
        masking: Optional[DataMaskingService] = None,
    ):
        """
        初始化导出服务 / Initialize export service
        
        Args:
            repository: 审计仓库 / Audit repository
            masking: 脱敏服务 / Masking service
        """
        self._repository = repository
        self._masking = masking or masking_service
        self._tasks: Dict[str, ExportTask] = {}
    
    async def create_export_task(
        self,
        format: str,
        event_type: Optional[str] = None,
        user_id: Optional[UUID] = None,
        resource_type: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        include_details: bool = False,
        mask_sensitive: bool = True,
    ) -> str:
        """
        创建导出任务 / Create export task
        
        Args:
            format: 导出格式 (csv, excel) / Export format
            event_type: 事件类型 / Event type
            user_id: 用户ID / User ID
            resource_type: 资源类型 / Resource type
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            include_details: 是否包含详情 / Include details
            mask_sensitive: 是否脱敏 / Mask sensitive data
        
        Returns:
            str: 导出任务ID / Export task ID
        """
        export_id = str(uuid4())
        
        task = ExportTask(
            export_id=export_id,
            format=format,
            query_params={
                "event_type": event_type,
                "user_id": str(user_id) if user_id else None,
                "resource_type": resource_type,
                "start_time": start_time.isoformat() if start_time else None,
                "end_time": end_time.isoformat() if end_time else None,
                "include_details": include_details,
                "mask_sensitive": mask_sensitive,
            },
        )
        
        self._tasks[export_id] = task
        
        return export_id
    
    async def export_to_csv(
        self,
        logs: List[AuditLogRecord],
        include_details: bool = False,
        mask_sensitive: bool = True,
    ) -> str:
        """
        导出为CSV格式 / Export to CSV format
        
        Args:
            logs: 日志列表 / Log list
            include_details: 是否包含详情 / Include details
            mask_sensitive: 是否脱敏 / Mask sensitive data
        
        Returns:
            str: CSV内容 / CSV content
        """
        output = io.StringIO()
        
        # 定义字段 / Define fields
        fields = [
            "id", "event_type", "timestamp", "trace_id", "request_id",
            "service_name", "user_id", "operation_type", "resource_type",
            "resource_id", "success", "error_code", "error_message", "ip_address",
        ]
        
        if include_details:
            fields.append("details")
        
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        
        for log in logs:
            row = self._record_to_dict(log, include_details)
            
            if mask_sensitive:
                row = self._masking.mask_dict(row)
            
            writer.writerow(row)
        
        return output.getvalue()
    
    async def get_task_status(self, export_id: str) -> Optional[ExportTask]:
        """
        获取任务状态 / Get task status
        
        Args:
            export_id: 导出任务ID / Export task ID
        
        Returns:
            Optional[ExportTask]: 导出任务 / Export task
        """
        return self._tasks.get(export_id)
    
    def _record_to_dict(
        self,
        record: AuditLogRecord,
        include_details: bool = False,
    ) -> Dict[str, Any]:
        """
        将记录转换为字典 / Convert record to dictionary
        
        Args:
            record: 审计日志记录 / Audit log record
            include_details: 是否包含详情 / Include details
        
        Returns:
            Dict[str, Any]: 字典 / Dictionary
        """
        data = {
            "id": str(record.id),
            "event_type": record.event_type,
            "timestamp": record.timestamp.isoformat() if record.timestamp else "",
            "trace_id": record.trace_id,
            "request_id": record.request_id,
            "service_name": record.service_name,
            "user_id": str(record.user_id) if record.user_id else "",
            "operation_type": record.operation_type or "",
            "resource_type": record.resource_type or "",
            "resource_id": record.resource_id or "",
            "success": str(record.success),
            "error_code": record.error_code or "",
            "error_message": record.error_message or "",
            "ip_address": record.ip_address or "",
        }
        
        if include_details and record.details:
            data["details"] = str(record.details)
        
        return data
