"""
模型服务指标中间件 / Model Service Metrics Middleware

提供Prometheus指标收集功能
Provides Prometheus metrics collection functionality
"""
import logging
import time
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from collections import deque
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


@dataclass
class LatencyMetrics:
    """
    延迟指标 / Latency Metrics
    
    存储延迟统计信息
    Stores latency statistics
    """
    p50_ms: float = 0.0
    p95_ms: float = 0.0
    p99_ms: float = 0.0
    avg_ms: float = 0.0
    count: int = 0


@dataclass
class ModelMetrics:
    """
    模型指标 / Model Metrics
    
    存储单个模型的指标
    Stores metrics for a single model
    """
    model_name: str
    version: int
    prediction_count: int = 0
    error_count: int = 0
    latencies: deque = field(default_factory=lambda: deque(maxlen=1000))
    last_prediction_time: Optional[datetime] = None


class ModelMetricsCollector:
    """
    模型指标收集器 / Model Metrics Collector
    
    收集和暴露模型服务的Prometheus指标
    Collects and exposes Prometheus metrics for model service
    """
    
    def __init__(self, max_latency_samples: int = 1000):
        """
        初始化指标收集器 / Initialize metrics collector
        
        Args:
            max_latency_samples: 最大延迟样本数 / Max latency samples
        """
        self._max_samples = max_latency_samples
        self._model_metrics: Dict[str, ModelMetrics] = {}
        self._global_latencies: deque = deque(maxlen=max_latency_samples)
        self._global_prediction_count = 0
        self._global_error_count = 0
        self._cache_hits = 0
        self._cache_misses = 0
        
        logger.info("Model metrics collector initialized")
    
    def _get_model_key(self, model_name: str, version: int) -> str:
        """生成模型键 / Generate model key"""
        return f"{model_name}:v{version}"
    
    def _ensure_model_metrics(self, model_name: str, version: int) -> ModelMetrics:
        """
        确保模型指标存在 / Ensure model metrics exist
        
        Args:
            model_name: 模型名称 / Model name
            version: 版本号 / Version number
            
        Returns:
            ModelMetrics: 模型指标 / Model metrics
        """
        key = self._get_model_key(model_name, version)
        if key not in self._model_metrics:
            self._model_metrics[key] = ModelMetrics(
                model_name=model_name,
                version=version,
                latencies=deque(maxlen=self._max_samples)
            )
        return self._model_metrics[key]
    
    def record_prediction(
        self,
        model_name: str,
        version: int,
        latency_ms: float,
        success: bool = True
    ) -> None:
        """
        记录预测指标 / Record prediction metrics
        
        Args:
            model_name: 模型名称 / Model name
            version: 版本号 / Version number
            latency_ms: 延迟(毫秒) / Latency in milliseconds
            success: 是否成功 / Success status
        """
        metrics = self._ensure_model_metrics(model_name, version)
        
        metrics.prediction_count += 1
        metrics.latencies.append(latency_ms)
        metrics.last_prediction_time = datetime.now(timezone.utc)
        
        self._global_latencies.append(latency_ms)
        self._global_prediction_count += 1
        
        if not success:
            metrics.error_count += 1
            self._global_error_count += 1
    
    def record_cache_hit(self) -> None:
        """记录缓存命中 / Record cache hit"""
        self._cache_hits += 1
    
    def record_cache_miss(self) -> None:
        """记录缓存未命中 / Record cache miss"""
        self._cache_misses += 1
    
    def _calculate_percentile(self, latencies: List[float], percentile: float) -> float:
        """
        计算百分位数 / Calculate percentile
        
        Args:
            latencies: 延迟列表 / Latency list
            percentile: 百分位数(0-100) / Percentile (0-100)
            
        Returns:
            float: 百分位数值 / Percentile value
        """
        if not latencies:
            return 0.0
        
        sorted_latencies = sorted(latencies)
        index = int(len(sorted_latencies) * percentile / 100)
        index = min(index, len(sorted_latencies) - 1)
        return sorted_latencies[index]
    
    def get_latency_metrics(
        self,
        model_name: Optional[str] = None,
        version: Optional[int] = None
    ) -> LatencyMetrics:
        """
        获取延迟指标 / Get latency metrics
        
        Args:
            model_name: 模型名称(可选) / Model name (optional)
            version: 版本号(可选) / Version number (optional)
            
        Returns:
            LatencyMetrics: 延迟指标 / Latency metrics
        """
        if model_name and version:
            key = self._get_model_key(model_name, version)
            metrics = self._model_metrics.get(key)
            if not metrics:
                return LatencyMetrics()
            latencies = list(metrics.latencies)
        else:
            latencies = list(self._global_latencies)
        
        if not latencies:
            return LatencyMetrics()
        
        return LatencyMetrics(
            p50_ms=self._calculate_percentile(latencies, 50),
            p95_ms=self._calculate_percentile(latencies, 95),
            p99_ms=self._calculate_percentile(latencies, 99),
            avg_ms=sum(latencies) / len(latencies),
            count=len(latencies)
        )
    
    def get_error_rate(
        self,
        model_name: Optional[str] = None,
        version: Optional[int] = None
    ) -> float:
        """
        获取错误率 / Get error rate
        
        Args:
            model_name: 模型名称(可选) / Model name (optional)
            version: 版本号(可选) / Version number (optional)
            
        Returns:
            float: 错误率(0-1) / Error rate (0-1)
        """
        if model_name and version:
            key = self._get_model_key(model_name, version)
            metrics = self._model_metrics.get(key)
            if not metrics or metrics.prediction_count == 0:
                return 0.0
            return metrics.error_count / metrics.prediction_count
        else:
            if self._global_prediction_count == 0:
                return 0.0
            return self._global_error_count / self._global_prediction_count
    
    def get_cache_hit_rate(self) -> float:
        """
        获取缓存命中率 / Get cache hit rate
        
        Returns:
            float: 命中率(0-1) / Hit rate (0-1)
        """
        total = self._cache_hits + self._cache_misses
        if total == 0:
            return 0.0
        return self._cache_hits / total
    
    def get_prometheus_metrics(self) -> str:
        """
        获取Prometheus格式指标 / Get Prometheus format metrics
        
        Returns:
            str: Prometheus格式的指标文本 / Prometheus format metrics text
        """
        lines = []
        
        # 全局延迟指标 / Global latency metrics
        global_latency = self.get_latency_metrics()
        lines.append(f"# HELP model_prediction_latency_p50_ms P50 prediction latency in milliseconds")
        lines.append(f"# TYPE model_prediction_latency_p50_ms gauge")
        lines.append(f"model_prediction_latency_p50_ms {global_latency.p50_ms:.2f}")
        
        lines.append(f"# HELP model_prediction_latency_p95_ms P95 prediction latency in milliseconds")
        lines.append(f"# TYPE model_prediction_latency_p95_ms gauge")
        lines.append(f"model_prediction_latency_p95_ms {global_latency.p95_ms:.2f}")
        
        lines.append(f"# HELP model_prediction_latency_p99_ms P99 prediction latency in milliseconds")
        lines.append(f"# TYPE model_prediction_latency_p99_ms gauge")
        lines.append(f"model_prediction_latency_p99_ms {global_latency.p99_ms:.2f}")
        
        # 预测计数 / Prediction count
        lines.append(f"# HELP model_prediction_total Total number of predictions")
        lines.append(f"# TYPE model_prediction_total counter")
        lines.append(f"model_prediction_total {self._global_prediction_count}")
        
        # 错误计数 / Error count
        lines.append(f"# HELP model_prediction_errors_total Total number of prediction errors")
        lines.append(f"# TYPE model_prediction_errors_total counter")
        lines.append(f"model_prediction_errors_total {self._global_error_count}")
        
        # 错误率 / Error rate
        lines.append(f"# HELP model_prediction_error_rate Prediction error rate")
        lines.append(f"# TYPE model_prediction_error_rate gauge")
        lines.append(f"model_prediction_error_rate {self.get_error_rate():.4f}")
        
        # 缓存命中率 / Cache hit rate
        lines.append(f"# HELP model_cache_hit_rate Cache hit rate")
        lines.append(f"# TYPE model_cache_hit_rate gauge")
        lines.append(f"model_cache_hit_rate {self.get_cache_hit_rate():.4f}")
        
        # 每个模型的指标 / Per-model metrics
        for key, metrics in self._model_metrics.items():
            model_latency = self.get_latency_metrics(metrics.model_name, metrics.version)
            labels = f'model="{metrics.model_name}",version="{metrics.version}"'
            
            lines.append(f'model_prediction_latency_p50_ms{{{labels}}} {model_latency.p50_ms:.2f}')
            lines.append(f'model_prediction_latency_p95_ms{{{labels}}} {model_latency.p95_ms:.2f}')
            lines.append(f'model_prediction_latency_p99_ms{{{labels}}} {model_latency.p99_ms:.2f}')
            lines.append(f'model_prediction_total{{{labels}}} {metrics.prediction_count}')
            lines.append(f'model_prediction_errors_total{{{labels}}} {metrics.error_count}')
        
        return "\n".join(lines)
    
    def check_latency_alert(
        self,
        environment: str = "research",
        model_name: Optional[str] = None,
        version: Optional[int] = None
    ) -> Optional[str]:
        """
        检查延迟告警 / Check latency alert
        
        Args:
            environment: 环境(research/trading) / Environment
            model_name: 模型名称(可选) / Model name (optional)
            version: 版本号(可选) / Version number (optional)
            
        Returns:
            Optional[str]: 告警消息(如果有) / Alert message (if any)
        """
        latency = self.get_latency_metrics(model_name, version)
        
        # 阈值: research > 100ms, trading > 50ms
        threshold = 100.0 if environment == "research" else 50.0
        
        if latency.p99_ms > threshold:
            return f"P99 latency ({latency.p99_ms:.2f}ms) exceeds threshold ({threshold}ms) for {environment} environment"
        
        return None
    
    def check_error_rate_alert(
        self,
        threshold: float = 0.01,
        model_name: Optional[str] = None,
        version: Optional[int] = None
    ) -> Optional[str]:
        """
        检查错误率告警 / Check error rate alert
        
        Args:
            threshold: 错误率阈值 / Error rate threshold
            model_name: 模型名称(可选) / Model name (optional)
            version: 版本号(可选) / Version number (optional)
            
        Returns:
            Optional[str]: 告警消息(如果有) / Alert message (if any)
        """
        error_rate = self.get_error_rate(model_name, version)
        
        if error_rate > threshold:
            return f"Error rate ({error_rate:.2%}) exceeds threshold ({threshold:.2%})"
        
        return None


# 全局指标收集器实例 / Global metrics collector instance
metrics_collector = ModelMetricsCollector()
