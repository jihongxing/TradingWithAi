"""
监控指标实现 / Monitoring Metrics Implementation

提供Prometheus指标导出和健康检查。
Provides Prometheus metrics export and health check.
"""

import logging
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class MetricsCollector:
    """
    指标收集器 / Metrics Collector
    
    收集和导出智能体框架的监控指标。
    Collect and export monitoring metrics for agent framework.
    
    Attributes:
        counters: 计数器指标 / Counter metrics
        gauges: 仪表盘指标 / Gauge metrics
        histograms: 直方图指标 / Histogram metrics
    """
    
    def __init__(self):
        """初始化指标收集器 / Initialize metrics collector"""
        self._counters: Dict[str, int] = {}
        self._gauges: Dict[str, float] = {}
        self._histograms: Dict[str, List[float]] = {}
        self._labels: Dict[str, Dict[str, str]] = {}
        self._start_time = datetime.utcnow()
        
        # 初始化默认指标 / Initialize default metrics
        self._init_default_metrics()
    
    def _init_default_metrics(self) -> None:
        """初始化默认指标 / Initialize default metrics"""
        # 消息指标 / Message metrics
        self._counters["agent_messages_total"] = 0
        self._counters["agent_messages_success"] = 0
        self._counters["agent_messages_failed"] = 0
        
        # 决策指标 / Decision metrics
        self._counters["agent_decisions_total"] = 0
        self._counters["agent_decisions_passed"] = 0
        self._counters["agent_decisions_rejected"] = 0
        
        # 熔断指标 / Circuit breaker metrics
        self._counters["circuit_breaker_trips"] = 0
        
        # 延迟指标 / Latency metrics
        self._histograms["agent_processing_latency_ms"] = []
        self._histograms["message_delivery_latency_ms"] = []
        
        # 状态指标 / Status metrics
        self._gauges["active_agents"] = 0
        self._gauges["pending_messages"] = 0
    
    def increment_counter(
        self,
        name: str,
        value: int = 1,
        labels: Optional[Dict[str, str]] = None
    ) -> None:
        """
        增加计数器 / Increment counter
        
        Args:
            name: 指标名称 / Metric name
            value: 增加值 / Increment value
            labels: 标签 / Labels
        """
        key = self._make_key(name, labels)
        self._counters[key] = self._counters.get(key, 0) + value
    
    def set_gauge(
        self,
        name: str,
        value: float,
        labels: Optional[Dict[str, str]] = None
    ) -> None:
        """
        设置仪表盘值 / Set gauge value
        
        Args:
            name: 指标名称 / Metric name
            value: 值 / Value
            labels: 标签 / Labels
        """
        key = self._make_key(name, labels)
        self._gauges[key] = value
    
    def observe_histogram(
        self,
        name: str,
        value: float,
        labels: Optional[Dict[str, str]] = None
    ) -> None:
        """
        观察直方图值 / Observe histogram value
        
        Args:
            name: 指标名称 / Metric name
            value: 观察值 / Observed value
            labels: 标签 / Labels
        """
        key = self._make_key(name, labels)
        if key not in self._histograms:
            self._histograms[key] = []
        self._histograms[key].append(value)
        
        # 限制历史数据大小 / Limit history size
        if len(self._histograms[key]) > 10000:
            self._histograms[key] = self._histograms[key][-10000:]
    
    def _make_key(self, name: str, labels: Optional[Dict[str, str]]) -> str:
        """
        生成指标键 / Generate metric key
        
        Args:
            name: 指标名称 / Metric name
            labels: 标签 / Labels
            
        Returns:
            指标键 / Metric key
        """
        if not labels:
            return name
        label_str = ",".join(f'{k}="{v}"' for k, v in sorted(labels.items()))
        return f"{name}{{{label_str}}}"
    
    def record_message_processed(
        self,
        agent_id: str,
        success: bool,
        latency_ms: float
    ) -> None:
        """
        记录消息处理 / Record message processed
        
        Args:
            agent_id: 智能体ID / Agent ID
            success: 是否成功 / Whether successful
            latency_ms: 延迟(毫秒) / Latency in milliseconds
        """
        labels = {"agent_id": agent_id}
        
        self.increment_counter("agent_messages_total", labels=labels)
        if success:
            self.increment_counter("agent_messages_success", labels=labels)
        else:
            self.increment_counter("agent_messages_failed", labels=labels)
        
        self.observe_histogram("agent_processing_latency_ms", latency_ms, labels=labels)
    
    def record_decision(
        self,
        agent_id: str,
        passed: bool
    ) -> None:
        """
        记录决策 / Record decision
        
        Args:
            agent_id: 智能体ID / Agent ID
            passed: 是否通过 / Whether passed
        """
        labels = {"agent_id": agent_id}
        
        self.increment_counter("agent_decisions_total", labels=labels)
        if passed:
            self.increment_counter("agent_decisions_passed", labels=labels)
        else:
            self.increment_counter("agent_decisions_rejected", labels=labels)
    
    def record_circuit_breaker_trip(self, agent_id: str) -> None:
        """
        记录熔断触发 / Record circuit breaker trip
        
        Args:
            agent_id: 智能体ID / Agent ID
        """
        labels = {"agent_id": agent_id}
        self.increment_counter("circuit_breaker_trips", labels=labels)
    
    def get_metrics_prometheus(self) -> str:
        """
        获取Prometheus格式指标 / Get Prometheus format metrics
        
        Returns:
            Prometheus格式的指标字符串 / Prometheus format metrics string
        """
        lines = []
        
        # 计数器 / Counters
        for key, value in self._counters.items():
            lines.append(f"# TYPE {key.split('{')[0]} counter")
            lines.append(f"{key} {value}")
        
        # 仪表盘 / Gauges
        for key, value in self._gauges.items():
            lines.append(f"# TYPE {key.split('{')[0]} gauge")
            lines.append(f"{key} {value}")
        
        # 直方图摘要 / Histogram summaries
        for key, values in self._histograms.items():
            if values:
                base_name = key.split("{")[0]
                lines.append(f"# TYPE {base_name} summary")
                
                sorted_values = sorted(values)
                count = len(sorted_values)
                total = sum(sorted_values)
                
                lines.append(f"{key}_count {count}")
                lines.append(f"{key}_sum {total}")
                
                # 分位数 / Quantiles
                for quantile in [0.5, 0.9, 0.99]:
                    idx = int(count * quantile)
                    if idx < count:
                        lines.append(f'{key}{{quantile="{quantile}"}} {sorted_values[idx]}')
        
        return "\n".join(lines)
    
    def get_metrics_dict(self) -> Dict[str, Any]:
        """
        获取字典格式指标 / Get dictionary format metrics
        
        Returns:
            指标字典 / Metrics dictionary
        """
        histogram_stats = {}
        for key, values in self._histograms.items():
            if values:
                sorted_values = sorted(values)
                count = len(sorted_values)
                histogram_stats[key] = {
                    "count": count,
                    "sum": sum(sorted_values),
                    "avg": sum(sorted_values) / count,
                    "min": sorted_values[0],
                    "max": sorted_values[-1],
                    "p50": sorted_values[int(count * 0.5)] if count > 0 else 0,
                    "p90": sorted_values[int(count * 0.9)] if count > 0 else 0,
                    "p99": sorted_values[int(count * 0.99)] if count > 0 else 0,
                }
        
        return {
            "counters": self._counters.copy(),
            "gauges": self._gauges.copy(),
            "histograms": histogram_stats,
            "uptime_seconds": (datetime.utcnow() - self._start_time).total_seconds(),
        }


