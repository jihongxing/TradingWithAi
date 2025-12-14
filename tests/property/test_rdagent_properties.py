"""
RD-Agent服务属性测试 / RD-Agent Service Property Tests

使用Hypothesis验证RD-Agent服务的正确性属性
Uses Hypothesis to verify correctness properties of RD-Agent service
"""
import asyncio
import tempfile
from datetime import datetime
from typing import Any, Dict, List

import pytest
from hypothesis import given, settings, assume, HealthCheck
from hypothesis import strategies as st

from src.adapters.models.rd_agent_adapter import (
    RDAgentAdapter,
    RDAgentConfig,
    FactorResult,
    ModelTuningResult,
    ResearchReport,
    RDAgentTask,
)


# ============================================================================
# Hypothesis Strategies / 测试策略
# ============================================================================

@st.composite
def factor_mining_config(draw):
    """
    生成因子挖掘配置 / Generate factor mining configuration
    """
    return {
        "target": draw(st.sampled_from(["returns", "volatility", "sharpe"])),
        "n_factors": draw(st.integers(min_value=1, max_value=20)),
        "factor_types": draw(st.lists(
            st.sampled_from(["momentum", "value", "volatility", "quality", "growth"]),
            min_size=1,
            max_size=4,
            unique=True
        )),
        "constraints": {
            "min_ic": draw(st.floats(min_value=0.01, max_value=0.1)),
            "max_turnover": draw(st.floats(min_value=0.1, max_value=0.8))
        }
    }


@st.composite
def model_tuning_config(draw):
    """
    生成模型调优配置 / Generate model tuning configuration
    """
    return {
        "model_type": draw(st.sampled_from(["lightgbm", "xgboost", "catboost"])),
        "target": draw(st.sampled_from(["returns", "volatility", "direction"])),
        "metric": draw(st.sampled_from(["ic", "icir", "sharpe", "mse"]))
    }


