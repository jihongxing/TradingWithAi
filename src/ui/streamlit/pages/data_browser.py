# -*- coding: utf-8 -*-
"""
数据浏览器页面
Data browser page

提供数据浏览和探索功能
Provides data browsing and exploration functionality
"""
import asyncio
from datetime import datetime, timedelta
from typing import Optional, Tuple

import pandas as pd
import streamlit as st

from src.ui.streamlit.api.data_client import DataAPIClient
from src.ui.streamlit.models import DataStatistics
from src.ui.streamlit.state.session_manager import SessionStateManager
from src.ui.streamlit.utils.charts import ChartGenerator
from src.ui.streamlit.utils.error_handler import ErrorHandler
from src.ui.streamlit.utils.statistics import calculate_data_statistics


class DataBrowserPage:
    """
    数据浏览器页面组件
    Data browser page component
    """
    
    def __init__(self, api_base_url: str):
        """
        初始化数据浏览器页面
        Initialize data browser page
        
        Args:
            api_base_url: API基础URL / API base URL
        """
        self.api_client = DataAPIClient(
            base_url=api_base_url,
            token=SessionStateManager.get_token()
        )
    
    def render(self) -> None:
        """
        渲染数据浏览器页面
        Render data browser page
        """
        st.title("📊 数据浏览器 / Data Browser")
        
        # 侧边栏：数据选择 / Sidebar: Data selection
        with st.sidebar:
            st.header("数据选择 / Data Selection")
            symbol = self.render_symbol_selector()
            start_date, end_date = self.render_date_range_picker()
            data_version = self.render_data_version_selector()
            
            load_button = st.button(
                "加载数据 / Load Data",
                type="primary",
                use_container_width=True
            )
        
        # 主内容区 / Main content area
        if load_button and symbol:
            self._load_and_display_data(symbol, start_date, end_date, data_version)
        elif "current_data" in st.session_state:
            self._display_cached_data()
    
    def render_symbol_selector(self) -> str:
        """
        渲染标的选择器
        Render symbol selector
        
        Returns:
            str: 选中的标的代码 / Selected symbol code
        """
        # 获取标的列表 / Get symbol list
        symbols = self._get_symbols()
        
        state = SessionStateManager.get_state()
        default_index = 0
        if state.selected_symbol and state.selected_symbol in symbols:
            default_index = symbols.index(state.selected_symbol)
        
        selected = st.selectbox(
            "标的代码 / Symbol",
            options=symbols,
            index=default_index,
            help="选择要查看的标的 / Select symbol to view"
        )
        
        # 更新状态 / Update state
        SessionStateManager.update_state(selected_symbol=selected)
        
        return selected or ""
    
    def render_date_range_picker(self) -> Tuple[datetime, datetime]:
        """
        渲染日期范围选择器
        Render date range picker
        
        Returns:
            Tuple[datetime, datetime]: 开始和结束日期 / Start and end dates
        """
        state = SessionStateManager.get_state()
        
        # 默认日期范围：最近一年 / Default date range: last year
        default_end = datetime.now()
        default_start = default_end - timedelta(days=365)
        
        if state.date_range:
            default_start, default_end = state.date_range
        
        col1, col2 = st.columns(2)
        
        with col1:
            start_date = st.date_input(
                "开始日期 / Start Date",
                value=default_start.date(),
                help="选择数据开始日期 / Select data start date"
            )
        
        with col2:
            end_date = st.date_input(
                "结束日期 / End Date",
                value=default_end.date(),
                help="选择数据结束日期 / Select data end date"
            )
        
        # 转换为datetime / Convert to datetime
        start_dt = datetime.combine(start_date, datetime.min.time())
        end_dt = datetime.combine(end_date, datetime.max.time())
        
        # 更新状态 / Update state
        SessionStateManager.update_state(date_range=(start_dt, end_dt))
        
        return start_dt, end_dt
    
    def render_data_version_selector(self) -> Optional[str]:
        """
        渲染数据版本选择器
        Render data version selector
        
        Returns:
            Optional[str]: 选中的数据版本 / Selected data version
        """
        versions = self._get_data_versions()
        
        if not versions:
            return None
        
        version_options = ["最新版本 / Latest"] + [v.version for v in versions]
        
        selected = st.selectbox(
            "数据版本 / Data Version",
            options=version_options,
            index=0,
            help="选择数据版本 / Select data version"
        )
        
        if selected == "最新版本 / Latest":
            return None
        
        SessionStateManager.update_state(selected_data_version=selected)
        return selected
    
    def render_data_table(self, data: pd.DataFrame) -> None:
        """
        渲染数据表格
        Render data table
        
        Args:
            data: OHLCV数据 / OHLCV data
        """
        st.subheader("📋 数据表格 / Data Table")
        
        # 显示数据表格 / Display data table
        st.dataframe(
            data,
            use_container_width=True,
            height=400
        )
    
    def render_candlestick_chart(self, data: pd.DataFrame) -> None:
        """
        渲染K线图
        Render candlestick chart
        
        Args:
            data: OHLCV数据 / OHLCV data
        """
        st.subheader("📈 K线图 / Candlestick Chart")
        
        fig = ChartGenerator.create_candlestick_chart(data)
        st.plotly_chart(fig, use_container_width=True)
    
    def render_data_statistics(self, stats: DataStatistics) -> None:
        """
        渲染数据统计摘要
        Render data statistics summary
        
        Args:
            stats: 数据统计 / Data statistics
        """
        st.subheader("📊 数据统计 / Data Statistics")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("记录数 / Records", f"{stats.record_count:,}")
        
        with col2:
            st.metric(
                "时间跨度 / Time Span",
                f"{(stats.end_date - stats.start_date).days} 天/days"
            )
        
        with col3:
            st.metric(
                "缺失率 / Missing Ratio",
                f"{stats.missing_ratio:.2%}"
            )
        
        with col4:
            st.metric("标的数 / Symbols", len(stats.symbols))
    
    def _load_and_display_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        data_version: Optional[str]
    ) -> None:
        """
        加载并显示数据
        Load and display data
        """
        with st.spinner("加载数据中... / Loading data..."):
            try:
                data = asyncio.run(
                    self.api_client.get_ohlcv(
                        symbol=symbol,
                        start_date=start_date,
                        end_date=end_date,
                        data_version=data_version
                    )
                )
                
                if data.empty:
                    st.warning("未找到数据 / No data found")
                    return
                
                # 缓存数据 / Cache data
                st.session_state["current_data"] = data
                
                # 显示数据 / Display data
                self._display_data(data)
                
            except Exception as e:
                st.error(ErrorHandler.handle_api_error(e))
    
    def _display_cached_data(self) -> None:
        """
        显示缓存的数据
        Display cached data
        """
        data = st.session_state.get("current_data")
        if data is not None:
            self._display_data(data)
    
    def _display_data(self, data: pd.DataFrame) -> None:
        """
        显示数据
        Display data
        """
        # 计算统计 / Calculate statistics
        stats = calculate_data_statistics(data)
        
        # 显示统计 / Display statistics
        self.render_data_statistics(stats)
        
        # 显示图表 / Display chart
        self.render_candlestick_chart(data)
        
        # 显示表格 / Display table
        with st.expander("查看原始数据 / View Raw Data", expanded=False):
            self.render_data_table(data)
    
    def _get_symbols(self) -> list:
        """
        获取标的列表
        Get symbol list
        """
        try:
            return asyncio.run(self.api_client.get_symbols())
        except Exception:
            return ["600000.SH", "000001.SZ", "000300.SH"]  # 默认列表 / Default list
    
    def _get_data_versions(self) -> list:
        """
        获取数据版本列表
        Get data version list
        """
        try:
            return asyncio.run(self.api_client.get_data_versions())
        except Exception:
            return []
