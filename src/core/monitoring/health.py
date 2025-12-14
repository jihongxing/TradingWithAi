"""
健康检查模块 / Health Check Module

提供服务和依赖的健康检查功能
Provides health check functionality for services and dependencies

主要组件 / Main Components:
- HealthChecker: 健康检查器基类 / Health checker base class
- PostgresHealthChecker: PostgreSQL健康检查 / PostgreSQL health checker
- RedisHealthChecker: Redis健康检查 / Redis health checker
- HealthAggregator: 健康状态聚合器 / Health status aggregator
"""

import asyncio
import time
from abc import ABC
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from src.core.monitoring.interfaces import (
    HealthCheckerInterface,
    HealthStatus,
    DependencyInfo,
)
from src.core.monitoring.exceptions import HealthCheckError


class HealthChecker(HealthCheckerInterface, ABC):
    """
    健康检查器基类 / Health Checker Base Class
    
    提供健康检查的通用功能
    Provides common functionality for health checks
    
    Attributes:
        _name: 检查器名称 / Checker name
        _timeout: 超时时间(秒) / Timeout in seconds
        _consecutive_failures: 连续失败次数 / Consecutive failure count
        _last_check_time: 最后检查时间 / Last check time
        _last_status: 最后状态 / Last status
        
    使用示例 / Usage Example:
        class MyChecker(HealthChecker):
            async def _do_check(self) -> DependencyInfo:
                # 实现具体检查逻辑 / Implement specific check logic
                pass
    """
    
    # 连续失败阈值，超过此值状态变为UNHEALTHY / Consecutive failure threshold
    FAILURE_THRESHOLD = 3
    
    # 恢复所需的连续成功次数 / Consecutive successes needed for recovery
    RECOVERY_THRESHOLD = 2
    
    def __init__(
        self,
        name: str,
        timeout: float = 5.0,
        critical: bool = True
    ):
        """
        初始化健康检查器 / Initialize health checker
        
        Args:
            name: 检查器名称 / Checker name
            timeout: 超时时间(秒) / Timeout in seconds
            critical: 是否为关键依赖 / Whether critical dependency
        """
        self._name = name
        self._timeout = timeout
        self._critical = critical
        self._consecutive_failures = 0
        self._consecutive_successes = 0
        self._last_check_time: Optional[datetime] = None
        self._last_status: HealthStatus = HealthStatus.HEALTHY
        self._last_latency_ms: float = 0.0
    
    @property
    def name(self) -> str:
        """
        获取检查器名称 / Get checker name
        
        Returns:
            str: 检查器名称 / Checker name
        """
        return self._name
    
    @property
    def is_critical(self) -> bool:
        """
        是否为关键依赖 / Whether critical dependency
        
        Returns:
            bool: 是否关键 / Whether critical
        """
        return self._critical
    
    async def check(self) -> DependencyInfo:
        """
        执行健康检查 / Execute health check
        
        Returns:
            DependencyInfo: 依赖健康信息 / Dependency health info
        """
        start_time = time.perf_counter()
        
        try:
            # 带超时执行检查 / Execute check with timeout
            result = await asyncio.wait_for(
                self._do_check(),
                timeout=self._timeout
            )
            
            latency_ms = (time.perf_counter() - start_time) * 1000
            self._last_latency_ms = latency_ms
            self._last_check_time = datetime.now(timezone.utc)
            
            # 更新状态 / Update status
            self._update_status(result.status == HealthStatus.HEALTHY)
            
            return DependencyInfo(
                name=self._name,
                status=self._last_status,
                latency_ms=latency_ms,
                message=result.message,
                details=result.details,
                last_check=self._last_check_time,
                consecutive_failures=self._consecutive_failures
            )
            
        except asyncio.TimeoutError:
            latency_ms = (time.perf_counter() - start_time) * 1000
            self._last_latency_ms = latency_ms
            self._last_check_time = datetime.now(timezone.utc)
            self._update_status(False)
            
            return DependencyInfo(
                name=self._name,
                status=self._last_status,
                latency_ms=latency_ms,
                message=f"Health check timed out after {self._timeout}s",
                details={"timeout": self._timeout},
                last_check=self._last_check_time,
                consecutive_failures=self._consecutive_failures
            )
            
        except Exception as e:
            latency_ms = (time.perf_counter() - start_time) * 1000
            self._last_latency_ms = latency_ms
            self._last_check_time = datetime.now(timezone.utc)
            self._update_status(False)
            
            return DependencyInfo(
                name=self._name,
                status=self._last_status,
                latency_ms=latency_ms,
                message=f"Health check failed: {str(e)}",
                details={"error": str(e), "error_type": type(e).__name__},
                last_check=self._last_check_time,
                consecutive_failures=self._consecutive_failures
            )
    
    def _update_status(self, success: bool) -> None:
        """
        更新健康状态 / Update health status
        
        根据连续失败/成功次数更新状态
        Updates status based on consecutive failures/successes
        
        Args:
            success: 本次检查是否成功 / Whether this check succeeded
        """
        if success:
            self._consecutive_failures = 0
            self._consecutive_successes += 1
            
            # 恢复逻辑: 需要连续成功RECOVERY_THRESHOLD次才能恢复
            # Recovery logic: need RECOVERY_THRESHOLD consecutive successes
            if self._last_status == HealthStatus.UNHEALTHY:
                if self._consecutive_successes >= self.RECOVERY_THRESHOLD:
                    self._last_status = HealthStatus.HEALTHY
                else:
                    # 仍在恢复中，保持DEGRADED状态
                    # Still recovering, keep DEGRADED status
                    self._last_status = HealthStatus.DEGRADED
            elif self._last_status == HealthStatus.DEGRADED:
                if self._consecutive_successes >= self.RECOVERY_THRESHOLD:
                    self._last_status = HealthStatus.HEALTHY
            else:
                self._last_status = HealthStatus.HEALTHY
        else:
            self._consecutive_successes = 0
            self._consecutive_failures += 1
            
            # 失败逻辑: 超过阈值变为UNHEALTHY
            # Failure logic: become UNHEALTHY after threshold
            if self._consecutive_failures >= self.FAILURE_THRESHOLD:
                self._last_status = HealthStatus.UNHEALTHY
            elif self._consecutive_failures > 0:
                self._last_status = HealthStatus.DEGRADED
    
    async def is_healthy(self) -> bool:
        """
        快速健康检查 / Quick health check
        
        Returns:
            bool: 是否健康 / Whether healthy
        """
        result = await self.check()
        return result.status == HealthStatus.HEALTHY
    
    async def _do_check(self) -> DependencyInfo:
        """
        执行具体检查逻辑 / Execute specific check logic
        
        子类必须实现此方法
        Subclasses must implement this method
        
        Returns:
            DependencyInfo: 检查结果 / Check result
        """
        raise NotImplementedError("Subclasses must implement _do_check")


