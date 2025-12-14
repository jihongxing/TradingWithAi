"""
数据管道服务 / Data Pipeline Service
"""
import asyncio
import hashlib
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from uuid import uuid4
import pandas as pd
from src.services.data_service.cleaning import DataCleaningService
from src.services.data_service.versioning import DataVersionService
from src.services.data_service.models import PipelineStatus, PipelineStatusEnum
from src.services.data_service.exceptions import DataPipelineError

logger = logging.getLogger(__name__)


class DataPipelineService:
    def __init__(self, data_dir: str = "data/market", default_source: str = "openbb"):
        self.data_dir = data_dir
        self.default_source = default_source
        self.cleaning_service = DataCleaningService()
        self.version_service = DataVersionService(data_dir=data_dir)
        self._pipeline_status: Dict[str, PipelineStatus] = {}
        self._last_fetch: Dict[str, datetime] = {}

    async def run_pipeline(self, symbols: List[str], start_date: datetime, end_date: datetime,
                           source_type: Optional[str] = None, version_tag: Optional[str] = None,
                           incremental: bool = False) -> PipelineStatus:
        pipeline_id = uuid4()
        status = PipelineStatus(pipeline_id=pipeline_id, pipeline_name="data_pipeline",
                                status=PipelineStatusEnum.RUNNING, started_at=datetime.utcnow(),
                                total_steps=4, metrics={"symbols": symbols})
        self._pipeline_status[str(pipeline_id)] = status
        try:
            status.current_step = "fetch_data"
            status.progress = 25.0
            actual_start = start_date
            if incremental:
                cache_key = f"{','.join(sorted(symbols))}_{source_type or self.default_source}"
                if cache_key in self._last_fetch:
                    actual_start = self._last_fetch[cache_key]
            df = await self._fetch_data(symbols=symbols, start_date=actual_start, end_date=end_date, source_type=source_type)
            status.metrics["rows_fetched"] = len(df)
            if df.empty:
                status.status = PipelineStatusEnum.SUCCESS
                status.finished_at = datetime.utcnow()
                status.progress = 100.0
                return status
            status.current_step = "clean_data"
            status.progress = 50.0
            cleaned_df = await self.cleaning_service.clean_data(df)
            quality_report = await self.cleaning_service.validate_quality(cleaned_df)
            status.metrics["quality_score"] = quality_report["quality_score"]
            status.current_step = "version_data"
            status.progress = 75.0
            if not version_tag:
                version_tag = f"v{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
            version = await self.version_service.create_version(df=cleaned_df, version_tag=version_tag,
                                                                 source=source_type or self.default_source)
            status.metrics["version_tag"] = version_tag
            status.current_step = "complete"
            status.progress = 100.0
            status.status = PipelineStatusEnum.SUCCESS
            status.finished_at = datetime.utcnow()
            cache_key = f"{','.join(sorted(symbols))}_{source_type or self.default_source}"
            self._last_fetch[cache_key] = end_date
            return status
        except Exception as e:
            status.status = PipelineStatusEnum.FAILED
            status.error_message = str(e)
            status.finished_at = datetime.utcnow()
            raise DataPipelineError(f"Pipeline failed: {str(e)}", pipeline_id=str(pipeline_id), step=status.current_step)

    async def get_data(self, symbols: Optional[List[str]] = None, start_date: Optional[datetime] = None,
                       end_date: Optional[datetime] = None, version: Optional[str] = None,
                       source_type: Optional[str] = None) -> pd.DataFrame:
        if version:
            df = await self.version_service.checkout_version(version)
            if symbols:
                df = df[df["symbol"].isin(symbols)]
            if start_date and "timestamp" in df.columns:
                df = df[df["timestamp"] >= start_date]
            if end_date and "timestamp" in df.columns:
                df = df[df["timestamp"] <= end_date]
            return df
        if not symbols:
            raise ValueError("symbols is required when version is not specified")
        return await self._fetch_data(symbols=symbols, start_date=start_date or datetime(2020, 1, 1),
                                       end_date=end_date or datetime.utcnow(), source_type=source_type)

    async def get_pipeline_status(self, pipeline_id: str) -> Optional[PipelineStatus]:
        return self._pipeline_status.get(pipeline_id)

    async def list_pipeline_runs(self, limit: int = 10) -> List[PipelineStatus]:
        runs = list(self._pipeline_status.values())
        runs.sort(key=lambda x: x.started_at or datetime.min, reverse=True)
        return runs[:limit]

    async def _fetch_data(self, symbols: List[str], start_date: datetime, end_date: datetime,
                          source_type: Optional[str] = None) -> pd.DataFrame:
        from src.adapters.data import adapter_registry
        source = source_type or self.default_source
        try:
            adapter = adapter_registry.get_adapter(source)
        except Exception:
            adapter = adapter_registry.get_adapter(self.default_source)
        df = await adapter.fetch_market_data(symbols=symbols, start_date=start_date, end_date=end_date)
        return df

    async def run_idempotent(self, symbols: List[str], start_date: datetime, end_date: datetime,
                             source_type: Optional[str] = None) -> PipelineStatus:
        key = f"{','.join(sorted(symbols))}_{start_date.date()}_{end_date.date()}_{source_type or self.default_source}"
        version_tag = f"v{hashlib.md5(key.encode()).hexdigest()[:12]}"
        existing = await self.version_service.get_version_metadata(version_tag)
        if existing:
            return PipelineStatus(pipeline_id=uuid4(), pipeline_name="data_pipeline",
                                  status=PipelineStatusEnum.SUCCESS, started_at=existing.created_at,
                                  finished_at=existing.created_at, progress=100.0, current_step="complete",
                                  metrics={"version_tag": version_tag, "cached": True})
        return await self.run_pipeline(symbols=symbols, start_date=start_date, end_date=end_date,
                                        source_type=source_type, version_tag=version_tag)
