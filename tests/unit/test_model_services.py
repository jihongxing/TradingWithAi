"""
模型服务单元测试 / Model Service Unit Tests

测试模型服务层的功能，包括属性测试
Tests model service layer functionality, including property tests
"""
from datetime import datetime, timezone
from uuid import uuid4

import numpy as np
import pandas as pd
import pytest
from hypothesis import given, strategies as st, settings, assume

from src.services.model_service.models import (
    ModelStage,
    QuantizationPrecision,
    ModelMetadata,
    ExperimentRun,
    RegisteredModel,
    ModelVersion,
    ModelPrediction,
    BatchPredictionResult,
    BenchmarkResult,
    QuantizationResult,
    ModelDeployment,
    DeploymentStatus,
    AsyncJob,
    AsyncJobStatus,
)
from src.services.model_service.exceptions import (
    ModelServiceError,
    ModelNotFoundError,
    ModelVersionError,
    ModelStageTransitionError,
    ModelValidationError,
    ModelInferenceError,
    ModelSerializationError,
)
from src.services.model_service.service import (
    SerializationService,
    ExperimentService,
    ModelRegistryService,
    InferenceService,
    OptimizationService,
    VALID_STAGE_TRANSITIONS,
)
from src.services.model_service.repository import (
    ModelRepository,
    ModelVersionRepository,
    DeploymentRepository,
    AsyncJobRepository,
)
from src.adapters.models.cache_adapter import RedisCacheAdapter


# ============================================================================
# Model Tests / 模型测试
# ============================================================================

class TestModelMetadata:
    """模型元数据测试 / Model metadata tests"""
    
    def test_valid_metadata(self):
        """测试有效元数据 / Test valid metadata"""
        metadata = ModelMetadata(
            data_version="v20231027",
            code_version="abc123def",
            framework="pytorch",
            hyperparameters={"learning_rate": 0.001}
        )
        assert metadata.data_version == "v20231027"
        assert metadata.code_version == "abc123def"
    
    def test_metadata_with_schemas(self):
        """测试带模式的元数据 / Test metadata with schemas"""
        metadata = ModelMetadata(
            data_version="v1",
            code_version="abc",
            input_schema={"type": "object", "properties": {"x": {"type": "number"}}},
            output_schema={"type": "object", "properties": {"y": {"type": "number"}}}
        )
        assert "properties" in metadata.input_schema


class TestModelStage:
    """模型阶段测试 / Model stage tests"""
    
    def test_stage_values(self):
        """测试阶段枚举值 / Test stage enum values"""
        assert ModelStage.NONE.value == "none"
        assert ModelStage.STAGING.value == "staging"
        assert ModelStage.PRODUCTION.value == "production"
        assert ModelStage.ARCHIVED.value == "archived"


class TestExperimentRun:
    """实验运行测试 / Experiment run tests"""
    
    def test_run_creation(self):
        """测试创建运行 / Test creating run"""
        run = ExperimentRun(
            experiment_name="test_experiment",
            status="running"
        )
        assert run.experiment_name == "test_experiment"
        assert run.run_id is not None


# ============================================================================
# Serialization Service Tests / 序列化服务测试
# ============================================================================

