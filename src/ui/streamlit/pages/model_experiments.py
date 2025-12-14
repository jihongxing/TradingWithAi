# -*- coding: utf-8 -*-
"""
模型实验面板页面
Model experiment panel page

查看和对比MLflow中的模型实验
View and compare model experiments in MLflow
"""
import asyncio
from typing import List

import pandas as pd
import streamlit as st

from src.ui.streamlit.api.model_client import ModelAPIClient
from src.ui.streamlit.models import ComparisonResult, Experiment, ExperimentDetail
from src.ui.streamlit.state.session_manager import SessionStateManager
from src.ui.streamlit.utils.error_handler import ErrorHandler


class ModelExperimentPage:
    """
    模型实验面板页面组件
    Model experiment panel page component
    """
    
    def __init__(self, api_base_url: str):
        """
        初始化模型实验页面
        Initialize model experiment page
        
        Args:
            api_base_url: API基础URL / API base URL
        """
        self.api_client = ModelAPIClient(
            base_url=api_base_url,
            token=SessionStateManager.get_token()
        )
    
    def render(self) -> None:
        """
        渲染模型实验页面
        Render model experiment page
        """
        st.title("🧪 模型实验 / Model Experiments")
        
        # 检查服务可用性 / Check service availability
        if not self._check_service_availability():
            self._render_service_unavailable()
            return
        
        # 标签页 / Tabs
        tab1, tab2, tab3 = st.tabs([
            "📋 实验列表 / Experiment List",
            "🔍 实验对比 / Comparison",
            "📊 实验详情 / Details"
        ])
        
        with tab1:
            self._render_experiment_list_tab()
        
        with tab2:
            self._render_comparison_tab()
        
        with tab3:
            self._render_detail_tab()
    
    def render_experiment_list(self, experiments: List[Experiment]) -> None:
        """
        渲染实验列表
        Render experiment list
        
        Args:
            experiments: 实验列表 / Experiment list
        """
        if not experiments:
            st.info("暂无实验记录 / No experiment records")
            return
        
        # 转换为DataFrame / Convert to DataFrame
        data = []
        for exp in experiments:
            row = {
                "选择 / Select": False,
                "实验ID / ID": exp.experiment_id[:8] + "...",
                "名称 / Name": exp.name,
                "状态 / Status": exp.status.value,
                "创建时间 / Created": exp.created_at.strftime("%Y-%m-%d %H:%M"),
            }
            # 添加关键指标 / Add key metrics
            for key, value in list(exp.metrics.items())[:3]:
                row[key] = f"{value:.4f}"
            data.append(row)
        
        df = pd.DataFrame(data)
        
        # 显示可编辑表格 / Display editable table
        edited_df = st.data_editor(
            df,
            column_config={
                "选择 / Select": st.column_config.CheckboxColumn(
                    "选择",
                    help="选择用于对比的实验 / Select experiments for comparison",
                    default=False
                )
            },
            disabled=["实验ID / ID", "名称 / Name", "状态 / Status", "创建时间 / Created"],
            hide_index=True,
            use_container_width=True
        )
        
        # 获取选中的实验 / Get selected experiments
        selected_indices = edited_df[edited_df["选择 / Select"] == True].index.tolist()
        selected_ids = [experiments[i].experiment_id for i in selected_indices]
        
        # 更新状态 / Update state
        SessionStateManager.update_state(selected_experiment_ids=selected_ids)
    
    def render_experiment_comparison(self, selected: List[str]) -> None:
        """
        渲染实验对比
        Render experiment comparison
        
        Args:
            selected: 选中的实验ID列表 / Selected experiment ID list
        """
        if len(selected) < 2:
            st.info("请至少选择2个实验进行对比 / Please select at least 2 experiments for comparison")
            return
        
        with st.spinner("加载对比数据... / Loading comparison data..."):
            try:
                comparison = asyncio.run(self.api_client.compare_experiments(selected))
                self._display_comparison(comparison)
            except Exception as e:
                st.error(f"对比失败 / Comparison failed: {str(e)}")
    
    def render_experiment_detail(self, experiment_id: str) -> None:
        """
        渲染实验详情
        Render experiment detail
        
        Args:
            experiment_id: 实验ID / Experiment ID
        """
        with st.spinner("加载实验详情... / Loading experiment details..."):
            try:
                detail = asyncio.run(self.api_client.get_experiment_detail(experiment_id))
                self._display_detail(detail)
            except Exception as e:
                st.error(f"加载失败 / Load failed: {str(e)}")
    
    def select_model_for_strategy(self, experiment_id: str, model_version: str) -> None:
        """
        选择模型用于策略
        Select model for strategy
        
        Args:
            experiment_id: 实验ID / Experiment ID
            model_version: 模型版本 / Model version
        """
        SessionStateManager.update_state(selected_model_version=model_version)
        st.success(f"已选择模型版本 / Model version selected: {model_version}")
    
    def _check_service_availability(self) -> bool:
        """
        检查MLflow服务可用性
        Check MLflow service availability
        """
        try:
            asyncio.run(self.api_client.get_experiments(page=1, page_size=1))
            return True
        except Exception:
            return False
    
    def _render_service_unavailable(self) -> None:
        """
        渲染服务不可用状态
        Render service unavailable state
        """
        st.error("❌ MLflow服务不可用 / MLflow service unavailable")
        st.info("请检查MLflow服务是否正常运行 / Please check if MLflow service is running")
        
        if st.button("🔄 重试 / Retry"):
            st.rerun()
    
    def _render_experiment_list_tab(self) -> None:
        """
        渲染实验列表标签页
        Render experiment list tab
        """
        st.subheader("📋 实验列表 / Experiment List")
        
        # 刷新按钮 / Refresh button
        if st.button("🔄 刷新 / Refresh"):
            st.rerun()
        
        try:
            experiments = asyncio.run(self.api_client.get_experiments())
            self.render_experiment_list(experiments)
        except Exception as e:
            st.error(f"加载实验列表失败 / Failed to load experiments: {str(e)}")
    
    def _render_comparison_tab(self) -> None:
        """
        渲染对比标签页
        Render comparison tab
        """
        st.subheader("🔍 实验对比 / Experiment Comparison")
        
        state = SessionStateManager.get_state()
        selected = state.selected_experiment_ids
        
        if selected:
            st.write(f"已选择 {len(selected)} 个实验 / {len(selected)} experiments selected")
            self.render_experiment_comparison(selected)
        else:
            st.info("请在实验列表中选择要对比的实验 / Please select experiments from the list")
    
    def _render_detail_tab(self) -> None:
        """
        渲染详情标签页
        Render detail tab
        """
        st.subheader("📊 实验详情 / Experiment Details")
        
        # 实验ID输入 / Experiment ID input
        experiment_id = st.text_input(
            "实验ID / Experiment ID",
            help="输入要查看的实验ID / Enter experiment ID to view"
        )
        
        if experiment_id:
            self.render_experiment_detail(experiment_id)
    
    def _display_comparison(self, comparison: ComparisonResult) -> None:
        """
        显示对比结果
        Display comparison result
        """
        # 参数对比 / Parameters comparison
        st.write("**参数对比 / Parameters Comparison**")
        
        if comparison.params_comparison:
            params_df = pd.DataFrame(comparison.params_comparison)
            st.dataframe(params_df, use_container_width=True)
        
        # 指标对比 / Metrics comparison
        st.write("**指标对比 / Metrics Comparison**")
        
        if comparison.metrics_comparison:
            metrics_df = pd.DataFrame(comparison.metrics_comparison)
            st.dataframe(metrics_df, use_container_width=True)
            
            # 可视化对比 / Visual comparison
            st.bar_chart(metrics_df.T)
    
    def _display_detail(self, detail: ExperimentDetail) -> None:
        """
        显示实验详情
        Display experiment detail
        """
        # 基本信息 / Basic info
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**名称 / Name:** {detail.name}")
            st.write(f"**状态 / Status:** {detail.status.value}")
        with col2:
            st.write(f"**创建时间 / Created:** {detail.created_at.strftime('%Y-%m-%d %H:%M')}")
            if detail.run_id:
                st.write(f"**Run ID:** {detail.run_id[:8]}...")
        
        # 参数 / Parameters
        st.write("**超参数 / Hyperparameters**")
        if detail.params:
            params_df = pd.DataFrame([detail.params])
            st.dataframe(params_df, use_container_width=True)
        
        # 指标 / Metrics
        st.write("**评估指标 / Evaluation Metrics**")
        if detail.metrics:
            metrics_df = pd.DataFrame([detail.metrics])
            st.dataframe(metrics_df, use_container_width=True)
        
        # 产物 / Artifacts
        if detail.artifacts:
            st.write("**产物列表 / Artifacts**")
            for artifact in detail.artifacts:
                st.text(f"📁 {artifact}")
        
        # 选择模型按钮 / Select model button
        st.divider()
        if st.button("✅ 选择此模型用于策略 / Select for Strategy", type="primary"):
            model_version = f"{detail.experiment_id}:{detail.run_id or 'latest'}"
            self.select_model_for_strategy(detail.experiment_id, model_version)
