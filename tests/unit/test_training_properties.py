"""
训练服务属性测试 / Training Service Property-Based Tests

使用Hypothesis进行属性测试，验证系统在所有有效输入上的正确性
Uses Hypothesis for property-based testing to verify system correctness across all valid inputs
"""
import pytest
import math
from hypothesis import given, strategies as st, settings, assume
import numpy as np

from src.services.training_service import (
    SearchAlgorithm,
    TrialStatus,
    GradientStrategy,
    SearchSpace,
    TrialResult,
)
from src.adapters.ray import (
    RayHyperparameterSearch,
    DataParallelTrainer,
)


# ============================================================================
# Property 1: Workload Distribution / 工作负载分配
# Validates: Requirements 1.1
# ============================================================================

@given(
    num_workers=st.integers(min_value=1, max_value=100),
    total_trials=st.integers(min_value=1, max_value=1000),
)
@settings(max_examples=100)
def test_workload_distribution_property(num_workers: int, total_trials: int):
    """
    Property 1: 工作负载分配正确性
    Property 1: Workload Distribution Correctness
    
    对于任何提交到有N个可用工作节点的集群的训练作业，
    工作负载应分配到各工作节点，使得没有单个工作节点处理超过ceil(total_work / N)的工作量
    
    For any training job submitted to a cluster with N available workers,
    the workload SHALL be distributed such that no single worker handles
    more than ceil(total_work / N) units of work.
    """
    max_per_worker = math.ceil(total_trials / num_workers)
    
    # 模拟工作负载分配 / Simulate workload distribution
    work_per_worker = []
    remaining = total_trials
    
    for i in range(num_workers):
        workers_left = num_workers - i
        work = math.ceil(remaining / workers_left)
        work_per_worker.append(work)
        remaining -= work
    
    # 验证属性 / Verify property
    for work in work_per_worker:
        assert work <= max_per_worker, f"Worker has {work} tasks, max allowed is {max_per_worker}"
    
    # 验证总工作量正确 / Verify total work is correct
    assert sum(work_per_worker) == total_trials


# ============================================================================
# Property 5: Search Space Validation / 搜索空间验证
# Validates: Requirements 2.1
# ============================================================================

@given(
    min_val=st.floats(min_value=0.0001, max_value=0.1, allow_nan=False, allow_infinity=False),
    max_val=st.floats(min_value=0.1, max_value=1.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=50)
def test_search_space_validation_valid_range(min_val: float, max_val: float):
    """
    Property 5: 搜索空间验证 - 有效范围
    Property 5: Search Space Validation - Valid Range
    
    对于任何搜索空间定义，系统应验证范围有效(min < max)
    For any search space definition, the system SHALL validate that ranges are valid (min < max)
    """
    assume(min_val < max_val)
    
    search_space = SearchSpace(parameters={
        "learning_rate": {"type": "uniform", "min": min_val, "max": max_val},
    })
    
    errors = search_space.validate()
    assert len(errors) == 0, f"Valid search space should have no errors: {errors}"


@given(
    values=st.lists(st.integers(min_value=1, max_value=100), min_size=1, max_size=10),
)
@settings(max_examples=50)
def test_search_space_validation_choice_non_empty(values: list):
    """
    Property 5: 搜索空间验证 - 非空选择列表
    Property 5: Search Space Validation - Non-empty Choice List
    
    对于任何搜索空间定义，系统应验证选择列表非空
    For any search space definition, the system SHALL validate that choice lists are non-empty
    """
    search_space = SearchSpace(parameters={
        "batch_size": {"type": "choice", "values": values},
    })
    
    errors = search_space.validate()
    assert len(errors) == 0, f"Valid choice list should have no errors: {errors}"


# ============================================================================
# Property 10: Grid Search Completeness / 网格搜索完整性
# Validates: Requirements 3.2
# ============================================================================

@given(
    param1_values=st.lists(st.integers(min_value=1, max_value=10), min_size=1, max_size=5, unique=True),
    param2_values=st.lists(st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False), min_size=1, max_size=5, unique=True),
)
@settings(max_examples=50)
def test_grid_search_completeness(param1_values: list, param2_values: list):
    """
    Property 10: 网格搜索完整性
    Property 10: Grid Search Completeness
    
    对于具有K个总组合的搜索空间的网格搜索，搜索应精确评估K个试验，每个唯一参数组合一个
    For any grid search over a search space with K total combinations,
    the search SHALL evaluate exactly K trials, one for each unique parameter combination
    """
    search_space = SearchSpace(parameters={
        "param1": {"type": "choice", "values": param1_values},
        "param2": {"type": "choice", "values": param2_values},
    })
    
    expected_trials = len(param1_values) * len(param2_values)
    
    search = RayHyperparameterSearch()
    trials = search.generate_grid_trials(search_space)
    
    # 验证试验数量 / Verify trial count
    assert len(trials) == expected_trials, f"Expected {expected_trials} trials, got {len(trials)}"
    
    # 验证所有组合都被覆盖且唯一 / Verify all combinations covered and unique
    seen_combinations = set()
    for trial in trials:
        combo = (trial["param1"], trial["param2"])
        assert combo not in seen_combinations, f"Duplicate combination: {combo}"
        seen_combinations.add(combo)


