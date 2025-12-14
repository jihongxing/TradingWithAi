"""
业务指标模块 / Business Metrics Module

定义平台业务相关的Prometheus指标
Defines Prometheus metrics for platform business operations

指标分类 / Metric Categories:
- 数据管道指标 / Data pipeline metrics
- 模型服务指标 / Model service metrics
- 回测指标 / Backtest metrics
- 认证指标 / Auth metrics
"""

from typing import Optional, List

from src.core.monitoring.metrics import (
    MetricsRegistry,
    Counter,
    Gauge,
    Histogram,
    Summary,
)

# 尝试导入prometheus_client / Try to import prometheus_client
try:
    from prometheus_client import CollectorRegistry
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    CollectorRegistry = None


class DataPipelineMetrics:
    """
    数据管道指标 / Data Pipeline Metrics
    
    跟踪数据管道任务的执行状态和性能
    Tracks data pipeline task execution status and performance
    
    指标列表 / Metrics List:
    - pipeline_task_total: 任务执行总数 / Total task executions
    - pipeline_task_duration_seconds: 任务执行时长 / Task execution duration
    - pipeline_data_volume_bytes: 处理数据量 / Processed data volume
    - pipeline_data_freshness_seconds: 数据新鲜度 / Data freshness
    
    使用示例 / Usage Example:
        metrics = DataPipelineMetrics()
        metrics.record_task_start("daily_sync", "fetch")
        metrics.record_task_complete("daily_sync", "fetch", duration=10.5, status="success")
    """
    
    def __init__(self, registry: Optional[MetricsRegistry] = None):
        """
        初始化数据管道指标 / Initialize data pipeline metrics
        
        Args:
            registry: 指标注册表 / Metrics registry
        """
        if registry is None:
            try:
                prom_registry = CollectorRegistry() if PROMETHEUS_AVAILABLE else None
            except:
                prom_registry = None
            registry = MetricsRegistry(prefix="quant", registry=prom_registry)
        
        self._registry = registry
        
        # 任务执行计数 / Task execution count
        self.task_total = registry.counter(
            "pipeline_task_total",
            "Total number of pipeline task executions / 管道任务执行总数",
            labels=["pipeline_name", "step", "status"]
        )
        
        # 任务执行时长 / Task execution duration
        self.task_duration = registry.histogram(
            "pipeline_task_duration_seconds",
            "Pipeline task execution duration in seconds / 管道任务执行时长(秒)",
            labels=["pipeline_name", "step"],
            buckets=[1.0, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0, 600.0, 1800.0, 3600.0]
        )
        
        # 处理数据量 / Processed data volume
        self.data_volume = registry.counter(
            "pipeline_data_volume_bytes",
            "Total data volume processed by pipeline in bytes / 管道处理的数据量(字节)",
            labels=["pipeline_name", "source"]
        )
        
        # 数据新鲜度 / Data freshness
        self.data_freshness = registry.gauge(
            "pipeline_data_freshness_seconds",
            "Time since last data update in seconds / 距离上次数据更新的秒数",
            labels=["source", "symbol"]
        )
        
        # 数据缺失率 / Data missing rate
        self.data_missing_rate = registry.gauge(
            "pipeline_data_missing_rate",
            "Rate of missing data points / 数据缺失率",
            labels=["source", "symbol"]
        )
    
    def record_task_start(self, pipeline_name: str, step: str) -> None:
        """
        记录任务开始 / Record task start
        
        Args:
            pipeline_name: 管道名称 / Pipeline name
            step: 步骤名称 / Step name
        """
        self.task_total.inc(pipeline_name=pipeline_name, step=step, status="started")
    
    def record_task_complete(
        self,
        pipeline_name: str,
        step: str,
        duration: float,
        status: str = "success"
    ) -> None:
        """
        记录任务完成 / Record task completion
        
        Args:
            pipeline_name: 管道名称 / Pipeline name
            step: 步骤名称 / Step name
            duration: 执行时长(秒) / Execution duration in seconds
            status: 状态(success/failure) / Status (success/failure)
        """
        self.task_total.inc(pipeline_name=pipeline_name, step=step, status=status)
        self.task_duration.observe(duration, pipeline_name=pipeline_name, step=step)
    
    def record_data_volume(
        self,
        pipeline_name: str,
        source: str,
        bytes_processed: int
    ) -> None:
        """
        记录处理数据量 / Record processed data volume
        
        Args:
            pipeline_name: 管道名称 / Pipeline name
            source: 数据源 / Data source
            bytes_processed: 处理字节数 / Bytes processed
        """
        self.data_volume.inc(
            amount=bytes_processed,
            pipeline_name=pipeline_name,
            source=source
        )
    
    def update_data_freshness(
        self,
        source: str,
        symbol: str,
        seconds_since_update: float
    ) -> None:
        """
        更新数据新鲜度 / Update data freshness
        
        Args:
            source: 数据源 / Data source
            symbol: 标的代码 / Symbol code
            seconds_since_update: 距离上次更新的秒数 / Seconds since last update
        """
        self.data_freshness.set(seconds_since_update, source=source, symbol=symbol)
    
    def update_missing_rate(
        self,
        source: str,
        symbol: str,
        rate: float
    ) -> None:
        """
        更新数据缺失率 / Update data missing rate
        
        Args:
            source: 数据源 / Data source
            symbol: 标的代码 / Symbol code
            rate: 缺失率(0-1) / Missing rate (0-1)
        """
        self.data_missing_rate.set(rate, source=source, symbol=symbol)


