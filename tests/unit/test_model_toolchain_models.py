"""
轻量化模型工具链数据模型单元测试 / Lightweight Model Toolchain Data Models Unit Tests

测试枚举值、数据类序列化和异常处理
Tests enum values, dataclass serialization and exception handling
"""
import pytest
from uuid import uuid4
from datetime import datetime

from src.services.model_toolchain.models import (
    OptimizationType,
    QuantizationPrecision,
    ExportFormat,
    CacheLevel,
    AlertSeverity,
    OptimizationConfig,
    OptimizedModel,
    InferenceRequest,
    InferenceResponse,
    DriftMetrics,
    BenchmarkResult,
    CacheConfig,
    CacheStats,
    AuditLogEntry,
    HealthStatus,
    AlertConfig,
)
from src.services.model_toolchain.exceptions import (
    ErrorCategory,
    ErrorCode,
    ToolchainError,
    OptimizationError,
    ExportError,
    InferenceError,
    CacheError,
    DriftError,
    SerializationError,
    CircuitBreakerOpenError,
)


class TestEnums:
    """枚举值测试 / Enum Value Tests"""
    
    def test_optimization_type_values(self):
        """测试优化类型枚举值 / Test optimization type enum values"""
        assert OptimizationType.DISTILLATION.value == "distillation"
        assert OptimizationType.PRUNING.value == "pruning"
        assert OptimizationType.QUANTIZATION.value == "quantization"
        assert OptimizationType.NONE.value == "none"

    
    def test_quantization_precision_values(self):
        """测试量化精度枚举值 / Test quantization precision enum values"""
        assert QuantizationPrecision.FP32.value == "fp32"
        assert QuantizationPrecision.FP16.value == "fp16"
        assert QuantizationPrecision.INT8.value == "int8"
        assert QuantizationPrecision.INT4.value == "int4"
    
    def test_export_format_values(self):
        """测试导出格式枚举值 / Test export format enum values"""
        assert ExportFormat.ONNX.value == "onnx"
        assert ExportFormat.TENSORRT.value == "tensorrt"
        assert ExportFormat.TORCHSCRIPT.value == "torchscript"
        assert ExportFormat.PYTORCH.value == "pytorch"
    
    def test_cache_level_values(self):
        """测试缓存级别枚举值 / Test cache level enum values"""
        assert CacheLevel.L1.value == "l1"
        assert CacheLevel.L2.value == "l2"
        assert CacheLevel.L3.value == "l3"
    
    def test_error_category_values(self):
        """测试错误类别枚举值 / Test error category enum values"""
        assert ErrorCategory.OPTIMIZATION.value == "optimization"
        assert ErrorCategory.EXPORT.value == "export"
        assert ErrorCategory.INFERENCE.value == "inference"
        assert ErrorCategory.CACHE.value == "cache"
        assert ErrorCategory.DRIFT.value == "drift"
    
    def test_error_code_values(self):
        """测试错误代码枚举值 / Test error code enum values"""
        assert ErrorCode.OPT_MODEL_LOAD_FAILED.value == "OPT_001"
        assert ErrorCode.EXP_ONNX_FAILED.value == "EXP_001"
        assert ErrorCode.INF_PREDICTION_FAILED.value == "INF_002"
        assert ErrorCode.CACHE_CONNECTION_FAILED.value == "CACHE_001"


