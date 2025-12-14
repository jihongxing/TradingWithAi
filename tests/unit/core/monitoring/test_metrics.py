"""
指标模块属性测试 / Metrics Module Property Tests

使用Hypothesis进行属性测试，验证指标模块的核心行为
Uses Hypothesis for property-based testing to verify metrics module core behaviors

测试属性 / Test Properties:
14. 指标类型支持 / Metric type support
15. 指标命名验证 / Metric naming validation
16. 标签基数限制 / Label cardinality enforcement
5. HTTP指标记录 / HTTP metrics recording
"""

import pytest
from hypothesis import given, settings, strategies as st, assume
from unittest.mock import MagicMock, patch

from src.core.monitoring.metrics import (
    MetricsRegistry,
    Counter,
    Gauge,
    Histogram,
    Summary,
    validate_metric_name,
    validate_label_name,
    METRIC_NAME_PATTERN,
    LABEL_NAME_PATTERN,
    DEFAULT_MAX_LABEL_CARDINALITY,
)
from src.core.monitoring.exceptions import MetricsError


# ============================================================================
# Property 14: 指标类型支持 / Metric Type Support
# Validates: Requirements 8.2
# ============================================================================

class TestMetricTypeSupport:
    """
    测试指标类型支持 / Test Metric Type Support
    
    验证所有四种指标类型都能正确创建和使用
    Verifies all four metric types can be created and used correctly
    """
    
    @given(
        name=st.from_regex(r'[a-zA-Z_][a-zA-Z0-9_]{0,20}', fullmatch=True),
        description=st.text(min_size=1, max_size=100)
    )
    @settings(max_examples=30)
    def test_counter_creation(self, name: str, description: str):
        """
        测试计数器创建 / Test counter creation
        
        Property: 任何有效名称都能创建Counter
        Property: Any valid name can create a Counter
        """
        assume(validate_metric_name(name))
        
        # 使用独立注册表避免冲突 / Use separate registry to avoid conflicts
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        counter = Counter(name, description, registry=registry)
        
        assert counter.name == name
        assert counter.description == description
        assert isinstance(counter, Counter)
    
    @given(
        name=st.from_regex(r'[a-zA-Z_][a-zA-Z0-9_]{0,20}', fullmatch=True),
        description=st.text(min_size=1, max_size=100)
    )
    @settings(max_examples=30)
    def test_gauge_creation(self, name: str, description: str):
        """
        测试仪表盘创建 / Test gauge creation
        
        Property: 任何有效名称都能创建Gauge
        Property: Any valid name can create a Gauge
        """
        assume(validate_metric_name(name))
        
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        gauge = Gauge(name, description, registry=registry)
        
        assert gauge.name == name
        assert gauge.description == description
        assert isinstance(gauge, Gauge)
    
    @given(
        name=st.from_regex(r'[a-zA-Z_][a-zA-Z0-9_]{0,20}', fullmatch=True),
        description=st.text(min_size=1, max_size=100)
    )
    @settings(max_examples=30)
    def test_histogram_creation(self, name: str, description: str):
        """
        测试直方图创建 / Test histogram creation
        
        Property: 任何有效名称都能创建Histogram
        Property: Any valid name can create a Histogram
        """
        assume(validate_metric_name(name))
        
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        histogram = Histogram(name, description, registry=registry)
        
        assert histogram.name == name
        assert histogram.description == description
        assert isinstance(histogram, Histogram)
    
    @given(
        name=st.from_regex(r'[a-zA-Z_][a-zA-Z0-9_]{0,20}', fullmatch=True),
        description=st.text(min_size=1, max_size=100)
    )
    @settings(max_examples=30)
    def test_summary_creation(self, name: str, description: str):
        """
        测试摘要创建 / Test summary creation
        
        Property: 任何有效名称都能创建Summary
        Property: Any valid name can create a Summary
        """
        assume(validate_metric_name(name))
        
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        summary = Summary(name, description, registry=registry)
        
        assert summary.name == name
        assert summary.description == description
        assert isinstance(summary, Summary)
    
    def test_registry_creates_all_types(self):
        """
        测试注册表创建所有类型 / Test registry creates all types
        
        Property: MetricsRegistry能创建所有四种指标类型
        Property: MetricsRegistry can create all four metric types
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        metrics_registry = MetricsRegistry(registry=registry)
        
        counter = metrics_registry.counter("test_counter", "Test counter")
        gauge = metrics_registry.gauge("test_gauge", "Test gauge")
        histogram = metrics_registry.histogram("test_histogram", "Test histogram")
        summary = metrics_registry.summary("test_summary", "Test summary")
        
        assert isinstance(counter, Counter)
        assert isinstance(gauge, Gauge)
        assert isinstance(histogram, Histogram)
        assert isinstance(summary, Summary)


# ============================================================================
# Property 15: 指标命名验证 / Metric Naming Validation
# Validates: Requirements 8.3
# ============================================================================

class TestMetricNamingValidation:
    """
    测试指标命名验证 / Test Metric Naming Validation
    
    验证指标名称必须符合Prometheus命名规范
    Verifies metric names must conform to Prometheus naming conventions
    """
    
    @given(
        name=st.from_regex(r'[a-zA-Z_:][a-zA-Z0-9_:]{0,30}', fullmatch=True)
    )
    @settings(max_examples=50)
    def test_valid_metric_names_accepted(self, name: str):
        """
        测试有效名称被接受 / Test valid names are accepted
        
        Property: 符合[a-zA-Z_:][a-zA-Z0-9_:]*的名称必须有效
        Property: Names matching [a-zA-Z_:][a-zA-Z0-9_:]* must be valid
        """
        assert validate_metric_name(name) is True
    
    @given(
        name=st.from_regex(r'[0-9][a-zA-Z0-9_]*', fullmatch=True)
    )
    @settings(max_examples=30)
    def test_names_starting_with_digit_rejected(self, name: str):
        """
        测试数字开头的名称被拒绝 / Test names starting with digit are rejected
        
        Property: 以数字开头的名称必须无效
        Property: Names starting with digit must be invalid
        """
        assert validate_metric_name(name) is False
    
    def test_names_with_invalid_chars_rejected(self):
        """
        测试包含无效字符的名称被拒绝 / Test names with invalid chars are rejected
        
        Property: 包含连字符或空格的名称必须无效
        Property: Names containing hyphens or spaces must be invalid
        """
        invalid_names = [
            "metric-name",
            "metric name",
            "metric.name",
            "123metric",
            "-metric",
            " metric",
        ]
        for name in invalid_names:
            assert validate_metric_name(name) is False, f"Expected {name} to be invalid"
    
    @given(
        label=st.from_regex(r'[a-zA-Z_][a-zA-Z0-9_]{0,20}', fullmatch=True)
    )
    @settings(max_examples=50)
    def test_valid_label_names_accepted(self, label: str):
        """
        测试有效标签名称被接受 / Test valid label names are accepted
        
        Property: 符合[a-zA-Z_][a-zA-Z0-9_]*的标签名称必须有效
        Property: Label names matching [a-zA-Z_][a-zA-Z0-9_]* must be valid
        """
        assert validate_label_name(label) is True
    
    def test_registry_rejects_invalid_metric_name(self):
        """
        测试注册表拒绝无效指标名称 / Test registry rejects invalid metric name
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        metrics_registry = MetricsRegistry(registry=registry)
        
        with pytest.raises(MetricsError) as exc_info:
            metrics_registry.counter("invalid-name", "Test")
        
        assert "Invalid metric name" in str(exc_info.value.message)
    
    def test_registry_rejects_invalid_label_name(self):
        """
        测试注册表拒绝无效标签名称 / Test registry rejects invalid label name
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        metrics_registry = MetricsRegistry(registry=registry)
        
        with pytest.raises(MetricsError) as exc_info:
            metrics_registry.counter("valid_name", "Test", labels=["invalid-label"])
        
        assert "Invalid label name" in str(exc_info.value.message)
    
    def test_registry_rejects_duplicate_metric(self):
        """
        测试注册表拒绝重复指标 / Test registry rejects duplicate metric
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        metrics_registry = MetricsRegistry(registry=registry)
        
        metrics_registry.counter("duplicate_metric", "First")
        
        with pytest.raises(MetricsError) as exc_info:
            metrics_registry.counter("duplicate_metric", "Second")
        
        assert "already registered" in str(exc_info.value.message)


