"""
数据服务数据库模型 / Data Service Database Models

定义数据源、数据任务、数据版本、特征的数据库表结构
Defines database table structures for data sources, tasks, versions, features
"""
from datetime import datetime
from typing import Optional
from uuid import uuid4

from sqlalchemy import (
    Column, String, Boolean, Integer, Float, DateTime, Text, JSON,
    ForeignKey, Index, CheckConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from src.core.database import Base


class DataSourceModel(Base):
    """
    数据源表 / Data Sources Table
    
    存储数据源配置信息
    Stores data source configuration
    """
    __tablename__ = "data_sources"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(100), nullable=False, unique=True)
    type = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False, default="active")
    config = Column(JSON, nullable=False, default=dict)
    description = Column(Text, nullable=True)
    last_sync = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships / 关联关系
    tasks = relationship("DataTaskModel", back_populates="source")
    
    # Indexes / 索引
    __table_args__ = (
        Index("idx_data_sources_name", "name", postgresql_where=Column("deleted_at").is_(None)),
        Index("idx_data_sources_type", "type"),
        Index("idx_data_sources_status", "status"),
        CheckConstraint("status IN ('active', 'inactive', 'error')", name="chk_data_sources_status"),
    )


class DataTaskModel(Base):
    """
    数据任务表 / Data Tasks Table
    
    存储数据同步任务配置
    Stores data synchronization task configuration
    """
    __tablename__ = "data_tasks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(100), nullable=False)
    source_id = Column(UUID(as_uuid=True), ForeignKey("data_sources.id"), nullable=False)
    cron_expression = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False, default="active")
    symbols = Column(JSON, nullable=False, default=list)
    config = Column(JSON, nullable=False, default=dict)
    last_run = Column(DateTime(timezone=True), nullable=True)
    next_run = Column(DateTime(timezone=True), nullable=True)
    last_run_status = Column(String(20), nullable=True)
    last_run_message = Column(Text, nullable=True)
    run_count = Column(Integer, nullable=False, default=0)
    error_count = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships / 关联关系
    source = relationship("DataSourceModel", back_populates="tasks")
    
    # Indexes / 索引
    __table_args__ = (
        Index("idx_data_tasks_source", "source_id"),
        Index("idx_data_tasks_status", "status"),
        Index("idx_data_tasks_next_run", "next_run"),
        CheckConstraint("status IN ('active', 'inactive', 'running', 'error')", name="chk_data_tasks_status"),
    )


class DataVersionModel(Base):
    """
    数据版本表 / Data Versions Table
    
    存储数据版本信息，用于数据版本控制
    Stores data version information for version control
    """
    __tablename__ = "data_versions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    version = Column(String(50), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    data_hash = Column(String(64), nullable=True)
    row_count = Column(Integer, nullable=True)
    file_size_bytes = Column(Integer, nullable=True)
    symbols_count = Column(Integer, nullable=True)
    start_date = Column(DateTime(timezone=True), nullable=True)
    end_date = Column(DateTime(timezone=True), nullable=True)
    source = Column(String(50), nullable=True)
    file_path = Column(String(500), nullable=True)
    # 注意: 'metadata' 是 SQLAlchemy 保留字，使用 'meta_info' 代替
    # Note: 'metadata' is reserved in SQLAlchemy, using 'meta_info' instead
    meta_info = Column(JSON, nullable=False, default=dict)
    created_by = Column(UUID(as_uuid=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    
    # Indexes / 索引
    __table_args__ = (
        Index("idx_data_versions_version", "version"),
        Index("idx_data_versions_created_at", "created_at"),
    )


class FeatureModel(Base):
    """
    特征表 / Features Table
    
    存储特征定义信息
    Stores feature definition information
    """
    __tablename__ = "features"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String(100), nullable=False, unique=True)
    display_name = Column(String(200), nullable=True)
    description = Column(Text, nullable=True)
    category = Column(String(50), nullable=False, default="custom")
    formula = Column(Text, nullable=True)
    data_type = Column(String(20), nullable=False, default="float")
    is_builtin = Column(Boolean, nullable=False, default=False)
    is_enabled = Column(Boolean, nullable=False, default=True)
    config = Column(JSON, nullable=False, default=dict)
    created_by = Column(UUID(as_uuid=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    
    # Indexes / 索引
    __table_args__ = (
        Index("idx_features_name", "name", postgresql_where=Column("deleted_at").is_(None)),
        Index("idx_features_category", "category"),
        Index("idx_features_is_enabled", "is_enabled"),
    )