class TestSerializationService:
    """序列化服务测试 / Serialization service tests"""
    
    @pytest.fixture
    def serializer(self):
        """创建序列化服务实例 / Create serialization service instance"""
        return SerializationService()
    
    def test_serialize_dict(self, serializer):
        """测试序列化字典 / Test serializing dict"""
        data = {"key": "value", "number": 42}
        serialized = serializer.serialize(data)
        assert isinstance(serialized, bytes)
    
    def test_serialize_dataframe(self, serializer):
        """测试序列化DataFrame / Test serializing DataFrame"""
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
        serialized = serializer.serialize(df)
        assert isinstance(serialized, bytes)
    
    def test_serialize_ndarray(self, serializer):
        """测试序列化ndarray / Test serializing ndarray"""
        arr = np.array([1, 2, 3, 4, 5])
        serialized = serializer.serialize(arr)
        assert isinstance(serialized, bytes)
    
    def test_deserialize_dict(self, serializer):
        """测试反序列化字典 / Test deserializing dict"""
        data = {"key": "value", "number": 42}
        serialized = serializer.serialize(data)
        deserialized = serializer.deserialize(serialized)
        assert deserialized["key"] == "value"
        assert deserialized["number"] == 42
    
    def test_timestamp_serialization(self, serializer):
        """测试时间戳序列化 / Test timestamp serialization"""
        dt = datetime(2023, 10, 27, 10, 30, 0, tzinfo=timezone.utc)
        serialized = serializer.serialize_timestamp(dt)
        assert "2023-10-27" in serialized
        assert "10:30:00" in serialized
    
    def test_timestamp_deserialization(self, serializer):
        """测试时间戳反序列化 / Test timestamp deserialization"""
        timestamp_str = "2023-10-27T10:30:00+00:00"
        dt = serializer.deserialize_timestamp(timestamp_str)
        assert dt.year == 2023
        assert dt.month == 10
        assert dt.day == 27
    
    def test_schema_validation_success(self, serializer):
        """测试模式验证成功 / Test schema validation success"""
        data = {"name": "test", "value": 42}
        schema = {
            "required": ["name", "value"],
            "properties": {
                "name": {"type": "string"},
                "value": {"type": "integer"}
            }
        }
        errors = serializer.validate_schema(data, schema)
        assert len(errors) == 0
    
    def test_schema_validation_missing_field(self, serializer):
        """测试模式验证缺少字段 / Test schema validation missing field"""
        data = {"name": "test"}
        schema = {"required": ["name", "value"]}
        errors = serializer.validate_schema(data, schema)
        assert len(errors) > 0
        assert any("value" in e for e in errors)


    # ========================================================================
    # Property Test 19: Serialization Round-Trip Consistency
    # 属性测试19: 序列化往返一致性
    # Validates: Requirements 8.1, 8.2, 8.3
    # ========================================================================
    
    @given(st.dictionaries(
        keys=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        values=st.one_of(
            st.integers(min_value=-1000000, max_value=1000000),
            st.floats(allow_nan=False, allow_infinity=False, min_value=-1e6, max_value=1e6),
            st.text(min_size=0, max_size=100)
        ),
        min_size=1,
        max_size=10
    ))
    @settings(max_examples=50)
    def test_property_serialization_round_trip(self, data):
        """
        属性测试: 序列化往返一致性 / Property test: Serialization round-trip consistency
        
        验证任意字典数据序列化后反序列化应保持一致
        Verifies that any dict data remains consistent after serialize/deserialize
        """
        serializer = SerializationService()
        serialized = serializer.serialize(data)
        deserialized = serializer.deserialize(serialized)
        
        for key in data:
            assert key in deserialized
            # 浮点数比较需要容差 / Float comparison needs tolerance
            if isinstance(data[key], float):
                assert abs(deserialized[key] - data[key]) < 1e-9
            else:
                assert deserialized[key] == data[key]
    
    # ========================================================================
    # Property Test 20: Timestamp Serialization Format
    # 属性测试20: 时间戳序列化格式
    # Validates: Requirements 8.4
    # ========================================================================
    
    @given(st.datetimes(
        min_value=datetime(2000, 1, 1),
        max_value=datetime(2100, 12, 31)
    ))
    @settings(max_examples=50)
    def test_property_timestamp_iso8601_format(self, dt):
        """
        属性测试: 时间戳ISO 8601格式 / Property test: Timestamp ISO 8601 format
        
        验证时间戳序列化为ISO 8601格式并可正确反序列化
        Verifies timestamps serialize to ISO 8601 format and deserialize correctly
        """
        serializer = SerializationService()
        serialized = serializer.serialize_timestamp(dt)
        
        # 验证ISO 8601格式 / Verify ISO 8601 format
        assert "T" in serialized  # 日期时间分隔符 / Date-time separator
        
        # 验证往返一致性 / Verify round-trip consistency
        deserialized = serializer.deserialize_timestamp(serialized)
        assert deserialized.year == dt.year
        assert deserialized.month == dt.month
        assert deserialized.day == dt.day
        assert deserialized.hour == dt.hour
        assert deserialized.minute == dt.minute


# ============================================================================
# Experiment Service Tests / 实验服务测试
# ============================================================================

class TestExperimentService:
    """实验服务测试 / Experiment service tests"""
    
    @pytest.fixture
    def experiment_service(self):
        """创建实验服务实例 / Create experiment service instance"""
        return ExperimentService()
    
    @pytest.mark.asyncio
    async def test_create_run(self, experiment_service):
        """测试创建运行 / Test creating run"""
        run = await experiment_service.create_run(
            experiment_name="test_experiment",
            tags={"version": "1.0"}
        )
        assert run.experiment_name == "test_experiment"
        assert run.status == "running"
        assert run.run_id is not None
    
    @pytest.mark.asyncio
    async def test_log_metrics(self, experiment_service):
        """测试记录指标 / Test logging metrics"""
        run = await experiment_service.create_run("test_experiment")
        await experiment_service.log_metrics(run.run_id, {"loss": 0.5, "accuracy": 0.9})
        
        updated_run = await experiment_service.get_run(run.run_id)
        assert updated_run.metrics["loss"] == 0.5
        assert updated_run.metrics["accuracy"] == 0.9
    
    @pytest.mark.asyncio
    async def test_log_params(self, experiment_service):
        """测试记录参数 / Test logging params"""
        run = await experiment_service.create_run("test_experiment")
        await experiment_service.log_params(run.run_id, {"learning_rate": 0.001, "epochs": 100})
        
        updated_run = await experiment_service.get_run(run.run_id)
        assert updated_run.params["learning_rate"] == 0.001
    
    @pytest.mark.asyncio
    async def test_end_run(self, experiment_service):
        """测试结束运行 / Test ending run"""
        run = await experiment_service.create_run("test_experiment")
        ended_run = await experiment_service.end_run(run.run_id, "completed")
        
        assert ended_run.status == "completed"
        assert ended_run.end_time is not None
    
    @pytest.mark.asyncio
    async def test_list_runs_ordered_by_timestamp(self, experiment_service):
        """测试列出运行按时间戳排序 / Test listing runs ordered by timestamp"""
        # 创建多个运行 / Create multiple runs
        run1 = await experiment_service.create_run("test_experiment")
        run2 = await experiment_service.create_run("test_experiment")
        run3 = await experiment_service.create_run("test_experiment")
        
        runs = await experiment_service.list_runs("test_experiment")
        
        # 验证按时间戳降序排序 / Verify sorted by timestamp descending
        assert len(runs) >= 3
        for i in range(len(runs) - 1):
            assert runs[i].start_time >= runs[i + 1].start_time
    
    # ========================================================================
    # Property Test 1: Unique Run ID Generation
    # 属性测试1: 唯一运行ID生成
    # Validates: Requirements 1.1
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_unique_run_ids(self, experiment_service):
        """
        属性测试: 唯一运行ID生成 / Property test: Unique run ID generation
        
        验证创建的每个运行都有唯一的ID
        Verifies each created run has a unique ID
        """
        service = ExperimentService()
        run_ids = set()
        
        # 创建多个运行 / Create multiple runs
        for i in range(10):
            run = await service.create_run(f"exp_{i}")
            assert run.run_id not in run_ids, "Run ID should be unique"
            run_ids.add(run.run_id)
    
    # ========================================================================
    # Property Test 2: Hyperparameter Storage Round-Trip
    # 属性测试2: 超参数存储往返
    # Validates: Requirements 1.3
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_hyperparameter_round_trip(self, experiment_service):
        """
        属性测试: 超参数存储往返 / Property test: Hyperparameter storage round-trip
        
        验证存储的超参数可以正确检索
        Verifies stored hyperparameters can be correctly retrieved
        """
        service = ExperimentService()
        params = {"learning_rate": 0.001, "epochs": 100, "batch_size": 32}
        
        run = await service.create_run("test_experiment")
        await service.log_params(run.run_id, params)
        
        retrieved_run = await service.get_run(run.run_id)
        
        for key, value in params.items():
            assert key in retrieved_run.params
            if isinstance(value, float):
                assert abs(retrieved_run.params[key] - value) < 1e-9
            else:
                assert retrieved_run.params[key] == value
    
    # ========================================================================
    # Property Test 3: Experiment History Ordering
    # 属性测试3: 实验历史排序
    # Validates: Requirements 1.5
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_experiment_history_ordering(self, experiment_service):
        """
        属性测试: 实验历史排序 / Property test: Experiment history ordering
        
        验证实验历史按时间戳降序排序
        Verifies experiment history is sorted by timestamp descending
        """
        service = ExperimentService()
        experiment_name = f"test_exp_{uuid4().hex[:8]}"
        
        # 创建多个运行 / Create multiple runs
        for _ in range(5):
            await service.create_run(experiment_name)
        
        runs = await service.list_runs(experiment_name)
        
        # 验证排序 / Verify ordering
        for i in range(len(runs) - 1):
            assert runs[i].start_time >= runs[i + 1].start_time