class ModelServiceMetrics:
    """
    模型服务指标 / Model Service Metrics
    
    跟踪模型推理的性能和错误率
    Tracks model inference performance and error rate
    
    指标列表 / Metrics List:
    - inference_total: 推理请求总数 / Total inference requests
    - inference_latency_seconds: 推理延迟 / Inference latency
    - inference_errors_total: 推理错误总数 / Total inference errors
    - model_loaded: 已加载模型数 / Loaded models count
    
    使用示例 / Usage Example:
        metrics = ModelServiceMetrics()
        metrics.record_inference("lstm_v1", latency=0.05, success=True)
    """
    
    def __init__(self, registry: Optional[MetricsRegistry] = None):
        """
        初始化模型服务指标 / Initialize model service metrics
        
        Args:
            registry: 指标注册表 / Metrics registry
        """
        if registry is None:
            try:
                prom_registry = CollectorRegistry() if PROMETHEUS_AVAILABLE else None
            except:
                prom_registry = None
            registry = MetricsRegistry(prefix="quant", registry=prom_registry)
        
        self._registry = registry
        
        # 推理请求计数 / Inference request count
        self.inference_total = registry.counter(
            "model_inference_total",
            "Total number of model inference requests / 模型推理请求总数",
            labels=["model_name", "model_version", "status"]
        )
        
        # 推理延迟 / Inference latency
        self.inference_latency = registry.histogram(
            "model_inference_latency_seconds",
            "Model inference latency in seconds / 模型推理延迟(秒)",
            labels=["model_name", "model_version"],
            buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0]
        )
        
        # 推理错误计数 / Inference error count
        self.inference_errors = registry.counter(
            "model_inference_errors_total",
            "Total number of model inference errors / 模型推理错误总数",
            labels=["model_name", "model_version", "error_type"]
        )
        
        # 已加载模型数 / Loaded models count
        self.models_loaded = registry.gauge(
            "model_loaded_count",
            "Number of currently loaded models / 当前已加载的模型数",
            labels=["model_type"]
        )
        
        # 模型加载时间 / Model load time
        self.model_load_time = registry.histogram(
            "model_load_duration_seconds",
            "Model loading duration in seconds / 模型加载时长(秒)",
            labels=["model_name", "model_version"],
            buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0]
        )
    
    def record_inference(
        self,
        model_name: str,
        model_version: str,
        latency: float,
        success: bool = True,
        error_type: Optional[str] = None
    ) -> None:
        """
        记录推理请求 / Record inference request
        
        Args:
            model_name: 模型名称 / Model name
            model_version: 模型版本 / Model version
            latency: 延迟(秒) / Latency in seconds
            success: 是否成功 / Whether successful
            error_type: 错误类型 / Error type
        """
        status = "success" if success else "failure"
        self.inference_total.inc(
            model_name=model_name,
            model_version=model_version,
            status=status
        )
        self.inference_latency.observe(
            latency,
            model_name=model_name,
            model_version=model_version
        )
        
        if not success and error_type:
            self.inference_errors.inc(
                model_name=model_name,
                model_version=model_version,
                error_type=error_type
            )
    
    def record_model_load(
        self,
        model_name: str,
        model_version: str,
        load_time: float
    ) -> None:
        """
        记录模型加载 / Record model load
        
        Args:
            model_name: 模型名称 / Model name
            model_version: 模型版本 / Model version
            load_time: 加载时间(秒) / Load time in seconds
        """
        self.model_load_time.observe(
            load_time,
            model_name=model_name,
            model_version=model_version
        )
    
    def update_loaded_models(self, model_type: str, count: int) -> None:
        """
        更新已加载模型数 / Update loaded models count
        
        Args:
            model_type: 模型类型 / Model type
            count: 数量 / Count
        """
        self.models_loaded.set(count, model_type=model_type)


