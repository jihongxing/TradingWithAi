"""
数据库模块 / Database Module

提供数据库连接和会话管理
Provides database connection and session management
"""
from src.core.database.session import (
    get_engine,
    get_async_engine,
    get_session,
    get_async_session,
    Base,
)

# 别名，保持向后兼容 / Alias for backward compatibility
get_db_session = get_async_session

__all__ = [
    "get_engine",
    "get_async_engine", 
    "get_session",
    "get_async_session",
    "get_db_session",  # 别名 / Alias
    "Base",
]