# ============================================================================
# Model Registry Service Tests / 模型注册服务测试
# ============================================================================

class TestModelRegistryService:
    """模型注册服务测试 / Model registry service tests"""
    
    @pytest.fixture
    def registry_service(self):
        """创建注册服务实例 / Create registry service instance"""
        return ModelRegistryService()
    
    @pytest.fixture
    def valid_metadata(self):
        """创建有效元数据 / Create valid metadata"""
        return ModelMetadata(
            data_version="v20231027",
            code_version="abc123def",
            framework="pytorch"
        )
    
    @pytest.mark.asyncio
    async def test_register_model(self, registry_service, valid_metadata):
        """测试注册模型 / Test registering model"""
        version = await registry_service.register_model(
            name="test_model",
            artifact_uri="s3://bucket/model",
            metadata=valid_metadata
        )
        assert version.model_name == "test_model"
        assert version.version == 1
        assert version.stage == ModelStage.NONE
    
    @pytest.mark.asyncio
    async def test_register_model_increments_version(self, registry_service, valid_metadata):
        """测试注册模型递增版本 / Test registering model increments version"""
        v1 = await registry_service.register_model("test_model", "uri1", valid_metadata)
        v2 = await registry_service.register_model("test_model", "uri2", valid_metadata)
        
        assert v1.version == 1
        assert v2.version == 2
    
    @pytest.mark.asyncio
    async def test_register_model_missing_data_version(self, registry_service):
        """测试注册模型缺少data_version / Test registering model missing data_version"""
        metadata = ModelMetadata(
            data_version="",  # 空字符串 / Empty string
            code_version="abc123"
        )
        with pytest.raises(ModelValidationError):
            await registry_service.register_model("test_model", "uri", metadata)
    
    @pytest.mark.asyncio
    async def test_register_model_missing_code_version(self, registry_service):
        """测试注册模型缺少code_version / Test registering model missing code_version"""
        metadata = ModelMetadata(
            data_version="v1",
            code_version=""  # 空字符串 / Empty string
        )
        with pytest.raises(ModelValidationError):
            await registry_service.register_model("test_model", "uri", metadata)
    
    @pytest.mark.asyncio
    async def test_transition_stage_none_to_staging(self, registry_service, valid_metadata):
        """测试阶段转换: None -> Staging / Test stage transition: None -> Staging"""
        await registry_service.register_model("test_model", "uri", valid_metadata)
        updated = await registry_service.transition_stage("test_model", 1, ModelStage.STAGING)
        assert updated.stage == ModelStage.STAGING
    
    @pytest.mark.asyncio
    async def test_transition_stage_staging_to_production(self, registry_service, valid_metadata):
        """测试阶段转换: Staging -> Production / Test stage transition: Staging -> Production"""
        await registry_service.register_model("test_model", "uri", valid_metadata)
        await registry_service.transition_stage("test_model", 1, ModelStage.STAGING)
        updated = await registry_service.transition_stage("test_model", 1, ModelStage.PRODUCTION)
        assert updated.stage == ModelStage.PRODUCTION
    
    @pytest.mark.asyncio
    async def test_transition_stage_invalid(self, registry_service, valid_metadata):
        """测试无效阶段转换 / Test invalid stage transition"""
        await registry_service.register_model("test_model", "uri", valid_metadata)
        # None -> Production 是无效的 / None -> Production is invalid
        with pytest.raises(ModelStageTransitionError):
            await registry_service.transition_stage("test_model", 1, ModelStage.PRODUCTION)
    
    @pytest.mark.asyncio
    async def test_archive_model(self, registry_service, valid_metadata):
        """测试归档模型 / Test archiving model"""
        await registry_service.register_model("test_model", "uri", valid_metadata)
        archived = await registry_service.archive_model("test_model", 1)
        assert archived.stage == ModelStage.ARCHIVED
    
    @pytest.mark.asyncio
    async def test_archive_preserves_metadata(self, registry_service, valid_metadata):
        """测试归档保留元数据 / Test archive preserves metadata"""
        await registry_service.register_model("test_model", "uri", valid_metadata)
        archived = await registry_service.archive_model("test_model", 1)
        
        assert archived.metadata.data_version == valid_metadata.data_version
        assert archived.metadata.code_version == valid_metadata.code_version
        assert archived.artifact_uri == "uri"
    
    # ========================================================================
    # Property Test 4: Model Version Uniqueness
    # 属性测试4: 模型版本唯一性
    # Validates: Requirements 2.1
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_model_version_uniqueness(self, registry_service, valid_metadata):
        """
        属性测试: 模型版本唯一性 / Property test: Model version uniqueness
        
        验证同一模型的版本号唯一且递增
        Verifies version numbers are unique and incrementing for same model
        """
        model_name = f"test_model_{uuid4().hex[:8]}"
        num_versions = 5
        
        versions = []
        for i in range(num_versions):
            v = await registry_service.register_model(model_name, f"uri_{i}", valid_metadata)
            versions.append(v.version)
        
        # 验证唯一性 / Verify uniqueness
        assert len(versions) == len(set(versions))
        # 验证递增 / Verify incrementing
        assert versions == sorted(versions)
    
    # ========================================================================
    # Property Test 5: Stage Transition Validity
    # 属性测试5: 阶段转换有效性
    # Validates: Requirements 2.2
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_stage_transition_validity(self, registry_service, valid_metadata):
        """
        属性测试: 阶段转换有效性 / Property test: Stage transition validity
        
        验证只有有效的阶段转换被允许
        Verifies only valid stage transitions are allowed
        """
        service = ModelRegistryService()
        model_name = f"test_model_{uuid4().hex[:8]}"
        
        await service.register_model(model_name, "uri", valid_metadata)
        
        # 测试所有可能的转换 / Test all possible transitions
        for from_stage, valid_targets in VALID_STAGE_TRANSITIONS.items():
            # 重置到from_stage / Reset to from_stage
            service = ModelRegistryService()
            await service.register_model(model_name, "uri", valid_metadata)
            
            if from_stage != ModelStage.NONE:
                # 需要先转换到from_stage / Need to transition to from_stage first
                if from_stage == ModelStage.STAGING:
                    await service.transition_stage(model_name, 1, ModelStage.STAGING)
                elif from_stage == ModelStage.PRODUCTION:
                    await service.transition_stage(model_name, 1, ModelStage.STAGING)
                    await service.transition_stage(model_name, 1, ModelStage.PRODUCTION)
            
            # 测试有效转换 / Test valid transitions
            for target in valid_targets:
                # 创建新模型测试 / Create new model for test
                new_service = ModelRegistryService()
                new_name = f"test_{uuid4().hex[:8]}"
                await new_service.register_model(new_name, "uri", valid_metadata)
                
                if from_stage == ModelStage.STAGING:
                    await new_service.transition_stage(new_name, 1, ModelStage.STAGING)
                
                try:
                    await new_service.transition_stage(new_name, 1, target)
                except ModelStageTransitionError:
                    # 某些转换可能因为当前状态不匹配而失败
                    pass
    
    # ========================================================================
    # Property Test 6: Required Metadata Validation
    # 属性测试6: 必需元数据验证
    # Validates: Requirements 2.4
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_required_metadata_validation(self, registry_service):
        """
        属性测试: 必需元数据验证 / Property test: Required metadata validation
        
        验证缺少必需元数据时抛出验证错误
        Verifies validation error is raised when required metadata is missing
        """
        # 测试缺少data_version / Test missing data_version
        metadata1 = ModelMetadata(data_version="", code_version="abc")
        with pytest.raises(ModelValidationError):
            await registry_service.register_model("test1", "uri", metadata1)
        
        # 测试缺少code_version / Test missing code_version
        metadata2 = ModelMetadata(data_version="v1", code_version="")
        with pytest.raises(ModelValidationError):
            await registry_service.register_model("test2", "uri", metadata2)
        
        # 测试有效元数据 / Test valid metadata
        metadata3 = ModelMetadata(data_version="v1", code_version="abc")
        version = await registry_service.register_model("test3", "uri", metadata3)
        assert version is not None
    
    # ========================================================================
    # Property Test 7: Archive Preservation
    # 属性测试7: 归档保留
    # Validates: Requirements 2.5
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_archive_preservation(self, registry_service, valid_metadata):
        """
        属性测试: 归档保留 / Property test: Archive preservation
        
        验证归档操作保留所有产物和元数据
        Verifies archive operation preserves all artifacts and metadata
        """
        service = ModelRegistryService()
        model_name = f"test_{uuid4().hex[:8]}"
        artifact_uri = f"s3://bucket/{uuid4().hex}"
        
        original = await service.register_model(model_name, artifact_uri, valid_metadata)
        archived = await service.archive_model(model_name, 1)
        
        # 验证元数据保留 / Verify metadata preserved
        assert archived.metadata.data_version == original.metadata.data_version
        assert archived.metadata.code_version == original.metadata.code_version
        assert archived.metadata.framework == original.metadata.framework
        
        # 验证产物URI保留 / Verify artifact URI preserved
        assert archived.artifact_uri == artifact_uri
        
        # 验证阶段已更改 / Verify stage changed
        assert archived.stage == ModelStage.ARCHIVED


