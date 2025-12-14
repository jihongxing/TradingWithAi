# -*- coding: utf-8 -*-
"""
Streamlit研究工作台主应用
Streamlit Research Workbench main application

AI量化投资决策平台的研究工作台入口
Entry point for AI Quantitative Investment Platform Research Workbench
"""
import os

import streamlit as st

from src.ui.streamlit.components.backtest_control import BacktestControl
from src.ui.streamlit.pages.backtest_visualizer import BacktestVisualizerPage
from src.ui.streamlit.pages.data_browser import DataBrowserPage
from src.ui.streamlit.pages.model_experiments import ModelExperimentPage
from src.ui.streamlit.pages.strategy_editor import StrategyEditorPage
from src.ui.streamlit.state.session_manager import SessionStateManager


# 配置 / Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")


def configure_page() -> None:
    """
    配置Streamlit页面
    Configure Streamlit page
    """
    st.set_page_config(
        page_title="AI量化研究工作台 / AI Quant Research Workbench",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="expanded",
        menu_items={
            "Get Help": "https://github.com/your-repo/docs",
            "Report a bug": "https://github.com/your-repo/issues",
            "About": "AI量化投资决策平台 - 研究工作台 v1.0"
        }
    )


def check_authentication() -> bool:
    """
    检查用户认证状态
    Check user authentication status
    
    Returns:
        bool: 是否已认证 / Whether authenticated
    """
    return SessionStateManager.is_authenticated()


def render_login_page() -> None:
    """
    渲染登录页面
    Render login page
    """
    st.title("🔐 登录 / Login")
    
    with st.form("login_form"):
        username = st.text_input("用户名 / Username")
        password = st.text_input("密码 / Password", type="password")
        submitted = st.form_submit_button("登录 / Login", use_container_width=True)
        
        if submitted:
            if username and password:
                # 模拟登录 / Simulate login
                # 实际应用中应调用认证API / In real app, should call auth API
                mock_token = f"mock_token_{username}"
                SessionStateManager.set_token(mock_token)
                SessionStateManager.update_state(user_id=username)
                st.success("登录成功 / Login successful")
                st.rerun()
            else:
                st.error("请输入用户名和密码 / Please enter username and password")


def render_sidebar() -> str:
    """
    渲染侧边栏导航
    Render sidebar navigation
    
    Returns:
        str: 选中的页面 / Selected page
    """
    with st.sidebar:
        st.title("📈 研究工作台")
        st.caption("AI Quant Research Workbench")
        
        st.divider()
        
        # 导航菜单 / Navigation menu
        page = st.radio(
            "导航 / Navigation",
            options=[
                "📊 数据浏览 / Data Browser",
                "📝 策略编辑 / Strategy Editor",
                "🚀 回测执行 / Run Backtest",
                "📈 回测结果 / Backtest Results",
                "🧪 模型实验 / Model Experiments",
            ],
            label_visibility="collapsed"
        )
        
        st.divider()
        
        # 用户信息 / User info
        state = SessionStateManager.get_state()
        if state.user_id:
            st.caption(f"👤 {state.user_id}")
            
            if st.button("退出登录 / Logout", use_container_width=True):
                SessionStateManager.clear_state()
                st.rerun()
        
        # 网络状态 / Network status
        st.divider()
        st.caption(f"🌐 API: {API_BASE_URL}")
        
        return page


def render_main_content(page: str) -> None:
    """
    渲染主内容区
    Render main content area
    
    Args:
        page: 当前页面 / Current page
    """
    if "数据浏览" in page or "Data Browser" in page:
        data_browser = DataBrowserPage(API_BASE_URL)
        data_browser.render()
        
    elif "策略编辑" in page or "Strategy Editor" in page:
        strategy_editor = StrategyEditorPage()
        strategy_editor.render()
        
    elif "回测执行" in page or "Run Backtest" in page:
        st.title("🚀 回测执行 / Run Backtest")
        backtest_control = BacktestControl(API_BASE_URL)
        backtest_control.render()
        
    elif "回测结果" in page or "Backtest Results" in page:
        backtest_visualizer = BacktestVisualizerPage(API_BASE_URL)
        backtest_visualizer.render()
        
    elif "模型实验" in page or "Model Experiments" in page:
        model_experiments = ModelExperimentPage(API_BASE_URL)
        model_experiments.render()


def show_loading_indicator() -> None:
    """
    显示加载指示器
    Show loading indicator
    """
    with st.spinner("加载中... / Loading..."):
        pass


def show_toast(message: str, icon: str = "✅") -> None:
    """
    显示Toast通知
    Show toast notification
    
    Args:
        message: 通知消息 / Notification message
        icon: 图标 / Icon
    """
    st.toast(message, icon=icon)


def main() -> None:
    """
    主函数
    Main function
    """
    # 配置页面 / Configure page
    configure_page()
    
    # 检查认证 / Check authentication
    if not check_authentication():
        render_login_page()
        return
    
    # 渲染侧边栏 / Render sidebar
    page = render_sidebar()
    
    # 渲染主内容 / Render main content
    render_main_content(page)


if __name__ == "__main__":
    main()
