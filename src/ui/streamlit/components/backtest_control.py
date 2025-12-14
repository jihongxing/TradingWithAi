# -*- coding: utf-8 -*-
"""
回测控制组件
Backtest control component

提供回测执行和监控功能
Provides backtest execution and monitoring functionality
"""
import asyncio
import time
from typing import Optional

import streamlit as st

from src.ui.streamlit.api.backtest_client import BacktestAPIClient
from src.ui.streamlit.models import BacktestConfig, BacktestStatus
from src.ui.streamlit.state.session_manager import SessionStateManager


class BacktestControl:
    """
    回测控制组件
    Backtest control component
    """
    
    POLL_INTERVAL = 2.0  # 轮询间隔(秒) / Poll interval (seconds)
    
    def __init__(self, api_base_url: str):
        """
        初始化回测控制组件
        Initialize backtest control component
        
        Args:
            api_base_url: API基础URL / API base URL
        """
        self.api_client = BacktestAPIClient(
            base_url=api_base_url,
            token=SessionStateManager.get_token()
        )
    
    def render(self) -> None:
        """
        渲染回测控制组件
        Render backtest control component
        """
        state = SessionStateManager.get_state()
        
        # 检查是否有正在运行的回测 / Check if backtest is running
        if state.current_backtest_id:
            self._render_running_state(state.current_backtest_id)
        else:
            self._render_idle_state()
    
    def submit_backtest(self, strategy_id: str, config: BacktestConfig) -> Optional[str]:
        """
        提交回测任务
        Submit backtest task
        
        Args:
            strategy_id: 策略ID / Strategy ID
            config: 回测配置 / Backtest config
            
        Returns:
            Optional[str]: 回测ID / Backtest ID
        """
        try:
            backtest_id = asyncio.run(
                self.api_client.submit_backtest(strategy_id, config)
            )
            
            # 更新状态 / Update state
            SessionStateManager.update_state(current_backtest_id=backtest_id)
            
            return backtest_id
        except Exception as e:
            st.error(f"提交回测失败 / Failed to submit backtest: {str(e)}")
            return None
    
    def cancel_backtest(self, backtest_id: str) -> bool:
        """
        取消回测任务
        Cancel backtest task
        
        Args:
            backtest_id: 回测ID / Backtest ID
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        try:
            success = asyncio.run(self.api_client.cancel_backtest(backtest_id))
            
            if success:
                SessionStateManager.update_state(current_backtest_id=None)
                st.success("回测已取消 / Backtest cancelled")
            
            return success
        except Exception as e:
            st.error(f"取消回测失败 / Failed to cancel backtest: {str(e)}")
            return False
    
    def poll_status(self, backtest_id: str) -> BacktestStatus:
        """
        轮询回测状态
        Poll backtest status
        
        Args:
            backtest_id: 回测ID / Backtest ID
            
        Returns:
            BacktestStatus: 回测状态 / Backtest status
        """
        try:
            return asyncio.run(self.api_client.get_backtest_status(backtest_id))
        except Exception:
            return BacktestStatus.PENDING
    
    def _render_idle_state(self) -> None:
        """
        渲染空闲状态
        Render idle state
        """
        state = SessionStateManager.get_state()
        
        st.subheader("🚀 运行回测 / Run Backtest")
        
        # 检查是否有策略 / Check if strategy exists
        if not state.current_strategy_id:
            st.warning("请先保存策略 / Please save strategy first")
            return
        
        if not state.strategy_config:
            st.warning("请先配置回测参数 / Please configure backtest parameters first")
            return
        
        # 显示配置摘要 / Display config summary
        with st.expander("📋 回测配置 / Backtest Config", expanded=True):
            config = state.strategy_config
            col1, col2 = st.columns(2)
            with col1:
                st.text(f"开始日期: {config.start_date.strftime('%Y-%m-%d')}")
                st.text(f"初始资金: {config.initial_capital:,.0f}")
            with col2:
                st.text(f"结束日期: {config.end_date.strftime('%Y-%m-%d')}")
                st.text(f"手续费率: {config.commission_rate:.4f}")
        
        # 运行按钮 / Run button
        if st.button("▶️ 运行回测 / Run Backtest", type="primary", use_container_width=True):
            backtest_config = BacktestConfig(
                strategy_id=state.current_strategy_id,
                strategy_config=state.strategy_config,
                data_version=state.selected_data_version,
                model_version=state.selected_model_version
            )
            
            backtest_id = self.submit_backtest(state.current_strategy_id, backtest_config)
            
            if backtest_id:
                st.success(f"回测已提交 / Backtest submitted: {backtest_id[:8]}...")
                st.rerun()
    
    def _render_running_state(self, backtest_id: str) -> None:
        """
        渲染运行状态
        Render running state
        """
        st.subheader("⏳ 回测进行中 / Backtest Running")
        
        # 状态显示 / Status display
        status_placeholder = st.empty()
        progress_bar = st.progress(0)
        
        # 取消按钮 / Cancel button
        col1, col2 = st.columns([3, 1])
        with col2:
            if st.button("❌ 取消 / Cancel"):
                self.cancel_backtest(backtest_id)
                st.rerun()
        
        # 轮询状态 / Poll status
        status = self.poll_status(backtest_id)
        
        if status == BacktestStatus.RUNNING:
            status_placeholder.info(f"🔄 回测运行中... / Running... (ID: {backtest_id[:8]}...)")
            progress_bar.progress(50)
            
            # 自动刷新 / Auto refresh
            time.sleep(self.POLL_INTERVAL)
            st.rerun()
            
        elif status == BacktestStatus.COMPLETED:
            status_placeholder.success("✅ 回测完成 / Backtest completed")
            progress_bar.progress(100)
            
            # 加载结果 / Load result
            self._load_result(backtest_id)
            
        elif status == BacktestStatus.FAILED:
            status_placeholder.error("❌ 回测失败 / Backtest failed")
            progress_bar.progress(100)
            
            # 加载结果(包含错误信息) / Load result (with error info)
            self._load_result(backtest_id)
            
        elif status == BacktestStatus.CANCELLED:
            status_placeholder.warning("⚠️ 回测已取消 / Backtest cancelled")
            SessionStateManager.update_state(current_backtest_id=None)
            
        else:
            status_placeholder.info(f"⏳ 等待中... / Pending... (ID: {backtest_id[:8]}...)")
            progress_bar.progress(10)
            
            time.sleep(self.POLL_INTERVAL)
            st.rerun()
    
    def _load_result(self, backtest_id: str) -> None:
        """
        加载回测结果
        Load backtest result
        """
        try:
            result = asyncio.run(self.api_client.get_backtest_result(backtest_id))
            SessionStateManager.update_state(
                backtest_results=result,
                current_backtest_id=None
            )
            st.info("结果已加载，请查看回测结果页面 / Result loaded, please view backtest results page")
        except Exception as e:
            st.error(f"加载结果失败 / Failed to load result: {str(e)}")
            SessionStateManager.update_state(current_backtest_id=None)