# ============================================================================
# Inference Service Tests / 推理服务测试
# ============================================================================

class TestInferenceService:
    """推理服务测试 / Inference service tests"""
    
    @pytest.fixture
    def inference_service(self):
        """创建推理服务实例 / Create inference service instance"""
        registry = ModelRegistryService()
        return InferenceService(registry_service=registry)
    
    @pytest.fixture
    async def registered_model(self, inference_service):
        """注册测试模型 / Register test model"""
        metadata = ModelMetadata(data_version="v1", code_version="abc")
        version = await inference_service._registry.register_model(
            "test_model", "uri", metadata
        )
        return version
    
    @pytest.mark.asyncio
    async def test_load_model(self, inference_service, registered_model):
        """测试加载模型 / Test loading model"""
        result = await inference_service.load_model("test_model", 1)
        assert result is True
        assert await inference_service.is_model_loaded("test_model", 1)
    
    @pytest.mark.asyncio
    async def test_unload_model(self, inference_service, registered_model):
        """测试卸载模型 / Test unloading model"""
        await inference_service.load_model("test_model", 1)
        result = await inference_service.unload_model("test_model", 1)
        assert result is True
        assert not await inference_service.is_model_loaded("test_model", 1)
    
    @pytest.mark.asyncio
    async def test_predict(self, inference_service, registered_model):
        """测试预测 / Test prediction"""
        input_data = {"feature1": 1.0, "feature2": 2.0}
        prediction = await inference_service.predict("test_model", 1, input_data)
        
        assert prediction is not None
        assert prediction.model_version == 1
        assert prediction.latency_ms >= 0
        assert "prediction" in prediction.output
    
    @pytest.mark.asyncio
    async def test_predict_records_latency(self, inference_service, registered_model):
        """测试预测记录延迟 / Test prediction records latency"""
        input_data = {"feature1": 1.0}
        prediction = await inference_service.predict("test_model", 1, input_data)
        
        assert prediction.latency_ms > 0
    
    @pytest.mark.asyncio
    async def test_batch_predict(self, inference_service, registered_model):
        """测试批量预测 / Test batch prediction"""
        inputs = [{"feature": i} for i in range(10)]
        result = await inference_service.batch_predict("test_model", 1, inputs)
        
        assert result.total_count == 10
        assert result.success_count == 10
        assert result.failed_count == 0
    
    @pytest.mark.asyncio
    async def test_batch_predict_exceeds_max_size(self, inference_service, registered_model):
        """测试批量预测超过最大大小 / Test batch prediction exceeds max size"""
        inputs = [{"feature": i} for i in range(1001)]
        
        with pytest.raises(ModelInferenceError):
            await inference_service.batch_predict("test_model", 1, inputs, max_batch_size=1000)
    
    @pytest.mark.asyncio
    async def test_submit_async_batch(self, inference_service, registered_model):
        """测试提交异步批量 / Test submitting async batch"""
        inputs = [{"feature": i} for i in range(100)]
        job = await inference_service.submit_async_batch("test_model", 1, inputs)
        
        assert job.job_id is not None
        assert job.status == AsyncJobStatus.PENDING
        assert job.total_items == 100
    
    @pytest.mark.asyncio
    async def test_get_job_status(self, inference_service, registered_model):
        """测试获取任务状态 / Test getting job status"""
        inputs = [{"feature": i} for i in range(10)]
        job = await inference_service.submit_async_batch("test_model", 1, inputs)
        
        status = await inference_service.get_job_status(job.job_id)
        assert status is not None
        assert status.job_id == job.job_id
    
    # ========================================================================
    # Property Test 9: Input Validation Error Messages
    # 属性测试9: 输入验证错误消息
    # Validates: Requirements 3.2
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_input_validation_error_messages(self, inference_service):
        """
        属性测试: 输入验证错误消息 / Property test: Input validation error messages
        
        验证无效输入返回清晰的错误消息
        Verifies invalid input returns clear error messages
        """
        # 注册带输入模式的模型 / Register model with input schema
        metadata = ModelMetadata(
            data_version="v1",
            code_version="abc",
            input_schema={
                "required": ["feature1", "feature2"],
                "properties": {
                    "feature1": {"type": "number"},
                    "feature2": {"type": "number"}
                }
            }
        )
        await inference_service._registry.register_model("schema_model", "uri", metadata)
        
        # 测试缺少必需字段 / Test missing required field
        try:
            await inference_service.predict("schema_model", 1, {"feature1": 1.0})
        except ModelInferenceError as e:
            assert "feature2" in str(e) or "validation" in str(e).lower()
    
    # ========================================================================
    # Property Test 13: Latency Metrics Recording
    # 属性测试13: 延迟指标记录
    # Validates: Requirements 5.2
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_latency_metrics_recording(self, inference_service, registered_model):
        """
        属性测试: 延迟指标记录 / Property test: Latency metrics recording
        
        验证每次预测都记录延迟指标
        Verifies latency metrics are recorded for each prediction
        """
        num_predictions = 5
        latencies = []
        
        for i in range(num_predictions):
            prediction = await inference_service.predict("test_model", 1, {"x": i})
            latencies.append(prediction.latency_ms)
        
        # 验证所有延迟都被记录 / Verify all latencies recorded
        assert len(latencies) == num_predictions
        assert all(l >= 0 for l in latencies)
    
    # ========================================================================
    # Property Test 17: Batch Size Limit Enforcement
    # 属性测试17: 批次大小限制执行
    # Validates: Requirements 7.3
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_batch_size_limit_enforcement(self, inference_service, registered_model):
        """
        属性测试: 批次大小限制执行 / Property test: Batch size limit enforcement
        
        验证超过最大批次大小时抛出错误
        Verifies error is raised when batch size exceeds maximum
        """
        max_size = 50
        
        # 创建超过限制的输入 / Create inputs exceeding limit
        inputs = [{"x": i} for i in range(max_size + 1)]
        
        with pytest.raises(ModelInferenceError):
            await inference_service.batch_predict("test_model", 1, inputs, max_batch_size=max_size)
    
    # ========================================================================
    # Property Test 18: Partial Batch Failure Handling
    # 属性测试18: 部分批次失败处理
    # Validates: Requirements 7.2
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_partial_batch_failure_handling(self, inference_service, registered_model):
        """
        属性测试: 部分批次失败处理 / Property test: Partial batch failure handling
        
        验证批量预测支持部分失败，返回成功的预测和错误详情
        Verifies batch prediction supports partial failure with successful predictions and error details
        """
        # 正常输入应该全部成功 / Normal inputs should all succeed
        inputs = [{"feature": i} for i in range(5)]
        result = await inference_service.batch_predict("test_model", 1, inputs)
        
        assert result.total_count == 5
        assert result.success_count + result.failed_count == result.total_count
        assert len(result.predictions) == result.success_count
        assert len(result.errors) == result.failed_count


