"""
Alembic 环境配置 / Alembic Environment Configuration

配置数据库迁移运行环境
Configure database migration runtime environment
"""
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import os
import sys

# 添加项目根目录到路径 / Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.core.config import get_settings

# Alembic Config 对象 / Alembic Config object
config = context.config

# 设置日志 / Setup logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 获取数据库URL / Get database URL
settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.database.url)

# 目标元数据 (用于autogenerate) / Target metadata (for autogenerate)
target_metadata = None


def run_migrations_offline() -> None:
    """
    离线模式运行迁移 / Run migrations in offline mode
    
    在此模式下，只生成SQL脚本而不实际执行
    In this mode, only SQL scripts are generated without actual execution
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    在线模式运行迁移 / Run migrations in online mode
    
    连接数据库并执行迁移
    Connect to database and execute migrations
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, 
            target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
