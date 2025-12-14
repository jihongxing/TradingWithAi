"""
配置管理 / Configuration Management

提供类型安全的配置管理，支持环境变量和.env文件
Provides type-safe configuration management with environment variable and .env file support
"""
from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
from functools import lru_cache


class DatabaseSettings(BaseSettings):
    """
    数据库配置 / Database Configuration
    
    用途: 管理PostgreSQL数据库连接配置
    Purpose: Manage PostgreSQL database connection configuration
    
    Environment Variables:
        DB_HOST: 数据库主机 / Database host
        DB_PORT: 数据库端口 / Database port
        DB_USER: 数据库用户 / Database user
        DB_PASSWORD: 数据库密码 / Database password
        DB_NAME: 数据库名称 / Database name
    """
    host: str = Field(default="localhost", alias="DB_HOST")
    port: int = Field(default=5500, alias="DB_PORT")
    user: str = Field(default="quant", alias="DB_USER")
    password: str = Field(default="quant123", alias="DB_PASSWORD")
    database: str = Field(default="quant_platform", alias="DB_NAME")
    
    @property
    def url(self) -> str:
        """
        获取数据库连接URL / Get database connection URL
        
        Returns:
            str: PostgreSQL连接字符串 / PostgreSQL connection string
        """
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    @property
    def async_url(self) -> str:
        """
        获取异步数据库连接URL / Get async database connection URL
        
        Returns:
            str: PostgreSQL异步连接字符串 / PostgreSQL async connection string
        """
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    model_config = {
        "env_file": ".env",
        "extra": "ignore",
        "populate_by_name": True,
    }


class RedisSettings(BaseSettings):
    """
    Redis配置 / Redis Configuration
    
    用途: 管理Redis缓存连接配置
    Purpose: Manage Redis cache connection configuration
    
    Environment Variables:
        REDIS_HOST: Redis主机 / Redis host
        REDIS_PORT: Redis端口 / Redis port
        REDIS_PASSWORD: Redis密码 / Redis password
        REDIS_DB: Redis数据库编号 / Redis database number
    """
    host: str = Field(default="localhost", alias="REDIS_HOST")
    port: int = Field(default=5600, alias="REDIS_PORT")
    password: Optional[str] = Field(default=None, alias="REDIS_PASSWORD")
    db: int = Field(default=0, alias="REDIS_DB")
    
    @property
    def url(self) -> str:
        """
        获取Redis连接URL / Get Redis connection URL
        
        Returns:
            str: Redis连接字符串 / Redis connection string
        """
        if self.password:
            return f"redis://:{self.password}@{self.host}:{self.port}/{self.db}"
        return f"redis://{self.host}:{self.port}/{self.db}"
    
    model_config = {
        "env_file": ".env",
        "extra": "ignore",
        "populate_by_name": True,
    }


class MLflowSettings(BaseSettings):
    """
    MLflow配置 / MLflow Configuration
    
    用途: 管理MLflow模型追踪服务配置
    Purpose: Manage MLflow model tracking service configuration
    
    Environment Variables:
        MLFLOW_TRACKING_URI: MLflow追踪服务URI / MLflow tracking service URI
    """
    tracking_uri: str = Field(
        default="http://localhost:5000", 
        alias="MLFLOW_TRACKING_URI"
    )
    
    model_config = {
        "env_file": ".env",
        "extra": "ignore",
        "populate_by_name": True,
    }


class Settings(BaseSettings):
    """
    应用主配置 / Main Application Settings
    
    用途: 聚合所有配置项，提供统一访问入口
    Purpose: Aggregate all settings, provide unified access point
    
    Environment Variables:
        APP_NAME: 应用名称 / Application name
        DEBUG: 调试模式 / Debug mode
        LOG_LEVEL: 日志级别 / Log level
        
    Example:
        >>> settings = get_settings()
        >>> print(settings.database.url)
        >>> print(settings.redis.url)
    """
    app_name: str = Field(default="quant-platform", alias="APP_NAME")
    debug: bool = Field(default=False, alias="DEBUG")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    
    # 子配置 / Sub-configurations
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    mlflow: MLflowSettings = Field(default_factory=MLflowSettings)
    
    model_config = {
        "env_file": ".env",
        "extra": "ignore",
        "populate_by_name": True,
    }


@lru_cache()
def get_settings() -> Settings:
    """
    获取配置单例 / Get settings singleton
    
    使用 lru_cache 确保只创建一次
    Use lru_cache to ensure single creation
    
    Returns:
        Settings: 应用配置实例 / Application settings instance
    """
    return Settings()
