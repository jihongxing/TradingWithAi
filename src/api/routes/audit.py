"""
审计日志API路由 / Audit Log API Routes

提供审计日志查询和导出的API端点
Provides API endpoints for audit log query and export
"""
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import uuid4
import json
import csv
import io

from fastapi import APIRouter, HTTPException, Request, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field


router = APIRouter(prefix="/audit", tags=["audit"])


# ============================================================================
# Request/Response Schemas / 请求响应模型
# ============================================================================

class AuditLogEntry(BaseModel):
    """
    审计日志条目 / Audit Log Entry
    """
    id: str = Field(..., description="日志ID / Log ID")
    event_type: str = Field(..., description="事件类型 / Event type")
    user_id: Optional[str] = Field(None, description="用户ID / User ID")
    resource_type: str = Field(..., description="资源类型 / Resource type")
    resource_id: Optional[str] = Field(None, description="资源ID / Resource ID")
    action: str = Field(..., description="操作 / Action")
    details: Dict[str, Any] = Field(default_factory=dict, description="详情 / Details")
    ip_address: Optional[str] = Field(None, description="IP地址 / IP address")
    user_agent: Optional[str] = Field(None, description="用户代理 / User agent")
    timestamp: datetime = Field(..., description="时间戳 / Timestamp")


class AuditQueryResponse(BaseModel):
    """
    审计查询响应 / Audit Query Response
    """
    success: bool = Field(default=True, description="是否成功 / Whether successful")
    code: int = Field(default=200, description="状态码 / Status code")
    message: str = Field(default="获取成功", description="消息 / Message")
    data: Dict[str, Any] = Field(default_factory=dict, description="查询结果 / Query result")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="请求ID / Request ID")


class ExportRequest(BaseModel):
    """
    导出请求 / Export Request
    """
    format: str = Field(default="json", description="导出格式 / Export format (json/csv)")
    start_time: Optional[datetime] = Field(None, description="开始时间 / Start time")
    end_time: Optional[datetime] = Field(None, description="结束时间 / End time")
    event_types: Optional[List[str]] = Field(None, description="事件类型过滤 / Event type filter")
    user_ids: Optional[List[str]] = Field(None, description="用户ID过滤 / User ID filter")


class ExportResponse(BaseModel):
    """
    导出响应 / Export Response
    """
    success: bool = Field(..., description="是否成功 / Whether successful")
    code: int = Field(default=200, description="状态码 / Status code")
    message: str = Field(default="导出成功", description="消息 / Message")
    data: Dict[str, Any] = Field(default_factory=dict, description="导出结果 / Export result")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="请求ID / Request ID")


# ============================================================================
# Mock Data Generator / 模拟数据生成器
# ============================================================================

def generate_mock_audit_logs(
    count: int = 20,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    event_types: Optional[List[str]] = None,
    user_ids: Optional[List[str]] = None
) -> List[AuditLogEntry]:
    """
    生成模拟审计日志 / Generate mock audit logs
    """
    import random
    
    if start_time is None:
        start_time = datetime.utcnow() - timedelta(days=7)
    if end_time is None:
        end_time = datetime.utcnow()
    
    all_event_types = ["secret_access", "secret_create", "secret_update", "secret_delete",
                       "code_execute", "code_analyze", "model_predict", "model_compare"]
    all_user_ids = ["user_001", "user_002", "user_003", "admin_001"]
    all_actions = ["read", "write", "delete", "execute", "analyze"]
    
    if event_types:
        all_event_types = [et for et in all_event_types if et in event_types]
    if user_ids:
        all_user_ids = [uid for uid in all_user_ids if uid in user_ids]
    
    logs = []
    time_range = (end_time - start_time).total_seconds()
    
    for i in range(count):
        log_time = start_time + timedelta(seconds=random.uniform(0, time_range))
        event_type = random.choice(all_event_types) if all_event_types else "unknown"
        
        logs.append(AuditLogEntry(
            id=str(uuid4()),
            event_type=event_type,
            user_id=random.choice(all_user_ids) if all_user_ids else None,
            resource_type=event_type.split("_")[0],
            resource_id=str(uuid4())[:8],
            action=random.choice(all_actions),
            details={
                "source": "api",
                "duration_ms": random.randint(10, 500)
            },
            ip_address=f"192.168.1.{random.randint(1, 255)}",
            user_agent="Mozilla/5.0",
            timestamp=log_time
        ))
    
    # 按时间排序 / Sort by time
    logs.sort(key=lambda x: x.timestamp, reverse=True)
    return logs


