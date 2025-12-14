"""
市场服务监控指标 / Market Service Monitoring Metrics

提供Prometheus指标收集和健康检查功能
Provides Prometheus metrics collection and health check functionality

Requirements: 5.4, 8.1
"""

import logging
import time
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# 尝试导入prometheus_client / Try to import prometheus_client
try:
    from prometheus_client import Counter, Gauge, Histogram, Info
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    logger.warning("prometheus_client not installed, metrics will be disabled")


# ============================================================================
# 指标定义 / Metrics Definitions
# ============================================================================

if PROMETHEUS_AVAILABLE:
    # 数据获取指标 / Data fetch metrics
    DATA_FETCH_TOTAL = Counter(
        "market_data_fetch_total",
        "Total number of data fetch operations",
        ["market_type", "source", "status"]
    )
    
    DATA_FETCH_LATENCY = Histogram(
        "market_data_fetch_latency_seconds",
        "Data fetch latency in seconds",
        ["market_type", "source"],
        buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
    )
    
    DATA_FETCH_RECORDS = Histogram(
        "market_data_fetch_records",
        "Number of records fetched",
        ["market_type", "source"],
        buckets=[10, 50, 100, 500, 1000, 5000, 10000]
    )
    
    # 成本估算指标 / Cost estimation metrics
    COST_ESTIMATE_TOTAL = Counter(
        "cost_estimate_total",
        "Total number of cost estimation operations",
        ["market_type", "status"]
    )
    
    COST_ESTIMATE_LATENCY = Histogram(
        "cost_estimate_latency_seconds",
        "Cost estimation latency in seconds",
        ["market_type"],
        buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5]
    )
    
    # 数据质量指标 / Data quality metrics
    DATA_QUALITY_SCORE = Gauge(
        "data_quality_score",
        "Data quality score (0-1)",
        ["market_type", "symbol", "check_type"]
    )
    
    DATA_QUALITY_ALERTS = Counter(
        "data_quality_alerts_total",
        "Total number of data quality alerts",
        ["market_type", "severity"]
    )
    
    # 适配器健康指标 / Adapter health metrics
    ADAPTER_HEALTH = Gauge(
        "market_adapter_health",
        "Adapter health status (1=healthy, 0=unhealthy)",
        ["market_type", "source"]
    )
    
    ADAPTER_LAST_CHECK = Gauge(
        "market_adapter_last_health_check_timestamp",
        "Timestamp of last health check",
        ["market_type", "source"]
    )
    
    # 错误指标 / Error metrics
    ERROR_TOTAL = Counter(
        "market_service_errors_total",
        "Total number of errors",
        ["market_type", "operation", "error_type"]
    )
    
    # 服务信息 / Service info
    SERVICE_INFO = Info(
        "market_service",
        "Market service information"
    )


class MarketMetrics:
    """
    市场服务指标收集器 / Market Service Metrics Collector
    
    提供指标记录和查询功能
    Provides metrics recording and querying
    
    Requirements: 5.4
    """
    
    def __init__(self):
        """初始化指标收集器 / Initialize metrics collector"""
        self._enabled = PROMETHEUS_AVAILABLE
        
        if self._enabled:
            SERVICE_INFO.info({
                "version": "1.0.0",
                "component": "market_service",
            })
    
    @contextmanager
    def track_fetch(self, market_type: str, source: str):
        """
        追踪数据获取操作 / Track data fetch operation
        
        使用上下文管理器自动记录延迟和状态
        Uses context manager to automatically record latency and status
        
        Args:
            market_type: 市场类型 / Market type
            source: 数据源 / Data source
            
        Yields:
            dict: 用于记录额外信息 / For recording additional info
        """
        start_time = time.time()
        result = {"status": "success", "records": 0}
        
        try:
            yield result
        except Exception as e:
            result["status"] = "error"
            if self._enabled:
                ERROR_TOTAL.labels(
                    market_type=market_type,
                    operation="fetch",
                    error_type=type(e).__name__
                ).inc()
            raise
        finally:
            latency = time.time() - start_time
            
            if self._enabled:
                DATA_FETCH_TOTAL.labels(
                    market_type=market_type,
                    source=source,
                    status=result["status"]
                ).inc()
                
                DATA_FETCH_LATENCY.labels(
                    market_type=market_type,
                    source=source
                ).observe(latency)
                
                if result["records"] > 0:
                    DATA_FETCH_RECORDS.labels(
                        market_type=market_type,
                        source=source
                    ).observe(result["records"])
    
    @contextmanager
    def track_cost_estimate(self, market_type: str):
        """
        追踪成本估算操作 / Track cost estimation operation
        
        Args:
            market_type: 市场类型 / Market type
        """
        start_time = time.time()
        status = "success"
        
        try:
            yield
        except Exception as e:
            status = "error"
            if self._enabled:
                ERROR_TOTAL.labels(
                    market_type=market_type,
                    operation="cost_estimate",
                    error_type=type(e).__name__
                ).inc()
            raise
        finally:
            latency = time.time() - start_time
            
            if self._enabled:
                COST_ESTIMATE_TOTAL.labels(
                    market_type=market_type,
                    status=status
                ).inc()
                
                COST_ESTIMATE_LATENCY.labels(
                    market_type=market_type
                ).observe(latency)
    
    def record_quality_score(
        self,
        market_type: str,
        symbol: str,
        check_type: str,
        score: float,
    ) -> None:
        """
        记录数据质量分数 / Record data quality score
        
        Args:
            market_type: 市场类型 / Market type
            symbol: 标的代码 / Symbol code
            check_type: 检查类型 / Check type
            score: 质量分数 / Quality score
        """
        if self._enabled:
            DATA_QUALITY_SCORE.labels(
                market_type=market_type,
                symbol=symbol,
                check_type=check_type
            ).set(score)
    
    def record_quality_alert(
        self,
        market_type: str,
        severity: str,
    ) -> None:
        """
        记录质量告警 / Record quality alert
        
        Args:
            market_type: 市场类型 / Market type
            severity: 严重程度 / Severity
        """
        if self._enabled:
            DATA_QUALITY_ALERTS.labels(
                market_type=market_type,
                severity=severity
            ).inc()
    
    def update_adapter_health(
        self,
        market_type: str,
        source: str,
        is_healthy: bool,
    ) -> None:
        """
        更新适配器健康状态 / Update adapter health status
        
        Args:
            market_type: 市场类型 / Market type
            source: 数据源 / Data source
            is_healthy: 是否健康 / Whether healthy
        """
        if self._enabled:
            ADAPTER_HEALTH.labels(
                market_type=market_type,
                source=source
            ).set(1 if is_healthy else 0)
            
            ADAPTER_LAST_CHECK.labels(
                market_type=market_type,
                source=source
            ).set(time.time())
    
    def record_error(
        self,
        market_type: str,
        operation: str,
        error_type: str,
    ) -> None:
        """
        记录错误 / Record error
        
        Args:
            market_type: 市场类型 / Market type
            operation: 操作类型 / Operation type
            error_type: 错误类型 / Error type
        """
        if self._enabled:
            ERROR_TOTAL.labels(
                market_type=market_type,
                operation=operation,
                error_type=error_type
            ).inc()


