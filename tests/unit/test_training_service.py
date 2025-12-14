"""
训练服务单元测试 / Training Service Unit Tests

测试Ray分布式训练服务的核心功能
Tests core functionality of Ray distributed training service
"""
import pytest
import asyncio
from datetime import datetime
from typing import Dict, Any
import numpy as np

from src.services.training_service import (
    JobStatus,
    SearchAlgorithm,
    TrialStatus,
    ResourceType,
    GradientStrategy,
    ResourceRequirement,
    SearchSpace,
    TrialConfig,
    TrialResult,
    JobConfig,
    JobProgress,
    Checkpoint,
    ClusterNode,
    PipelineStage,
    TrainingPipeline,
)
from src.services.training_service.repository import (
    TrainingJobRepository,
    TrialRepository,
    CheckpointRepository,
    ClusterNodeRepository,
    TrainingPipelineRepository,
    TrainingAuditLogRepository,
)
from src.adapters.ray import (
    RayClusterManager,
    RayJobManager,
    RayHyperparameterSearch,
    RayCheckpointManager,
    RayTrainingPipeline,
    DataParallelTrainer,
)


# ============================================================================
# Model Tests / 模型测试
# ============================================================================

class TestSearchSpace:
    """搜索空间测试 / Search Space Tests"""
    
    def test_validate_valid_search_space(self):
        """测试有效搜索空间验证 / Test valid search space validation"""
        search_space = SearchSpace(parameters={
            "learning_rate": {"type": "loguniform", "min": 0.0001, "max": 0.1},
            "batch_size": {"type": "choice", "values": [16, 32, 64, 128]},
            "hidden_size": {"type": "randint", "min": 64, "max": 512},
        })
        
        errors = search_space.validate()
        assert len(errors) == 0
    
    def test_validate_invalid_type(self):
        """测试无效类型验证 / Test invalid type validation"""
        search_space = SearchSpace(parameters={
            "param": {"type": "invalid_type", "min": 0, "max": 1},
        })
        
        errors = search_space.validate()
        assert len(errors) > 0
        assert "invalid type" in errors[0].lower()
    
    def test_validate_invalid_range(self):
        """测试无效范围验证 / Test invalid range validation"""
        search_space = SearchSpace(parameters={
            "param": {"type": "uniform", "min": 10, "max": 5},  # min > max
        })
        
        errors = search_space.validate()
        assert len(errors) > 0
        assert "min" in errors[0].lower()
    
    def test_validate_empty_choice(self):
        """测试空选择列表验证 / Test empty choice list validation"""
        search_space = SearchSpace(parameters={
            "param": {"type": "choice", "values": []},
        })
        
        errors = search_space.validate()
        assert len(errors) > 0


class TestJobConfig:
    """作业配置测试 / Job Config Tests"""
    
    def test_to_dict_and_from_dict(self):
        """测试序列化和反序列化 / Test serialization and deserialization"""
        config = JobConfig(
            name="test_job",
            model_type="lstm",
            training_script="train.py",
            num_workers=4,
            num_trials=10,
        )
        
        data = config.to_dict()
        restored = JobConfig.from_dict(data)
        
        assert restored.name == config.name
        assert restored.model_type == config.model_type
        assert restored.num_workers == config.num_workers
        assert restored.num_trials == config.num_trials


class TestTrainingPipeline:
    """训练管道测试 / Training Pipeline Tests"""
    
    def test_to_json_and_from_json(self):
        """测试JSON序列化往返 / Test JSON serialization round-trip"""
        pipeline = TrainingPipeline(
            name="test_pipeline",
            stages=[
                PipelineStage(stage_id="1", name="load", stage_type="data_load"),
                PipelineStage(stage_id="2", name="train", stage_type="train"),
            ],
        )
        
        json_str = pipeline.to_json()
        restored = TrainingPipeline.from_json(json_str)
        
        assert restored.name == pipeline.name
        assert len(restored.stages) == len(pipeline.stages)
        assert restored.stages[0].name == pipeline.stages[0].name
        assert restored.stages[1].stage_type == pipeline.stages[1].stage_type


# ============================================================================
# Repository Tests / 仓库测试
# ============================================================================

