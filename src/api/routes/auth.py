"""
认证API路由 / Auth API Routes

实现登录、登出、令牌刷新等认证端点
Implements login, logout, token refresh and other auth endpoints
"""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response

from src.api.schemas.common import ApiResponse, PaginatedResponse
from src.api.schemas.auth import (
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest,
    LogoutRequest,
    UserCreate,
    UserUpdate,
    UserResponse,
    RoleAssignRequest,
    AuditLogResponse,
    AuditExportRequest,
)
from src.services.auth_service.models import Role, User
from src.services.auth_service.service import (
    AuthService,
    UserService,
    PermissionService,
    AuditService,
)
from src.services.auth_service.exceptions import (
    AuthenticationError,
    TokenError,
    UserError,
    AccountLockedError,
    AccountDisabledError,
)


# 创建路由器 / Create routers
# Note: prefix is added in main.py, don't add here
# 注意：prefix 在 main.py 中添加，这里不要添加
auth_router = APIRouter(tags=["认证 / Authentication"])
users_router = APIRouter(tags=["用户管理 / User Management"])
audit_router = APIRouter(tags=["审计日志 / Audit Logs"])


# 环境变量控制是否使用数据库 / Environment variable to control database usage
import os
USE_DATABASE = os.getenv("USE_DATABASE", "true").lower() == "true"

# 服务实例 / Service instances
_auth_service = None
_user_service = None
_permission_service: Optional[PermissionService] = None
_audit_service: Optional[AuditService] = None


def get_auth_service():
    """
    获取认证服务 / Get auth service
    
    根据USE_DATABASE环境变量决定使用数据库版或内存版
    Uses database or in-memory version based on USE_DATABASE env var
    """
    global _auth_service
    if _auth_service is None:
        secret_key = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
        if USE_DATABASE:
            from src.services.auth_service.db_service import DbAuthService
            _auth_service = DbAuthService(secret_key=secret_key)
        else:
            _auth_service = AuthService(secret_key=secret_key)
    return _auth_service


def get_user_service():
    """
    获取用户服务 / Get user service
    
    根据USE_DATABASE环境变量决定使用数据库版或内存版
    Uses database or in-memory version based on USE_DATABASE env var
    """
    global _user_service
    if _user_service is None:
        if USE_DATABASE:
            from src.services.auth_service.db_service import DbUserService
            _user_service = DbUserService(get_auth_service())
        else:
            _user_service = UserService(get_auth_service())
    return _user_service


def get_permission_service() -> PermissionService:
    """获取权限服务 / Get permission service"""
    global _permission_service
    if _permission_service is None:
        _permission_service = PermissionService(get_auth_service())
    return _permission_service


def get_audit_service() -> AuditService:
    """获取审计服务 / Get audit service"""
    global _audit_service
    if _audit_service is None:
        _audit_service = AuditService()
    return _audit_service


def _user_to_response(user: User) -> UserResponse:
    """转换User为响应模型 / Convert User to response model"""
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role.value,
        status=user.status.value,
        created_at=user.created_at,
        updated_at=user.updated_at,
        last_login=user.last_login
    )


# ============ 认证路由 / Auth Routes ============