# 全局指标实例 / Global metrics instance
metrics = MarketMetrics()


# ============================================================================
# 健康检查服务 / Health Check Service
# ============================================================================

class HealthCheckService:
    """
    健康检查服务 / Health Check Service
    
    提供服务和适配器的健康状态检查
    Provides health status checks for services and adapters
    
    Requirements: 5.4
    """
    
    def __init__(self):
        """初始化健康检查服务 / Initialize health check service"""
        self._adapter_status: Dict[str, Dict[str, Any]] = {}
    
    async def check_overall_health(self) -> Dict[str, Any]:
        """
        检查整体健康状态 / Check overall health status
        
        Returns:
            Dict[str, Any]: 健康状态 / Health status
        """
        # 检查各组件状态 / Check component status
        components = {
            "database": await self._check_database(),
            "adapters": self._get_adapters_summary(),
        }
        
        # 计算整体状态 / Calculate overall status
        all_healthy = all(
            c.get("status") == "healthy" 
            for c in components.values()
        )
        
        return {
            "status": "healthy" if all_healthy else "degraded",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "1.0.0",
            "components": components,
        }
    
    async def check_adapters_health(self) -> Dict[str, Dict[str, Any]]:
        """
        检查所有适配器健康状态 / Check all adapters health
        
        Returns:
            Dict[str, Dict[str, Any]]: 各适配器状态 / Status of each adapter
        """
        return self._adapter_status.copy()
    
    def update_adapter_status(
        self,
        market_type: str,
        source: str,
        status: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """
        更新适配器状态 / Update adapter status
        
        Args:
            market_type: 市场类型 / Market type
            source: 数据源 / Data source
            status: 状态 / Status
            details: 详细信息 / Details
        """
        key = f"{market_type}:{source}"
        self._adapter_status[key] = {
            "market_type": market_type,
            "source": source,
            "status": status,
            "last_check": datetime.utcnow().isoformat(),
            "details": details or {},
        }
        
        # 更新Prometheus指标 / Update Prometheus metrics
        metrics.update_adapter_health(
            market_type, source, status == "healthy"
        )
    
    async def _check_database(self) -> Dict[str, Any]:
        """
        检查数据库连接 / Check database connection
        """
        # 这里应该实际检查数据库连接 / Should actually check DB connection
        return {"status": "healthy"}
    
    def _get_adapters_summary(self) -> Dict[str, Any]:
        """
        获取适配器状态汇总 / Get adapters status summary
        """
        if not self._adapter_status:
            return {"status": "unknown", "count": 0}
        
        healthy_count = sum(
            1 for s in self._adapter_status.values()
            if s.get("status") == "healthy"
        )
        total_count = len(self._adapter_status)
        
        if healthy_count == total_count:
            status = "healthy"
        elif healthy_count > 0:
            status = "degraded"
        else:
            status = "unhealthy"
        
        return {
            "status": status,
            "healthy": healthy_count,
            "total": total_count,
        }


# 全局健康检查实例 / Global health check instance
health_service = HealthCheckService()