class PostgresHealthChecker(HealthChecker):
    """
    PostgreSQL健康检查器 / PostgreSQL Health Checker
    
    检查PostgreSQL数据库连接状态
    Checks PostgreSQL database connection status
    
    使用示例 / Usage Example:
        checker = PostgresHealthChecker(
            connection_string="postgresql://user:pass@localhost/db"
        )
        result = await checker.check()
    """
    
    def __init__(
        self,
        connection_string: Optional[str] = None,
        pool: Optional[Any] = None,
        timeout: float = 5.0
    ):
        """
        初始化PostgreSQL健康检查器 / Initialize PostgreSQL health checker
        
        Args:
            connection_string: 数据库连接字符串 / Database connection string
            pool: 数据库连接池 / Database connection pool
            timeout: 超时时间(秒) / Timeout in seconds
        """
        super().__init__(name="postgres", timeout=timeout, critical=True)
        self._connection_string = connection_string
        self._pool = pool
    
    async def _do_check(self) -> DependencyInfo:
        """
        执行PostgreSQL健康检查 / Execute PostgreSQL health check
        
        Returns:
            DependencyInfo: 检查结果 / Check result
        """
        try:
            # 如果有连接池，使用连接池 / Use pool if available
            if self._pool is not None:
                async with self._pool.acquire() as conn:
                    result = await conn.fetchval("SELECT 1")
                    version = await conn.fetchval("SELECT version()")
                    
                    return DependencyInfo(
                        name=self._name,
                        status=HealthStatus.HEALTHY,
                        message="Connection successful",
                        details={"version": version[:50] if version else "unknown"}
                    )
            
            # 否则尝试创建新连接 / Otherwise try to create new connection
            if self._connection_string:
                try:
                    import asyncpg
                    conn = await asyncpg.connect(
                        self._connection_string,
                        timeout=self._timeout
                    )
                    try:
                        result = await conn.fetchval("SELECT 1")
                        version = await conn.fetchval("SELECT version()")
                        return DependencyInfo(
                            name=self._name,
                            status=HealthStatus.HEALTHY,
                            message="Connection successful",
                            details={"version": version[:50] if version else "unknown"}
                        )
                    finally:
                        await conn.close()
                except ImportError:
                    return DependencyInfo(
                        name=self._name,
                        status=HealthStatus.DEGRADED,
                        message="asyncpg not installed, cannot check"
                    )
            
            # 没有配置连接信息 / No connection info configured
            return DependencyInfo(
                name=self._name,
                status=HealthStatus.DEGRADED,
                message="No connection configured"
            )
            
        except Exception as e:
            return DependencyInfo(
                name=self._name,
                status=HealthStatus.UNHEALTHY,
                message=f"Connection failed: {str(e)}",
                details={"error": str(e)}
            )


