"""
配置管理单元测试 / Configuration Management Unit Tests

测试配置加载、默认值和类型安全
Tests configuration loading, defaults, and type safety
"""
import pytest
import os
from unittest.mock import patch
from hypothesis import given, settings as hypothesis_settings
from hypothesis import strategies as st

from src.core.config import (
    DatabaseSettings,
    RedisSettings,
    MLflowSettings,
    Settings,
    get_settings,
)


class TestDatabaseSettings:
    """数据库配置测试类 / Database settings test class"""
    
    def test_default_values(self):
        """
        测试默认值 / Test default values
        
        Property 7: Configuration Default Fallback
        """
        with patch.dict(os.environ, {}, clear=True):
            settings = DatabaseSettings()
            
            assert settings.host == "localhost"
            assert settings.port == 5500
            assert settings.user == "quant"
            assert settings.password == "quant123"
            assert settings.database == "quant_platform"
    
    def test_url_property(self):
        """
        测试URL属性 / Test URL property
        """
        settings = DatabaseSettings()
        expected = f"postgresql://{settings.user}:{settings.password}@{settings.host}:{settings.port}/{settings.database}"
        assert settings.url == expected
    
    def test_async_url_property(self):
        """
        测试异步URL属性 / Test async URL property
        """
        settings = DatabaseSettings()
        expected = f"postgresql+asyncpg://{settings.user}:{settings.password}@{settings.host}:{settings.port}/{settings.database}"
        assert settings.async_url == expected
    
    def test_env_override(self):
        """
        测试环境变量覆盖 / Test environment variable override
        """
        env_vars = {
            "DB_HOST": "db.example.com",
            "DB_PORT": "5432",
            "DB_USER": "admin",
            "DB_PASSWORD": "secret",
            "DB_NAME": "production",
        }
        with patch.dict(os.environ, env_vars, clear=True):
            settings = DatabaseSettings()
            
            assert settings.host == "db.example.com"
            assert settings.port == 5432
            assert settings.user == "admin"
            assert settings.password == "secret"
            assert settings.database == "production"


class TestRedisSettings:
    """Redis配置测试类 / Redis settings test class"""
    
    def test_default_values(self):
        """
        测试默认值 / Test default values
        """
        with patch.dict(os.environ, {}, clear=True):
            settings = RedisSettings()
            
            assert settings.host == "localhost"
            assert settings.port == 5600
            assert settings.password is None
            assert settings.db == 0
    
    def test_url_without_password(self):
        """
        测试无密码URL / Test URL without password
        """
        with patch.dict(os.environ, {}, clear=True):
            settings = RedisSettings()
            expected = f"redis://{settings.host}:{settings.port}/{settings.db}"
            assert settings.url == expected
    
    def test_url_with_password(self):
        """
        测试有密码URL / Test URL with password
        """
        env_vars = {"REDIS_PASSWORD": "secret123"}
        with patch.dict(os.environ, env_vars, clear=True):
            settings = RedisSettings()
            expected = f"redis://:secret123@{settings.host}:{settings.port}/{settings.db}"
            assert settings.url == expected


class TestMLflowSettings:
    """MLflow配置测试类 / MLflow settings test class"""
    
    def test_default_values(self):
        """
        测试默认值 / Test default values
        """
        with patch.dict(os.environ, {}, clear=True):
            settings = MLflowSettings()
            
            assert settings.tracking_uri == "http://localhost:5000"
    
    def test_env_override(self):
        """
        测试环境变量覆盖 / Test environment variable override
        """
        env_vars = {"MLFLOW_TRACKING_URI": "http://mlflow.example.com:5000"}
        with patch.dict(os.environ, env_vars, clear=True):
            settings = MLflowSettings()
            
            assert settings.tracking_uri == "http://mlflow.example.com:5000"


class TestSettings:
    """主配置测试类 / Main settings test class"""
    
    def test_default_values(self):
        """
        测试默认值 / Test default values
        """
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            
            assert settings.app_name == "quant-platform"
            assert settings.debug is False
            assert settings.log_level == "INFO"
    
    def test_nested_settings(self):
        """
        测试嵌套配置 / Test nested settings
        """
        settings = Settings()
        
        assert isinstance(settings.database, DatabaseSettings)
        assert isinstance(settings.redis, RedisSettings)
        assert isinstance(settings.mlflow, MLflowSettings)
    
    def test_debug_mode(self):
        """
        测试调试模式 / Test debug mode
        """
        env_vars = {"DEBUG": "true"}
        with patch.dict(os.environ, env_vars, clear=True):
            settings = Settings()
            
            assert settings.debug is True


class TestTypeSafety:
    """
    类型安全测试 / Type Safety Tests
    
    Property 8: Configuration Type Safety
    """
    
    @given(port=st.integers(min_value=1, max_value=65535))
    @hypothesis_settings(max_examples=50)
    @pytest.mark.property
    def test_port_is_integer(self, port: int):
        """
        测试端口是整数 / Test port is integer
        """
        env_vars = {"DB_PORT": str(port)}
        with patch.dict(os.environ, env_vars, clear=True):
            settings = DatabaseSettings()
            
            assert isinstance(settings.port, int)
            assert settings.port == port
    
    def test_debug_is_boolean(self):
        """
        测试debug是布尔值 / Test debug is boolean
        """
        for value, expected in [("true", True), ("false", False), ("1", True), ("0", False)]:
            env_vars = {"DEBUG": value}
            with patch.dict(os.environ, env_vars, clear=True):
                settings = Settings()
                
                assert isinstance(settings.debug, bool)


class TestConfigurationValidation:
    """
    配置验证测试 / Configuration Validation Tests
    
    Property 9: Configuration Validation
    """
    
    def test_invalid_port_raises_error(self):
        """
        测试无效端口抛出错误 / Test invalid port raises error
        """
        env_vars = {"DB_PORT": "not_a_number"}
        with patch.dict(os.environ, env_vars, clear=True):
            with pytest.raises(Exception):  # Pydantic ValidationError
                DatabaseSettings()


class TestGetSettings:
    """get_settings函数测试 / get_settings function tests"""
    
    def test_returns_settings_instance(self):
        """
        测试返回Settings实例 / Test returns Settings instance
        """
        # 清除缓存 / Clear cache
        get_settings.cache_clear()
        
        settings = get_settings()
        
        assert isinstance(settings, Settings)
    
    def test_singleton_behavior(self):
        """
        测试单例行为 / Test singleton behavior
        """
        # 清除缓存 / Clear cache
        get_settings.cache_clear()
        
        settings1 = get_settings()
        settings2 = get_settings()
        
        assert settings1 is settings2
