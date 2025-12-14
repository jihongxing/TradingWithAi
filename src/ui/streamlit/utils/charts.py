# -*- coding: utf-8 -*-
"""
图表生成器
Chart generator

使用Plotly生成各类图表
Generates various charts using Plotly
"""
from typing import Optional

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots


class ChartGenerator:
    """
    图表生成器
    Chart generator
    """
    
    @staticmethod
    def create_candlestick_chart(
        data: pd.DataFrame,
        title: str = "K线图 / Candlestick Chart"
    ) -> go.Figure:
        """
        创建K线图
        Create candlestick chart
        
        Args:
            data: OHLCV数据，需包含open/high/low/close/volume列
                  OHLCV data, must contain open/high/low/close/volume columns
            title: 图表标题 / Chart title
            
        Returns:
            go.Figure: Plotly图表对象 / Plotly figure object
        """
        # 创建子图：K线图 + 成交量 / Create subplots: candlestick + volume
        fig = make_subplots(
            rows=2, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.03,
            row_heights=[0.7, 0.3]
        )
        
        # 添加K线图 / Add candlestick
        fig.add_trace(
            go.Candlestick(
                x=data.index if isinstance(data.index, pd.DatetimeIndex) else data.get("timestamp", data.index),
                open=data["open"],
                high=data["high"],
                low=data["low"],
                close=data["close"],
                name="K线 / Candlestick"
            ),
            row=1, col=1
        )
        
        # 添加成交量柱状图 / Add volume bar chart
        colors = ["red" if c < o else "green" 
                  for c, o in zip(data["close"], data["open"])]
        
        fig.add_trace(
            go.Bar(
                x=data.index if isinstance(data.index, pd.DatetimeIndex) else data.get("timestamp", data.index),
                y=data["volume"],
                marker_color=colors,
                name="成交量 / Volume"
            ),
            row=2, col=1
        )
        
        # 更新布局 / Update layout
        fig.update_layout(
            title=title,
            xaxis_rangeslider_visible=False,
            height=600,
            showlegend=False
        )
        
        fig.update_yaxes(title_text="价格 / Price", row=1, col=1)
        fig.update_yaxes(title_text="成交量 / Volume", row=2, col=1)
        
        return fig
    
    @staticmethod
    def create_equity_curve(
        equity: pd.Series,
        benchmark: Optional[pd.Series] = None,
        title: str = "资金曲线 / Equity Curve"
    ) -> go.Figure:
        """
        创建资金曲线图
        Create equity curve chart
        
        Args:
            equity: 策略资金曲线 / Strategy equity curve
            benchmark: 基准资金曲线(可选) / Benchmark equity curve (optional)
            title: 图表标题 / Chart title
            
        Returns:
            go.Figure: Plotly图表对象 / Plotly figure object
        """
        fig = go.Figure()
        
        # 添加策略资金曲线 / Add strategy equity curve
        fig.add_trace(
            go.Scatter(
                x=equity.index,
                y=equity.values,
                mode="lines",
                name="策略 / Strategy",
                line=dict(color="blue", width=2)
            )
        )
        
        # 添加基准曲线(如果有) / Add benchmark curve (if available)
        if benchmark is not None:
            fig.add_trace(
                go.Scatter(
                    x=benchmark.index,
                    y=benchmark.values,
                    mode="lines",
                    name="基准 / Benchmark",
                    line=dict(color="gray", width=1, dash="dash")
                )
            )
        
        # 更新布局 / Update layout
        fig.update_layout(
            title=title,
            xaxis_title="日期 / Date",
            yaxis_title="净值 / Net Value",
            height=400,
            hovermode="x unified"
        )
        
        return fig
    
    @staticmethod
    def create_drawdown_chart(
        drawdown: pd.Series,
        title: str = "回撤分析 / Drawdown Analysis"
    ) -> go.Figure:
        """
        创建回撤图
        Create drawdown chart
        
        Args:
            drawdown: 回撤序列 / Drawdown series
            title: 图表标题 / Chart title
            
        Returns:
            go.Figure: Plotly图表对象 / Plotly figure object
        """
        fig = go.Figure()
        
        # 添加回撤面积图 / Add drawdown area chart
        fig.add_trace(
            go.Scatter(
                x=drawdown.index,
                y=drawdown.values,
                fill="tozeroy",
                mode="lines",
                name="回撤 / Drawdown",
                line=dict(color="red", width=1),
                fillcolor="rgba(255, 0, 0, 0.3)"
            )
        )
        
        # 更新布局 / Update layout
        fig.update_layout(
            title=title,
            xaxis_title="日期 / Date",
            yaxis_title="回撤 / Drawdown",
            height=300,
            hovermode="x unified"
        )
        
        # 格式化Y轴为百分比 / Format Y-axis as percentage
        fig.update_yaxes(tickformat=".1%")
        
        return fig
    
    @staticmethod
    def calculate_drawdown_series(equity_curve: pd.Series) -> pd.Series:
        """
        计算回撤序列
        Calculate drawdown series
        
        Args:
            equity_curve: 资金曲线 / Equity curve
            
        Returns:
            pd.Series: 回撤序列 / Drawdown series
        """
        cummax = equity_curve.cummax()
        drawdown = (equity_curve - cummax) / cummax
        return drawdown
