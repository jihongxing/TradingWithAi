"""
API路由 / API Routes

定义所有API端点
Defines all API endpoints
"""

from src.api.routes.data import router as data_router
from src.api.routes.auth import (
    auth_router,
    users_router,
    audit_router as auth_audit_router,
)
from src.api.routes.sandbox import router as sandbox_router
from src.api.routes.kronos import router as kronos_router
from src.api.routes.rdagent import router as rdagent_router
from src.api.routes.audit import router as audit_router

__all__ = [
    "data_router",
    "auth_router",
    "users_router",
    "auth_audit_router",
    "sandbox_router",
    "kronos_router",
    "rdagent_router",
    "audit_router",
]
