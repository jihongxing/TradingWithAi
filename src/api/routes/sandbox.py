"""
代码沙箱API路由 / Code Sandbox API Routes

提供代码静态分析和安全执行的API端点
Provides API endpoints for code static analysis and secure execution
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from src.core.security.sandbox import CodeSandbox, SandboxConfig


router = APIRouter(prefix="/sandbox", tags=["sandbox"])

# 全局沙箱实例 / Global sandbox instance
_sandbox: Optional[CodeSandbox] = None


def get_sandbox() -> CodeSandbox:
    """获取沙箱实例 / Get sandbox instance"""
    global _sandbox
    if _sandbox is None:
        _sandbox = CodeSandbox(SandboxConfig())
    return _sandbox


# ============================================================================
# Request/Response Schemas / 请求响应模型
# ============================================================================

class AnalyzeRequest(BaseModel):
    """
    代码分析请求 / Code Analysis Request
    """
    code: str = Field(..., description="要分析的代码 / Code to analyze")


class ViolationResponse(BaseModel):
    """
    违规响应 / Violation Response
    """
    rule_id: str = Field(..., description="规则ID / Rule ID")
    severity: str = Field(..., description="严重程度 / Severity")
    message: str = Field(..., description="违规描述 / Violation description")
    line_number: Optional[int] = Field(None, description="行号 / Line number")
    code_snippet: Optional[str] = Field(None, description="代码片段 / Code snippet")


class AnalyzeResponse(BaseModel):
    """
    代码分析响应 / Code Analysis Response
    """
    success: bool = Field(..., description="是否成功 / Whether successful")
    code: int = Field(default=200, description="状态码 / Status code")
    message: str = Field(default="分析完成", description="消息 / Message")
    data: Dict[str, Any] = Field(default_factory=dict, description="分析结果 / Analysis result")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="请求ID / Request ID")


class ExecuteRequest(BaseModel):
    """
    代码执行请求 / Code Execution Request
    """
    code: str = Field(..., description="要执行的代码 / Code to execute")
    inputs: Dict[str, Any] = Field(default_factory=dict, description="输入参数 / Input parameters")
    timeout_seconds: int = Field(default=60, ge=1, le=300, description="超时时间(秒) / Timeout in seconds")
    memory_limit_mb: int = Field(default=512, ge=64, le=4096, description="内存限制(MB) / Memory limit in MB")


class ExecuteResponse(BaseModel):
    """
    代码执行响应 / Code Execution Response
    """
    success: bool = Field(..., description="是否成功 / Whether successful")
    code: int = Field(default=200, description="状态码 / Status code")
    message: str = Field(default="执行完成", description="消息 / Message")
    data: Dict[str, Any] = Field(default_factory=dict, description="执行结果 / Execution result")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="请求ID / Request ID")


class StatusResponse(BaseModel):
    """
    沙箱状态响应 / Sandbox Status Response
    """
    success: bool = Field(default=True, description="是否成功 / Whether successful")
    code: int = Field(default=200, description="状态码 / Status code")
    message: str = Field(default="获取成功", description="消息 / Message")
    data: Dict[str, Any] = Field(default_factory=dict, description="状态数据 / Status data")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳 / Timestamp")
    request_id: str = Field(default_factory=lambda: str(uuid4()), description="请求ID / Request ID")


# ============================================================================
# API Endpoints / API端点
# ============================================================================

@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_code(request: AnalyzeRequest, req: Request) -> AnalyzeResponse:
    """
    静态分析代码 / Static analysis of code
    
    对提交的代码进行安全静态分析，检测危险模式
    Perform security static analysis on submitted code, detect dangerous patterns
    
    Args:
        request: 分析请求 / Analysis request
        req: FastAPI请求对象 / FastAPI request object
    
    Returns:
        AnalyzeResponse: 分析结果 / Analysis result
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        sandbox = get_sandbox()
        result = await sandbox.analyze(request.code)
        
        violations = [
            ViolationResponse(
                rule_id=v.rule_id,
                severity=v.severity,
                message=v.message,
                line_number=v.line_number,
                code_snippet=v.code_snippet
            ).model_dump()
            for v in result.violations
        ]
        
        return AnalyzeResponse(
            success=True,
            code=200,
            message="分析完成 / Analysis completed",
            data={
                "is_safe": result.is_safe,
                "violations": violations,
                "code_hash": result.code_hash,
                "analyzed_at": result.analyzed_at.isoformat(),
                "high_severity_count": result.high_severity_count,
                "medium_severity_count": result.medium_severity_count,
                "low_severity_count": result.low_severity_count
            },
            request_id=request_id
        )
        
    except Exception as e:
        return AnalyzeResponse(
            success=False,
            code=500,
            message=f"分析失败 / Analysis failed: {str(e)}",
            data={},
            request_id=request_id
        )


@router.post("/execute", response_model=ExecuteResponse)
async def execute_code(request: ExecuteRequest, req: Request) -> ExecuteResponse:
    """
    在沙箱中执行代码 / Execute code in sandbox
    
    在安全隔离的环境中执行代码，返回执行结果
    Execute code in a secure isolated environment, return execution result
    
    Args:
        request: 执行请求 / Execution request
        req: FastAPI请求对象 / FastAPI request object
    
    Returns:
        ExecuteResponse: 执行结果 / Execution result
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    try:
        sandbox = get_sandbox()
        result = await sandbox.execute(
            code=request.code,
            context=request.inputs,
            timeout=request.timeout_seconds
        )
        
        if result.success:
            return ExecuteResponse(
                success=True,
                code=200,
                message="执行成功 / Execution successful",
                data={
                    "output": result.output,
                    "execution_time": result.execution_time
                },
                request_id=request_id
            )
        else:
            return ExecuteResponse(
                success=False,
                code=422,
                message=result.error or "执行失败 / Execution failed",
                data={
                    "violations": [v.model_dump() for v in result.violations] if result.violations else []
                },
                request_id=request_id
            )
            
    except Exception as e:
        return ExecuteResponse(
            success=False,
            code=500,
            message=f"执行错误 / Execution error: {str(e)}",
            data={},
            request_id=request_id
        )


@router.get("/status", response_model=StatusResponse)
async def get_sandbox_status(req: Request) -> StatusResponse:
    """
    获取沙箱状态 / Get sandbox status
    
    返回沙箱的当前状态，包括配置和资源使用情况
    Return current sandbox status including configuration and resource usage
    
    Args:
        req: FastAPI请求对象 / FastAPI request object
    
    Returns:
        StatusResponse: 状态响应 / Status response
    """
    request_id = req.headers.get("X-Request-ID", str(uuid4()))
    
    sandbox = get_sandbox()
    
    return StatusResponse(
        success=True,
        code=200,
        message="获取成功 / Retrieved successfully",
        data={
            "config": {
                "max_execution_time": sandbox.config.max_execution_time,
                "max_memory_mb": sandbox.config.max_memory_mb,
                "use_docker": sandbox.config.use_docker,
                "docker_image": sandbox.config.docker_image
            },
            "allowed_modules": sandbox.config.allowed_modules,
            "forbidden_modules": sandbox.config.forbidden_modules[:10],  # 只返回前10个
            "status": "ready"
        },
        request_id=request_id
    )