class RedisHealthChecker(HealthChecker):
    """
    Redis健康检查器 / Redis Health Checker
    
    检查Redis连接状态
    Checks Redis connection status
    
    使用示例 / Usage Example:
        checker = RedisHealthChecker(
            host="localhost",
            port=6379
        )
        result = await checker.check()
    """
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        password: Optional[str] = None,
        client: Optional[Any] = None,
        timeout: float = 5.0
    ):
        """
        初始化Redis健康检查器 / Initialize Redis health checker
        
        Args:
            host: Redis主机 / Redis host
            port: Redis端口 / Redis port
            password: Redis密码 / Redis password
            client: Redis客户端实例 / Redis client instance
            timeout: 超时时间(秒) / Timeout in seconds
        """
        super().__init__(name="redis", timeout=timeout, critical=False)
        self._host = host
        self._port = port
        self._password = password
        self._client = client
    
    async def _do_check(self) -> DependencyInfo:
        """
        执行Redis健康检查 / Execute Redis health check
        
        Returns:
            DependencyInfo: 检查结果 / Check result
        """
        try:
            # 如果有客户端实例，使用它 / Use client if available
            if self._client is not None:
                result = await self._client.ping()
                info = await self._client.info("server")
                
                return DependencyInfo(
                    name=self._name,
                    status=HealthStatus.HEALTHY,
                    message="Connection successful",
                    details={
                        "version": info.get("redis_version", "unknown"),
                        "uptime_seconds": info.get("uptime_in_seconds", 0)
                    }
                )
            
            # 否则尝试创建新连接 / Otherwise try to create new connection
            try:
                import redis.asyncio as aioredis
                client = aioredis.Redis(
                    host=self._host,
                    port=self._port,
                    password=self._password,
                    socket_timeout=self._timeout
                )
                try:
                    result = await client.ping()
                    info = await client.info("server")
                    return DependencyInfo(
                        name=self._name,
                        status=HealthStatus.HEALTHY,
                        message="Connection successful",
                        details={
                            "version": info.get("redis_version", "unknown"),
                            "uptime_seconds": info.get("uptime_in_seconds", 0)
                        }
                    )
                finally:
                    await client.close()
            except ImportError:
                return DependencyInfo(
                    name=self._name,
                    status=HealthStatus.DEGRADED,
                    message="redis package not installed, cannot check"
                )
                
        except Exception as e:
            return DependencyInfo(
                name=self._name,
                status=HealthStatus.UNHEALTHY,
                message=f"Connection failed: {str(e)}",
                details={"error": str(e)}
            )


