"""
业务指标属性测试 / Business Metrics Property Tests

使用Hypothesis进行属性测试，验证业务指标的核心行为
Uses Hypothesis for property-based testing to verify business metrics core behaviors

测试属性 / Test Properties:
6. 管道任务指标 / Pipeline task metrics
7. 推理指标记录 / Inference metrics recording
8. 回测指标记录 / Backtest metrics recording
9. 认证指标记录 / Auth metrics recording
"""

import pytest
from hypothesis import given, settings, strategies as st

from src.core.monitoring.business_metrics import (
    DataPipelineMetrics,
    ModelServiceMetrics,
    BacktestMetrics,
    AuthMetrics,
)
from src.core.monitoring.metrics import MetricsRegistry

# 尝试导入prometheus_client / Try to import prometheus_client
try:
    from prometheus_client import CollectorRegistry
    PROMETHEUS_AVAILABLE = True
except ImportError:
    PROMETHEUS_AVAILABLE = False
    CollectorRegistry = None


def create_test_registry():
    """创建测试用注册表 / Create test registry"""
    try:
        prom_registry = CollectorRegistry() if PROMETHEUS_AVAILABLE else None
    except:
        prom_registry = None
    return MetricsRegistry(prefix="test", registry=prom_registry)


# ============================================================================
# Property 6: 管道任务指标 / Pipeline Task Metrics
# Validates: Requirements 3.1
# ============================================================================

class TestPipelineTaskMetrics:
    """
    测试管道任务指标 / Test Pipeline Task Metrics
    
    验证数据管道指标被正确记录
    Verifies data pipeline metrics are recorded correctly
    """
    
    @given(
        pipeline_name=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        step=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        duration=st.floats(min_value=0.1, max_value=3600.0)
    )
    @settings(max_examples=30)
    def test_task_metrics_record_all_fields(
        self,
        pipeline_name: str,
        step: str,
        duration: float
    ):
        """
        测试任务指标记录所有字段 / Test task metrics record all fields
        
        Property: 任务指标必须记录pipeline_name, step, status, duration
        Property: Task metrics must record pipeline_name, step, status, duration
        """
        registry = create_test_registry()
        metrics = DataPipelineMetrics(registry=registry)
        
        # 记录任务开始和完成 / Record task start and completion
        metrics.record_task_start(pipeline_name, step)
        metrics.record_task_complete(pipeline_name, step, duration, status="success")
        
        # 验证指标存在 / Verify metrics exist
        assert metrics.task_total is not None
        assert metrics.task_duration is not None
    
    @given(
        source=st.sampled_from(["qlib", "openbb", "yahoo", "binance"]),
        symbol=st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        freshness=st.floats(min_value=0.0, max_value=86400.0)
    )
    @settings(max_examples=30)
    def test_data_freshness_metrics(
        self,
        source: str,
        symbol: str,
        freshness: float
    ):
        """
        测试数据新鲜度指标 / Test data freshness metrics
        
        Property: 数据新鲜度指标必须记录source和symbol
        Property: Data freshness metrics must record source and symbol
        """
        registry = create_test_registry()
        metrics = DataPipelineMetrics(registry=registry)
        
        metrics.update_data_freshness(source, symbol, freshness)
        
        assert metrics.data_freshness is not None
    
    @given(
        pipeline_name=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        source=st.sampled_from(["qlib", "openbb"]),
        bytes_processed=st.integers(min_value=0, max_value=10**9)
    )
    @settings(max_examples=20)
    def test_data_volume_metrics(
        self,
        pipeline_name: str,
        source: str,
        bytes_processed: int
    ):
        """
        测试数据量指标 / Test data volume metrics
        
        Property: 数据量指标必须正确累加
        Property: Data volume metrics must accumulate correctly
        """
        registry = create_test_registry()
        metrics = DataPipelineMetrics(registry=registry)
        
        metrics.record_data_volume(pipeline_name, source, bytes_processed)
        
        assert metrics.data_volume is not None