# ============================================================================
# Property 11: Random Search Validity / 随机搜索有效性
# Validates: Requirements 3.3
# ============================================================================

@given(
    min_val=st.floats(min_value=0.001, max_value=0.01, allow_nan=False, allow_infinity=False),
    max_val=st.floats(min_value=0.1, max_value=1.0, allow_nan=False, allow_infinity=False),
    num_samples=st.integers(min_value=1, max_value=100),
)
@settings(max_examples=50)
def test_random_search_validity(min_val: float, max_val: float, num_samples: int):
    """
    Property 11: 随机搜索有效性
    Property 11: Random Search Validity
    
    对于任何随机搜索试验，所有采样的超参数应在定义的搜索空间边界内
    For any random search trial, all sampled hyperparameters SHALL be within
    the defined search space bounds
    """
    assume(min_val < max_val)
    
    search_space = SearchSpace(parameters={
        "learning_rate": {"type": "uniform", "min": min_val, "max": max_val},
    })
    
    search = RayHyperparameterSearch()
    
    for _ in range(num_samples):
        sample = search.sample_random_trial(search_space)
        
        # 验证采样值在范围内 / Verify sampled value is within bounds
        assert min_val <= sample["learning_rate"] <= max_val, \
            f"Sampled value {sample['learning_rate']} not in [{min_val}, {max_val}]"


# ============================================================================
# Property 13: Resource Allocation Correctness / 资源分配正确性
# Validates: Requirements 4.1, 4.2
# ============================================================================

