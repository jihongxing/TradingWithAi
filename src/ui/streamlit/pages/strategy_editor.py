# -*- coding: utf-8 -*-
"""
策略编辑器页面
Strategy editor page

提供策略代码编辑和配置功能
Provides strategy code editing and configuration functionality
"""
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple

import streamlit as st

from src.ui.streamlit.models import Strategy, StrategyConfig, ValidationResult
from src.ui.streamlit.state.session_manager import SessionStateManager
from src.ui.streamlit.utils.error_handler import ErrorHandler
from src.ui.streamlit.utils.validator import CodeValidator


# 策略模板 / Strategy templates
STRATEGY_TEMPLATES: Dict[str, str] = {
    "空白模板 / Blank Template": '''# -*- coding: utf-8 -*-
"""
策略名称 / Strategy Name
策略描述 / Strategy Description
"""
import pandas as pd
import numpy as np


def execute_strategy(data: pd.DataFrame, params: dict) -> pd.DataFrame:
    """
    执行策略逻辑
    Execute strategy logic
    
    Args:
        data: OHLCV数据 / OHLCV data
        params: 策略参数 / Strategy parameters
        
    Returns:
        pd.DataFrame: 包含信号的数据 / Data with signals
    """
    # 在此编写策略逻辑 / Write strategy logic here
    data["signal"] = 0
    
    return data
''',
    "均线交叉 / MA Crossover": '''# -*- coding: utf-8 -*-
"""
均线交叉策略 / Moving Average Crossover Strategy
当短期均线上穿长期均线时买入，下穿时卖出
Buy when short MA crosses above long MA, sell when crosses below
"""
import pandas as pd
import numpy as np


def execute_strategy(data: pd.DataFrame, params: dict) -> pd.DataFrame:
    """
    执行均线交叉策略
    Execute MA crossover strategy
    
    Args:
        data: OHLCV数据 / OHLCV data
        params: 策略参数 / Strategy parameters
            - short_window: 短期均线周期 / Short MA period
            - long_window: 长期均线周期 / Long MA period
        
    Returns:
        pd.DataFrame: 包含信号的数据 / Data with signals
    """
    short_window = params.get("short_window", 5)
    long_window = params.get("long_window", 20)
    
    # 计算均线 / Calculate moving averages
    data["ma_short"] = data["close"].rolling(window=short_window).mean()
    data["ma_long"] = data["close"].rolling(window=long_window).mean()
    
    # 生成信号 / Generate signals
    # 1: 买入, -1: 卖出, 0: 持有
    # 1: buy, -1: sell, 0: hold
    data["signal"] = 0
    data.loc[data["ma_short"] > data["ma_long"], "signal"] = 1
    data.loc[data["ma_short"] < data["ma_long"], "signal"] = -1
    
    return data
''',
    "信号驱动 / Signal-Based": '''# -*- coding: utf-8 -*-
"""
信号驱动策略 / Signal-Based Strategy
基于模型预测信号进行交易
Trade based on model prediction signals
"""
import pandas as pd
import numpy as np


def execute_strategy(data: pd.DataFrame, params: dict) -> pd.DataFrame:
    """
    执行信号驱动策略
    Execute signal-based strategy
    
    Args:
        data: 包含预测信号的数据 / Data with prediction signals
        params: 策略参数 / Strategy parameters
            - signal_column: 信号列名 / Signal column name
            - threshold: 信号阈值 / Signal threshold
        
    Returns:
        pd.DataFrame: 包含交易信号的数据 / Data with trade signals
    """
    signal_column = params.get("signal_column", "prediction")
    threshold = params.get("threshold", 0.5)
    
    # 基于预测信号生成交易信号 / Generate trade signals from predictions
    data["signal"] = 0
    
    if signal_column in data.columns:
        data.loc[data[signal_column] > threshold, "signal"] = 1
        data.loc[data[signal_column] < -threshold, "signal"] = -1
    
    return data
''',
}