class TestDataclassSerialization:
    """数据类序列化测试 / Dataclass Serialization Tests"""
    
    def test_optimization_config_serialization(self):
        """测试优化配置序列化 / Test optimization config serialization"""
        config = OptimizationConfig(
            optimization_type=OptimizationType.QUANTIZATION,
            precision=QuantizationPrecision.INT8,
            accuracy_tolerance=0.02,
            calibration_samples=500
        )
        data = config.model_dump()
        assert data["optimization_type"] == "quantization"
        assert data["precision"] == "int8"
        assert data["accuracy_tolerance"] == 0.02
        assert data["calibration_samples"] == 500

    
    def test_optimized_model_serialization(self):
        """测试优化模型序列化 / Test optimized model serialization"""
        model_id = uuid4()
        source_id = uuid4()
        model = OptimizedModel(
            source_model_id=source_id,
            source_version=1,
            optimization_type=OptimizationType.PRUNING,
            precision=QuantizationPrecision.FP16,
            size_mb=50.0,
            original_size_mb=100.0,
            accuracy_degradation=0.005
        )
        data = model.model_dump()
        assert data["source_model_id"] == source_id
        assert data["source_version"] == 1
        assert data["optimization_type"] == "pruning"
        assert data["size_mb"] == 50.0
    
    def test_inference_request_serialization(self):
        """测试推理请求序列化 / Test inference request serialization"""
        model_id = uuid4()
        request = InferenceRequest(
            model_id=model_id,
            model_version=2,
            input_data={"features": [0.1, 0.2, 0.3]},
            use_cache=True,
            timeout_ms=50
        )
        data = request.model_dump()
        assert data["model_id"] == model_id
        assert data["model_version"] == 2
        assert data["input_data"] == {"features": [0.1, 0.2, 0.3]}
        assert data["use_cache"] is True
    
    def test_inference_response_serialization(self):
        """测试推理响应序列化 / Test inference response serialization"""
        model_id = uuid4()
        response = InferenceResponse(
            model_id=model_id,
            model_version=1,
            output={"prediction": 0.85},
            latency_ms=12.5,
            cached=True,
            cache_level=CacheLevel.L1
        )
        data = response.model_dump()
        assert data["model_id"] == model_id
        assert data["output"] == {"prediction": 0.85}
        assert data["latency_ms"] == 12.5
        assert data["cached"] is True
        assert data["cache_level"] == "l1"
    
    def test_drift_metrics_serialization(self):
        """测试漂移指标序列化 / Test drift metrics serialization"""
        model_id = uuid4()
        source_id = uuid4()
        metrics = DriftMetrics(
            model_id=model_id,
            model_version=1,
            source_model_id=source_id,
            source_version=1,
            mae=0.05,
            mse=0.003,
            correlation=0.95,
            sample_count=1000,
            drift_detected=False
        )
        data = metrics.model_dump()
        assert data["mae"] == 0.05
        assert data["mse"] == 0.003
        assert data["correlation"] == 0.95
        assert data["drift_detected"] is False

    
    def test_benchmark_result_serialization(self):
        """测试基准测试结果序列化 / Test benchmark result serialization"""
        model_id = uuid4()
        result = BenchmarkResult(
            model_id=model_id,
            model_version=1,
            latency_p50_ms=10.5,
            latency_p95_ms=25.0,
            latency_p99_ms=45.0,
            throughput_qps=1000.0,
            sample_count=10000
        )
        data = result.model_dump()
        assert data["latency_p50_ms"] == 10.5
        assert data["latency_p95_ms"] == 25.0
        assert data["latency_p99_ms"] == 45.0
        assert data["throughput_qps"] == 1000.0
    
    def test_cache_stats_hit_rate(self):
        """测试缓存统计命中率计算 / Test cache stats hit rate calculation"""
        stats = CacheStats(
            total_requests=100,
            l1_hits=50,
            l2_hits=20,
            l3_hits=10,
            misses=20
        )
        assert stats.hit_rate == 0.8
        
        # 测试零请求情况 / Test zero requests case
        empty_stats = CacheStats()
        assert empty_stats.hit_rate == 0.0