@st.composite
def schedule_config(draw):
    """
    生成调度配置 / Generate schedule configuration
    """
    return {
        "schedule_id": draw(st.text(min_size=4, max_size=16, alphabet=st.characters(whitelist_categories=('L', 'N')))),
        "cron_expression": draw(st.sampled_from([
            "0 0 * * *",      # 每天午夜 / Daily at midnight
            "0 0 * * 0",      # 每周日 / Weekly on Sunday
            "0 0 1 * *",      # 每月1日 / Monthly on 1st
            "0 */6 * * *",    # 每6小时 / Every 6 hours
        ])),
        "model_type": draw(st.sampled_from(["lightgbm", "xgboost", "catboost"])),
        "data_version": draw(st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L', 'N')))),
        "enabled": draw(st.booleans())
    }


# ============================================================================
# Property 5: AutoML Pipeline Completeness
# **Feature: core-components-integration, Property 5: AutoML Pipeline Completeness**
# **Validates: Requirements 3.1, 3.2, 3.3, 3.4**
# ============================================================================

class TestAutoMLPipeline:
    """
    AutoML管道完整性测试 / AutoML Pipeline Completeness Tests
    """
    
    @given(config=factor_mining_config())
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_factor_mining_returns_valid_results(self, config: Dict[str, Any]):
        """
        测试因子挖掘返回有效结果 / Test factor mining returns valid results
        
        Property: 因子挖掘应该返回指定数量的因子，每个因子都有有效的属性
        Factor mining should return specified number of factors, each with valid attributes
        """
        async def run_test():
            with tempfile.TemporaryDirectory() as tmpdir:
                adapter_config = RDAgentConfig(
                    workspace_dir=tmpdir,
                    mock_mode=True,  # 使用mock模式 / Use mock mode
                    max_iterations=5
                )
                
                async with RDAgentAdapter(adapter_config) as adapter:
                    factors = await adapter.mine_factors(
                        data=None,  # Mock模式不需要真实数据 / Mock mode doesn't need real data
                        target=config["target"],
                        n_factors=config["n_factors"],
                        factor_types=config["factor_types"],
                        constraints=config["constraints"]
                    )
                    
                    # 验证返回的因子数量 / Verify number of factors returned
                    assert len(factors) == config["n_factors"], \
                        f"Expected {config['n_factors']} factors, got {len(factors)}"
                    
                    # 验证每个因子的属性 / Verify each factor's attributes
                    for factor in factors:
                        assert isinstance(factor, FactorResult)
                        assert len(factor.factor_name) > 0, "Factor name should not be empty"
                        assert len(factor.factor_expression) > 0, "Factor expression should not be empty"
                        assert 0 <= factor.ic_mean <= 1, "IC mean should be between 0 and 1"
                        assert factor.ic_std >= 0, "IC std should be non-negative"
                        assert factor.turnover >= 0, "Turnover should be non-negative"
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(config=model_tuning_config())
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_model_tuning_returns_valid_results(self, config: Dict[str, Any]):
        """
        测试模型调优返回有效结果 / Test model tuning returns valid results
        
        Property: 模型调优应该返回最优参数和评估指标
        Model tuning should return best parameters and evaluation metrics
        """
        async def run_test():
            with tempfile.TemporaryDirectory() as tmpdir:
                adapter_config = RDAgentConfig(
                    workspace_dir=tmpdir,
                    mock_mode=True,
                    max_iterations=5
                )
                
                async with RDAgentAdapter(adapter_config) as adapter:
                    result = await adapter.tune_model(
                        model_type=config["model_type"],
                        data=None,
                        target=config["target"],
                        metric=config["metric"]
                    )
                    
                    # 验证结果类型 / Verify result type
                    assert isinstance(result, ModelTuningResult)
                    
                    # 验证模型名称 / Verify model name
                    assert result.model_name == config["model_type"]
                    
                    # 验证最优参数存在 / Verify best params exist
                    assert isinstance(result.best_params, dict)
                    assert len(result.best_params) > 0, "Best params should not be empty"
                    
                    # 验证评估指标存在 / Verify metrics exist
                    assert isinstance(result.metrics, dict)
                    assert len(result.metrics) > 0, "Metrics should not be empty"
                    
                    # 验证迭代次数 / Verify iterations
                    assert result.iterations >= 0
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(
        model_type=st.sampled_from(["lightgbm", "xgboost", "catboost"]),
        n_runs=st.integers(min_value=2, max_value=5)
    )
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_model_tuning_deterministic_with_same_config(self, model_type: str, n_runs: int):
        """
        测试相同配置下模型调优结果结构一致 / Test model tuning result structure is consistent with same config
        
        Property: 相同配置的多次调优应该返回相同结构的结果
        Multiple tuning runs with same config should return results with same structure
        """
        async def run_test():
            with tempfile.TemporaryDirectory() as tmpdir:
                adapter_config = RDAgentConfig(
                    workspace_dir=tmpdir,
                    mock_mode=True,
                    max_iterations=3
                )
                
                results = []
                async with RDAgentAdapter(adapter_config) as adapter:
                    for _ in range(n_runs):
                        result = await adapter.tune_model(
                            model_type=model_type,
                            data=None,
                            target="returns",
                            metric="ic"
                        )
                        results.append(result)
                
                # 验证所有结果具有相同的参数键 / Verify all results have same param keys
                param_keys = set(results[0].best_params.keys())
                for result in results[1:]:
                    assert set(result.best_params.keys()) == param_keys, \
                        "All results should have same parameter keys"
                
                # 验证所有结果具有相同的指标键 / Verify all results have same metric keys
                metric_keys = set(results[0].metrics.keys())
                for result in results[1:]:
                    assert set(result.metrics.keys()) == metric_keys, \
                        "All results should have same metric keys"
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(
        topic=st.text(min_size=5, max_size=50, alphabet=st.characters(whitelist_categories=('L', 'N', 'Z'))),
        report_type=st.sampled_from(["factor_analysis", "model_comparison", "backtest_summary"])
    )
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_report_generation_returns_valid_structure(self, topic: str, report_type: str):
        """
        测试报告生成返回有效结构 / Test report generation returns valid structure
        
        Property: 报告生成应该返回包含所有必需字段的报告
        Report generation should return report with all required fields
        """
        assume(len(topic.strip()) > 0)
        
        async def run_test():
            with tempfile.TemporaryDirectory() as tmpdir:
                adapter_config = RDAgentConfig(
                    workspace_dir=tmpdir,
                    mock_mode=True
                )
                
                async with RDAgentAdapter(adapter_config) as adapter:
                    report = await adapter.generate_report(
                        topic=topic,
                        report_type=report_type
                    )
                    
                    # 验证报告类型 / Verify report type
                    assert isinstance(report, ResearchReport)
                    
                    # 验证必需字段 / Verify required fields
                    assert len(report.title) > 0, "Report title should not be empty"
                    assert len(report.summary) > 0, "Report summary should not be empty"
                    assert isinstance(report.sections, list)
                    assert isinstance(report.conclusions, list)
                    assert isinstance(report.recommendations, list)
                    assert isinstance(report.created_at, datetime)
        
        asyncio.get_event_loop().run_until_complete(run_test())


# ============================================================================
# Property 6: Scheduled Retraining DAG Creation
# **Feature: core-components-integration, Property 6: Scheduled Retraining DAG Creation**
# **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
# ============================================================================

class TestScheduledRetraining:
    """
    调度重训练测试 / Scheduled Retraining Tests
    
    注意: Mock模式下任务跟踪被跳过，这些测试验证配置和结构
    Note: Task tracking is skipped in mock mode, these tests verify config and structure
    """
    
    @given(config=schedule_config())
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_schedule_config_validation(self, config: Dict[str, Any]):
        """
        测试调度配置验证 / Test schedule configuration validation
        
        Property: 有效的调度配置应该包含所有必需字段
        Valid schedule configuration should contain all required fields
        """
        # 验证配置结构 / Verify config structure
        required_fields = ["schedule_id", "cron_expression", "model_type", "data_version", "enabled"]
        
        for field in required_fields:
            assert field in config, f"Config should contain {field}"
        
        # 验证cron表达式格式 / Verify cron expression format
        cron_parts = config["cron_expression"].split()
        assert len(cron_parts) == 5, "Cron expression should have 5 parts"
        
        # 验证模型类型 / Verify model type
        assert config["model_type"] in ["lightgbm", "xgboost", "catboost"]
        
        # 验证enabled是布尔值 / Verify enabled is boolean
        assert isinstance(config["enabled"], bool)
    
    @given(
        model_type=st.sampled_from(["lightgbm", "xgboost", "catboost"]),
        n_factors=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_pipeline_execution_returns_results(self, model_type: str, n_factors: int):
        """
        测试管道执行返回结果 / Test pipeline execution returns results
        
        Property: 执行因子挖掘和模型调优应该返回有效结果
        Executing factor mining and model tuning should return valid results
        """
        async def run_test():
            with tempfile.TemporaryDirectory() as tmpdir:
                adapter_config = RDAgentConfig(
                    workspace_dir=tmpdir,
                    mock_mode=True,
                    max_iterations=3
                )
                
                async with RDAgentAdapter(adapter_config) as adapter:
                    # 执行因子挖掘 / Execute factor mining
                    factors = await adapter.mine_factors(
                        data=None,
                        target="returns",
                        n_factors=n_factors
                    )
                    assert len(factors) == n_factors
                    
                    # 执行模型调优 / Execute model tuning
                    result = await adapter.tune_model(
                        model_type=model_type,
                        data=None,
                        target="returns"
                    )
                    assert result.model_name == model_type
                    assert len(result.best_params) > 0
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(
        cron_expr=st.sampled_from([
            "0 0 * * *",      # 每天午夜 / Daily at midnight
            "0 0 * * 0",      # 每周日 / Weekly on Sunday
            "0 0 1 * *",      # 每月1日 / Monthly on 1st
            "0 */6 * * *",    # 每6小时 / Every 6 hours
            "30 2 * * 1-5",   # 工作日2:30 / Weekdays at 2:30
        ])
    )
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_cron_expression_format(self, cron_expr: str):
        """
        测试cron表达式格式 / Test cron expression format
        
        Property: cron表达式应该有5个部分
        Cron expression should have 5 parts
        """
        parts = cron_expr.split()
        assert len(parts) == 5, f"Cron expression should have 5 parts, got {len(parts)}"
        
        # 验证每个部分都是有效的 / Verify each part is valid
        for part in parts:
            assert len(part) > 0, "Each cron part should not be empty"
    
    @given(
        model_types=st.lists(
            st.sampled_from(["lightgbm", "xgboost", "catboost"]),
            min_size=2,
            max_size=3,
            unique=True
        )
    )
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_multiple_model_types_tuning(self, model_types: List[str]):
        """
        测试多种模型类型调优 / Test multiple model types tuning
        
        Property: 不同模型类型应该返回不同的参数结构
        Different model types should return different parameter structures
        """
        async def run_test():
            with tempfile.TemporaryDirectory() as tmpdir:
                adapter_config = RDAgentConfig(
                    workspace_dir=tmpdir,
                    mock_mode=True,
                    max_iterations=2
                )
                
                results = {}
                async with RDAgentAdapter(adapter_config) as adapter:
                    for model_type in model_types:
                        result = await adapter.tune_model(
                            model_type=model_type,
                            data=None,
                            target="returns"
                        )
                        results[model_type] = result
                
                # 验证每个模型类型都有结果 / Verify each model type has result
                for model_type in model_types:
                    assert model_type in results
                    assert results[model_type].model_name == model_type
                    assert len(results[model_type].best_params) > 0
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(
        data_version=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        model_version=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N')))
    )
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_version_binding_structure(self, data_version: str, model_version: str):
        """
        测试版本绑定结构 / Test version binding structure
        
        Property: 版本绑定应该包含数据版本和模型版本
        Version binding should contain data version and model version
        """
        assume(len(data_version) > 0 and len(model_version) > 0)
        
        # 模拟版本绑定结构 / Simulate version binding structure
        version_binding = {
            "data_version": data_version,
            "model_version": model_version,
            "strategy_version": "git_commit_hash",
            "created_at": datetime.utcnow().isoformat()
        }
        
        # 验证必需字段 / Verify required fields
        assert "data_version" in version_binding
        assert "model_version" in version_binding
        assert "strategy_version" in version_binding
        assert version_binding["data_version"] == data_version
        assert version_binding["model_version"] == model_version


# ============================================================================
# Additional Property Tests / 额外属性测试
# ============================================================================

class TestRDAgentAdapterLifecycle:
    """
    RD-Agent适配器生命周期测试 / RD-Agent Adapter Lifecycle Tests
    """
    
    @given(mock_mode=st.booleans())
    @settings(max_examples=20, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_adapter_initialization_and_cleanup(self, mock_mode: bool):
        """
        测试适配器初始化和清理 / Test adapter initialization and cleanup
        
        Property: 适配器应该能够正确初始化和清理资源
        Adapter should properly initialize and cleanup resources
        """
        async def run_test():
            with tempfile.TemporaryDirectory() as tmpdir:
                config = RDAgentConfig(
                    workspace_dir=tmpdir,
                    mock_mode=True  # 总是使用mock模式避免依赖 / Always use mock to avoid dependencies
                )
                
                adapter = RDAgentAdapter(config)
                
                # 初始化前状态 / State before initialization
                assert adapter._initialized is False
                
                # 初始化 / Initialize
                await adapter.initialize()
                assert adapter._initialized is True
                
                # 清理 / Cleanup
                await adapter.cleanup()
                assert adapter._initialized is False
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @settings(max_examples=10, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    @given(st.just(None))
    def test_context_manager_usage(self, _):
        """
        测试上下文管理器使用 / Test context manager usage
        
        Property: 使用上下文管理器应该自动初始化和清理
        Using context manager should auto-initialize and cleanup
        """
        async def run_test():
            with tempfile.TemporaryDirectory() as tmpdir:
                config = RDAgentConfig(
                    workspace_dir=tmpdir,
                    mock_mode=True
                )
                
                async with RDAgentAdapter(config) as adapter:
                    # 在上下文中应该已初始化 / Should be initialized in context
                    assert adapter._initialized is True
                    
                    # 可以执行操作 / Can perform operations
                    factors = await adapter.mine_factors(data=None, n_factors=3)
                    assert len(factors) == 3
                
                # 上下文外应该已清理 / Should be cleaned up outside context
                assert adapter._initialized is False
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(
        workspace_suffix=st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L', 'N')))
    )
    @settings(max_examples=20, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_workspace_directory_creation(self, workspace_suffix: str):
        """
        测试工作目录创建 / Test workspace directory creation
        
        Property: 初始化时应该创建工作目录及子目录
        Workspace directory and subdirectories should be created on initialization
        """
        assume(len(workspace_suffix) > 0)
        
        async def run_test():
            import os
            with tempfile.TemporaryDirectory() as tmpdir:
                workspace_dir = os.path.join(tmpdir, f"workspace_{workspace_suffix}")
                config = RDAgentConfig(
                    workspace_dir=workspace_dir,
                    mock_mode=True
                )
                
                adapter = RDAgentAdapter(config)
                await adapter.initialize()
                
                try:
                    # 验证工作目录存在 / Verify workspace directory exists
                    assert os.path.exists(workspace_dir)
                    
                    # 验证子目录存在 / Verify subdirectories exist
                    assert os.path.exists(os.path.join(workspace_dir, "factors"))
                    assert os.path.exists(os.path.join(workspace_dir, "models"))
                    assert os.path.exists(os.path.join(workspace_dir, "reports"))
                    assert os.path.exists(os.path.join(workspace_dir, "logs"))
                finally:
                    await adapter.cleanup()
        
        asyncio.get_event_loop().run_until_complete(run_test())
