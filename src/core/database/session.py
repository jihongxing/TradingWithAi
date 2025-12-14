"""
数据库会话管理 / Database Session Management

提供同步和异步数据库会话
Provides synchronous and asynchronous database sessions
"""
from contextlib import contextmanager, asynccontextmanager
from typing import Generator, AsyncGenerator

from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker, Session, declarative_base

from src.core.config import get_settings

# 获取配置 / Get settings
settings = get_settings()

# 创建基类 / Create base class
Base = declarative_base()

# 同步引擎 / Synchronous engine
_engine = None

# 异步引擎 / Asynchronous engine
_async_engine = None

# 同步会话工厂 / Synchronous session factory
_SessionLocal = None

# 异步会话工厂 / Asynchronous session factory
_AsyncSessionLocal = None


def get_engine():
    """
    获取同步数据库引擎 / Get synchronous database engine
    
    Returns:
        Engine: SQLAlchemy引擎实例 / SQLAlchemy engine instance
    """
    global _engine
    if _engine is None:
        _engine = create_engine(
            settings.database.url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            echo=settings.debug,
        )
    return _engine


def get_async_engine():
    """
    获取异步数据库引擎 / Get asynchronous database engine
    
    Returns:
        AsyncEngine: SQLAlchemy异步引擎实例 / SQLAlchemy async engine instance
    """
    global _async_engine
    if _async_engine is None:
        _async_engine = create_async_engine(
            settings.database.async_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            echo=settings.debug,
        )
    return _async_engine


def _get_session_factory():
    """
    获取同步会话工厂 / Get synchronous session factory
    """
    global _SessionLocal
    if _SessionLocal is None:
        _SessionLocal = sessionmaker(
            bind=get_engine(),
            autocommit=False,
            autoflush=False,
        )
    return _SessionLocal


def _get_async_session_factory():
    """
    获取异步会话工厂 / Get asynchronous session factory
    """
    global _AsyncSessionLocal
    if _AsyncSessionLocal is None:
        _AsyncSessionLocal = async_sessionmaker(
            bind=get_async_engine(),
            class_=AsyncSession,
            autocommit=False,
            autoflush=False,
            expire_on_commit=False,
        )
    return _AsyncSessionLocal


@contextmanager
def get_session() -> Generator[Session, None, None]:
    """
    获取同步数据库会话 / Get synchronous database session
    
    使用上下文管理器自动处理提交和回滚
    Uses context manager to handle commit and rollback automatically
    
    Yields:
        Session: 数据库会话 / Database session
        
    Example:
        >>> with get_session() as session:
        ...     user = session.query(User).first()
    """
    session = _get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


@asynccontextmanager
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """
    获取异步数据库会话 / Get asynchronous database session
    
    使用异步上下文管理器自动处理提交和回滚
    Uses async context manager to handle commit and rollback automatically
    
    Yields:
        AsyncSession: 异步数据库会话 / Async database session
        
    Example:
        >>> async with get_async_session() as session:
        ...     result = await session.execute(select(User))
    """
    session = _get_async_session_factory()()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()
