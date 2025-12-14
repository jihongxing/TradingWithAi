"""
审计装饰器 / Audit Decorators

提供便捷的审计日志记录装饰器
Provides convenient audit log recording decorators
"""
import functools
from typing import Any, Callable, Optional, TypeVar, Union
from uuid import UUID

from .constants import OperationType
from .service import AuditService
from .trace import TraceContext


F = TypeVar('F', bound=Callable[..., Any])


def audit_operation(
    operation_type: OperationType,
    resource_type: str,
    resource_id_param: str = "id",
    capture_old_value: bool = False,
    capture_new_value: bool = False,
    service: Optional[AuditService] = None,
) -> Callable[[F], F]:
    """
    操作审计装饰器 / Operation audit decorator
    
    自动记录函数执行的审计日志
    Automatically records audit log for function execution
    
    Args:
        operation_type: 操作类型 / Operation type
        resource_type: 资源类型 / Resource type
        resource_id_param: 资源ID参数名 / Resource ID parameter name
        capture_old_value: 是否捕获旧值 / Whether to capture old value
        capture_new_value: 是否捕获新值 / Whether to capture new value
        service: 审计服务实例 / Audit service instance
    
    Returns:
        装饰器函数 / Decorator function
    
    Example:
        @audit_operation(
            operation_type=OperationType.CREATE,
            resource_type="strategy",
            resource_id_param="strategy_id",
        )
        async def create_strategy(strategy_id: str, data: dict) -> dict:
            ...
    """
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            # 获取资源ID / Get resource ID
            resource_id = kwargs.get(resource_id_param, "unknown")
            if isinstance(resource_id, UUID):
                resource_id = str(resource_id)
            
            # 获取用户ID / Get user ID
            user_id_str = TraceContext.get_user_id()
            user_id = UUID(user_id_str) if user_id_str else None
            
            # 获取旧值（如果需要） / Get old value (if needed)
            old_value = None
            if capture_old_value and "old_value" in kwargs:
                old_value = kwargs.get("old_value")
            
            success = True
            error_code = None
            error_message = None
            result = None
            
            try:
                result = await func(*args, **kwargs)
                return result
            except Exception as e:
                success = False
                error_code = type(e).__name__
                error_message = str(e)
                raise
            finally:
                # 获取新值（如果需要） / Get new value (if needed)
                new_value = None
                if capture_new_value and result is not None:
                    if isinstance(result, dict):
                        new_value = result
                    elif hasattr(result, "model_dump"):
                        new_value = result.model_dump()
                
                # 记录审计日志 / Record audit log
                audit_service = service or AuditService()
                
                if user_id:
                    await audit_service.record_operation(
                        user_id=user_id,
                        operation_type=operation_type,
                        resource_type=resource_type,
                        resource_id=str(resource_id),
                        old_value=old_value,
                        new_value=new_value,
                        success=success,
                        error_code=error_code,
                        error_message=error_message,
                    )
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            # 同步版本暂不支持自动审计 / Sync version does not support auto audit yet
            return func(*args, **kwargs)
        
        # 根据函数类型返回对应的包装器 / Return wrapper based on function type
        if asyncio_iscoroutinefunction(func):
            return async_wrapper  # type: ignore
        return sync_wrapper  # type: ignore
    
    return decorator


def asyncio_iscoroutinefunction(func: Callable) -> bool:
    """
    检查是否为异步函数 / Check if function is async
    
    Args:
        func: 函数 / Function
    
    Returns:
        bool: 是否为异步函数 / Whether async function
    """
    import asyncio
    return asyncio.iscoroutinefunction(func)


class AuditContext:
    """
    审计上下文管理器 / Audit context manager
    
    支持批量审计操作的上下文管理
    Supports context management for batch audit operations
    
    Example:
        async with AuditContext(service) as ctx:
            await ctx.record_operation(...)
            await ctx.record_operation(...)
            # 所有操作在退出时批量提交 / All operations committed on exit
    """
    
    def __init__(self, service: Optional[AuditService] = None):
        """
        初始化审计上下文 / Initialize audit context
        
        Args:
            service: 审计服务实例 / Audit service instance
        """
        self._service = service or AuditService()
        self._pending_operations: list = []
    
    async def __aenter__(self) -> "AuditContext":
        """进入上下文 / Enter context"""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """退出上下文 / Exit context"""
        # 批量提交所有待处理的操作 / Batch commit all pending operations
        # 当前实现是立即提交，未来可优化为批量 / Current impl commits immediately, can optimize to batch
        pass
    
    async def record_operation(
        self,
        user_id: UUID,
        operation_type: OperationType,
        resource_type: str,
        resource_id: str,
        **kwargs,
    ) -> str:
        """
        记录操作 / Record operation
        
        Args:
            user_id: 用户ID / User ID
            operation_type: 操作类型 / Operation type
            resource_type: 资源类型 / Resource type
            resource_id: 资源ID / Resource ID
            **kwargs: 其他参数 / Other parameters
        
        Returns:
            str: 日志ID / Log ID
        """
        return await self._service.record_operation(
            user_id=user_id,
            operation_type=operation_type,
            resource_type=resource_type,
            resource_id=resource_id,
            **kwargs,
        )