@auth_router.post(
    "/login",
    response_model=ApiResponse[TokenResponse],
    summary="用户登录 / User Login",
    description="验证用户凭证并返回JWT令牌 / Validates credentials and returns JWT tokens"
)
async def login(
    request: LoginRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    用户登录 / User Login
    
    - 验证用户名和密码
    - 返回访问令牌和刷新令牌
    - 5次失败后锁定账户15分钟
    
    Validates username and password, returns access and refresh tokens.
    Account is locked for 15 minutes after 5 failed attempts.
    """
    try:
        token_pair = await auth_service.login(request.username, request.password)
        
        return ApiResponse.success_response(
            data=TokenResponse(
                access_token=token_pair.access_token,
                refresh_token=token_pair.refresh_token,
                token_type=token_pair.token_type,
                expires_in=token_pair.expires_in
            ),
            message="登录成功 / Login successful"
        )
    
    except AccountLockedError as e:
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "code": 401,
                "message": str(e.message),
                "errors": [{"code": "account_locked", "message": str(e.message)}]
            }
        )
    
    except AccountDisabledError as e:
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "code": 401,
                "message": str(e.message),
                "errors": [{"code": "account_disabled", "message": str(e.message)}]
            }
        )
    
    except AuthenticationError as e:
        # 不透露具体错误原因 / Don't reveal specific error reason
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "code": 401,
                "message": "Invalid username or password / 用户名或密码错误",
                "errors": [{"code": "invalid_credentials", "message": "Invalid username or password"}]
            }
        )


@auth_router.post(
    "/logout",
    response_model=ApiResponse[None],
    summary="用户登出 / User Logout",
    description="使刷新令牌失效 / Invalidates refresh token"
)
async def logout(
    request: LogoutRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    用户登出 / User Logout
    
    使刷新令牌失效，用户需要重新登录
    Invalidates refresh token, user needs to login again
    """
    await auth_service.logout(request.refresh_token)
    
    return ApiResponse.success_response(
        data=None,
        message="登出成功 / Logout successful"
    )


@auth_router.post(
    "/refresh",
    response_model=ApiResponse[TokenResponse],
    summary="刷新令牌 / Refresh Token",
    description="使用刷新令牌获取新的访问令牌 / Gets new access token using refresh token"
)
async def refresh_token(
    request: RefreshTokenRequest,
    auth_service: AuthService = Depends(get_auth_service)
):
    """
    刷新令牌 / Refresh Token
    
    使用有效的刷新令牌获取新的令牌对
    Gets new token pair using valid refresh token
    """
    try:
        token_pair = await auth_service.refresh_token(request.refresh_token)
        
        return ApiResponse.success_response(
            data=TokenResponse(
                access_token=token_pair.access_token,
                refresh_token=token_pair.refresh_token,
                token_type=token_pair.token_type,
                expires_in=token_pair.expires_in
            ),
            message="令牌刷新成功 / Token refreshed successfully"
        )
    
    except TokenError as e:
        raise HTTPException(
            status_code=401,
            detail={
                "success": False,
                "code": 401,
                "message": str(e.message),
                "errors": [{"code": "token_error", "message": str(e.message)}]
            }
        )


# ============ 用户路由 / User Routes ============

@users_router.post(
    "",
    response_model=ApiResponse[UserResponse],
    status_code=201,
    summary="创建用户 / Create User",
    description="创建新用户 / Creates a new user"
)
async def create_user(
    request: UserCreate,
    user_service: UserService = Depends(get_user_service)
):
    """
    创建用户 / Create User
    
    创建新用户，密码将被哈希存储
    Creates new user, password will be hashed
    """
    try:
        role = Role(request.role) if request.role else Role.RESEARCHER
        user = await user_service.create_user(
            username=request.username,
            email=request.email,
            password=request.password,
            role=role
        )
        
        return ApiResponse.success_response(
            data=_user_to_response(user),
            message="用户创建成功 / User created successfully",
            code=201
        )
    
    except UserError as e:
        raise HTTPException(
            status_code=409,
            detail={
                "success": False,
                "code": 409,
                "message": str(e.message),
                "errors": [{"code": "user_exists", "message": str(e.message)}]
            }
        )


@users_router.get(
    "",
    response_model=ApiResponse[PaginatedResponse[UserResponse]],
    summary="列出用户 / List Users",
    description="分页获取用户列表 / Gets paginated user list"
)
async def list_users(
    page: int = Query(1, ge=1, description="页码 / Page number"),
    page_size: int = Query(20, ge=1, le=100, description="每页大小 / Page size"),
    role: Optional[str] = Query(None, description="角色过滤 / Role filter"),
    status: Optional[str] = Query(None, description="状态过滤 / Status filter"),
    user_service: UserService = Depends(get_user_service)
):
    """
    列出用户 / List Users
    
    分页获取用户列表，支持按角色和状态过滤
    Gets paginated user list with role and status filters
    """
    role_enum = Role(role) if role else None
    result = await user_service.list_users(
        page=page,
        page_size=page_size,
        role=role_enum,
        status=status
    )
    
    items = [_user_to_response(u) for u in result["items"]]
    
    return ApiResponse.success_response(
        data=PaginatedResponse.create(
            items=items,
            total=result["total"],
            page=result["page"],
            page_size=result["page_size"]
        ),
        message="获取成功 / Retrieved successfully"
    )


@users_router.get(
    "/{user_id}",
    response_model=ApiResponse[UserResponse],
    summary="获取用户 / Get User",
    description="根据ID获取用户信息 / Gets user info by ID"
)
async def get_user(
    user_id: str,
    user_service: UserService = Depends(get_user_service)
):
    """
    获取用户 / Get User
    """
    user = await user_service.get_user(user_id)
    
    if not user:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "code": 404,
                "message": "User not found / 用户不存在",
                "errors": [{"code": "not_found", "message": "User not found"}]
            }
        )
    
    return ApiResponse.success_response(
        data=_user_to_response(user),
        message="获取成功 / Retrieved successfully"
    )