class StrategyEditorPage:
    """
    策略编辑器页面组件
    Strategy editor page component
    """
    
    def __init__(self):
        """
        初始化策略编辑器页面
        Initialize strategy editor page
        """
        self._init_session_state()
    
    def _init_session_state(self) -> None:
        """
        初始化会话状态
        Initialize session state
        """
        if "strategy_code" not in st.session_state:
            st.session_state["strategy_code"] = ""
        if "saved_strategies" not in st.session_state:
            st.session_state["saved_strategies"] = {}
    
    def render(self) -> None:
        """
        渲染策略编辑器页面
        Render strategy editor page
        """
        st.title("📝 策略编辑器 / Strategy Editor")
        
        # 侧边栏：策略管理 / Sidebar: Strategy management
        with st.sidebar:
            st.header("策略管理 / Strategy Management")
            self.render_template_selector()
            self._render_strategy_list()
        
        # 主内容区 / Main content area
        col1, col2 = st.columns([2, 1])
        
        with col1:
            code = self.render_code_editor()
            self._render_validation_result(code)
        
        with col2:
            config = self.render_parameter_form()
            self._render_action_buttons(code, config)
    
    def render_code_editor(self, initial_code: str = "") -> str:
        """
        渲染代码编辑器
        Render code editor
        
        Args:
            initial_code: 初始代码 / Initial code
            
        Returns:
            str: 编辑后的代码 / Edited code
        """
        st.subheader("📄 策略代码 / Strategy Code")
        
        # 获取当前代码 / Get current code
        current_code = st.session_state.get("strategy_code", initial_code)
        
        # 代码编辑器 / Code editor
        code = st.text_area(
            "Python代码 / Python Code",
            value=current_code,
            height=500,
            help="编写策略代码，必须包含execute_strategy函数 / Write strategy code, must include execute_strategy function",
            label_visibility="collapsed"
        )
        
        # 更新会话状态 / Update session state
        st.session_state["strategy_code"] = code
        
        return code
    
    def render_template_selector(self) -> Optional[str]:
        """
        渲染模板选择器
        Render template selector
        
        Returns:
            Optional[str]: 选中的模板代码 / Selected template code
        """
        st.subheader("📋 策略模板 / Templates")
        
        template_name = st.selectbox(
            "选择模板 / Select Template",
            options=list(STRATEGY_TEMPLATES.keys()),
            help="选择预定义的策略模板 / Select predefined strategy template"
        )
        
        if st.button("加载模板 / Load Template", use_container_width=True):
            template_code = STRATEGY_TEMPLATES.get(template_name, "")
            st.session_state["strategy_code"] = template_code
            st.rerun()
        
        return template_name
    
    def render_parameter_form(self) -> StrategyConfig:
        """
        渲染参数配置表单
        Render parameter configuration form
        
        Returns:
            StrategyConfig: 策略配置 / Strategy configuration
        """
        st.subheader("⚙️ 回测参数 / Backtest Parameters")
        
        # 日期范围 / Date range
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input(
                "开始日期 / Start Date",
                value=datetime.now() - timedelta(days=365)
            )
        with col2:
            end_date = st.date_input(
                "结束日期 / End Date",
                value=datetime.now()
            )
        
        # 资金和成本 / Capital and costs
        initial_capital = st.number_input(
            "初始资金 / Initial Capital",
            min_value=1000.0,
            max_value=100000000.0,
            value=100000.0,
            step=10000.0
        )
        
        commission_rate = st.number_input(
            "手续费率 / Commission Rate",
            min_value=0.0,
            max_value=0.1,
            value=0.001,
            step=0.0001,
            format="%.4f"
        )
        
        slippage = st.number_input(
            "滑点 / Slippage",
            min_value=0.0,
            max_value=0.1,
            value=0.001,
            step=0.0001,
            format="%.4f"
        )
        
        benchmark = st.text_input(
            "基准标的 / Benchmark Symbol",
            value="000300.SH",
            help="用于对比的基准指数 / Benchmark index for comparison"
        )
        
        return StrategyConfig(
            start_date=datetime.combine(start_date, datetime.min.time()),
            end_date=datetime.combine(end_date, datetime.max.time()),
            initial_capital=initial_capital,
            commission_rate=commission_rate,
            slippage=slippage,
            benchmark_symbol=benchmark if benchmark else None
        )
    
    def validate_strategy_code(self, code: str) -> ValidationResult:
        """
        验证策略代码语法
        Validate strategy code syntax
        
        Args:
            code: 策略代码 / Strategy code
            
        Returns:
            ValidationResult: 验证结果 / Validation result
        """
        return CodeValidator.validate_strategy(code)
    
    def save_strategy(self, code: str, config: StrategyConfig) -> str:
        """
        保存策略
        Save strategy
        
        Args:
            code: 策略代码 / Strategy code
            config: 策略配置 / Strategy config
            
        Returns:
            str: 策略ID / Strategy ID
        """
        strategy_id = str(uuid.uuid4())
        now = datetime.now()
        
        strategy = Strategy(
            strategy_id=strategy_id,
            name=f"Strategy_{strategy_id[:8]}",
            code=code,
            config=config,
            created_at=now,
            updated_at=now
        )
        
        # 保存到会话状态 / Save to session state
        st.session_state["saved_strategies"][strategy_id] = strategy
        
        # 更新当前策略 / Update current strategy
        SessionStateManager.update_state(
            current_strategy_id=strategy_id,
            current_strategy_code=code,
            strategy_config=config
        )
        
        return strategy_id
    
    def load_strategy(self, strategy_id: str) -> Tuple[str, StrategyConfig]:
        """
        加载策略
        Load strategy
        
        Args:
            strategy_id: 策略ID / Strategy ID
            
        Returns:
            Tuple[str, StrategyConfig]: 策略代码和配置 / Strategy code and config
        """
        strategies = st.session_state.get("saved_strategies", {})
        strategy = strategies.get(strategy_id)
        
        if strategy:
            return strategy.code, strategy.config
        
        raise ValueError(f"策略不存在 / Strategy not found: {strategy_id}")
    
    def _render_validation_result(self, code: str) -> None:
        """
        渲染验证结果
        Render validation result
        """
        if not code.strip():
            return
        
        result = self.validate_strategy_code(code)
        
        if result.is_valid:
            st.success("✅ 代码验证通过 / Code validation passed")
        else:
            error_msg = ErrorHandler.handle_validation_error(result)
            st.error(f"❌ 代码验证失败 / Code validation failed:\n{error_msg}")
        
        if result.warnings:
            for warning in result.warnings:
                st.warning(f"⚠️ {warning.message}")
    
    def _render_strategy_list(self) -> None:
        """
        渲染策略列表
        Render strategy list
        """
        st.subheader("📁 已保存策略 / Saved Strategies")
        
        strategies = st.session_state.get("saved_strategies", {})
        
        if not strategies:
            st.info("暂无保存的策略 / No saved strategies")
            return
        
        for sid, strategy in strategies.items():
            with st.expander(f"{strategy.name}", expanded=False):
                st.text(f"ID: {sid[:8]}...")
                st.text(f"创建时间: {strategy.created_at.strftime('%Y-%m-%d %H:%M')}")
                if st.button("加载 / Load", key=f"load_{sid}"):
                    st.session_state["strategy_code"] = strategy.code
                    SessionStateManager.update_state(
                        current_strategy_id=sid,
                        strategy_config=strategy.config
                    )
                    st.rerun()
    
    def _render_action_buttons(self, code: str, config: StrategyConfig) -> None:
        """
        渲染操作按钮
        Render action buttons
        """
        st.subheader("🎯 操作 / Actions")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("💾 保存策略 / Save", use_container_width=True):
                if not code.strip():
                    st.error("请输入策略代码 / Please enter strategy code")
                    return
                
                result = self.validate_strategy_code(code)
                if not result.is_valid:
                    st.error("请先修复代码错误 / Please fix code errors first")
                    return
                
                strategy_id = self.save_strategy(code, config)
                st.success(f"策略已保存 / Strategy saved: {strategy_id[:8]}...")
        
        with col2:
            if st.button("🚀 运行回测 / Run Backtest", use_container_width=True, type="primary"):
                state = SessionStateManager.get_state()
                if not state.current_strategy_id:
                    st.warning("请先保存策略 / Please save strategy first")
                else:
                    st.info("请前往回测页面执行 / Please go to backtest page")