class BacktestMetrics:
    """
    回测指标 / Backtest Metrics
    
    跟踪回测任务的执行状态和资源使用
    Tracks backtest task execution status and resource usage
    
    指标列表 / Metrics List:
    - backtest_total: 回测任务总数 / Total backtest tasks
    - backtest_duration_seconds: 回测执行时长 / Backtest execution duration
    - backtest_memory_peak_bytes: 回测内存峰值 / Backtest memory peak
    - backtest_queue_depth: 回测队列深度 / Backtest queue depth
    
    使用示例 / Usage Example:
        metrics = BacktestMetrics()
        metrics.record_backtest_start("strategy_1")
        metrics.record_backtest_complete("strategy_1", duration=120.5, status="success")
    """
    
    def __init__(self, registry: Optional[MetricsRegistry] = None):
        """
        初始化回测指标 / Initialize backtest metrics
        
        Args:
            registry: 指标注册表 / Metrics registry
        """
        if registry is None:
            try:
                prom_registry = CollectorRegistry() if PROMETHEUS_AVAILABLE else None
            except:
                prom_registry = None
            registry = MetricsRegistry(prefix="quant", registry=prom_registry)
        
        self._registry = registry
        
        # 回测任务计数 / Backtest task count
        self.backtest_total = registry.counter(
            "backtest_total",
            "Total number of backtest tasks / 回测任务总数",
            labels=["strategy_id", "status"]
        )
        
        # 回测执行时长 / Backtest execution duration
        self.backtest_duration = registry.histogram(
            "backtest_duration_seconds",
            "Backtest execution duration in seconds / 回测执行时长(秒)",
            labels=["strategy_id"],
            buckets=[10.0, 30.0, 60.0, 120.0, 300.0, 600.0, 1800.0, 3600.0, 7200.0]
        )
        
        # 回测内存峰值 / Backtest memory peak
        self.memory_peak = registry.gauge(
            "backtest_memory_peak_bytes",
            "Peak memory usage during backtest in bytes / 回测内存峰值(字节)",
            labels=["strategy_id"]
        )
        
        # 回测队列深度 / Backtest queue depth
        self.queue_depth = registry.gauge(
            "backtest_queue_depth",
            "Number of backtest tasks in queue / 回测队列中的任务数",
            labels=["priority"]
        )
        
        # 回测交易数 / Backtest trades count
        self.trades_count = registry.counter(
            "backtest_trades_total",
            "Total number of trades in backtest / 回测中的交易总数",
            labels=["strategy_id", "direction"]
        )
    
    def record_backtest_start(self, strategy_id: str) -> None:
        """
        记录回测开始 / Record backtest start
        
        Args:
            strategy_id: 策略ID / Strategy ID
        """
        self.backtest_total.inc(strategy_id=strategy_id, status="started")
    
    def record_backtest_complete(
        self,
        strategy_id: str,
        duration: float,
        status: str = "success",
        memory_peak_bytes: Optional[int] = None
    ) -> None:
        """
        记录回测完成 / Record backtest completion
        
        Args:
            strategy_id: 策略ID / Strategy ID
            duration: 执行时长(秒) / Execution duration in seconds
            status: 状态(success/failure) / Status (success/failure)
            memory_peak_bytes: 内存峰值(字节) / Memory peak in bytes
        """
        self.backtest_total.inc(strategy_id=strategy_id, status=status)
        self.backtest_duration.observe(duration, strategy_id=strategy_id)
        
        if memory_peak_bytes is not None:
            self.memory_peak.set(memory_peak_bytes, strategy_id=strategy_id)
    
    def update_queue_depth(self, priority: str, depth: int) -> None:
        """
        更新队列深度 / Update queue depth
        
        Args:
            priority: 优先级 / Priority
            depth: 深度 / Depth
        """
        self.queue_depth.set(depth, priority=priority)
    
    def record_trade(self, strategy_id: str, direction: str) -> None:
        """
        记录交易 / Record trade
        
        Args:
            strategy_id: 策略ID / Strategy ID
            direction: 方向(buy/sell) / Direction (buy/sell)
        """
        self.trades_count.inc(strategy_id=strategy_id, direction=direction)