# ============================================================================
# Property 16: 标签基数限制 / Label Cardinality Enforcement
# Validates: Requirements 8.4
# ============================================================================

class TestLabelCardinalityEnforcement:
    """
    测试标签基数限制 / Test Label Cardinality Enforcement
    
    验证标签基数超过限制时会抛出异常
    Verifies exception is raised when label cardinality exceeds limit
    """
    
    def test_cardinality_limit_enforced(self):
        """
        测试基数限制被执行 / Test cardinality limit is enforced
        
        Property: 超过max_cardinality时必须抛出MetricsError
        Property: Must raise MetricsError when exceeding max_cardinality
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        # 设置较小的基数限制 / Set small cardinality limit
        counter = Counter(
            "cardinality_test_enforced",
            "Test cardinality",
            labels=["user_id"],
            max_cardinality=5,
            registry=registry
        )
        
        # 前5个应该成功 / First 5 should succeed
        for i in range(5):
            # 直接调用_check_cardinality来测试基数限制
            # Directly call _check_cardinality to test cardinality limit
            counter._check_cardinality((f"user_{i}",))
        
        # 第6个应该失败 / 6th should fail
        with pytest.raises(MetricsError) as exc_info:
            counter._check_cardinality(("user_5",))
        
        assert "cardinality limit exceeded" in str(exc_info.value.message).lower()
    
    @given(
        max_cardinality=st.integers(min_value=1, max_value=20)
    )
    @settings(max_examples=20)
    def test_cardinality_limit_respects_setting(self, max_cardinality: int):
        """
        测试基数限制遵守设置 / Test cardinality limit respects setting
        
        Property: 恰好max_cardinality个不同标签值应该成功
        Property: Exactly max_cardinality different label values should succeed
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        counter = Counter(
            f"cardinality_test_setting_{max_cardinality}",
            "Test cardinality",
            labels=["id"],
            max_cardinality=max_cardinality,
            registry=registry
        )
        
        # 恰好max_cardinality个应该成功 / Exactly max_cardinality should succeed
        for i in range(max_cardinality):
            counter._check_cardinality((f"id_{i}",))
        
        # 下一个应该失败 / Next one should fail
        with pytest.raises(MetricsError):
            counter._check_cardinality((f"id_{max_cardinality}",))
    
    def test_same_label_values_dont_count_twice(self):
        """
        测试相同标签值不重复计数 / Test same label values don't count twice
        
        Property: 重复使用相同标签值不应增加基数计数
        Property: Reusing same label values should not increase cardinality count
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        counter = Counter(
            "same_label_test_unique",
            "Test same labels",
            labels=["method"],
            max_cardinality=2,
            registry=registry
        )
        
        # 使用两个不同值 / Use two different values
        counter._check_cardinality(("GET",))
        counter._check_cardinality(("POST",))
        
        # 重复使用相同值应该成功 / Reusing same values should succeed
        for _ in range(100):
            counter._check_cardinality(("GET",))
            counter._check_cardinality(("POST",))
        
        # 第三个不同值应该失败 / Third different value should fail
        with pytest.raises(MetricsError):
            counter._check_cardinality(("DELETE",))


# ============================================================================
# Property 5: HTTP指标记录 / HTTP Metrics Recording
# Validates: Requirements 2.4
# ============================================================================

class TestHTTPMetricsRecording:
    """
    测试HTTP指标记录 / Test HTTP Metrics Recording
    
    验证HTTP请求指标被正确记录
    Verifies HTTP request metrics are recorded correctly
    """
    
    @given(
        method=st.sampled_from(["GET", "POST", "PUT", "DELETE", "PATCH"]),
        status_code=st.sampled_from(["200", "201", "400", "404", "500"]),
        latency=st.floats(min_value=0.001, max_value=10.0)
    )
    @settings(max_examples=30)
    def test_http_metrics_record_all_dimensions(
        self,
        method: str,
        status_code: str,
        latency: float
    ):
        """
        测试HTTP指标记录所有维度 / Test HTTP metrics record all dimensions
        
        Property: HTTP指标必须记录method, endpoint, status_code
        Property: HTTP metrics must record method, endpoint, status_code
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        # 创建HTTP指标 / Create HTTP metrics
        request_count = Counter(
            f"http_requests_{method}_{status_code}",
            "HTTP requests",
            labels=["method", "endpoint", "status_code"],
            registry=registry
        )
        
        request_latency = Histogram(
            f"http_latency_{method}_{status_code}",
            "HTTP latency",
            labels=["method", "endpoint"],
            registry=registry
        )
        
        # 记录指标 / Record metrics
        request_count.inc(method=method, endpoint="/api/test", status_code=status_code)
        request_latency.observe(latency, method=method, endpoint="/api/test")
        
        # 验证指标存在 / Verify metrics exist
        assert request_count.name == f"http_requests_{method}_{status_code}"
        assert request_latency.name == f"http_latency_{method}_{status_code}"
    
    def test_histogram_buckets_cover_expected_range(self):
        """
        测试直方图桶覆盖预期范围 / Test histogram buckets cover expected range
        
        Property: 默认桶应覆盖从毫秒到秒级的延迟
        Property: Default buckets should cover latency from milliseconds to seconds
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        histogram = Histogram(
            "latency_bucket_test",
            "Test latency buckets",
            registry=registry
        )
        
        # 验证默认桶包含合理范围 / Verify default buckets contain reasonable range
        default_buckets = Histogram.DEFAULT_BUCKETS
        
        assert min(default_buckets) <= 0.01  # 至少10ms / At least 10ms
        assert max(default_buckets) >= 5.0   # 至少5秒 / At least 5 seconds


# ============================================================================
# 注册表功能测试 / Registry Functionality Tests
# ============================================================================

class TestMetricsRegistry:
    """
    测试指标注册表 / Test Metrics Registry
    """
    
    def test_prefix_applied_to_metrics(self):
        """
        测试前缀应用到指标 / Test prefix applied to metrics
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        metrics_registry = MetricsRegistry(prefix="myapp", registry=registry)
        
        counter = metrics_registry.counter("requests", "Total requests")
        
        assert counter.name == "myapp_requests"
    
    def test_list_metrics(self):
        """
        测试列出指标 / Test list metrics
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        metrics_registry = MetricsRegistry(registry=registry)
        
        metrics_registry.counter("counter1", "Counter 1")
        metrics_registry.gauge("gauge1", "Gauge 1")
        
        metrics_list = metrics_registry.list_metrics()
        
        assert len(metrics_list) == 2
        names = [m["name"] for m in metrics_list]
        assert "counter1" in names
        assert "gauge1" in names
    
    def test_get_metric(self):
        """
        测试获取指标 / Test get metric
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        metrics_registry = MetricsRegistry(registry=registry)
        
        original = metrics_registry.counter("my_counter", "My counter")
        retrieved = metrics_registry.get_metric("my_counter")
        
        assert retrieved is original
    
    def test_get_nonexistent_metric_returns_none(self):
        """
        测试获取不存在的指标返回None / Test get nonexistent metric returns None
        """
        try:
            from prometheus_client import CollectorRegistry
            registry = CollectorRegistry()
        except ImportError:
            registry = None
        
        metrics_registry = MetricsRegistry(registry=registry)
        
        result = metrics_registry.get_metric("nonexistent")
        
        assert result is None
