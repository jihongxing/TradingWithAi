# -*- coding: utf-8 -*-
"""
会话状态管理器
Session state manager

管理Streamlit应用的会话状态
Manages Streamlit application session state
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional, Tuple

import streamlit as st

from src.ui.streamlit.models import BacktestResult, StrategyConfig


@dataclass
class AppState:
    """
    应用状态数据类
    Application state dataclass
    """
    # 用户认证 / User authentication
    user_id: Optional[str] = None
    access_token: Optional[str] = None
    
    # 策略相关 / Strategy related
    current_strategy_id: Optional[str] = None
    current_strategy_code: str = ""
    strategy_config: Optional[StrategyConfig] = None
    
    # 数据选择 / Data selection
    selected_symbol: str = ""
    date_range: Optional[Tuple[datetime, datetime]] = None
    selected_data_version: Optional[str] = None
    
    # 模型选择 / Model selection
    selected_model_version: Optional[str] = None
    selected_experiment_ids: list = field(default_factory=list)
    
    # 回测结果 / Backtest results
    backtest_results: Optional[BacktestResult] = None
    current_backtest_id: Optional[str] = None
    
    # UI状态 / UI state
    ui_state: Dict[str, Any] = field(default_factory=dict)


class SessionStateManager:
    """
    会话状态管理器
    Session state manager
    
    封装Streamlit session_state的访问和更新
    Wraps access and updates to Streamlit session_state
    """
    
    _STATE_KEY = "_app_state"
    
    @classmethod
    def get_state(cls) -> AppState:
        """
        获取当前应用状态
        Get current application state
        
        Returns:
            AppState: 当前应用状态 / Current application state
        """
        if cls._STATE_KEY not in st.session_state:
            st.session_state[cls._STATE_KEY] = AppState()
        return st.session_state[cls._STATE_KEY]
    
    @classmethod
    def update_state(cls, **kwargs) -> None:
        """
        更新应用状态
        Update application state
        
        Args:
            **kwargs: 要更新的状态字段 / State fields to update
        """
        state = cls.get_state()
        for key, value in kwargs.items():
            if hasattr(state, key):
                setattr(state, key, value)
        cls.persist_to_session()
    
    @classmethod
    def clear_state(cls) -> None:
        """
        清除应用状态
        Clear application state
        """
        st.session_state[cls._STATE_KEY] = AppState()
    
    @classmethod
    def persist_to_session(cls) -> None:
        """
        持久化状态到Streamlit session
        Persist state to Streamlit session
        
        确保状态变更被保存到session_state
        Ensures state changes are saved to session_state
        """
        # Streamlit session_state会自动持久化dataclass
        # Streamlit session_state automatically persists dataclass
        pass
    
    @classmethod
    def get_token(cls) -> Optional[str]:
        """
        获取访问令牌
        Get access token
        
        Returns:
            Optional[str]: JWT访问令牌 / JWT access token
        """
        return cls.get_state().access_token
    
    @classmethod
    def set_token(cls, token: str) -> None:
        """
        设置访问令牌
        Set access token
        
        Args:
            token: JWT访问令牌 / JWT access token
        """
        cls.update_state(access_token=token)
    
    @classmethod
    def is_authenticated(cls) -> bool:
        """
        检查是否已认证
        Check if authenticated
        
        Returns:
            bool: 是否已认证 / Whether authenticated
        """
        return cls.get_state().access_token is not None
    
    @classmethod
    def get_ui_state(cls, key: str, default: Any = None) -> Any:
        """
        获取UI状态值
        Get UI state value
        
        Args:
            key: 状态键 / State key
            default: 默认值 / Default value
            
        Returns:
            Any: 状态值 / State value
        """
        return cls.get_state().ui_state.get(key, default)
    
    @classmethod
    def set_ui_state(cls, key: str, value: Any) -> None:
        """
        设置UI状态值
        Set UI state value
        
        Args:
            key: 状态键 / State key
            value: 状态值 / State value
        """
        state = cls.get_state()
        state.ui_state[key] = value
        cls.persist_to_session()