class AuthMetrics:
    """
    认证指标 / Auth Metrics
    
    跟踪用户认证相关的指标
    Tracks user authentication related metrics
    
    指标列表 / Metrics List:
    - login_total: 登录尝试总数 / Total login attempts
    - token_refresh_total: Token刷新总数 / Total token refreshes
    - active_sessions: 活跃会话数 / Active sessions count
    
    使用示例 / Usage Example:
        metrics = AuthMetrics()
        metrics.record_login(success=True, method="password")
    """
    
    def __init__(self, registry: Optional[MetricsRegistry] = None):
        """
        初始化认证指标 / Initialize auth metrics
        
        Args:
            registry: 指标注册表 / Metrics registry
        """
        if registry is None:
            try:
                prom_registry = CollectorRegistry() if PROMETHEUS_AVAILABLE else None
            except:
                prom_registry = None
            registry = MetricsRegistry(prefix="quant", registry=prom_registry)
        
        self._registry = registry
        
        # 登录尝试计数 / Login attempt count
        self.login_total = registry.counter(
            "auth_login_total",
            "Total number of login attempts / 登录尝试总数",
            labels=["method", "status"]
        )
        
        # Token刷新计数 / Token refresh count
        self.token_refresh_total = registry.counter(
            "auth_token_refresh_total",
            "Total number of token refresh attempts / Token刷新尝试总数",
            labels=["status"]
        )
        
        # 活跃会话数 / Active sessions count
        self.active_sessions = registry.gauge(
            "auth_active_sessions",
            "Number of active user sessions / 活跃用户会话数",
            labels=["user_type"]
        )
        
        # 认证延迟 / Auth latency
        self.auth_latency = registry.histogram(
            "auth_latency_seconds",
            "Authentication latency in seconds / 认证延迟(秒)",
            labels=["method"],
            buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5]
        )
        
        # 失败原因计数 / Failure reason count
        self.login_failures = registry.counter(
            "auth_login_failures_total",
            "Total number of login failures by reason / 按原因统计的登录失败总数",
            labels=["reason"]
        )
    
    def record_login(
        self,
        success: bool,
        method: str = "password",
        latency: Optional[float] = None,
        failure_reason: Optional[str] = None
    ) -> None:
        """
        记录登录尝试 / Record login attempt
        
        Args:
            success: 是否成功 / Whether successful
            method: 认证方法 / Auth method
            latency: 延迟(秒) / Latency in seconds
            failure_reason: 失败原因 / Failure reason
        """
        status = "success" if success else "failure"
        self.login_total.inc(method=method, status=status)
        
        if latency is not None:
            self.auth_latency.observe(latency, method=method)
        
        if not success and failure_reason:
            self.login_failures.inc(reason=failure_reason)
    
    def record_token_refresh(self, success: bool) -> None:
        """
        记录Token刷新 / Record token refresh
        
        Args:
            success: 是否成功 / Whether successful
        """
        status = "success" if success else "failure"
        self.token_refresh_total.inc(status=status)
    
    def update_active_sessions(self, user_type: str, count: int) -> None:
        """
        更新活跃会话数 / Update active sessions count
        
        Args:
            user_type: 用户类型 / User type
            count: 数量 / Count
        """
        self.active_sessions.set(count, user_type=user_type)


# 全局指标实例 / Global metrics instances
_data_pipeline_metrics: Optional[DataPipelineMetrics] = None
_model_service_metrics: Optional[ModelServiceMetrics] = None
_backtest_metrics: Optional[BacktestMetrics] = None
_auth_metrics: Optional[AuthMetrics] = None


def get_data_pipeline_metrics() -> DataPipelineMetrics:
    """
    获取数据管道指标实例 / Get data pipeline metrics instance
    
    Returns:
        DataPipelineMetrics: 数据管道指标 / Data pipeline metrics
    """
    global _data_pipeline_metrics
    if _data_pipeline_metrics is None:
        _data_pipeline_metrics = DataPipelineMetrics()
    return _data_pipeline_metrics


def get_model_service_metrics() -> ModelServiceMetrics:
    """
    获取模型服务指标实例 / Get model service metrics instance
    
    Returns:
        ModelServiceMetrics: 模型服务指标 / Model service metrics
    """
    global _model_service_metrics
    if _model_service_metrics is None:
        _model_service_metrics = ModelServiceMetrics()
    return _model_service_metrics


def get_backtest_metrics() -> BacktestMetrics:
    """
    获取回测指标实例 / Get backtest metrics instance
    
    Returns:
        BacktestMetrics: 回测指标 / Backtest metrics
    """
    global _backtest_metrics
    if _backtest_metrics is None:
        _backtest_metrics = BacktestMetrics()
    return _backtest_metrics


def get_auth_metrics() -> AuthMetrics:
    """
    获取认证指标实例 / Get auth metrics instance
    
    Returns:
        AuthMetrics: 认证指标 / Auth metrics
    """
    global _auth_metrics
    if _auth_metrics is None:
        _auth_metrics = AuthMetrics()
    return _auth_metrics