# ============================================================================
# API Endpoints / API端点
# ============================================================================

@router.get("/secrets", response_model=AuditQueryResponse)
async def query_secret_audit_logs(
    req: Request,
    user_id: Optional[str] = Query(None, description="用户ID过滤 / User ID filter"),
    start_time: Optional[datetime] = Query(None, description="开始时间 / Start time"),
    end_time: Optional[datetime] = Query(None, description="结束时间 / End time"),
    operation: Optional[str] = Query(None, description="操作类型 / Operation type"),
    page: int = Query(1, ge=1, description="页码 / Page number"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量 / Page size")
) -> AuditQueryResponse:
    """
    查询密钥访问审计日志 / Query secret access audit logs
    
    支持按用户、时间范围、操作类型过滤
    Supports filtering by user, time range, operation type
    
    Args:
        req: FastAPI请求对象 / FastAPI request object
        user_id: 用户ID过滤 / User ID filter
        start_time: 开始时间 / Start time
        end_time: 结束时间 / End time
        operation: 操作类型 / Operation type
        page: 页码 / Page number
        page_size: 每页数量 / Page size
    
    Returns:
        AuditQueryResponse: 查询结果 / Query result
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        # 生成模拟数据 / Generate mock data
        event_types = ["secret_access", "secret_create", "secret_update", "secret_delete"]
        if operation:
            event_types = [f"secret_{operation}"]
        
        user_ids = [user_id] if user_id else None
        
        all_logs = generate_mock_audit_logs(
            count=100,
            start_time=start_time,
            end_time=end_time,
            event_types=event_types,
            user_ids=user_ids
        )
        
        # 分页 / Pagination
        total = len(all_logs)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        page_logs = all_logs[start_idx:end_idx]
        
        return AuditQueryResponse(
            success=True,
            code=200,
            message="获取成功 / Retrieved successfully",
            data={
                "items": [log.model_dump() for log in page_logs],
                "total": total,
                "page": page,
                "page_size": page_size,
                "has_next": end_idx < total,
                "has_prev": page > 1
            },
            request_id=request_id
        )
        
    except Exception as e:
        return AuditQueryResponse(
            success=False,
            code=500,
            message=f"查询失败 / Query failed: {str(e)}",
            data={},
            request_id=request_id
        )


@router.get("/executions", response_model=AuditQueryResponse)
async def query_execution_audit_logs(
    req: Request,
    user_id: Optional[str] = Query(None, description="用户ID过滤 / User ID filter"),
    start_time: Optional[datetime] = Query(None, description="开始时间 / Start time"),
    end_time: Optional[datetime] = Query(None, description="结束时间 / End time"),
    result: Optional[str] = Query(None, description="执行结果 / Execution result"),
    page: int = Query(1, ge=1, description="页码 / Page number"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量 / Page size")
) -> AuditQueryResponse:
    """
    查询代码执行审计日志 / Query code execution audit logs
    
    支持按用户、时间范围、执行结果过滤
    Supports filtering by user, time range, execution result
    
    Args:
        req: FastAPI请求对象 / FastAPI request object
        user_id: 用户ID过滤 / User ID filter
        start_time: 开始时间 / Start time
        end_time: 结束时间 / End time
        result: 执行结果 / Execution result
        page: 页码 / Page number
        page_size: 每页数量 / Page size
    
    Returns:
        AuditQueryResponse: 查询结果 / Query result
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        # 生成模拟数据 / Generate mock data
        event_types = ["code_execute", "code_analyze"]
        user_ids = [user_id] if user_id else None
        
        all_logs = generate_mock_audit_logs(
            count=100,
            start_time=start_time,
            end_time=end_time,
            event_types=event_types,
            user_ids=user_ids
        )
        
        # 分页 / Pagination
        total = len(all_logs)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        page_logs = all_logs[start_idx:end_idx]
        
        return AuditQueryResponse(
            success=True,
            code=200,
            message="获取成功 / Retrieved successfully",
            data={
                "items": [log.model_dump() for log in page_logs],
                "total": total,
                "page": page,
                "page_size": page_size,
                "has_next": end_idx < total,
                "has_prev": page > 1
            },
            request_id=request_id
        )
        
    except Exception as e:
        return AuditQueryResponse(
            success=False,
            code=500,
            message=f"查询失败 / Query failed: {str(e)}",
            data={},
            request_id=request_id
        )


@router.post("/export", response_model=ExportResponse)
async def export_audit_logs(request: ExportRequest, req: Request) -> ExportResponse:
    """
    导出审计日志 / Export audit logs
    
    支持JSON和CSV格式导出
    Supports JSON and CSV format export
    
    Args:
        request: 导出请求 / Export request
        req: FastAPI请求对象 / FastAPI request object
    
    Returns:
        ExportResponse: 导出响应 / Export response
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        # 生成模拟数据 / Generate mock data
        logs = generate_mock_audit_logs(
            count=50,
            start_time=request.start_time,
            end_time=request.end_time,
            event_types=request.event_types,
            user_ids=request.user_ids
        )
        
        if request.format == "csv":
            # 生成CSV / Generate CSV
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=[
                "id", "event_type", "user_id", "resource_type", 
                "resource_id", "action", "ip_address", "timestamp"
            ])
            writer.writeheader()
            for log in logs:
                writer.writerow({
                    "id": log.id,
                    "event_type": log.event_type,
                    "user_id": log.user_id,
                    "resource_type": log.resource_type,
                    "resource_id": log.resource_id,
                    "action": log.action,
                    "ip_address": log.ip_address,
                    "timestamp": log.timestamp.isoformat()
                })
            
            export_data = output.getvalue()
            content_type = "text/csv"
        else:
            # 生成JSON / Generate JSON
            export_data = json.dumps(
                [log.model_dump(mode="json") for log in logs],
                indent=2,
                default=str
            )
            content_type = "application/json"
        
        return ExportResponse(
            success=True,
            code=200,
            message="导出成功 / Export successful",
            data={
                "format": request.format,
                "record_count": len(logs),
                "content_type": content_type,
                "export_time": datetime.utcnow().isoformat(),
                "download_url": f"/api/v1/audit/download/{request_id}"
            },
            request_id=request_id
        )
        
    except Exception as e:
        return ExportResponse(
            success=False,
            code=500,
            message=f"导出失败 / Export failed: {str(e)}",
            data={},
            request_id=request_id
        )


@router.get("/stats", response_model=AuditQueryResponse)
async def get_audit_stats(
    req: Request,
    start_time: Optional[datetime] = Query(None, description="开始时间 / Start time"),
    end_time: Optional[datetime] = Query(None, description="结束时间 / End time")
) -> AuditQueryResponse:
    """
    获取审计统计 / Get audit statistics
    
    返回审计日志的统计信息
    Return audit log statistics
    
    Args:
        req: FastAPI请求对象 / FastAPI request object
        start_time: 开始时间 / Start time
        end_time: 结束时间 / End time
    
    Returns:
        AuditQueryResponse: 统计结果 / Statistics result
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        # 生成模拟统计 / Generate mock statistics
        import random
        
        return AuditQueryResponse(
            success=True,
            code=200,
            message="获取成功 / Retrieved successfully",
            data={
                "total_events": random.randint(1000, 5000),
                "by_event_type": {
                    "secret_access": random.randint(200, 500),
                    "secret_create": random.randint(50, 100),
                    "secret_update": random.randint(30, 80),
                    "secret_delete": random.randint(10, 30),
                    "code_execute": random.randint(300, 800),
                    "code_analyze": random.randint(200, 500),
                    "model_predict": random.randint(100, 300),
                    "model_compare": random.randint(20, 50)
                },
                "by_user": {
                    "user_001": random.randint(200, 500),
                    "user_002": random.randint(150, 400),
                    "user_003": random.randint(100, 300),
                    "admin_001": random.randint(50, 150)
                },
                "time_range": {
                    "start": (start_time or datetime.utcnow() - timedelta(days=7)).isoformat(),
                    "end": (end_time or datetime.utcnow()).isoformat()
                }
            },
            request_id=request_id
        )
        
    except Exception as e:
        return AuditQueryResponse(
            success=False,
            code=500,
            message=f"获取统计失败 / Failed to get stats: {str(e)}",
            data={},
            request_id=request_id
        )