@users_router.put(
    "/{user_id}",
    response_model=ApiResponse[UserResponse],
    summary="更新用户 / Update User",
    description="更新用户信息 / Updates user information"
)
async def update_user(
    user_id: str,
    request: UserUpdate,
    user_service: UserService = Depends(get_user_service)
):
    """
    更新用户 / Update User
    """
    try:
        user = await user_service.update_user(
            user_id=user_id,
            email=request.email,
            password=request.password
        )
        
        return ApiResponse.success_response(
            data=_user_to_response(user),
            message="更新成功 / Updated successfully"
        )
    
    except UserError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "code": 404,
                "message": str(e.message),
                "errors": [{"code": "not_found", "message": str(e.message)}]
            }
        )


@users_router.delete(
    "/{user_id}",
    response_model=ApiResponse[None],
    summary="删除用户 / Delete User",
    description="软删除用户 / Soft deletes user"
)
async def delete_user(
    user_id: str,
    user_service: UserService = Depends(get_user_service)
):
    """
    删除用户 / Delete User
    
    软删除用户，保留审计记录
    Soft deletes user, preserving audit trail
    """
    try:
        await user_service.delete_user(user_id)
        
        return ApiResponse.success_response(
            data=None,
            message="删除成功 / Deleted successfully"
        )
    
    except UserError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "code": 404,
                "message": str(e.message),
                "errors": [{"code": "not_found", "message": str(e.message)}]
            }
        )


@users_router.post(
    "/{user_id}/disable",
    response_model=ApiResponse[None],
    summary="禁用用户 / Disable User",
    description="禁用用户并使所有会话失效 / Disables user and invalidates all sessions"
)
async def disable_user(
    user_id: str,
    user_service: UserService = Depends(get_user_service)
):
    """
    禁用用户 / Disable User
    """
    try:
        await user_service.disable_user(user_id)
        
        return ApiResponse.success_response(
            data=None,
            message="用户已禁用 / User disabled"
        )
    
    except UserError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "code": 404,
                "message": str(e.message),
                "errors": [{"code": "not_found", "message": str(e.message)}]
            }
        )


@users_router.post(
    "/{user_id}/enable",
    response_model=ApiResponse[None],
    summary="启用用户 / Enable User",
    description="启用用户账户 / Enables user account"
)
async def enable_user(
    user_id: str,
    user_service: UserService = Depends(get_user_service)
):
    """
    启用用户 / Enable User
    
    将用户状态设置为活跃
    Sets user status to active
    """
    try:
        await user_service.enable_user(user_id)
        
        return ApiResponse.success_response(
            data=None,
            message="用户已启用 / User enabled"
        )
    
    except UserError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "code": 404,
                "message": str(e.message),
                "errors": [{"code": "not_found", "message": str(e.message)}]
            }
        )


