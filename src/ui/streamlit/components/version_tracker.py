# -*- coding: utf-8 -*-
"""
版本追踪组件
Version tracker component

追踪和显示回测的版本信息
Tracks and displays version information for backtests
"""
import subprocess
from typing import Optional

import streamlit as st

from src.ui.streamlit.models import BacktestResult, VersionInfo
from src.ui.streamlit.state.session_manager import SessionStateManager


class VersionTracker:
    """
    版本追踪组件
    Version tracker component
    """
    
    @staticmethod
    def capture_version_info(
        data_version: Optional[str] = None,
        model_version: Optional[str] = None
    ) -> VersionInfo:
        """
        捕获版本信息
        Capture version information
        
        Args:
            data_version: 数据版本 / Data version
            model_version: 模型版本 / Model version
            
        Returns:
            VersionInfo: 版本信息 / Version information
        """
        # 获取Git哈希 / Get Git hash
        git_hash = VersionTracker._get_git_hash()
        
        # 获取数据版本 / Get data version
        if not data_version:
            data_version = VersionTracker._get_dvc_version()
        
        # 获取模型版本 / Get model version
        if not model_version:
            state = SessionStateManager.get_state()
            model_version = state.selected_model_version or "unknown"
        
        return VersionInfo(
            git_hash=git_hash,
            data_version=data_version,
            model_version=model_version
        )
    
    @staticmethod
    def render_version_info(version_info: VersionInfo) -> None:
        """
        渲染版本信息
        Render version information
        
        Args:
            version_info: 版本信息 / Version information
        """
        st.subheader("🔖 版本信息 / Version Information")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "Git Hash",
                version_info.git_hash[:8] + "..." if len(version_info.git_hash) > 8 else version_info.git_hash
            )
        
        with col2:
            st.metric(
                "数据版本 / Data Version",
                version_info.data_version
            )
        
        with col3:
            st.metric(
                "模型版本 / Model Version",
                version_info.model_version[:16] + "..." if len(version_info.model_version) > 16 else version_info.model_version
            )
    
    @staticmethod
    def render_version_comparison(
        original: VersionInfo,
        reproduced: VersionInfo
    ) -> None:
        """
        渲染版本对比
        Render version comparison
        
        Args:
            original: 原始版本信息 / Original version info
            reproduced: 复现版本信息 / Reproduced version info
        """
        st.subheader("🔍 版本对比 / Version Comparison")
        
        # 对比表格 / Comparison table
        data = {
            "项目 / Item": ["Git Hash", "数据版本 / Data", "模型版本 / Model"],
            "原始 / Original": [
                original.git_hash[:8],
                original.data_version,
                original.model_version[:16]
            ],
            "复现 / Reproduced": [
                reproduced.git_hash[:8],
                reproduced.data_version,
                reproduced.model_version[:16]
            ],
            "匹配 / Match": [
                "✅" if original.git_hash == reproduced.git_hash else "❌",
                "✅" if original.data_version == reproduced.data_version else "❌",
                "✅" if original.model_version == reproduced.model_version else "❌"
            ]
        }
        
        st.table(data)
    
    @staticmethod
    def validate_reproducibility(
        original: BacktestResult,
        reproduced: BacktestResult,
        tolerance: float = 1e-6
    ) -> bool:
        """
        验证可复现性
        Validate reproducibility
        
        Args:
            original: 原始回测结果 / Original backtest result
            reproduced: 复现回测结果 / Reproduced backtest result
            tolerance: 浮点数容差 / Floating point tolerance
            
        Returns:
            bool: 是否可复现 / Whether reproducible
        """
        if not original.metrics or not reproduced.metrics:
            return False
        
        # 比较关键指标 / Compare key metrics
        metrics_match = (
            abs(original.metrics.annual_return - reproduced.metrics.annual_return) < tolerance and
            abs(original.metrics.sharpe_ratio - reproduced.metrics.sharpe_ratio) < tolerance and
            abs(original.metrics.max_drawdown - reproduced.metrics.max_drawdown) < tolerance
        )
        
        # 比较交易数量 / Compare trade count
        trades_match = (
            original.metrics.total_trades == reproduced.metrics.total_trades
        )
        
        return metrics_match and trades_match
    
    @staticmethod
    def _get_git_hash() -> str:
        """
        获取当前Git提交哈希
        Get current Git commit hash
        """
        try:
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except Exception:
            pass
        return "unknown"
    
    @staticmethod
    def _get_dvc_version() -> str:
        """
        获取当前DVC数据版本
        Get current DVC data version
        """
        try:
            result = subprocess.run(
                ["dvc", "version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                # 解析DVC版本输出 / Parse DVC version output
                return result.stdout.strip().split("\n")[0]
        except Exception:
            pass
        return "unknown"