class TestTrainingJobRepository:
    """训练作业仓库测试 / Training Job Repository Tests"""
    
    @pytest.fixture
    def repo(self):
        return TrainingJobRepository()
    
    @pytest.mark.asyncio
    async def test_create_and_get(self, repo):
        """测试创建和获取 / Test create and get"""
        config = JobConfig(name="test_job", model_type="lstm", training_script="train.py")
        
        created = await repo.create(config)
        retrieved = await repo.get(config.job_id)
        
        assert retrieved is not None
        assert retrieved.name == config.name
    
    @pytest.mark.asyncio
    async def test_update_status(self, repo):
        """测试更新状态 / Test update status"""
        config = JobConfig(name="test_job", model_type="lstm", training_script="train.py")
        await repo.create(config)
        
        await repo.update_status(config.job_id, JobStatus.RUNNING)
        status = await repo.get_status(config.job_id)
        
        assert status == JobStatus.RUNNING
    
    @pytest.mark.asyncio
    async def test_list_with_filter(self, repo):
        """测试带过滤的列表 / Test list with filter"""
        config1 = JobConfig(name="job1", model_type="lstm", training_script="train.py", created_by="user1")
        config2 = JobConfig(name="job2", model_type="lstm", training_script="train.py", created_by="user2")
        
        await repo.create(config1)
        await repo.create(config2)
        
        jobs = await repo.list(user="user1")
        assert len(jobs) == 1
        assert jobs[0].name == "job1"
    
    @pytest.mark.asyncio
    async def test_delete(self, repo):
        """测试删除 / Test delete"""
        config = JobConfig(name="test_job", model_type="lstm", training_script="train.py")
        await repo.create(config)
        
        result = await repo.delete(config.job_id)
        assert result is True
        
        retrieved = await repo.get(config.job_id)
        assert retrieved is None


class TestCheckpointRepository:
    """检查点仓库测试 / Checkpoint Repository Tests"""
    
    @pytest.fixture
    def repo(self):
        return CheckpointRepository()
    
    @pytest.mark.asyncio
    async def test_create_and_list(self, repo):
        """测试创建和列表 / Test create and list"""
        checkpoint = Checkpoint(
            job_id="job1",
            trial_id="trial1",
            epoch=10,
            path="/checkpoints/epoch_10",
            metrics={"loss": 0.5},
        )
        
        await repo.create(checkpoint)
        checkpoints = await repo.list_by_job("job1")
        
        assert len(checkpoints) == 1
        assert checkpoints[0].epoch == 10
    
    @pytest.mark.asyncio
    async def test_cleanup_old(self, repo):
        """测试清理旧检查点 / Test cleanup old checkpoints"""
        for i in range(5):
            checkpoint = Checkpoint(
                job_id="job1",
                trial_id="trial1",
                epoch=i * 10,
                path=f"/checkpoints/epoch_{i * 10}",
            )
            await repo.create(checkpoint)
        
        deleted = await repo.cleanup_old("job1", keep_count=2)
        
        assert deleted == 3
        remaining = await repo.list_by_job("job1")
        assert len(remaining) == 2


# ============================================================================
# Adapter Tests / 适配器测试
# ============================================================================

class TestRayClusterManager:
    """Ray集群管理器测试 / Ray Cluster Manager Tests"""
    
    @pytest.fixture
    def manager(self):
        return RayClusterManager()
    
    @pytest.mark.asyncio
    async def test_initialize(self, manager):
        """测试初始化 / Test initialization"""
        result = await manager.initialize()
        assert result is True
    
    @pytest.mark.asyncio
    async def test_get_available_resources(self, manager):
        """测试获取可用资源 / Test get available resources"""
        await manager.initialize()
        resources = await manager.get_available_resources()
        
        assert "cpu" in resources
        assert "gpu" in resources
        assert "memory_gb" in resources
    
    @pytest.mark.asyncio
    async def test_allocate_and_release_resources(self, manager):
        """测试分配和释放资源 / Test allocate and release resources"""
        await manager.initialize()
        
        # 分配资源 / Allocate resources
        result = await manager.allocate_resources("job1", cpu=2.0, gpu=0.0, memory_gb=4.0)
        assert result is True
        
        # 释放资源 / Release resources
        result = await manager.release_resources("job1")
        assert result is True
    
    @pytest.mark.asyncio
    async def test_health_check(self, manager):
        """测试健康检查 / Test health check"""
        await manager.initialize()
        health = await manager.health_check()
        
        assert "is_healthy" in health
        assert "node_count" in health