@users_router.post(
    "/{user_id}/role",
    response_model=ApiResponse[UserResponse],
    summary="分配角色 / Assign Role",
    description="为用户分配新角色 / Assigns new role to user"
)
async def assign_role(
    user_id: str,
    request: RoleAssignRequest,
    user_service: UserService = Depends(get_user_service)
):
    """
    分配角色 / Assign Role
    """
    try:
        role = Role(request.role)
        user = await user_service.assign_role(user_id, role)
        
        return ApiResponse.success_response(
            data=_user_to_response(user),
            message="角色分配成功 / Role assigned successfully"
        )
    
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail={
                "success": False,
                "code": 400,
                "message": "Invalid role / 无效的角色",
                "errors": [{"code": "invalid_role", "message": "Invalid role"}]
            }
        )
    
    except UserError as e:
        raise HTTPException(
            status_code=404,
            detail={
                "success": False,
                "code": 404,
                "message": str(e.message),
                "errors": [{"code": "not_found", "message": str(e.message)}]
            }
        )


# ============ 审计路由 / Audit Routes ============

@audit_router.get(
    "/logs",
    response_model=ApiResponse[PaginatedResponse[AuditLogResponse]],
    summary="查询审计日志 / Query Audit Logs",
    description="分页查询审计日志 / Queries audit logs with pagination"
)
async def query_audit_logs(
    page: int = Query(1, ge=1, description="页码 / Page number"),
    page_size: int = Query(20, ge=1, le=100, description="每页大小 / Page size"),
    user_id: Optional[str] = Query(None, description="用户ID过滤 / User ID filter"),
    action: Optional[str] = Query(None, description="操作类型过滤 / Action filter"),
    resource: Optional[str] = Query(None, description="资源类型过滤 / Resource filter"),
    start_time: Optional[datetime] = Query(None, description="开始时间 / Start time"),
    end_time: Optional[datetime] = Query(None, description="结束时间 / End time"),
    audit_service: AuditService = Depends(get_audit_service)
):
    """
    查询审计日志 / Query Audit Logs
    """
    result = await audit_service.query_logs(
        page=page,
        page_size=page_size,
        user_id=user_id,
        action=action,
        resource=resource,
        start_time=start_time,
        end_time=end_time
    )
    
    items = [
        AuditLogResponse(
            id=log.id,
            user_id=log.user_id,
            username=log.username,
            action=log.action,
            resource=log.resource,
            resource_id=log.resource_id,
            request_method=log.request_method,
            request_path=log.request_path,
            response_status=log.response_status,
            ip_address=log.ip_address,
            timestamp=log.timestamp,
            duration_ms=log.duration_ms
        )
        for log in result["items"]
    ]
    
    return ApiResponse.success_response(
        data=PaginatedResponse.create(
            items=items,
            total=result["total"],
            page=result["page"],
            page_size=result["page_size"]
        ),
        message="获取成功 / Retrieved successfully"
    )


@audit_router.get(
    "/export",
    summary="导出审计日志 / Export Audit Logs",
    description="导出审计日志为CSV或JSON格式 / Exports audit logs in CSV or JSON format"
)
async def export_audit_logs(
    format: str = Query("csv", pattern=r"^(csv|json)$", description="导出格式 / Export format"),
    user_id: Optional[str] = Query(None, description="用户ID过滤 / User ID filter"),
    action: Optional[str] = Query(None, description="操作类型过滤 / Action filter"),
    resource: Optional[str] = Query(None, description="资源类型过滤 / Resource filter"),
    start_time: Optional[datetime] = Query(None, description="开始时间 / Start time"),
    end_time: Optional[datetime] = Query(None, description="结束时间 / End time"),
    audit_service: AuditService = Depends(get_audit_service)
):
    """
    导出审计日志 / Export Audit Logs
    """
    data = await audit_service.export_logs(
        format=format,
        user_id=user_id,
        action=action,
        resource=resource,
        start_time=start_time,
        end_time=end_time
    )
    
    content_type = "text/csv" if format == "csv" else "application/json"
    filename = f"audit_logs_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.{format}"
    
    return Response(
        content=data,
        media_type=content_type,
        headers={
            "Content-Disposition": f"attachment; filename={filename}"
        }
    )
