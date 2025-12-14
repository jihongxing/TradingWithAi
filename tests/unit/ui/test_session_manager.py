# -*- coding: utf-8 -*-
"""
会话状态管理器测试
Session state manager tests

**Feature: Phase 1.5research-workbench, Property 15: Session State Preservation**
测试会话状态的保持和更新
Tests session state preservation and updates
"""
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from hypothesis import given, settings, strategies as st

from src.ui.streamlit.models import StrategyConfig
from src.ui.streamlit.state.session_manager import AppState, SessionStateManager


@pytest.fixture
def mock_session_state():
    """模拟Streamlit session_state / Mock Streamlit session_state"""
    with patch("src.ui.streamlit.state.session_manager.st") as mock_st:
        mock_st.session_state = {}
        yield mock_st


class TestAppState:
    """应用状态测试 / App state tests"""
    
    def test_default_values(self):
        """测试默认值 / Test default values"""
        state = AppState()
        
        assert state.user_id is None
        assert state.access_token is None
        assert state.current_strategy_id is None
        assert state.current_strategy_code == ""
        assert state.selected_symbol == ""
        assert state.ui_state == {}
    
    def test_with_values(self):
        """测试带值初始化 / Test initialization with values"""
        state = AppState(
            user_id="test_user",
            access_token="test_token",
            selected_symbol="600000.SH"
        )
        
        assert state.user_id == "test_user"
        assert state.access_token == "test_token"
        assert state.selected_symbol == "600000.SH"


class TestSessionStateManager:
    """会话状态管理器测试 / Session state manager tests"""
    
    def test_get_state_creates_new(self, mock_session_state):
        """测试获取状态时创建新状态 / Test get_state creates new state"""
        state = SessionStateManager.get_state()
        
        assert isinstance(state, AppState)
        assert "_app_state" in mock_session_state.session_state
    
    def test_get_state_returns_existing(self, mock_session_state):
        """测试获取已存在的状态 / Test get_state returns existing state"""
        existing_state = AppState(user_id="existing_user")
        mock_session_state.session_state["_app_state"] = existing_state
        
        state = SessionStateManager.get_state()
        
        assert state.user_id == "existing_user"
    
    def test_update_state(self, mock_session_state):
        """测试更新状态 / Test update state"""
        SessionStateManager.get_state()  # 初始化 / Initialize
        
        SessionStateManager.update_state(
            user_id="new_user",
            selected_symbol="000001.SZ"
        )
        
        state = SessionStateManager.get_state()
        assert state.user_id == "new_user"
        assert state.selected_symbol == "000001.SZ"
    
    def test_clear_state(self, mock_session_state):
        """测试清除状态 / Test clear state"""
        SessionStateManager.update_state(user_id="test_user")
        SessionStateManager.clear_state()
        
        state = SessionStateManager.get_state()
        assert state.user_id is None
    
    def test_get_set_token(self, mock_session_state):
        """测试获取和设置令牌 / Test get and set token"""
        assert SessionStateManager.get_token() is None
        
        SessionStateManager.set_token("test_token_123")
        
        assert SessionStateManager.get_token() == "test_token_123"
    
    def test_is_authenticated(self, mock_session_state):
        """测试认证状态检查 / Test authentication status check"""
        assert SessionStateManager.is_authenticated() == False
        
        SessionStateManager.set_token("valid_token")
        
        assert SessionStateManager.is_authenticated() == True
    
    def test_ui_state_operations(self, mock_session_state):
        """测试UI状态操作 / Test UI state operations"""
        # 获取默认值 / Get default value
        assert SessionStateManager.get_ui_state("key1", "default") == "default"
        
        # 设置值 / Set value
        SessionStateManager.set_ui_state("key1", "value1")
        
        # 获取设置的值 / Get set value
        assert SessionStateManager.get_ui_state("key1") == "value1"
    
    @given(
        user_id=st.text(min_size=1, max_size=50),
        symbol=st.text(min_size=1, max_size=20),
    )
    @settings(max_examples=30)
    def test_state_preservation_property(self, mock_session_state, user_id: str, symbol: str):
        """
        **Property 15: Session State Preservation**
        测试状态值在更新后保持不变
        Test that state values remain unchanged after updates
        """
        # 设置状态 / Set state
        SessionStateManager.update_state(
            user_id=user_id,
            selected_symbol=symbol
        )
        
        # 模拟页面导航(重新获取状态) / Simulate page navigation (re-get state)
        state = SessionStateManager.get_state()
        
        # 验证状态保持 / Verify state preservation
        assert state.user_id == user_id
        assert state.selected_symbol == symbol