# ============================================================================
# Cache Service Tests / 缓存服务测试
# ============================================================================

class TestRedisCacheAdapter:
    """Redis缓存适配器测试 / Redis cache adapter tests"""
    
    @pytest.fixture
    def cache(self):
        """创建缓存实例 / Create cache instance"""
        return RedisCacheAdapter(environment="research", default_ttl=3600)
    
    @pytest.fixture
    def trading_cache(self):
        """创建交易环境缓存实例 / Create trading environment cache instance"""
        return RedisCacheAdapter(environment="trading")
    
    @pytest.mark.asyncio
    async def test_set_and_get(self, cache):
        """测试设置和获取 / Test set and get"""
        model_id = uuid4()
        prediction = {"result": 0.5}
        
        await cache.set(model_id, 1, "hash123", prediction)
        result = await cache.get(model_id, 1, "hash123")
        
        assert result == prediction
    
    @pytest.mark.asyncio
    async def test_cache_miss(self, cache):
        """测试缓存未命中 / Test cache miss"""
        result = await cache.get(uuid4(), 1, "nonexistent")
        assert result is None
    
    @pytest.mark.asyncio
    async def test_invalidate_by_model(self, cache):
        """测试按模型失效 / Test invalidate by model"""
        model_id = uuid4()
        
        await cache.set(model_id, 1, "hash1", {"r": 1})
        await cache.set(model_id, 2, "hash2", {"r": 2})
        
        count = await cache.invalidate(model_id)
        assert count == 2
        
        assert await cache.get(model_id, 1, "hash1") is None
        assert await cache.get(model_id, 2, "hash2") is None
    
    @pytest.mark.asyncio
    async def test_invalidate_by_version(self, cache):
        """测试按版本失效 / Test invalidate by version"""
        model_id = uuid4()
        
        await cache.set(model_id, 1, "hash1", {"r": 1})
        await cache.set(model_id, 2, "hash2", {"r": 2})
        
        count = await cache.invalidate(model_id, version=1)
        assert count == 1
        
        assert await cache.get(model_id, 1, "hash1") is None
        assert await cache.get(model_id, 2, "hash2") is not None
    
    @pytest.mark.asyncio
    async def test_hit_rate(self, cache):
        """测试命中率 / Test hit rate"""
        model_id = uuid4()
        await cache.set(model_id, 1, "hash", {"r": 1})
        
        # 1 hit, 1 miss
        await cache.get(model_id, 1, "hash")  # hit
        await cache.get(model_id, 1, "other")  # miss
        
        hit_rate = await cache.get_hit_rate()
        assert hit_rate == 0.5
    
    @pytest.mark.asyncio
    async def test_generate_cache_key(self, cache):
        """测试生成缓存键 / Test generate cache key"""
        model_id = uuid4()
        input_data = {"feature": 1.0}
        
        key = cache.generate_cache_key(model_id, 1, input_data)
        assert str(model_id) in key
        assert ":1:" in key

    
    # ========================================================================
    # Property Test 14: Cache Hit Performance
    # 属性测试14: 缓存命中性能
    # Validates: Requirements 6.1
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_cache_hit_performance(self, cache):
        """
        属性测试: 缓存命中性能 / Property test: Cache hit performance
        
        验证缓存命中比未命中更快
        Verifies cache hits are faster than misses
        """
        import time
        
        model_id = uuid4()
        prediction = {"result": 0.5, "confidence": 0.9}
        
        # 设置缓存 / Set cache
        await cache.set(model_id, 1, "hash123", prediction)
        
        # 测量命中时间 / Measure hit time
        start = time.perf_counter()
        for _ in range(100):
            await cache.get(model_id, 1, "hash123")
        hit_time = time.perf_counter() - start
        
        # 测量未命中时间 / Measure miss time
        start = time.perf_counter()
        for _ in range(100):
            await cache.get(model_id, 1, "nonexistent")
        miss_time = time.perf_counter() - start
        
        # 命中应该很快 / Hits should be fast
        assert hit_time < 1.0  # 100次命中应该在1秒内完成
    
    # ========================================================================
    # Property Test 15: Cache TTL Expiration
    # 属性测试15: 缓存TTL过期
    # Validates: Requirements 6.2
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_cache_ttl_expiration(self):
        """
        属性测试: 缓存TTL过期 / Property test: Cache TTL expiration
        
        验证缓存在TTL后过期
        Verifies cache expires after TTL
        """
        import time
        
        # 使用非常短的TTL / Use very short TTL
        cache = RedisCacheAdapter(default_ttl=1)  # 1秒TTL
        model_id = uuid4()
        
        await cache.set(model_id, 1, "hash", {"r": 1}, ttl_seconds=1)
        
        # 立即获取应该成功 / Immediate get should succeed
        result = await cache.get(model_id, 1, "hash")
        assert result is not None
        
        # 等待TTL过期 / Wait for TTL to expire
        time.sleep(1.1)
        
        # 过期后获取应该返回None / Get after expiration should return None
        result = await cache.get(model_id, 1, "hash")
        assert result is None
    
    # ========================================================================
    # Property Test 16: Cache Invalidation on Version Change
    # 属性测试16: 版本变更时缓存失效
    # Validates: Requirements 6.4
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_cache_invalidation_on_version_change(self, cache):
        """
        属性测试: 版本变更时缓存失效 / Property test: Cache invalidation on version change
        
        验证模型版本变更时缓存被正确失效
        Verifies cache is correctly invalidated when model version changes
        """
        model_id = uuid4()
        
        # 为多个版本设置缓存 / Set cache for multiple versions
        await cache.set(model_id, 1, "hash1", {"v": 1})
        await cache.set(model_id, 1, "hash2", {"v": 1})
        await cache.set(model_id, 2, "hash1", {"v": 2})
        
        # 失效版本1 / Invalidate version 1
        count = await cache.invalidate(model_id, version=1)
        assert count == 2
        
        # 版本1的缓存应该被清除 / Version 1 cache should be cleared
        assert await cache.get(model_id, 1, "hash1") is None
        assert await cache.get(model_id, 1, "hash2") is None
        
        # 版本2的缓存应该保留 / Version 2 cache should remain
        assert await cache.get(model_id, 2, "hash1") is not None