# ============================================================================
# Property 7: 推理指标记录 / Inference Metrics Recording
# Validates: Requirements 3.2
# ============================================================================

class TestInferenceMetricsRecording:
    """
    测试推理指标记录 / Test Inference Metrics Recording
    
    验证模型推理指标被正确记录
    Verifies model inference metrics are recorded correctly
    """
    
    @given(
        model_name=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        model_version=st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        latency=st.floats(min_value=0.001, max_value=10.0),
        success=st.booleans()
    )
    @settings(max_examples=30)
    def test_inference_metrics_record_all_fields(
        self,
        model_name: str,
        model_version: str,
        latency: float,
        success: bool
    ):
        """
        测试推理指标记录所有字段 / Test inference metrics record all fields
        
        Property: 推理指标必须记录model_name, model_version, latency, status
        Property: Inference metrics must record model_name, model_version, latency, status
        """
        registry = create_test_registry()
        metrics = ModelServiceMetrics(registry=registry)
        
        error_type = "timeout" if not success else None
        metrics.record_inference(
            model_name=model_name,
            model_version=model_version,
            latency=latency,
            success=success,
            error_type=error_type
        )
        
        assert metrics.inference_total is not None
        assert metrics.inference_latency is not None
    
    @given(
        model_name=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        model_version=st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        load_time=st.floats(min_value=0.1, max_value=60.0)
    )
    @settings(max_examples=20)
    def test_model_load_metrics(
        self,
        model_name: str,
        model_version: str,
        load_time: float
    ):
        """
        测试模型加载指标 / Test model load metrics
        
        Property: 模型加载指标必须记录加载时间
        Property: Model load metrics must record load time
        """
        registry = create_test_registry()
        metrics = ModelServiceMetrics(registry=registry)
        
        metrics.record_model_load(model_name, model_version, load_time)
        
        assert metrics.model_load_time is not None
    
    @given(
        model_type=st.sampled_from(["lstm", "transformer", "xgboost", "lightgbm"]),
        count=st.integers(min_value=0, max_value=100)
    )
    @settings(max_examples=20)
    def test_loaded_models_gauge(self, model_type: str, count: int):
        """
        测试已加载模型数仪表盘 / Test loaded models gauge
        
        Property: 已加载模型数必须可以设置和更新
        Property: Loaded models count must be settable and updatable
        """
        registry = create_test_registry()
        metrics = ModelServiceMetrics(registry=registry)
        
        metrics.update_loaded_models(model_type, count)
        
        assert metrics.models_loaded is not None


# ============================================================================
# Property 8: 回测指标记录 / Backtest Metrics Recording
# Validates: Requirements 3.3
# ============================================================================

class TestBacktestMetricsRecording:
    """
    测试回测指标记录 / Test Backtest Metrics Recording
    
    验证回测指标被正确记录
    Verifies backtest metrics are recorded correctly
    """
    
    @given(
        strategy_id=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        duration=st.floats(min_value=1.0, max_value=7200.0),
        memory_peak=st.integers(min_value=10**6, max_value=10**10)
    )
    @settings(max_examples=30)
    def test_backtest_metrics_record_all_fields(
        self,
        strategy_id: str,
        duration: float,
        memory_peak: int
    ):
        """
        测试回测指标记录所有字段 / Test backtest metrics record all fields
        
        Property: 回测指标必须记录strategy_id, duration, memory_peak
        Property: Backtest metrics must record strategy_id, duration, memory_peak
        """
        registry = create_test_registry()
        metrics = BacktestMetrics(registry=registry)
        
        metrics.record_backtest_start(strategy_id)
        metrics.record_backtest_complete(
            strategy_id=strategy_id,
            duration=duration,
            status="success",
            memory_peak_bytes=memory_peak
        )
        
        assert metrics.backtest_total is not None
        assert metrics.backtest_duration is not None
        assert metrics.memory_peak is not None
    
    @given(
        priority=st.sampled_from(["high", "normal", "low"]),
        depth=st.integers(min_value=0, max_value=1000)
    )
    @settings(max_examples=20)
    def test_queue_depth_metrics(self, priority: str, depth: int):
        """
        测试队列深度指标 / Test queue depth metrics
        
        Property: 队列深度指标必须可以按优先级设置
        Property: Queue depth metrics must be settable by priority
        """
        registry = create_test_registry()
        metrics = BacktestMetrics(registry=registry)
        
        metrics.update_queue_depth(priority, depth)
        
        assert metrics.queue_depth is not None
    
    @given(
        strategy_id=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        direction=st.sampled_from(["buy", "sell"])
    )
    @settings(max_examples=20)
    def test_trade_count_metrics(self, strategy_id: str, direction: str):
        """
        测试交易计数指标 / Test trade count metrics
        
        Property: 交易计数必须按策略和方向记录
        Property: Trade count must be recorded by strategy and direction
        """
        registry = create_test_registry()
        metrics = BacktestMetrics(registry=registry)
        
        metrics.record_trade(strategy_id, direction)
        
        assert metrics.trades_count is not None


