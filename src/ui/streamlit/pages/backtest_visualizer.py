# -*- coding: utf-8 -*-
"""
回测可视化页面
Backtest visualizer page

展示回测结果、绩效指标和交易明细
Displays backtest results, performance metrics and trade details
"""
import asyncio
from typing import List, Optional

import pandas as pd
import streamlit as st

from src.ui.streamlit.api.backtest_client import BacktestAPIClient
from src.ui.streamlit.models import (
    BacktestResult,
    BacktestStatus,
    PerformanceMetrics,
    Trade,
)
from src.ui.streamlit.state.session_manager import SessionStateManager
from src.ui.streamlit.utils.charts import ChartGenerator
from src.ui.streamlit.utils.error_handler import ErrorHandler
from src.ui.streamlit.utils.pagination import paginate_list
from src.ui.streamlit.utils.reports import ReportGenerator


class BacktestVisualizerPage:
    """
    回测可视化页面组件
    Backtest visualizer page component
    """
    
    def __init__(self, api_base_url: str):
        """
        初始化回测可视化页面
        Initialize backtest visualizer page
        
        Args:
            api_base_url: API基础URL / API base URL
        """
        self.api_client = BacktestAPIClient(
            base_url=api_base_url,
            token=SessionStateManager.get_token()
        )
    
    def render(self) -> None:
        """
        渲染回测可视化页面
        Render backtest visualizer page
        """
        st.title("📈 回测结果 / Backtest Results")
        
        # 获取当前回测结果 / Get current backtest result
        state = SessionStateManager.get_state()
        result = state.backtest_results
        
        if result is None:
            self._render_no_result()
            return
        
        # 检查回测状态 / Check backtest status
        if result.status == BacktestStatus.FAILED:
            self._render_error(result)
            return
        
        if result.status != BacktestStatus.COMPLETED:
            st.info(f"回测状态 / Backtest status: {result.status.value}")
            return
        
        # 渲染结果 / Render results
        self._render_result(result)
    
    def render_equity_curve(self, result: BacktestResult) -> None:
        """
        渲染资金曲线
        Render equity curve
        
        Args:
            result: 回测结果 / Backtest result
        """
        st.subheader("📊 资金曲线 / Equity Curve")
        
        if not result.equity_curve:
            st.warning("无资金曲线数据 / No equity curve data")
            return
        
        # 转换为DataFrame / Convert to DataFrame
        df = pd.DataFrame(result.equity_curve)
        
        if "timestamp" in df.columns:
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            df.set_index("timestamp", inplace=True)
        
        # 创建资金曲线 / Create equity curve
        equity = df["equity"] if "equity" in df.columns else df.iloc[:, 0]
        
        # 基准曲线(如果有) / Benchmark curve (if available)
        benchmark = df["benchmark"] if "benchmark" in df.columns else None
        
        fig = ChartGenerator.create_equity_curve(equity, benchmark)
        st.plotly_chart(fig, use_container_width=True)
    
    def render_metrics_cards(self, metrics: PerformanceMetrics) -> None:
        """
        渲染绩效指标卡片
        Render performance metrics cards
        
        Args:
            metrics: 绩效指标 / Performance metrics
        """
        st.subheader("📋 绩效指标 / Performance Metrics")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric(
                "年化收益率 / Annual Return",
                f"{metrics.annual_return:.2%}",
                delta=None
            )
            st.metric(
                "夏普比率 / Sharpe Ratio",
                f"{metrics.sharpe_ratio:.2f}"
            )
        
        with col2:
            st.metric(
                "最大回撤 / Max Drawdown",
                f"{metrics.max_drawdown:.2%}"
            )
            st.metric(
                "胜率 / Win Rate",
                f"{metrics.win_rate:.2%}"
            )
        
        with col3:
            st.metric(
                "总交易次数 / Total Trades",
                f"{metrics.total_trades}"
            )
            st.metric(
                "盈亏比 / Profit Factor",
                f"{metrics.profit_factor:.2f}"
            )
    
    def render_trade_table(self, trades: List[Trade], page: int = 1) -> None:
        """
        渲染交易明细表格
        Render trade detail table
        
        Args:
            trades: 交易记录列表 / Trade record list
            page: 当前页码 / Current page number
        """
        st.subheader("📝 交易明细 / Trade Details")
        
        if not trades:
            st.info("无交易记录 / No trade records")
            return
        
        # 分页 / Pagination
        page_size = 20
        paginated = paginate_list(trades, page, page_size)
        
        # 转换为DataFrame / Convert to DataFrame
        trade_data = []
        for t in paginated.items:
            trade_data.append({
                "时间 / Time": t.timestamp.strftime("%Y-%m-%d %H:%M"),
                "标的 / Symbol": t.symbol,
                "方向 / Direction": "买入/Buy" if t.direction.value == "buy" else "卖出/Sell",
                "价格 / Price": f"{t.price:.2f}",
                "数量 / Quantity": f"{t.quantity:.0f}",
                "手续费 / Commission": f"{t.commission:.2f}",
                "盈亏 / PnL": f"{t.pnl:.2f}",
            })
        
        df = pd.DataFrame(trade_data)
        st.dataframe(df, use_container_width=True, hide_index=True)
        
        # 分页控件 / Pagination controls
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.write(f"第 {paginated.page} / {paginated.total_pages} 页，共 {paginated.total} 条")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            if st.button("⏮️ 首页", disabled=not paginated.has_prev):
                st.session_state["trade_page"] = 1
                st.rerun()
        with col2:
            if st.button("◀️ 上一页", disabled=not paginated.has_prev):
                st.session_state["trade_page"] = page - 1
                st.rerun()
        with col3:
            if st.button("下一页 ▶️", disabled=not paginated.has_next):
                st.session_state["trade_page"] = page + 1
                st.rerun()
        with col4:
            if st.button("末页 ⏭️", disabled=not paginated.has_next):
                st.session_state["trade_page"] = paginated.total_pages
                st.rerun()
    
    def render_drawdown_analysis(self, result: BacktestResult) -> None:
        """
        渲染回撤分析
        Render drawdown analysis
        
        Args:
            result: 回测结果 / Backtest result
        """
        st.subheader("📉 回撤分析 / Drawdown Analysis")
        
        if not result.equity_curve:
            st.warning("无资金曲线数据 / No equity curve data")
            return
        
        # 转换为DataFrame / Convert to DataFrame
        df = pd.DataFrame(result.equity_curve)
        
        if "timestamp" in df.columns:
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            df.set_index("timestamp", inplace=True)
        
        equity = df["equity"] if "equity" in df.columns else df.iloc[:, 0]
        
        # 计算回撤序列 / Calculate drawdown series
        drawdown = ChartGenerator.calculate_drawdown_series(equity)
        
        # 创建回撤图 / Create drawdown chart
        fig = ChartGenerator.create_drawdown_chart(drawdown)
        st.plotly_chart(fig, use_container_width=True)
    
    def render_report_export(self, result: BacktestResult) -> None:
        """
        渲染报告导出
        Render report export
        
        Args:
            result: 回测结果 / Backtest result
        """
        st.subheader("📤 导出报告 / Export Report")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # HTML报告 / HTML report
            html_content = ReportGenerator.generate_html_report(result)
            st.download_button(
                label="📄 下载HTML报告 / Download HTML",
                data=html_content,
                file_name=f"backtest_report_{result.backtest_id[:8]}.html",
                mime="text/html",
                use_container_width=True
            )
        
        with col2:
            # PDF报告 / PDF report
            try:
                pdf_content = ReportGenerator.generate_pdf_report(result)
                st.download_button(
                    label="📑 下载PDF报告 / Download PDF",
                    data=pdf_content,
                    file_name=f"backtest_report_{result.backtest_id[:8]}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
            except ImportError:
                st.info("PDF导出需要安装weasyprint / PDF export requires weasyprint")
    
    def _render_no_result(self) -> None:
        """
        渲染无结果状态
        Render no result state
        """
        st.info("暂无回测结果，请先运行回测 / No backtest results, please run backtest first")
        
        # 显示历史回测列表 / Show backtest history
        st.subheader("📜 历史回测 / Backtest History")
        
        try:
            history = asyncio.run(self.api_client.get_backtest_history())
            
            if not history:
                st.info("暂无历史回测记录 / No backtest history")
                return
            
            for item in history[:10]:
                with st.expander(f"回测 {item.backtest_id[:8]}... - {item.status.value}"):
                    st.text(f"策略ID: {item.strategy_id[:8]}...")
                    st.text(f"创建时间: {item.created_at.strftime('%Y-%m-%d %H:%M')}")
                    if item.annual_return is not None:
                        st.text(f"年化收益: {item.annual_return:.2%}")
                    
                    if st.button("查看详情", key=f"view_{item.backtest_id}"):
                        self._load_backtest_result(item.backtest_id)
        except Exception as e:
            st.error(f"加载历史记录失败 / Failed to load history: {str(e)}")
    
    def _render_error(self, result: BacktestResult) -> None:
        """
        渲染错误状态
        Render error state
        """
        st.error("❌ 回测失败 / Backtest Failed")
        
        error_msg = ErrorHandler.format_backtest_error(result)
        st.code(error_msg, language="text")
    
    def _render_result(self, result: BacktestResult) -> None:
        """
        渲染回测结果
        Render backtest result
        """
        # 版本信息 / Version info
        if result.version_info:
            with st.expander("🔖 版本信息 / Version Info", expanded=False):
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.text(f"Git: {result.version_info.git_hash[:8]}...")
                with col2:
                    st.text(f"Data: {result.version_info.data_version}")
                with col3:
                    st.text(f"Model: {result.version_info.model_version}")
        
        # 绩效指标 / Performance metrics
        if result.metrics:
            self.render_metrics_cards(result.metrics)
        
        # 资金曲线 / Equity curve
        self.render_equity_curve(result)
        
        # 回撤分析 / Drawdown analysis
        self.render_drawdown_analysis(result)
        
        # 交易明细 / Trade details
        if result.trades:
            page = st.session_state.get("trade_page", 1)
            self.render_trade_table(result.trades, page)
        
        # 报告导出 / Report export
        self.render_report_export(result)
    
    def _load_backtest_result(self, backtest_id: str) -> None:
        """
        加载回测结果
        Load backtest result
        """
        with st.spinner("加载回测结果... / Loading backtest result..."):
            try:
                result = asyncio.run(self.api_client.get_backtest_result(backtest_id))
                SessionStateManager.update_state(backtest_results=result)
                st.rerun()
            except Exception as e:
                st.error(f"加载失败 / Load failed: {str(e)}")
