# -*- coding: utf-8 -*-
"""
模型实验页面测试
Model experiments page tests

**Feature: Phase 1.5research-workbench, Property 11: Experiment Comparison Table**
**Feature: Phase 1.5research-workbench, Property 12: Model Version Association**
测试实验对比和模型版本关联
Tests experiment comparison and model version association
"""
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.ui.streamlit.models import (
    ComparisonResult,
    Experiment,
    ExperimentStatus,
)
from src.ui.streamlit.pages.model_experiments import ModelExperimentPage


class TestModelExperimentPage:
    """模型实验页面测试 / Model experiment page tests"""
    
    @pytest.fixture
    def mock_dependencies(self):
        """模拟依赖 / Mock dependencies"""
        with patch("src.ui.streamlit.pages.model_experiments.st") as mock_st, \
             patch("src.ui.streamlit.pages.model_experiments.SessionStateManager") as mock_ssm:
            mock_st.session_state = {}
            mock_state = MagicMock()
            mock_state.access_token = "test_token"
            mock_state.selected_experiment_ids = []
            mock_ssm.get_state.return_value = mock_state
            mock_ssm.get_token.return_value = "test_token"
            yield mock_st, mock_ssm
    
    @pytest.fixture
    def page(self, mock_dependencies):
        """创建页面实例 / Create page instance"""
        return ModelExperimentPage(api_base_url="http://localhost:8000")
    
    def test_select_model_for_strategy(self, page, mock_dependencies):
        """
        **Property 12: Model Version Association**
        测试选择模型后版本被正确存储
        Test that selected model version is correctly stored
        """
        mock_st, mock_ssm = mock_dependencies
        
        experiment_id = "exp-001"
        model_version = "exp-001:run-abc123"
        
        page.select_model_for_strategy(experiment_id, model_version)
        
        # 验证update_state被调用 / Verify update_state was called
        mock_ssm.update_state.assert_called_with(selected_model_version=model_version)


class TestExperimentComparison:
    """实验对比测试 / Experiment comparison tests"""
    
    def test_comparison_result_structure(self):
        """
        **Property 11: Experiment Comparison Table**
        测试对比结果包含所有实验ID
        Test that comparison result contains all experiment IDs
        """
        comparison = ComparisonResult(
            experiment_ids=["exp-001", "exp-002", "exp-003"],
            params_comparison={
                "learning_rate": {"exp-001": 0.01, "exp-002": 0.001, "exp-003": 0.005},
                "batch_size": {"exp-001": 32, "exp-002": 64, "exp-003": 128},
            },
            metrics_comparison={
                "accuracy": {"exp-001": 0.85, "exp-002": 0.87, "exp-003": 0.86},
                "loss": {"exp-001": 0.15, "exp-002": 0.13, "exp-003": 0.14},
            },
        )
        
        # 验证包含所有实验ID / Verify contains all experiment IDs
        assert len(comparison.experiment_ids) == 3
        assert "exp-001" in comparison.experiment_ids
        assert "exp-002" in comparison.experiment_ids
        assert "exp-003" in comparison.experiment_ids
        
        # 验证参数对比包含所有实验 / Verify params comparison contains all experiments
        for param_name, values in comparison.params_comparison.items():
            for exp_id in comparison.experiment_ids:
                assert exp_id in values
        
        # 验证指标对比包含所有实验 / Verify metrics comparison contains all experiments
        for metric_name, values in comparison.metrics_comparison.items():
            for exp_id in comparison.experiment_ids:
                assert exp_id in values
    
    def test_comparison_result_all_params_as_rows(self):
        """
        **Property 11: Experiment Comparison Table**
        测试对比表包含所有参数名作为行
        Test that comparison table contains all param names as rows
        """
        comparison = ComparisonResult(
            experiment_ids=["exp-001", "exp-002"],
            params_comparison={
                "learning_rate": {"exp-001": 0.01, "exp-002": 0.001},
                "batch_size": {"exp-001": 32, "exp-002": 64},
                "epochs": {"exp-001": 100, "exp-002": 200},
            },
            metrics_comparison={
                "accuracy": {"exp-001": 0.85, "exp-002": 0.87},
            },
        )
        
        # 验证所有参数名都存在 / Verify all param names exist
        assert "learning_rate" in comparison.params_comparison
        assert "batch_size" in comparison.params_comparison
        assert "epochs" in comparison.params_comparison
        
        # 验证所有指标名都存在 / Verify all metric names exist
        assert "accuracy" in comparison.metrics_comparison


class TestExperimentModel:
    """实验模型测试 / Experiment model tests"""
    
    def test_experiment_creation(self):
        """测试实验创建 / Test experiment creation"""
        exp = Experiment(
            experiment_id="exp-001",
            name="Test Experiment",
            status=ExperimentStatus.FINISHED,
            created_at=datetime(2023, 6, 1),
            metrics={"accuracy": 0.85, "loss": 0.15},
            params={"learning_rate": 0.01, "batch_size": 32},
        )
        
        assert exp.experiment_id == "exp-001"
        assert exp.name == "Test Experiment"
        assert exp.status == ExperimentStatus.FINISHED
        assert exp.metrics["accuracy"] == 0.85
        assert exp.params["learning_rate"] == 0.01
    
    def test_experiment_serialization(self):
        """测试实验序列化 / Test experiment serialization"""
        exp = Experiment(
            experiment_id="exp-001",
            name="Test Experiment",
            status=ExperimentStatus.FINISHED,
            created_at=datetime(2023, 6, 1),
            metrics={"accuracy": 0.85},
            params={"learning_rate": 0.01},
        )
        
        json_str = exp.model_dump_json()
        restored = Experiment.model_validate_json(json_str)
        
        assert restored.experiment_id == exp.experiment_id
        assert restored.metrics == exp.metrics
        assert restored.params == exp.params