class TestExceptionHandling:
    """异常处理测试 / Exception Handling Tests"""
    
    def test_toolchain_error_basic(self):
        """测试工具链基础异常 / Test toolchain base exception"""
        error = ToolchainError(
            message="Test error",
            category=ErrorCategory.OPTIMIZATION,
            code=ErrorCode.OPT_MODEL_LOAD_FAILED
        )
        assert error.category == ErrorCategory.OPTIMIZATION
        assert error.code == ErrorCode.OPT_MODEL_LOAD_FAILED
        assert error.recoverable is False
    
    def test_optimization_error(self):
        """测试优化异常 / Test optimization exception"""
        error = OptimizationError(
            message="Accuracy exceeded tolerance",
            code=ErrorCode.OPT_ACCURACY_EXCEEDED,
            model_id="test-model",
            accuracy_degradation=0.05
        )
        assert error.category == ErrorCategory.OPTIMIZATION
        assert error.code == ErrorCode.OPT_ACCURACY_EXCEEDED
        assert error.recoverable is False
        assert error.details["accuracy_degradation"] == 0.05
    
    def test_export_error(self):
        """测试导出异常 / Test export exception"""
        error = ExportError(
            message="ONNX export failed",
            code=ErrorCode.EXP_ONNX_FAILED,
            export_format="onnx",
            output_path="/tmp/model.onnx"
        )
        assert error.category == ErrorCategory.EXPORT
        assert error.recoverable is True
        assert error.details["export_format"] == "onnx"

    
    def test_inference_error(self):
        """测试推理异常 / Test inference exception"""
        error = InferenceError(
            message="Prediction timeout",
            code=ErrorCode.INF_TIMEOUT,
            model_id="test-model",
            latency_ms=150.0
        )
        assert error.category == ErrorCategory.INFERENCE
        assert error.code == ErrorCode.INF_TIMEOUT
        assert error.recoverable is True
        assert error.details["latency_ms"] == 150.0
    
    def test_cache_error(self):
        """测试缓存异常 / Test cache exception"""
        error = CacheError(
            message="Redis connection failed",
            code=ErrorCode.CACHE_CONNECTION_FAILED,
            cache_key="model:v1:hash123",
            operation="get"
        )
        assert error.category == ErrorCategory.CACHE
        assert error.recoverable is True
        assert error.details["cache_key"] == "model:v1:hash123"
    
    def test_drift_error(self):
        """测试漂移异常 / Test drift exception"""
        error = DriftError(
            message="Drift threshold exceeded",
            code=ErrorCode.DRIFT_THRESHOLD_EXCEEDED,
            model_id="test-model",
            drift_metrics={"mae": 0.15, "correlation": 0.85}
        )
        assert error.category == ErrorCategory.DRIFT
        assert error.code == ErrorCode.DRIFT_THRESHOLD_EXCEEDED
        assert error.recoverable is False
    
    def test_serialization_error(self):
        """测试序列化异常 / Test serialization exception"""
        error = SerializationError(
            message="Checksum mismatch",
            code=ErrorCode.SER_CHECKSUM_MISMATCH,
            expected_checksum="abc123",
            actual_checksum="def456"
        )
        assert error.category == ErrorCategory.SERIALIZATION
        assert error.recoverable is False
        assert error.details["expected_checksum"] == "abc123"
    
    def test_circuit_breaker_error(self):
        """测试熔断器异常 / Test circuit breaker exception"""
        error = CircuitBreakerOpenError(
            service_name="inference-service",
            retry_after_seconds=30
        )
        assert error.category == ErrorCategory.SYSTEM
        assert error.code == ErrorCode.SYS_CIRCUIT_BREAKER_OPEN
        assert error.recoverable is True
        assert error.details["retry_after_seconds"] == 30


class TestModelValidation:
    """模型验证测试 / Model Validation Tests"""
    
    def test_optimization_config_validation(self):
        """测试优化配置验证 / Test optimization config validation"""
        # 有效配置 / Valid config
        config = OptimizationConfig(
            accuracy_tolerance=0.5,
            pruning_ratio=0.5
        )
        assert config.accuracy_tolerance == 0.5
        
        # 无效配置应抛出异常 / Invalid config should raise exception
        with pytest.raises(ValueError):
            OptimizationConfig(accuracy_tolerance=1.5)
        
        with pytest.raises(ValueError):
            OptimizationConfig(pruning_ratio=0.95)
    
    def test_drift_metrics_validation(self):
        """测试漂移指标验证 / Test drift metrics validation"""
        model_id = uuid4()
        source_id = uuid4()
        
        # 有效指标 / Valid metrics
        metrics = DriftMetrics(
            model_id=model_id,
            model_version=1,
            source_model_id=source_id,
            source_version=1,
            mae=0.05,
            mse=0.003,
            correlation=0.95,
            sample_count=100
        )
        assert metrics.correlation == 0.95
        
        # 相关系数超出范围 / Correlation out of range
        with pytest.raises(ValueError):
            DriftMetrics(
                model_id=model_id,
                model_version=1,
                source_model_id=source_id,
                source_version=1,
                mae=0.05,
                mse=0.003,
                correlation=1.5,
                sample_count=100
            )