class TestRayHyperparameterSearch:
    """Ray超参数搜索测试 / Ray Hyperparameter Search Tests"""
    
    @pytest.fixture
    def search(self):
        return RayHyperparameterSearch()
    
    def test_generate_grid_trials(self, search):
        """测试网格搜索生成 / Test grid search generation"""
        search_space = SearchSpace(parameters={
            "param1": {"type": "choice", "values": [1, 2, 3]},
            "param2": {"type": "choice", "values": ["a", "b"]},
        })
        
        trials = search.generate_grid_trials(search_space)
        
        # 应该生成 3 * 2 = 6 个组合 / Should generate 3 * 2 = 6 combinations
        assert len(trials) == 6
        
        # 验证所有组合都是唯一的 / Verify all combinations are unique
        seen = set()
        for trial in trials:
            combo = (trial["param1"], trial["param2"])
            assert combo not in seen
            seen.add(combo)
    
    def test_sample_random_trial(self, search):
        """测试随机采样 / Test random sampling"""
        search_space = SearchSpace(parameters={
            "learning_rate": {"type": "uniform", "min": 0.001, "max": 0.1},
            "batch_size": {"type": "choice", "values": [16, 32, 64]},
            "hidden_size": {"type": "randint", "min": 64, "max": 256},
        })
        
        sample = search.sample_random_trial(search_space)
        
        # 验证采样值在范围内 / Verify sampled values are within bounds
        assert 0.001 <= sample["learning_rate"] <= 0.1
        assert sample["batch_size"] in [16, 32, 64]
        assert 64 <= sample["hidden_size"] <= 256
    
    @pytest.mark.asyncio
    async def test_create_search(self, search):
        """测试创建搜索 / Test create search"""
        search_space = SearchSpace(parameters={
            "param": {"type": "choice", "values": [1, 2, 3]},
        })
        
        search_id = await search.create_search(
            search_space=search_space,
            algorithm=SearchAlgorithm.RANDOM,
            num_trials=10,
            optimization_metric="accuracy",
        )
        
        assert search_id is not None


class TestDataParallelTrainer:
    """数据并行训练器测试 / Data Parallel Trainer Tests"""
    
    @pytest.fixture
    def trainer(self):
        return DataParallelTrainer(num_workers=4, gradient_strategy=GradientStrategy.ALL_REDUCE)
    
    def test_partition_data(self, trainer):
        """测试数据分区 / Test data partitioning"""
        partitions = trainer.partition_data(dataset_size=1000, batch_size=32)
        
        assert len(partitions) == 4
        
        # 验证总数据量正确 / Verify total data is correct
        total = sum(p["size"] for p in partitions)
        assert total == 1000
        
        # 验证分区正确性 / Verify partition correctness
        assert trainer.validate_partition_correctness(partitions, 1000, 32)
    
    def test_aggregate_gradients_all_reduce(self, trainer):
        """测试All-Reduce梯度聚合 / Test All-Reduce gradient aggregation"""
        gradients = {
            0: np.array([1.0, 2.0, 3.0]),
            1: np.array([2.0, 3.0, 4.0]),
            2: np.array([3.0, 4.0, 5.0]),
            3: np.array([4.0, 5.0, 6.0]),
        }
        
        aggregated = trainer.aggregate_gradients(gradients)
        
        # 验证聚合结果是平均值 / Verify aggregated result is mean
        expected = np.mean(list(gradients.values()), axis=0)
        assert np.allclose(aggregated, expected)
    
    def test_distribute_batch(self, trainer):
        """测试批次分发 / Test batch distribution"""
        distributions = trainer.distribute_batch(batch_size=100)
        
        assert len(distributions) == 4
        
        # 验证总批次大小正确 / Verify total batch size is correct
        total = sum(d["batch_size"] for d in distributions)
        assert total == 100