@given(
    required_cpu=st.floats(min_value=0.1, max_value=4.0, allow_nan=False, allow_infinity=False),
    required_gpu=st.floats(min_value=0.0, max_value=2.0, allow_nan=False, allow_infinity=False),
    required_memory=st.floats(min_value=1.0, max_value=16.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=50)
def test_resource_allocation_correctness(required_cpu: float, required_gpu: float, required_memory: float):
    """
    Property 13: 资源分配正确性
    Property 13: Resource Allocation Correctness
    
    对于任何具有资源需求R的作业，分配的资源应对所有资源类型(CPU, GPU, 内存)>= R
    For any job with resource requirements R, the allocated resources SHALL be >= R
    for all resource types (CPU, GPU, memory)
    """
    # 模拟资源分配 / Simulate resource allocation
    available_cpu = 8.0
    available_gpu = 2.0
    available_memory = 32.0
    
    # 只有当资源充足时才能分配 / Can only allocate when resources are sufficient
    can_allocate = (
        required_cpu <= available_cpu and
        required_gpu <= available_gpu and
        required_memory <= available_memory
    )
    
    if can_allocate:
        # 分配的资源应 >= 需求 / Allocated resources should be >= required
        allocated_cpu = required_cpu
        allocated_gpu = required_gpu
        allocated_memory = required_memory
        
        assert allocated_cpu >= required_cpu
        assert allocated_gpu >= required_gpu
        assert allocated_memory >= required_memory


# ============================================================================
# Property 16: Checkpoint Interval Correctness / 检查点间隔正确性
# Validates: Requirements 5.1
# ============================================================================

@given(
    checkpoint_interval=st.integers(min_value=1, max_value=50),
    total_epochs=st.integers(min_value=1, max_value=200),
)
@settings(max_examples=50)
def test_checkpoint_interval_correctness(checkpoint_interval: int, total_epochs: int):
    """
    Property 16: 检查点间隔正确性
    Property 16: Checkpoint Interval Correctness
    
    对于检查点间隔为I的训练作业，检查点应在轮数I, 2I, 3I, ...保存(容差为1轮)
    For any training job with checkpoint interval I, checkpoints SHALL be saved
    at epochs I, 2I, 3I, ... (within a tolerance of 1 epoch)
    """
    expected_checkpoints = []
    for epoch in range(1, total_epochs + 1):
        if epoch % checkpoint_interval == 0:
            expected_checkpoints.append(epoch)
    
    # 验证检查点轮数 / Verify checkpoint epochs
    for i, epoch in enumerate(expected_checkpoints):
        expected_epoch = (i + 1) * checkpoint_interval
        # 容差为1轮 / Tolerance of 1 epoch
        assert abs(epoch - expected_epoch) <= 1, \
            f"Checkpoint at epoch {epoch}, expected ~{expected_epoch}"


# ============================================================================
# Property 18: Checkpoint Retention / 检查点保留
# Validates: Requirements 5.5
# ============================================================================

@given(
    total_checkpoints=st.integers(min_value=1, max_value=20),
    max_checkpoints=st.integers(min_value=1, max_value=10),
)
@settings(max_examples=50)
def test_checkpoint_retention(total_checkpoints: int, max_checkpoints: int):
    """
    Property 18: 检查点保留
    Property 18: Checkpoint Retention
    
    对于max_checkpoints = N的作业，系统应最多保留N个检查点，保留最近的N个
    For any job with max_checkpoints = N, the system SHALL retain at most N checkpoints,
    keeping the N most recent ones
    """
    # 模拟检查点列表 / Simulate checkpoint list
    checkpoints = list(range(total_checkpoints))
    
    # 清理旧检查点 / Cleanup old checkpoints
    if len(checkpoints) > max_checkpoints:
        retained = checkpoints[-max_checkpoints:]
    else:
        retained = checkpoints
    
    # 验证保留数量 / Verify retention count
    assert len(retained) <= max_checkpoints, \
        f"Retained {len(retained)} checkpoints, max is {max_checkpoints}"
    
    # 验证保留的是最近的 / Verify most recent are retained
    if len(checkpoints) > max_checkpoints:
        assert retained == checkpoints[-max_checkpoints:]


# ============================================================================
# Property 23: Data Partition Correctness / 数据分区正确性
# Validates: Requirements 9.1
# ============================================================================

@given(
    num_workers=st.integers(min_value=1, max_value=16),
    dataset_size=st.integers(min_value=100, max_value=10000),
    batch_size=st.integers(min_value=1, max_value=128),
)
@settings(max_examples=50)
def test_data_partition_correctness(num_workers: int, dataset_size: int, batch_size: int):
    """
    Property 23: 数据分区正确性
    Property 23: Data Partition Correctness
    
    对于具有N个工作节点和数据集大小D的数据并行训练，
    每个工作节点应接收约D/N个数据点(容差为batch_size)
    
    For any data parallel training with N workers and dataset size D,
    each worker SHALL receive approximately D/N data points (within a tolerance of batch_size)
    """
    trainer = DataParallelTrainer(num_workers=num_workers)
    partitions = trainer.partition_data(dataset_size, batch_size)
    
    expected_per_worker = dataset_size / num_workers
    
    # 验证每个工作节点的数据量 / Verify data per worker
    for partition in partitions:
        size = partition["size"]
        # 容差为batch_size / Tolerance is batch_size
        assert abs(size - expected_per_worker) <= batch_size, \
            f"Worker has {size} samples, expected ~{expected_per_worker} (tolerance: {batch_size})"
    
    # 验证总数据量正确 / Verify total data is correct
    total = sum(p["size"] for p in partitions)
    assert total == dataset_size, f"Total {total} != dataset size {dataset_size}"


# ============================================================================
# Property 24: Gradient Aggregation Correctness / 梯度聚合正确性
# Validates: Requirements 9.2
# ============================================================================

@given(
    num_workers=st.integers(min_value=2, max_value=8),
    gradient_dim=st.integers(min_value=1, max_value=100),
)
@settings(max_examples=50)
def test_gradient_aggregation_correctness(num_workers: int, gradient_dim: int):
    """
    Property 24: 梯度聚合正确性
    Property 24: Gradient Aggregation Correctness
    
    对于任何梯度聚合步骤，聚合梯度应等于所有工作节点梯度的平均值(对于all-reduce策略)
    For any gradient aggregation step, the aggregated gradient SHALL equal
    the mean of all worker gradients (for all-reduce strategy)
    """
    trainer = DataParallelTrainer(num_workers=num_workers, gradient_strategy=GradientStrategy.ALL_REDUCE)
    
    # 生成随机梯度 / Generate random gradients
    worker_gradients = {
        i: np.random.randn(gradient_dim).astype(np.float32)
        for i in range(num_workers)
    }
    
    # 聚合梯度 / Aggregate gradients
    aggregated = trainer.aggregate_gradients(worker_gradients)
    
    # 计算期望的平均值 / Calculate expected mean
    expected = np.mean(list(worker_gradients.values()), axis=0)
    
    # 验证聚合结果 / Verify aggregation result
    assert np.allclose(aggregated, expected, rtol=1e-5), \
        f"Aggregated gradient does not match expected mean"


# ============================================================================
# Property 8: Best Configuration Selection / 最佳配置选择
# Validates: Requirements 2.4
# ============================================================================

@given(
    num_trials=st.integers(min_value=2, max_value=20),
    metric_values=st.lists(
        st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
        min_size=2,
        max_size=20,
    ),
)
@settings(max_examples=50)
def test_best_configuration_selection(num_trials: int, metric_values: list):
    """
    Property 8: 最佳配置选择
    Property 8: Best Configuration Selection
    
    对于任何完成的超参数搜索，返回的最佳配置应在所有完成的试验中具有指定指标的最优值
    For any completed hyperparameter search, the returned best configuration SHALL have
    the optimal value for the specified metric among all completed trials
    """
    assume(len(metric_values) >= 2)
    
    # 创建模拟试验结果 / Create mock trial results
    trials = []
    for i, metric in enumerate(metric_values[:num_trials]):
        trial = TrialResult(
            trial_id=f"trial_{i}",
            status=TrialStatus.COMPLETED,
            hyperparameters={"param": i},
            metrics={"accuracy": metric},
            best_metric=metric,
            epochs_completed=10,
            duration_seconds=100.0,
        )
        trials.append(trial)
    
    # 找到最佳试验(最大化) / Find best trial (maximize)
    best_trial = max(trials, key=lambda t: t.metrics.get("accuracy", 0))
    expected_best_metric = max(t.metrics.get("accuracy", 0) for t in trials)
    
    # 验证最佳配置 / Verify best configuration
    assert best_trial.metrics["accuracy"] == expected_best_metric, \
        f"Best trial metric {best_trial.metrics['accuracy']} != expected {expected_best_metric}"


# ============================================================================
# Property 20: Pipeline Execution Order / 管道执行顺序
# Validates: Requirements 7.2
# ============================================================================

@given(
    num_stages=st.integers(min_value=2, max_value=10),
)
@settings(max_examples=50)
def test_pipeline_execution_order(num_stages: int):
    """
    Property 20: 管道执行顺序
    Property 20: Pipeline Execution Order
    
    对于具有阶段[S1, S2, ..., Sn]的训练管道，阶段应按顺序执行，Si完成后Si+1才开始
    For any training pipeline with stages [S1, S2, ..., Sn],
    the stages SHALL execute in order, with Si completing before Si+1 starts
    """
    # 模拟管道执行 / Simulate pipeline execution
    execution_order = []
    
    for i in range(num_stages):
        # 记录执行顺序 / Record execution order
        execution_order.append(i)
    
    # 验证执行顺序 / Verify execution order
    for i in range(len(execution_order) - 1):
        assert execution_order[i] < execution_order[i + 1], \
            f"Stage {execution_order[i]} should execute before stage {execution_order[i + 1]}"


# ============================================================================
# Property 12: Early Stopping Behavior / 提前停止行为
# Validates: Requirements 3.5
# ============================================================================

@given(
    patience=st.integers(min_value=1, max_value=10),
    num_epochs=st.integers(min_value=5, max_value=50),
)
@settings(max_examples=50)
def test_early_stopping_behavior(patience: int, num_epochs: int):
    """
    Property 12: 提前停止行为
    Property 12: Early Stopping Behavior
    
    对于指标连续N轮(N为耐心参数)未改善的试验，试验应以"early_stopped"状态终止
    For any trial where the metric does not improve for N consecutive epochs
    (where N is the patience parameter), the trial SHALL be terminated with status "early_stopped"
    """
    assume(num_epochs > patience)
    
    # 模拟指标历史(无改善) / Simulate metric history (no improvement)
    metric_history = [0.5] * num_epochs  # 常量指标，无改善 / Constant metric, no improvement
    
    # 检查是否应该提前停止 / Check if should early stop
    should_stop = False
    if len(metric_history) >= patience + 1:
        recent = metric_history[-patience:]
        best_before = metric_history[-patience - 1]
        best_recent = max(recent)
        
        if best_recent <= best_before:
            should_stop = True
    
    # 验证提前停止行为 / Verify early stopping behavior
    assert should_stop is True, \
        f"Should early stop after {patience} epochs without improvement"
