"""
认证中间件 / Authentication Middleware

处理JWT令牌验证和用户上下文设置
Handles JWT token validation and user context setup
"""

import time
import uuid
from datetime import datetime, timezone
from typing import Optional, Callable, Dict, Any

from fastapi import Request, Response, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from src.services.auth_service.models import TokenPayload, AuditEntry
from src.services.auth_service.service import AuthService, PermissionService, AuditService
from src.services.auth_service.exceptions import (
    TokenError,
    AuthorizationError,
    AuthErrorCode,
)


# 不需要认证的路径 / Paths that don't require authentication
PUBLIC_PATHS = [
    "/api/v1/auth/login",
    "/api/v1/auth/refresh",
    "/api/v1/health",
    "/docs",
    "/openapi.json",
    "/redoc",
]

# 敏感操作路径 (需要审计) / Sensitive operation paths (require audit)
SENSITIVE_PATHS = [
    "/api/v1/users",
    "/api/v1/strategies",
    "/api/v1/trading",
    "/api/v1/orders",
    "/api/v1/risk",
]

# 敏感字段 (需要脱敏) / Sensitive fields (require masking)
SENSITIVE_FIELDS = ["password", "token", "secret", "api_key", "authorization"]


class AuthenticationMiddleware(BaseHTTPMiddleware):
    """
    认证中间件 / Authentication Middleware
    
    从请求头提取Bearer令牌并验证
    Extracts Bearer token from header and validates
    """
    
    def __init__(self, app, auth_service: AuthService):
        """
        初始化认证中间件 / Initialize authentication middleware
        
        Args:
            app: FastAPI应用 / FastAPI application
            auth_service: 认证服务 / Auth service
        """
        super().__init__(app)
        self._auth_service = auth_service
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        处理请求 / Process request
        
        验证令牌并设置用户上下文
        Validates token and sets user context
        """
        # 检查是否为公开路径 / Check if public path
        if self._is_public_path(request.url.path):
            return await call_next(request)
        
        # 提取令牌 / Extract token
        auth_header = request.headers.get("Authorization")
        
        if not auth_header:
            return self._unauthorized_response("Missing authorization header / 缺少认证头")
        
        if not auth_header.startswith("Bearer "):
            return self._unauthorized_response("Invalid authorization format / 认证格式无效")
        
        token = auth_header[7:]  # 移除 "Bearer " 前缀 / Remove "Bearer " prefix
        
        try:
            # 验证令牌 / Validate token
            payload = await self._auth_service.validate_token(token)
            
            # 设置用户上下文 / Set user context
            request.state.user = payload
            request.state.user_id = payload.sub
            request.state.username = payload.username
            request.state.role = payload.role
            
        except TokenError as e:
            error_code = e.auth_error_code
            if error_code == AuthErrorCode.TOKEN_EXPIRED:
                return self._unauthorized_response(
                    "Token has expired / 令牌已过期",
                    "token_expired"
                )
            elif error_code == AuthErrorCode.TOKEN_REVOKED:
                return self._unauthorized_response(
                    "Token has been revoked / 令牌已被撤销",
                    "token_revoked"
                )
            else:
                return self._unauthorized_response(
                    "Invalid token / 令牌无效",
                    "token_invalid"
                )
        
        return await call_next(request)
    
    def _is_public_path(self, path: str) -> bool:
        """
        检查是否为公开路径 / Check if public path
        """
        for public_path in PUBLIC_PATHS:
            if path.startswith(public_path):
                return True
        return False
    
    def _unauthorized_response(
        self,
        message: str,
        error_code: str = "unauthorized"
    ) -> JSONResponse:
        """
        返回401响应 / Return 401 response
        """
        return JSONResponse(
            status_code=401,
            content={
                "success": False,
                "code": 401,
                "message": message,
                "errors": [{"code": error_code, "message": message}],
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )


class AuthorizationMiddleware(BaseHTTPMiddleware):
    """
    授权中间件 / Authorization Middleware
    
    检查用户是否有权限访问端点
    Checks if user has permission to access endpoint
    """
    
    def __init__(self, app, permission_service: PermissionService):
        """
        初始化授权中间件 / Initialize authorization middleware
        
        Args:
            app: FastAPI应用 / FastAPI application
            permission_service: 权限服务 / Permission service
        """
        super().__init__(app)
        self._permission_service = permission_service
        
        # 路径到资源/操作的映射 / Path to resource/action mapping
        self._path_permissions: Dict[str, Dict[str, str]] = {
            "/api/v1/strategies": {"resource": "strategies", "GET": "read", "POST": "create"},
            "/api/v1/backtests": {"resource": "backtests", "GET": "read", "POST": "create"},
            "/api/v1/trading": {"resource": "trading", "GET": "read", "POST": "create"},
            "/api/v1/orders": {"resource": "orders", "GET": "read", "POST": "create"},
            "/api/v1/users": {"resource": "users", "GET": "read", "POST": "create"},
            "/api/v1/audit": {"resource": "audit_logs", "GET": "read"},
        }
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        处理请求 / Process request
        
        检查用户权限
        Checks user permissions
        """
        # 检查是否为公开路径 / Check if public path
        if self._is_public_path(request.url.path):
            return await call_next(request)
        
        # 获取用户上下文 / Get user context
        user_id = getattr(request.state, "user_id", None)
        
        if not user_id:
            # 未认证，跳过授权检查 / Not authenticated, skip authorization check
            return await call_next(request)
        
        # 获取所需权限 / Get required permission
        permission_info = self._get_required_permission(request.url.path, request.method)
        
        if permission_info:
            resource = permission_info["resource"]
            action = permission_info.get(request.method, "read")
            
            # 检查权限 / Check permission
            has_permission = await self._permission_service.check_permission(
                user_id, resource, action
            )
            
            if not has_permission:
                return self._forbidden_response(
                    f"Permission denied for {action} on {resource} / 无权限执行 {action} 操作于 {resource}"
                )
        
        return await call_next(request)
    
    def _is_public_path(self, path: str) -> bool:
        """
        检查是否为公开路径 / Check if public path
        """
        for public_path in PUBLIC_PATHS:
            if path.startswith(public_path):
                return True
        return False
    
    def _get_required_permission(
        self,
        path: str,
        method: str
    ) -> Optional[Dict[str, str]]:
        """
        获取所需权限 / Get required permission
        """
        for prefix, perm_info in self._path_permissions.items():
            if path.startswith(prefix):
                return perm_info
        return None
    
    def _forbidden_response(self, message: str) -> JSONResponse:
        """
        返回403响应 / Return 403 response
        """
        return JSONResponse(
            status_code=403,
            content={
                "success": False,
                "code": 403,
                "message": message,
                "errors": [{"code": "permission_denied", "message": message}],
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )


class AuditMiddleware(BaseHTTPMiddleware):
    """
    审计中间件 / Audit Middleware
    
    记录敏感操作的审计日志
    Records audit logs for sensitive operations
    """
    
    def __init__(self, app, audit_service: AuditService):
        """
        初始化审计中间件 / Initialize audit middleware
        
        Args:
            app: FastAPI应用 / FastAPI application
            audit_service: 审计服务 / Audit service
        """
        super().__init__(app)
        self._audit_service = audit_service
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        处理请求 / Process request
        
        记录敏感操作
        Records sensitive operations
        """
        start_time = time.time()
        
        # 处理请求 / Process request
        response = await call_next(request)
        
        # 检查是否需要审计 / Check if audit is needed
        if self._should_audit(request.url.path, request.method):
            duration_ms = (time.time() - start_time) * 1000
            
            # 获取用户信息 / Get user info
            user_id = getattr(request.state, "user_id", None)
            username = getattr(request.state, "username", None)
            
            # 获取请求体 (已脱敏) / Get request body (masked)
            request_body = await self._get_masked_body(request)
            
            # 创建审计条目 / Create audit entry
            audit_entry = AuditEntry(
                id=str(uuid.uuid4()),
                user_id=user_id,
                username=username,
                action=self._get_action(request.method),
                resource=self._get_resource(request.url.path),
                resource_id=self._get_resource_id(request.url.path),
                request_method=request.method,
                request_path=str(request.url.path),
                request_body=request_body,
                response_status=response.status_code,
                ip_address=self._get_client_ip(request),
                user_agent=request.headers.get("User-Agent", ""),
                timestamp=datetime.now(timezone.utc),
                duration_ms=duration_ms
            )
            
            # 异步记录日志 / Log asynchronously
            await self._audit_service.log_action(audit_entry)
        
        return response
    
    def _should_audit(self, path: str, method: str) -> bool:
        """
        检查是否需要审计 / Check if audit is needed
        """
        # 只审计敏感路径的写操作 / Only audit write operations on sensitive paths
        if method in ["POST", "PUT", "PATCH", "DELETE"]:
            for sensitive_path in SENSITIVE_PATHS:
                if path.startswith(sensitive_path):
                    return True
        return False
    
    async def _get_masked_body(self, request: Request) -> Optional[Dict[str, Any]]:
        """
        获取脱敏后的请求体 / Get masked request body
        """
        try:
            # 注意: 这里简化处理，实际应该缓存body
            # Note: Simplified here, should cache body in production
            return None  # 暂不记录请求体 / Don't record body for now
        except Exception:
            return None
    
    def _mask_sensitive_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        脱敏敏感数据 / Mask sensitive data
        """
        masked = {}
        for key, value in data.items():
            if key.lower() in SENSITIVE_FIELDS:
                masked[key] = "***MASKED***"
            elif isinstance(value, dict):
                masked[key] = self._mask_sensitive_data(value)
            else:
                masked[key] = value
        return masked
    
    def _get_action(self, method: str) -> str:
        """
        获取操作类型 / Get action type
        """
        method_action_map = {
            "GET": "read",
            "POST": "create",
            "PUT": "update",
            "PATCH": "update",
            "DELETE": "delete"
        }
        return method_action_map.get(method, "unknown")
    
    def _get_resource(self, path: str) -> str:
        """
        获取资源类型 / Get resource type
        """
        # 从路径提取资源 / Extract resource from path
        parts = path.strip("/").split("/")
        if len(parts) >= 3:
            return parts[2]  # /api/v1/{resource}
        return "unknown"
    
    def _get_resource_id(self, path: str) -> Optional[str]:
        """
        获取资源ID / Get resource ID
        """
        parts = path.strip("/").split("/")
        if len(parts) >= 4:
            return parts[3]  # /api/v1/{resource}/{id}
        return None
    
    def _get_client_ip(self, request: Request) -> str:
        """
        获取客户端IP / Get client IP
        """
        # 检查代理头 / Check proxy headers
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else "unknown"
