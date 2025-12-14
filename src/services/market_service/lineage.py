"""
数据血缘服务 / Data Lineage Service

提供数据血缘追踪、查询和审计导出功能
Provides data lineage tracking, querying, and audit export

Requirements: 10.1, 10.2, 10.3, 10.4
"""

import csv
import io
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID

from src.adapters.markets.interfaces import DataLineageInterface
from src.adapters.markets.models import MarketType, DataLineageRecord
from src.services.market_service.repository import DataLineageRepository

logger = logging.getLogger(__name__)


class DataLineageService(DataLineageInterface):
    """
    数据血缘服务实现 / Data Lineage Service Implementation
    
    追踪数据来源和转换历史
    Tracks data source and transformation history
    
    Requirements: 10.1, 10.2, 10.3, 10.4
    """
    
    def __init__(self, repository: Optional[DataLineageRepository] = None):
        """
        初始化血缘服务 / Initialize lineage service
        
        Args:
            repository: 血缘数据仓储 / Lineage repository
        """
        self._repository = repository
    
    async def record_lineage(
        self,
        record: DataLineageRecord,
    ) -> bool:
        """
        记录数据血缘 / Record data lineage
        
        Args:
            record: 血缘记录 / Lineage record
            
        Returns:
            bool: 是否成功 / Whether successful
            
        Requirements: 10.1
        """
        try:
            if self._repository:
                await self._repository.create(
                    symbol=record.symbol,
                    market_type=record.market_type,
                    source=record.source,
                    operation=record.operation,
                    source_version=record.source_version,
                    operation_params=record.operation_params,
                    data_start=record.data_start,
                    data_end=record.data_end,
                    parent_id=record.parent_id,
                    transformations=record.transformations,
                )
            
            logger.debug(
                f"Recorded lineage for {record.symbol}: "
                f"{record.operation} from {record.source}"
            )
            return True
            
        except Exception as e:
            logger.error(f"Failed to record lineage: {e}")
            return False
    
    async def get_lineage(
        self,
        symbol: str,
        market_type: MarketType,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[DataLineageRecord]:
        """
        获取数据血缘 / Get data lineage
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            List[DataLineageRecord]: 血缘记录列表 / List of lineage records
            
        Requirements: 10.2
        """
        if not self._repository:
            return []
        
        records = await self._repository.get_lineage(
            symbol, market_type, start_date, end_date
        )
        
        return [
            DataLineageRecord(
                id=r["id"],
                symbol=r["symbol"],
                market_type=MarketType(r["market_type"]),
                source=r["source"],
                source_version=r.get("source_version"),
                operation=r["operation"],
                operation_params=r.get("operation_params", {}),
                fetch_time=r["fetch_time"],
                data_start=r.get("data_start"),
                data_end=r.get("data_end"),
                parent_id=r.get("parent_id"),
                transformations=r.get("transformations", []),
                consumed_by=r.get("consumed_by", []),
            )
            for r in records
        ]
    
    async def get_lineage_chain(
        self,
        record_id: str,
    ) -> List[DataLineageRecord]:
        """
        获取血缘链 / Get lineage chain
        
        递归获取完整的数据来源链
        Recursively gets complete data provenance chain
        
        Args:
            record_id: 记录ID / Record ID
            
        Returns:
            List[DataLineageRecord]: 血缘链 / Lineage chain
            
        Requirements: 10.2
        """
        if not self._repository:
            return []
        
        try:
            record_uuid = UUID(record_id)
        except ValueError:
            logger.error(f"Invalid record ID: {record_id}")
            return []
        
        records = await self._repository.get_lineage_chain(record_uuid)
        
        return [
            DataLineageRecord(
                id=r["id"],
                symbol=r["symbol"],
                market_type=MarketType(r["market_type"]),
                source=r["source"],
                source_version=r.get("source_version"),
                operation=r["operation"],
                operation_params=r.get("operation_params", {}),
                fetch_time=r["fetch_time"],
                data_start=r.get("data_start"),
                data_end=r.get("data_end"),
                parent_id=r.get("parent_id"),
                transformations=r.get("transformations", []),
                consumed_by=r.get("consumed_by", []),
            )
            for r in records
        ]
    
    async def export_audit(
        self,
        symbol: str,
        market_type: MarketType,
        format: str = "json",
    ) -> str:
        """
        导出审计数据 / Export audit data
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            format: 导出格式 (json/csv) / Export format
            
        Returns:
            str: 导出数据 / Exported data
            
        Requirements: 10.3
        """
        if not self._repository:
            return "" if format == "csv" else "[]"
        
        if format == "json":
            return await self._repository.export_to_json(symbol, market_type)
        elif format == "csv":
            return await self._repository.export_to_csv(symbol, market_type)
        else:
            logger.warning(f"Unknown format: {format}, using json")
            return await self._repository.export_to_json(symbol, market_type)
    
    async def record_fetch(
        self,
        symbol: str,
        market_type: MarketType,
        source: str,
        data_start: datetime,
        data_end: datetime,
        record_count: int,
        checksum: Optional[str] = None,
    ) -> Optional[UUID]:
        """
        记录数据获取操作 / Record data fetch operation
        
        便捷方法，用于记录数据获取
        Convenience method for recording data fetch
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            source: 数据源 / Data source
            data_start: 数据开始时间 / Data start time
            data_end: 数据结束时间 / Data end time
            record_count: 记录数量 / Record count
            checksum: 数据校验和 / Data checksum
            
        Returns:
            Optional[UUID]: 记录ID / Record ID
            
        Requirements: 10.1
        """
        record = DataLineageRecord(
            symbol=symbol,
            market_type=market_type,
            source=source,
            operation="fetch",
            operation_params={
                "record_count": record_count,
                "checksum": checksum,
            },
            data_start=data_start,
            data_end=data_end,
        )
        
        success = await self.record_lineage(record)
        return record.id if success else None
    
    async def record_transformation(
        self,
        symbol: str,
        market_type: MarketType,
        parent_id: UUID,
        transformation: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Optional[UUID]:
        """
        记录数据转换操作 / Record data transformation operation
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            parent_id: 父记录ID / Parent record ID
            transformation: 转换类型 / Transformation type
            params: 转换参数 / Transformation parameters
            
        Returns:
            Optional[UUID]: 记录ID / Record ID
            
        Requirements: 10.4
        """
        record = DataLineageRecord(
            symbol=symbol,
            market_type=market_type,
            source="internal",
            operation="transform",
            operation_params=params or {},
            parent_id=parent_id,
            transformations=[transformation],
        )
        
        success = await self.record_lineage(record)
        return record.id if success else None
    
    async def add_consumer(
        self,
        record_id: UUID,
        consumer: str,
    ) -> bool:
        """
        添加数据消费者 / Add data consumer
        
        Args:
            record_id: 记录ID / Record ID
            consumer: 消费者标识 / Consumer identifier
            
        Returns:
            bool: 是否成功 / Whether successful
            
        Requirements: 10.1
        """
        if not self._repository:
            return False
        
        return await self._repository.add_consumer(record_id, consumer)