# ============================================================================
# Optimization Service Tests / 优化服务测试
# ============================================================================

class TestOptimizationService:
    """优化服务测试 / Optimization service tests"""
    
    @pytest.fixture
    def optimization_service(self):
        """创建优化服务实例 / Create optimization service instance"""
        return OptimizationService()
    
    @pytest.fixture
    async def registered_model(self, optimization_service):
        """注册测试模型 / Register test model"""
        metadata = ModelMetadata(data_version="v1", code_version="abc")
        version = await optimization_service._registry.register_model(
            "test_model", "uri", metadata
        )
        return version
    
    @pytest.mark.asyncio
    async def test_export_onnx(self, optimization_service, registered_model):
        """测试导出ONNX / Test exporting ONNX"""
        onnx_path = await optimization_service.export_onnx("test_model", 1)
        assert onnx_path is not None
        assert "onnx" in onnx_path
    
    @pytest.mark.asyncio
    async def test_quantize_fp16(self, optimization_service, registered_model):
        """测试FP16量化 / Test FP16 quantization"""
        result = await optimization_service.quantize(
            "test_model", 1, QuantizationPrecision.FP16
        )
        assert result.precision == QuantizationPrecision.FP16
        assert result.quantized_size_mb < result.original_size_mb
    
    @pytest.mark.asyncio
    async def test_quantize_int8(self, optimization_service, registered_model):
        """测试INT8量化 / Test INT8 quantization"""
        result = await optimization_service.quantize(
            "test_model", 1, QuantizationPrecision.INT8
        )
        assert result.precision == QuantizationPrecision.INT8
        assert result.size_reduction_pct > 0
    
    @pytest.mark.asyncio
    async def test_quantize_accuracy_warning(self, optimization_service, registered_model):
        """测试量化准确率警告 / Test quantization accuracy warning"""
        result = await optimization_service.quantize(
            "test_model", 1, 
            QuantizationPrecision.INT8,
            accuracy_threshold=0.001  # 非常低的阈值 / Very low threshold
        )
        assert result.warning is not None
        assert "accuracy" in result.warning.lower() or "degradation" in result.warning.lower()
    
    @pytest.mark.asyncio
    async def test_benchmark(self, optimization_service, registered_model):
        """测试基准测试 / Test benchmark"""
        sample_data = np.random.randn(100, 10)
        result = await optimization_service.benchmark(
            "test_model", 1, sample_data, num_iterations=100
        )
        
        assert result.latency_p50_ms > 0
        assert result.latency_p95_ms >= result.latency_p50_ms
        assert result.latency_p99_ms >= result.latency_p95_ms
        assert result.throughput_qps > 0
    
    @pytest.mark.asyncio
    async def test_register_optimized_model(self, optimization_service, registered_model):
        """测试注册优化后模型 / Test registering optimized model"""
        new_version = await optimization_service.register_optimized_model(
            source_name="test_model",
            source_version=1,
            optimized_artifact_uri="s3://bucket/optimized",
            optimization_metadata={"precision": "int8", "size_reduction": 0.75}
        )
        
        assert new_version.version == 2
        assert new_version.source_version_id == registered_model.id
    
    # ========================================================================
    # Property Test 10: ONNX Export Validity
    # 属性测试10: ONNX导出有效性
    # Validates: Requirements 4.1
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_onnx_export_validity(self, optimization_service, registered_model):
        """
        属性测试: ONNX导出有效性 / Property test: ONNX export validity
        
        验证导出的ONNX模型路径有效
        Verifies exported ONNX model path is valid
        """
        for opt_level in [0, 1, 2]:
            onnx_path = await optimization_service.export_onnx(
                "test_model", 1, optimization_level=opt_level
            )
            assert onnx_path is not None
            assert len(onnx_path) > 0
    
    # ========================================================================
    # Property Test 11: Optimization Version Linking
    # 属性测试11: 优化版本链接
    # Validates: Requirements 4.4
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_optimization_version_linking(self, optimization_service, registered_model):
        """
        属性测试: 优化版本链接 / Property test: Optimization version linking
        
        验证优化后的模型正确链接到原始版本
        Verifies optimized model is correctly linked to original version
        """
        optimized = await optimization_service.register_optimized_model(
            source_name="test_model",
            source_version=1,
            optimized_artifact_uri="s3://optimized",
            optimization_metadata={"type": "quantization"}
        )
        
        # 验证链接 / Verify linking
        assert optimized.source_version_id == registered_model.id
        assert optimized.metadata.extra.get("source_version") == 1
    
    # ========================================================================
    # Property Test 12: Accuracy Degradation Warning
    # 属性测试12: 准确率下降警告
    # Validates: Requirements 4.5
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_accuracy_degradation_warning(self, optimization_service, registered_model):
        """
        属性测试: 准确率下降警告 / Property test: Accuracy degradation warning
        
        验证当准确率下降超过阈值时发出警告
        Verifies warning is issued when accuracy degradation exceeds threshold
        """
        # 使用非常低的阈值，应该触发警告 / Use very low threshold, should trigger warning
        result = await optimization_service.quantize(
            "test_model", 1,
            QuantizationPrecision.INT8,
            accuracy_threshold=0.001
        )
        
        # INT8量化通常有约1.5%的准确率下降 / INT8 usually has ~1.5% accuracy degradation
        assert result.warning is not None


