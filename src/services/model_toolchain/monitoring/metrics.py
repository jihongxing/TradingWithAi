"""
Prometheus指标导出器 / Prometheus Metrics Exporter

提供模型推理服务的监控指标
Provides monitoring metrics for model inference service
"""
import logging
import time
from typing import Any, Dict, Optional
from dataclasses import dataclass, field
from datetime import datetime

from ..models import AlertSeverity, AlertConfig


logger = logging.getLogger(__name__)


@dataclass
class MetricsCollector:
    """
    指标收集器 / Metrics Collector
    
    收集和存储服务运行指标
    Collects and stores service runtime metrics
    """
    # 请求计数 / Request counts
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    
    # 延迟统计 / Latency statistics
    latencies: list = field(default_factory=list)
    
    # 缓存统计 / Cache statistics
    cache_hits: int = 0
    cache_misses: int = 0
    
    # 启动时间 / Start time
    start_time: datetime = field(default_factory=datetime.utcnow)
    
    def record_request(self, success: bool, latency_ms: float, cached: bool) -> None:
        """
        记录请求 / Record request
        
        Args:
            success: 是否成功 / Whether successful
            latency_ms: 延迟(毫秒) / Latency in ms
            cached: 是否缓存命中 / Whether cache hit
        """
        self.total_requests += 1
        if success:
            self.successful_requests += 1
        else:
            self.failed_requests += 1
        
        self.latencies.append(latency_ms)
        # 保留最近10000条记录 / Keep last 10000 records
        if len(self.latencies) > 10000:
            self.latencies = self.latencies[-10000:]
        
        if cached:
            self.cache_hits += 1
        else:
            self.cache_misses += 1
    
    @property
    def error_rate(self) -> float:
        """计算错误率 / Calculate error rate"""
        if self.total_requests == 0:
            return 0.0
        return self.failed_requests / self.total_requests
    
    @property
    def cache_hit_rate(self) -> float:
        """计算缓存命中率 / Calculate cache hit rate"""
        total = self.cache_hits + self.cache_misses
        if total == 0:
            return 0.0
        return self.cache_hits / total
    
    def get_latency_percentiles(self) -> Dict[str, float]:
        """
        获取延迟百分位数 / Get latency percentiles
        
        Returns:
            Dict[str, float]: P50, P95, P99延迟 / P50, P95, P99 latencies
        """
        if not self.latencies:
            return {"p50": 0.0, "p95": 0.0, "p99": 0.0}
        
        import numpy as np
        arr = np.array(self.latencies)
        return {
            "p50": float(np.percentile(arr, 50)),
            "p95": float(np.percentile(arr, 95)),
            "p99": float(np.percentile(arr, 99))
        }


