"""
合规审计API路由 / Compliance Audit API Routes

实现审计日志、决策血缘、合规报告等端点。
Implements audit logs, decision lineage, and compliance report endpoints.
"""
from datetime import datetime
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from src.api.schemas.common import ApiResponse, PaginatedResponse
from src.services.compliance_service.models import (
    AuditEventType,
    DataCategory,
    RetentionAction,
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
    LegalHoldActiveError,
)


# =============================================================================
# Pydantic Schemas / 请求响应模型
# =============================================================================

class AuditRecordResponse(BaseModel):
    """审计记录响应 / Audit Record Response"""
    record_id: str
    event_type: str
    resource_type: str
    resource_id: str
    user_id: str
    user_ip: Optional[str]
    success: bool
    timestamp: datetime
    hash: str


class LineageResponse(BaseModel):
    """血缘响应 / Lineage Response"""
    lineage_id: str
    trade_id: str
    signal_id: str
    signal_source: str
    risk_check_id: Optional[str]
    approval_id: Optional[str]
    order_id: str
    steps: List[dict]
    hash: str


class LineageTrackRequest(BaseModel):
    """血缘追踪请求 / Lineage Track Request"""
    step_type: str = Field(..., description="步骤类型 / Step type")
    signal_id: Optional[str] = Field(None, description="信号ID / Signal ID")
    signal_source: Optional[str] = Field(None, description="信号来源 / Signal source")
    risk_check_id: Optional[str] = Field(None, description="风控检查ID / Risk check ID")
    approval_id: Optional[str] = Field(None, description="审批ID / Approval ID")
    order_id: Optional[str] = Field(None, description="订单ID / Order ID")
    details: Optional[dict] = Field(None, description="详细信息 / Details")


class ReportGenerateRequest(BaseModel):
    """生成报告请求 / Generate Report Request"""
    template_id: str = Field(..., description="模板ID / Template ID")
    period_start: datetime = Field(..., description="开始时间 / Start time")
    period_end: datetime = Field(..., description="结束时间 / End time")


class ReportResponse(BaseModel):
    """报告响应 / Report Response"""
    report_id: str
    report_type: str
    template_id: str
    period_start: datetime
    period_end: datetime
    status: str
    generated_at: datetime


class ReportCompareResponse(BaseModel):
    """报告比较响应 / Report Compare Response"""
    report_1_id: str
    report_2_id: str
    changes: List[dict]
    anomalies: List[dict]
    compared_at: str


class RetentionPolicyCreateRequest(BaseModel):
    """创建保留策略请求 / Create Retention Policy Request"""
    name: str = Field(..., description="策略名称 / Policy name")
    data_category: str = Field(..., description="数据类别 / Data category")
    retention_days: int = Field(180, description="保留天数 / Retention days")
    archive_after_days: int = Field(90, description="归档天数 / Archive after days")
    action_on_expiry: str = Field("archive", description="到期操作 / Action on expiry")


class LegalHoldRequest(BaseModel):
    """法律保留请求 / Legal Hold Request"""
    resource_ids: List[str] = Field(..., description="资源ID列表 / Resource IDs")
    hold: bool = Field(..., description="是否保留 / Whether to hold")


class RetentionStatusResponse(BaseModel):
    """保留状态响应 / Retention Status Response"""
    resource_id: str
    legal_hold: bool
    archived: bool
    scheduled_actions: List[dict]


# =============================================================================
# Routers / 路由器
# =============================================================================

compliance_audit_router = APIRouter(
    prefix="/api/v1/audit", 
    tags=["合规审计 / Compliance Audit"]
)
lineage_router = APIRouter(
    prefix="/api/v1/lineage", 
    tags=["决策血缘 / Decision Lineage"]
)
compliance_report_router = APIRouter(
    prefix="/api/v1/compliance", 
    tags=["合规报告 / Compliance Reports"]
)
retention_router = APIRouter(
    prefix="/api/v1/retention", 
    tags=["数据保留 / Data Retention"]
)


# =============================================================================
# Service Dependencies / 服务依赖
# =============================================================================

_audit_service: Optional[AuditService] = None
_lineage_service: Optional[LineageService] = None
_retention_service: Optional[RetentionService] = None
_report_service: Optional[ComplianceReportService] = None


def get_audit_service() -> AuditService:
    """获取审计服务 / Get audit service"""
    global _audit_service
    if _audit_service is None:
        _audit_service = AuditService()
    return _audit_service


def get_lineage_service() -> LineageService:
    """获取血缘服务 / Get lineage service"""
    global _lineage_service
    if _lineage_service is None:
        _lineage_service = LineageService()
    return _lineage_service


def get_retention_service() -> RetentionService:
    """获取保留服务 / Get retention service"""
    global _retention_service
    if _retention_service is None:
        _retention_service = RetentionService()
    return _retention_service


def get_report_service() -> ComplianceReportService:
    """获取报告服务 / Get report service"""
    global _report_service
    if _report_service is None:
        _report_service = ComplianceReportService()
    return _report_service