# ============================================================================
# Integration Tests / 集成测试
# ============================================================================

class TestJobManagerIntegration:
    """作业管理器集成测试 / Job Manager Integration Tests"""
    
    @pytest.fixture
    def manager(self):
        return RayJobManager()
    
    @pytest.mark.asyncio
    async def test_submit_and_get_status(self, manager):
        """测试提交和获取状态 / Test submit and get status"""
        config = JobConfig(
            name="integration_test_job",
            model_type="lstm",
            training_script="train.py",
            num_workers=2,
            num_trials=5,
        )
        
        job_id = await manager.submit(config)
        assert job_id is not None
        
        progress = await manager.get_status(job_id)
        assert progress.job_id == job_id
        assert progress.status in [JobStatus.PENDING, JobStatus.RUNNING]
    
    @pytest.mark.asyncio
    async def test_cancel_job(self, manager):
        """测试取消作业 / Test cancel job"""
        config = JobConfig(
            name="cancel_test_job",
            model_type="lstm",
            training_script="train.py",
        )
        
        job_id = await manager.submit(config)
        result = await manager.cancel(job_id)
        
        assert result is True
        
        progress = await manager.get_status(job_id)
        assert progress.status == JobStatus.CANCELLED


class TestCheckpointManagerIntegration:
    """检查点管理器集成测试 / Checkpoint Manager Integration Tests"""
    
    @pytest.fixture
    def manager(self):
        return RayCheckpointManager()
    
    @pytest.mark.asyncio
    async def test_save_and_restore(self, manager):
        """测试保存和恢复 / Test save and restore"""
        model_state = b"model_state_bytes"
        optimizer_state = b"optimizer_state_bytes"
        metrics = {"loss": 0.5, "accuracy": 0.9}
        
        checkpoint_id = await manager.save(
            job_id="job1",
            trial_id="trial1",
            epoch=10,
            model_state=model_state,
            optimizer_state=optimizer_state,
            metrics=metrics,
        )
        
        assert checkpoint_id is not None
        
        restored = await manager.restore(checkpoint_id)
        
        assert restored["model_state"] == model_state
        assert restored["optimizer_state"] == optimizer_state
        assert restored["epoch"] == 10
        assert restored["metrics"] == metrics


class TestPipelineIntegration:
    """管道集成测试 / Pipeline Integration Tests"""
    
    @pytest.fixture
    def pipeline_service(self):
        return RayTrainingPipeline()
    
    @pytest.mark.asyncio
    async def test_create_and_execute_pipeline(self, pipeline_service):
        """测试创建和执行管道 / Test create and execute pipeline"""
        stages = [
            PipelineStage(stage_id="1", name="load", stage_type="data_load", config={"expected_records": 100}),
            PipelineStage(stage_id="2", name="train", stage_type="train", config={"epochs": 10}),
        ]
        
        pipeline_id = await pipeline_service.create_pipeline("test_pipeline", stages)
        assert pipeline_id is not None
        
        # 执行管道 / Execute pipeline
        success = await pipeline_service.execute_pipeline(pipeline_id)
        assert success is True
        
        # 获取状态 / Get status
        pipeline = await pipeline_service.get_pipeline_status(pipeline_id)
        assert pipeline.status == JobStatus.COMPLETED
    
    @pytest.mark.asyncio
    async def test_serialize_deserialize_pipeline(self, pipeline_service):
        """测试管道序列化往返 / Test pipeline serialization round-trip"""
        stages = [
            PipelineStage(stage_id="1", name="load", stage_type="data_load"),
            PipelineStage(stage_id="2", name="train", stage_type="train"),
        ]
        
        pipeline_id = await pipeline_service.create_pipeline("test_pipeline", stages)
        
        # 序列化 / Serialize
        json_str = await pipeline_service.serialize_pipeline(pipeline_id)
        
        # 反序列化 / Deserialize
        new_pipeline_id = await pipeline_service.deserialize_pipeline(json_str)
        
        # 验证新管道 / Verify new pipeline
        new_pipeline = await pipeline_service.get_pipeline_status(new_pipeline_id)
        assert new_pipeline.name == "test_pipeline"
        assert len(new_pipeline.stages) == 2