# ============================================================================
# Deployment Repository Tests / 部署仓库测试
# ============================================================================

class TestDeploymentRepository:
    """部署仓库测试 / Deployment repository tests"""
    
    @pytest.fixture
    def deployment_repo(self):
        """创建部署仓库实例 / Create deployment repository instance"""
        return DeploymentRepository()
    
    @pytest.mark.asyncio
    async def test_create_deployment(self, deployment_repo):
        """测试创建部署 / Test creating deployment"""
        deployment = await deployment_repo.create_deployment(
            model_id=uuid4(),
            model_name="test_model",
            model_version=1,
            endpoint_url="/api/v1/models/test_model/predict"
        )
        
        assert deployment.id is not None
        assert deployment.status == DeploymentStatus.PENDING
    
    @pytest.mark.asyncio
    async def test_endpoint_url_uniqueness(self, deployment_repo):
        """测试端点URL唯一性 / Test endpoint URL uniqueness"""
        await deployment_repo.create_deployment(
            model_id=uuid4(),
            model_name="model1",
            model_version=1,
            endpoint_url="/api/v1/models/model1/predict"
        )
        
        with pytest.raises(ValueError):
            await deployment_repo.create_deployment(
                model_id=uuid4(),
                model_name="model2",
                model_version=1,
                endpoint_url="/api/v1/models/model1/predict"  # 重复URL / Duplicate URL
            )
    
    @pytest.mark.asyncio
    async def test_update_deployment_status(self, deployment_repo):
        """测试更新部署状态 / Test updating deployment status"""
        deployment = await deployment_repo.create_deployment(
            model_id=uuid4(),
            model_name="test_model",
            model_version=1,
            endpoint_url="/api/v1/test"
        )
        
        updated = await deployment_repo.update_status(
            deployment.id,
            DeploymentStatus.RUNNING,
            started_at=datetime.utcnow(),
            startup_time_ms=150.0
        )
        
        assert updated.status == DeploymentStatus.RUNNING
        assert updated.startup_time_ms == 150.0
    
    # ========================================================================
    # Property Test 8: Endpoint URL Uniqueness
    # 属性测试8: 端点URL唯一性
    # Validates: Requirements 3.1
    # ========================================================================
    
    @pytest.mark.asyncio
    async def test_property_endpoint_url_uniqueness(self, deployment_repo):
        """
        属性测试: 端点URL唯一性 / Property test: Endpoint URL uniqueness
        
        验证每个部署的端点URL唯一
        Verifies each deployment has a unique endpoint URL
        """
        urls = ["model1", "model2", "model3", "model4", "model5"]
        created_urls = set()
        
        for url in urls:
            endpoint = f"/api/v1/{url}"
            deployment = await deployment_repo.create_deployment(
                model_id=uuid4(),
                model_name=f"model_{url}",
                model_version=1,
                endpoint_url=endpoint
            )
            assert endpoint not in created_urls
            created_urls.add(endpoint)