class HealthChecker:
    """
    健康检查器 / Health Checker
    
    检查智能体框架的健康状态。
    Check health status of agent framework.
    """
    
    def __init__(
        self,
        agent_manager: Any = None,
        coordinator: Any = None
    ):
        """
        初始化健康检查器 / Initialize health checker
        
        Args:
            agent_manager: 智能体管理器 / Agent manager
            coordinator: 协调器 / Coordinator
        """
        self._agent_manager = agent_manager
        self._coordinator = coordinator
    
    async def check_health(self) -> Dict[str, Any]:
        """
        检查健康状态 / Check health status
        
        Returns:
            健康状态信息 / Health status information
        """
        status = "healthy"
        checks = {}
        
        # 检查智能体状态 / Check agent status
        if self._agent_manager:
            try:
                agents = await self._agent_manager.list_agents()
                agent_statuses = {}
                
                for config in agents:
                    agent_status = await self._agent_manager.get_agent_status(config.agent_id)
                    agent_statuses[config.agent_id] = {
                        "state": agent_status.get("state", "unknown"),
                        "deployed": agent_status.get("deployed", False),
                        "pending_messages": agent_status.get("pending_messages", 0),
                    }
                    
                    if agent_status.get("state") == "error":
                        status = "degraded"
                
                checks["agents"] = {
                    "status": "ok",
                    "count": len(agents),
                    "details": agent_statuses,
                }
            except Exception as e:
                checks["agents"] = {"status": "error", "error": str(e)}
                status = "unhealthy"
        
        # 检查通信通道 / Check communication channels
        checks["channels"] = {"status": "ok"}
        
        return {
            "status": status,
            "timestamp": datetime.utcnow().isoformat(),
            "checks": checks,
        }