# =============================================================================
# Audit Routes / 审计路由
# =============================================================================

@compliance_audit_router.get(
    "/logs",
    response_model=ApiResponse[List[AuditRecordResponse]],
    summary="查询审计日志 / Query Audit Logs",
)
async def query_audit_logs(
    user_id: Optional[str] = Query(None, description="用户ID / User ID"),
    event_type: Optional[str] = Query(None, description="事件类型 / Event type"),
    resource_type: Optional[str] = Query(None, description="资源类型 / Resource type"),
    resource_id: Optional[str] = Query(None, description="资源ID / Resource ID"),
    start_time: Optional[datetime] = Query(None, description="开始时间 / Start time"),
    end_time: Optional[datetime] = Query(None, description="结束时间 / End time"),
    success: Optional[bool] = Query(None, description="是否成功 / Success"),
    page: int = Query(1, ge=1, description="页码 / Page"),
    page_size: int = Query(20, ge=1, le=100, description="每页大小 / Page size"),
    service: AuditService = Depends(get_audit_service),
):
    """
    查询审计日志 / Query Audit Logs
    
    支持按用户、事件类型、资源、时间范围过滤。
    Supports filtering by user, event type, resource, and time range.
    """
    filters = {}
    if user_id:
        filters["user_id"] = user_id
    if event_type:
        filters["event_type"] = event_type
    if resource_type:
        filters["resource_type"] = resource_type
    if resource_id:
        filters["resource_id"] = resource_id
    if start_time:
        filters["start_time"] = start_time
    if end_time:
        filters["end_time"] = end_time
    if success is not None:
        filters["success"] = success
    
    records = await service.query(filters, page, page_size)
    
    items = [
        AuditRecordResponse(
            record_id=r.record_id,
            event_type=r.event_type.value,
            resource_type=r.resource_type,
            resource_id=r.resource_id,
            user_id=r.user_id,
            user_ip=r.user_ip,
            success=r.success,
            timestamp=r.timestamp,
            hash=r.hash,
        )
        for r in records
    ]
    
    return ApiResponse.success_response(
        data=items,
        message="获取成功 / Retrieved successfully",
    )