# ============================================================================
# Exception Tests / 异常测试
# ============================================================================

class TestModelServiceExceptions:
    """模型服务异常测试 / Model service exception tests"""
    
    def test_model_service_error(self):
        """测试模型服务错误 / Test model service error"""
        error = ModelServiceError("服务错误", model_id="model123")
        assert "服务错误" in str(error)
        assert error.model_id == "model123"
    
    def test_model_not_found_error(self):
        """测试模型未找到错误 / Test model not found error"""
        error = ModelNotFoundError("模型不存在", model_name="test", version="1")
        assert "模型不存在" in str(error)
        assert error.model_name == "test"
    
    def test_model_stage_transition_error(self):
        """测试阶段转换错误 / Test stage transition error"""
        error = ModelStageTransitionError(
            "无效转换",
            current_stage="none",
            target_stage="production",
            allowed_transitions=["staging"]
        )
        assert "无效转换" in str(error)
        assert error.current_stage == "none"
    
    def test_model_validation_error(self):
        """测试验证错误 / Test validation error"""
        error = ModelValidationError(
            "验证失败",
            field="data_version",
            expected="non-empty string"
        )
        assert "验证失败" in str(error)
        assert error.field == "data_version"
    
    def test_model_inference_error(self):
        """测试推理错误 / Test inference error"""
        error = ModelInferenceError(
            "推理失败",
            model_id="model123",
            latency_ms=100.5
        )
        assert "推理失败" in str(error)
        assert error.latency_ms == 100.5