class HealthAggregator:
    """
    健康状态聚合器 / Health Status Aggregator
    
    聚合多个依赖的健康状态
    Aggregates health status from multiple dependencies
    
    聚合规则 / Aggregation Rules:
    - 任何关键依赖UNHEALTHY -> 整体UNHEALTHY
    - 任何依赖DEGRADED或非关键依赖UNHEALTHY -> 整体DEGRADED
    - 所有依赖HEALTHY -> 整体HEALTHY
    
    使用示例 / Usage Example:
        aggregator = HealthAggregator()
        aggregator.register(PostgresHealthChecker(...))
        aggregator.register(RedisHealthChecker(...))
        result = await aggregator.check_all()
    """
    
    def __init__(self, version: str = "unknown"):
        """
        初始化聚合器 / Initialize aggregator
        
        Args:
            version: 服务版本 / Service version
        """
        self._checkers: List[HealthChecker] = []
        self._version = version
        self._start_time = datetime.now(timezone.utc)
    
    def register(self, checker: HealthChecker) -> None:
        """
        注册健康检查器 / Register health checker
        
        Args:
            checker: 健康检查器 / Health checker
        """
        self._checkers.append(checker)
    
    def unregister(self, name: str) -> bool:
        """
        注销健康检查器 / Unregister health checker
        
        Args:
            name: 检查器名称 / Checker name
        
        Returns:
            bool: 是否成功注销 / Whether successfully unregistered
        """
        for i, checker in enumerate(self._checkers):
            if checker.name == name:
                self._checkers.pop(i)
                return True
        return False
    
    async def check_all(self) -> Dict[str, Any]:
        """
        执行所有健康检查 / Execute all health checks
        
        Returns:
            Dict[str, Any]: 聚合的健康检查结果 / Aggregated health check result
        """
        # 并行执行所有检查 / Execute all checks in parallel
        results = await asyncio.gather(
            *[checker.check() for checker in self._checkers],
            return_exceptions=True
        )
        
        dependencies: List[Dict[str, Any]] = []
        overall_status = HealthStatus.HEALTHY
        
        for i, result in enumerate(results):
            checker = self._checkers[i]
            
            if isinstance(result, Exception):
                # 检查过程中发生异常 / Exception during check
                dep_info = DependencyInfo(
                    name=checker.name,
                    status=HealthStatus.UNHEALTHY,
                    message=f"Check failed: {str(result)}",
                    details={"error": str(result)}
                )
            else:
                dep_info = result
            
            dependencies.append(dep_info.to_dict())
            
            # 更新整体状态 / Update overall status
            if dep_info.status == HealthStatus.UNHEALTHY:
                if checker.is_critical:
                    overall_status = HealthStatus.UNHEALTHY
                elif overall_status == HealthStatus.HEALTHY:
                    overall_status = HealthStatus.DEGRADED
            elif dep_info.status == HealthStatus.DEGRADED:
                if overall_status == HealthStatus.HEALTHY:
                    overall_status = HealthStatus.DEGRADED
        
        uptime_seconds = (datetime.now(timezone.utc) - self._start_time).total_seconds()
        
        return {
            "status": overall_status.value,
            "version": self._version,
            "uptime_seconds": uptime_seconds,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "dependencies": dependencies
        }
    
    async def is_healthy(self) -> bool:
        """
        快速健康检查 / Quick health check
        
        Returns:
            bool: 是否健康 / Whether healthy
        """
        result = await self.check_all()
        return result["status"] == HealthStatus.HEALTHY.value
    
    def get_uptime_seconds(self) -> float:
        """
        获取运行时间 / Get uptime
        
        Returns:
            float: 运行时间(秒) / Uptime in seconds
        """
        return (datetime.now(timezone.utc) - self._start_time).total_seconds()