@compliance_audit_router.get(
    "/export",
    summary="导出审计日志 / Export Audit Logs",
)
async def export_audit_logs(
    format: str = Query("json", pattern=r"^(json|csv)$", description="导出格式 / Format"),
    user_id: Optional[str] = Query(None, description="用户ID / User ID"),
    event_type: Optional[str] = Query(None, description="事件类型 / Event type"),
    start_time: Optional[datetime] = Query(None, description="开始时间 / Start time"),
    end_time: Optional[datetime] = Query(None, description="结束时间 / End time"),
    service: AuditService = Depends(get_audit_service),
):
    """
    导出审计日志 / Export Audit Logs
    """
    filters = {}
    if user_id:
        filters["user_id"] = user_id
    if event_type:
        filters["event_type"] = event_type
    if start_time:
        filters["start_time"] = start_time
    if end_time:
        filters["end_time"] = end_time
    
    data = await service.export(filters, format)
    
    content_type = "text/csv" if format == "csv" else "application/json"
    filename = f"audit_logs_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.{format}"
    
    return Response(
        content=data,
        media_type=content_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# =============================================================================
# Lineage Routes / 血缘路由
# =============================================================================

@lineage_router.post(
    "/{trade_id}/track",
    response_model=ApiResponse[None],
    summary="追踪决策步骤 / Track Decision Step",
)
async def track_step(
    trade_id: str,
    request: LineageTrackRequest,
    service: LineageService = Depends(get_lineage_service),
):
    """
    追踪决策步骤 / Track Decision Step
    """
    step = request.model_dump(exclude_none=True)
    await service.track(trade_id, step)
    
    return ApiResponse.success_response(
        data=None,
        message="追踪成功 / Tracked successfully",
    )


@lineage_router.get(
    "/{trade_id}",
    response_model=ApiResponse[LineageResponse],
    summary="获取决策血缘 / Get Decision Lineage",
)
async def get_lineage(
    trade_id: str,
    service: LineageService = Depends(get_lineage_service),
):
    """
    获取决策血缘 / Get Decision Lineage
    """
    try:
        lineage = await service.get_lineage(trade_id)
        
        return ApiResponse.success_response(
            data=LineageResponse(
                lineage_id=lineage.lineage_id,
                trade_id=lineage.trade_id,
                signal_id=lineage.signal_id,
                signal_source=lineage.signal_source,
                risk_check_id=lineage.risk_check_id,
                approval_id=lineage.approval_id,
                order_id=lineage.order_id,
                steps=lineage.steps,
                hash=lineage.hash,
            ),
            message="获取成功 / Retrieved successfully",
        )
    except LineageNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@lineage_router.get(
    "/{trade_id}/export",
    summary="导出血缘数据 / Export Lineage Data",
)
async def export_lineage(
    trade_id: str,
    format: str = Query("json", description="导出格式 / Format"),
    service: LineageService = Depends(get_lineage_service),
):
    """
    导出血缘数据 / Export Lineage Data
    """
    try:
        data = await service.export_lineage(trade_id, format)
        
        return Response(
            content=data,
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=lineage_{trade_id}.json"},
        )
    except LineageNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


# =============================================================================
# Compliance Report Routes / 合规报告路由
# =============================================================================

@compliance_report_router.post(
    "/reports",
    response_model=ApiResponse[ReportResponse],
    status_code=201,
    summary="生成合规报告 / Generate Compliance Report",
)
async def generate_report(
    request: ReportGenerateRequest,
    generated_by: str = Query("", description="生成者ID / Generator ID"),
    service: ComplianceReportService = Depends(get_report_service),
):
    """
    生成合规报告 / Generate Compliance Report
    """
    try:
        report_id = await service.generate(
            template_id=request.template_id,
            period_start=request.period_start,
            period_end=request.period_end,
            generated_by=generated_by,
        )
        
        report = await service.get_report(report_id)
        
        return ApiResponse.success_response(
            data=ReportResponse(
                report_id=report.report_id,
                report_type=report.report_type,
                template_id=report.template_id,
                period_start=report.period_start,
                period_end=report.period_end,
                status=report.status,
                generated_at=report.generated_at,
            ),
            message="报告生成成功 / Report generated successfully",
            code=201,
        )
    except ReportNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@compliance_report_router.get(
    "/reports/{report_id}",
    response_model=ApiResponse[ReportResponse],
    summary="获取合规报告 / Get Compliance Report",
)
async def get_report(
    report_id: str,
    service: ComplianceReportService = Depends(get_report_service),
):
    """
    获取合规报告 / Get Compliance Report
    """
    report = await service.get_report(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    
    return ApiResponse.success_response(
        data=ReportResponse(
            report_id=report.report_id,
            report_type=report.report_type,
            template_id=report.template_id,
            period_start=report.period_start,
            period_end=report.period_end,
            status=report.status,
            generated_at=report.generated_at,
        ),
        message="获取成功 / Retrieved successfully",
    )


@compliance_report_router.get(
    "/reports/compare",
    response_model=ApiResponse[ReportCompareResponse],
    summary="比较合规报告 / Compare Compliance Reports",
)
async def compare_reports(
    report_id_1: str = Query(..., description="报告1 ID / Report 1 ID"),
    report_id_2: str = Query(..., description="报告2 ID / Report 2 ID"),
    service: ComplianceReportService = Depends(get_report_service),
):
    """
    比较合规报告 / Compare Compliance Reports
    """
    try:
        comparison = await service.compare(report_id_1, report_id_2)
        
        return ApiResponse.success_response(
            data=ReportCompareResponse(**comparison),
            message="比较完成 / Comparison complete",
        )
    except ReportNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


# =============================================================================
# Retention Routes / 保留路由
# =============================================================================

@retention_router.post(
    "/policies",
    response_model=ApiResponse[dict],
    status_code=201,
    summary="创建保留策略 / Create Retention Policy",
)
async def create_retention_policy(
    request: RetentionPolicyCreateRequest,
    service: RetentionService = Depends(get_retention_service),
):
    """
    创建保留策略 / Create Retention Policy
    """
    from src.services.compliance_service.models import RetentionPolicy, DataCategory, RetentionAction
    
    policy = RetentionPolicy(
        name=request.name,
        data_category=DataCategory(request.data_category),
        retention_days=request.retention_days,
        archive_after_days=request.archive_after_days,
        action_on_expiry=RetentionAction(request.action_on_expiry),
    )
    
    policy_id = await service.create_policy(policy)
    
    return ApiResponse.success_response(
        data={"policy_id": policy_id},
        message="策略创建成功 / Policy created successfully",
        code=201,
    )


@retention_router.post(
    "/legal-hold",
    response_model=ApiResponse[None],
    summary="设置法律保留 / Set Legal Hold",
)
async def set_legal_hold(
    request: LegalHoldRequest,
    service: RetentionService = Depends(get_retention_service),
):
    """
    设置法律保留 / Set Legal Hold
    """
    await service.set_legal_hold(request.resource_ids, request.hold)
    
    action = "设置" if request.hold else "释放"
    return ApiResponse.success_response(
        data=None,
        message=f"法律保留{action}成功 / Legal hold {'set' if request.hold else 'released'} successfully",
    )


@retention_router.get(
    "/status/{resource_id}",
    response_model=ApiResponse[RetentionStatusResponse],
    summary="获取保留状态 / Get Retention Status",
)
async def get_retention_status(
    resource_id: str,
    service: RetentionService = Depends(get_retention_service),
):
    """
    获取保留状态 / Get Retention Status
    """
    status = await service.get_retention_status(resource_id)
    
    return ApiResponse.success_response(
        data=RetentionStatusResponse(**status),
        message="获取成功 / Retrieved successfully",
    )