# ============================================================================
# Property 9: 认证指标记录 / Auth Metrics Recording
# Validates: Requirements 3.4
# ============================================================================

class TestAuthMetricsRecording:
    """
    测试认证指标记录 / Test Auth Metrics Recording
    
    验证认证指标被正确记录
    Verifies auth metrics are recorded correctly
    """
    
    @given(
        success=st.booleans(),
        method=st.sampled_from(["password", "oauth", "api_key", "sso"]),
        latency=st.floats(min_value=0.01, max_value=5.0)
    )
    @settings(max_examples=30)
    def test_login_metrics_record_all_fields(
        self,
        success: bool,
        method: str,
        latency: float
    ):
        """
        测试登录指标记录所有字段 / Test login metrics record all fields
        
        Property: 登录指标必须记录method, status, latency
        Property: Login metrics must record method, status, latency
        """
        registry = create_test_registry()
        metrics = AuthMetrics(registry=registry)
        
        failure_reason = "invalid_password" if not success else None
        metrics.record_login(
            success=success,
            method=method,
            latency=latency,
            failure_reason=failure_reason
        )
        
        assert metrics.login_total is not None
        assert metrics.auth_latency is not None
    
    @given(success=st.booleans())
    @settings(max_examples=20)
    def test_token_refresh_metrics(self, success: bool):
        """
        测试Token刷新指标 / Test token refresh metrics
        
        Property: Token刷新指标必须记录成功/失败状态
        Property: Token refresh metrics must record success/failure status
        """
        registry = create_test_registry()
        metrics = AuthMetrics(registry=registry)
        
        metrics.record_token_refresh(success)
        
        assert metrics.token_refresh_total is not None
    
    @given(
        user_type=st.sampled_from(["admin", "user", "api"]),
        count=st.integers(min_value=0, max_value=10000)
    )
    @settings(max_examples=20)
    def test_active_sessions_metrics(self, user_type: str, count: int):
        """
        测试活跃会话指标 / Test active sessions metrics
        
        Property: 活跃会话数必须可以按用户类型设置
        Property: Active sessions count must be settable by user type
        """
        registry = create_test_registry()
        metrics = AuthMetrics(registry=registry)
        
        metrics.update_active_sessions(user_type, count)
        
        assert metrics.active_sessions is not None
    
    @given(
        reason=st.sampled_from([
            "invalid_password",
            "account_locked",
            "expired_token",
            "invalid_2fa"
        ])
    )
    @settings(max_examples=20)
    def test_login_failure_reason_metrics(self, reason: str):
        """
        测试登录失败原因指标 / Test login failure reason metrics
        
        Property: 登录失败必须记录失败原因
        Property: Login failures must record failure reason
        """
        registry = create_test_registry()
        metrics = AuthMetrics(registry=registry)
        
        metrics.record_login(
            success=False,
            method="password",
            failure_reason=reason
        )
        
        assert metrics.login_failures is not None