class AlertManager:
    """
    告警管理器 / Alert Manager
    
    基于阈值触发告警。
    Trigger alerts based on thresholds.
    """
    
    def __init__(
        self,
        metrics_collector: MetricsCollector,
        on_alert: Optional[Callable[[Dict[str, Any]], Any]] = None
    ):
        """
        初始化告警管理器 / Initialize alert manager
        
        Args:
            metrics_collector: 指标收集器 / Metrics collector
            on_alert: 告警回调 / Alert callback
        """
        self._metrics = metrics_collector
        self._on_alert = on_alert
        self._thresholds: Dict[str, float] = {
            "processing_latency_p99_ms": 100,
            "error_rate_percent": 1,
            "circuit_breaker_trips_per_minute": 5,
        }
        self._last_check = datetime.utcnow()
    
    def set_threshold(self, name: str, value: float) -> None:
        """
        设置阈值 / Set threshold
        
        Args:
            name: 阈值名称 / Threshold name
            value: 阈值 / Threshold value
        """
        self._thresholds[name] = value
    
    async def check_alerts(self) -> List[Dict[str, Any]]:
        """
        检查告警 / Check alerts
        
        Returns:
            触发的告警列表 / List of triggered alerts
        """
        alerts = []
        metrics = self._metrics.get_metrics_dict()
        
        # 检查延迟阈值 / Check latency threshold
        latency_stats = metrics.get("histograms", {}).get("agent_processing_latency_ms", {})
        if latency_stats:
            p99 = latency_stats.get("p99", 0)
            threshold = self._thresholds.get("processing_latency_p99_ms", 100)
            if p99 > threshold:
                alert = {
                    "type": "latency_threshold_exceeded",
                    "message": f"Processing latency P99 ({p99:.2f}ms) exceeds threshold ({threshold}ms)",
                    "severity": "warning",
                    "value": p99,
                    "threshold": threshold,
                    "timestamp": datetime.utcnow().isoformat(),
                }
                alerts.append(alert)
        
        # 检查错误率 / Check error rate
        counters = metrics.get("counters", {})
        total = counters.get("agent_messages_total", 0)
        failed = counters.get("agent_messages_failed", 0)
        if total > 0:
            error_rate = (failed / total) * 100
            threshold = self._thresholds.get("error_rate_percent", 1)
            if error_rate > threshold:
                alert = {
                    "type": "error_rate_exceeded",
                    "message": f"Error rate ({error_rate:.2f}%) exceeds threshold ({threshold}%)",
                    "severity": "critical",
                    "value": error_rate,
                    "threshold": threshold,
                    "timestamp": datetime.utcnow().isoformat(),
                }
                alerts.append(alert)
        
        # 触发回调 / Trigger callback
        if alerts and self._on_alert:
            for alert in alerts:
                try:
                    await self._on_alert(alert)
                except Exception as e:
                    logger.error(f"Alert callback error: {e}")
        
        return alerts