class PrometheusMetricsExporter:
    """
    Prometheus指标导出器 / Prometheus Metrics Exporter
    
    导出Prometheus格式的监控指标
    Exports monitoring metrics in Prometheus format
    """
    
    def __init__(self, alert_config: Optional[AlertConfig] = None):
        """
        初始化指标导出器 / Initialize metrics exporter
        
        Args:
            alert_config: 告警配置 / Alert configuration
        """
        self._collector = MetricsCollector()
        self._alert_config = alert_config or AlertConfig()
        self._alerts: list = []
    
    def record_request(
        self,
        success: bool,
        latency_ms: float,
        cached: bool = False
    ) -> None:
        """
        记录请求指标 / Record request metrics
        
        Args:
            success: 是否成功 / Whether successful
            latency_ms: 延迟(毫秒) / Latency in ms
            cached: 是否缓存命中 / Whether cache hit
        """
        self._collector.record_request(success, latency_ms, cached)
        
        # 检查告警阈值 / Check alert thresholds
        self._check_alerts()
    
    def _check_alerts(self) -> None:
        """检查告警阈值 / Check alert thresholds"""
        percentiles = self._collector.get_latency_percentiles()
        
        # P99延迟告警 / P99 latency alert
        if percentiles["p99"] > self._alert_config.latency_p99_threshold_ms:
            self._trigger_alert(
                "latency_p99_exceeded",
                AlertSeverity.WARNING,
                f"P99 latency {percentiles['p99']:.2f}ms > {self._alert_config.latency_p99_threshold_ms}ms"
            )
        
        # 错误率告警 / Error rate alert
        if self._collector.error_rate > self._alert_config.error_rate_threshold:
            self._trigger_alert(
                "error_rate_exceeded",
                AlertSeverity.ERROR,
                f"Error rate {self._collector.error_rate:.2%} > {self._alert_config.error_rate_threshold:.2%}"
            )
        
        # 缓存命中率告警 / Cache hit rate alert
        if self._collector.cache_hit_rate < self._alert_config.cache_hit_rate_min:
            self._trigger_alert(
                "cache_hit_rate_low",
                AlertSeverity.WARNING,
                f"Cache hit rate {self._collector.cache_hit_rate:.2%} < {self._alert_config.cache_hit_rate_min:.2%}"
            )
    
    def _trigger_alert(
        self,
        alert_type: str,
        severity: AlertSeverity,
        message: str
    ) -> None:
        """触发告警 / Trigger alert"""
        alert = {
            "type": alert_type,
            "severity": severity.value,
            "message": message,
            "timestamp": datetime.utcnow().isoformat()
        }
        self._alerts.append(alert)
        logger.warning(f"Alert triggered: {alert_type} - {message}")
    
    def get_metrics(self) -> str:
        """
        获取Prometheus格式指标 / Get Prometheus format metrics
        
        Returns:
            str: Prometheus格式的指标文本 / Prometheus format metrics text
        """
        percentiles = self._collector.get_latency_percentiles()
        uptime = (datetime.utcnow() - self._collector.start_time).total_seconds()
        
        lines = [
            "# HELP model_toolchain_requests_total Total number of requests",
            "# TYPE model_toolchain_requests_total counter",
            f"model_toolchain_requests_total {self._collector.total_requests}",
            "",
            "# HELP model_toolchain_requests_success_total Total successful requests",
            "# TYPE model_toolchain_requests_success_total counter",
            f"model_toolchain_requests_success_total {self._collector.successful_requests}",
            "",
            "# HELP model_toolchain_requests_failed_total Total failed requests",
            "# TYPE model_toolchain_requests_failed_total counter",
            f"model_toolchain_requests_failed_total {self._collector.failed_requests}",
            "",
            "# HELP model_toolchain_error_rate Current error rate",
            "# TYPE model_toolchain_error_rate gauge",
            f"model_toolchain_error_rate {self._collector.error_rate:.6f}",
            "",
            "# HELP model_toolchain_latency_p50_ms P50 latency in milliseconds",
            "# TYPE model_toolchain_latency_p50_ms gauge",
            f"model_toolchain_latency_p50_ms {percentiles['p50']:.3f}",
            "",
            "# HELP model_toolchain_latency_p95_ms P95 latency in milliseconds",
            "# TYPE model_toolchain_latency_p95_ms gauge",
            f"model_toolchain_latency_p95_ms {percentiles['p95']:.3f}",
            "",
            "# HELP model_toolchain_latency_p99_ms P99 latency in milliseconds",
            "# TYPE model_toolchain_latency_p99_ms gauge",
            f"model_toolchain_latency_p99_ms {percentiles['p99']:.3f}",
            "",
            "# HELP model_toolchain_cache_hits_total Total cache hits",
            "# TYPE model_toolchain_cache_hits_total counter",
            f"model_toolchain_cache_hits_total {self._collector.cache_hits}",
            "",
            "# HELP model_toolchain_cache_misses_total Total cache misses",
            "# TYPE model_toolchain_cache_misses_total counter",
            f"model_toolchain_cache_misses_total {self._collector.cache_misses}",
            "",
            "# HELP model_toolchain_cache_hit_rate Current cache hit rate",
            "# TYPE model_toolchain_cache_hit_rate gauge",
            f"model_toolchain_cache_hit_rate {self._collector.cache_hit_rate:.6f}",
            "",
            "# HELP model_toolchain_uptime_seconds Service uptime in seconds",
            "# TYPE model_toolchain_uptime_seconds gauge",
            f"model_toolchain_uptime_seconds {uptime:.1f}",
        ]
        
        return "\n".join(lines)
    
    def get_health_status(self) -> Dict[str, Any]:
        """
        获取健康状态 / Get health status
        
        Returns:
            Dict[str, Any]: 健康状态信息 / Health status information
        """
        percentiles = self._collector.get_latency_percentiles()
        uptime = (datetime.utcnow() - self._collector.start_time).total_seconds()
        
        # 判断健康状态 / Determine health status
        status = "healthy"
        if self._collector.error_rate > self._alert_config.error_rate_threshold:
            status = "degraded"
        if self._collector.error_rate > 0.1:  # 10%以上错误率 / >10% error rate
            status = "unhealthy"
        
        return {
            "status": status,
            "uptime_seconds": uptime,
            "metrics": {
                "total_requests": self._collector.total_requests,
                "error_rate": self._collector.error_rate,
                "cache_hit_rate": self._collector.cache_hit_rate,
                "latency_p50_ms": percentiles["p50"],
                "latency_p95_ms": percentiles["p95"],
                "latency_p99_ms": percentiles["p99"]
            },
            "alerts": self._alerts[-10:],  # 最近10条告警 / Last 10 alerts
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def get_alerts(self) -> list:
        """获取告警列表 / Get alerts list"""
        return self._alerts.copy()
    
    def clear_alerts(self) -> None:
        """清除告警 / Clear alerts"""
        self._alerts.clear()
