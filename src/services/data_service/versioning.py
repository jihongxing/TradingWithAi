"""
数据版本服务 / Data Version Service
"""
import asyncio
import hashlib
import logging
import subprocess
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from uuid import uuid4
import pandas as pd
from src.services.data_service.models import DataVersion
from src.services.data_service.exceptions import DataPipelineError

logger = logging.getLogger(__name__)


class DataVersionService:
    def __init__(self, data_dir: str = "data/market", use_dvc: bool = True):
        self.data_dir = Path(data_dir)
        self.use_dvc = use_dvc
        self._versions: Dict[str, DataVersion] = {}
        self.data_dir.mkdir(parents=True, exist_ok=True)

    async def create_version(self, df: pd.DataFrame, version_tag: str, source: str = "unknown",
                             description: str = "", created_by: Optional[str] = None) -> DataVersion:
        try:
            file_name = f"{version_tag}.parquet"
            file_path = self.data_dir / file_name
            await asyncio.get_event_loop().run_in_executor(None, lambda: df.to_parquet(file_path, index=False))
            data_hash = await self._calculate_hash(file_path)
            file_size = file_path.stat().st_size
            symbols = df["symbol"].unique().tolist() if "symbol" in df.columns else []
            start_date = end_date = datetime.utcnow()
            if "timestamp" in df.columns:
                start_date = pd.to_datetime(df["timestamp"].min())
                end_date = pd.to_datetime(df["timestamp"].max())
                if pd.notna(start_date):
                    start_date = start_date.to_pydatetime()
                if pd.notna(end_date):
                    end_date = end_date.to_pydatetime()
            version = DataVersion(version_id=uuid4(), version_tag=version_tag, data_hash=f"sha256:{data_hash}",
                                  row_count=len(df), symbols=symbols, start_date=start_date, end_date=end_date,
                                  source=source, file_path=str(file_path), file_size_bytes=file_size,
                                  created_at=datetime.utcnow(), created_by=created_by, description=description,
                                  metadata={"columns": list(df.columns)})
            self._versions[version_tag] = version
            if self.use_dvc:
                await self._dvc_add(file_path)
            return version
        except Exception as e:
            raise DataPipelineError(f"Failed to create version {version_tag}: {str(e)}", step="create_version")

    async def checkout_version(self, version_tag: str) -> pd.DataFrame:
        try:
            file_path = self.data_dir / f"{version_tag}.parquet"
            if not file_path.exists():
                if self.use_dvc:
                    await self._dvc_checkout(version_tag)
                if not file_path.exists():
                    raise DataPipelineError(f"Version {version_tag} not found", step="checkout_version")
            df = await asyncio.get_event_loop().run_in_executor(None, lambda: pd.read_parquet(file_path))
            return df
        except DataPipelineError:
            raise
        except Exception as e:
            raise DataPipelineError(f"Failed to checkout version {version_tag}: {str(e)}", step="checkout_version")

    async def list_versions(self) -> List[DataVersion]:
        versions = list(self._versions.values())
        for file_path in self.data_dir.glob("*.parquet"):
            version_tag = file_path.stem
            if version_tag not in self._versions:
                try:
                    df = pd.read_parquet(file_path)
                    data_hash = await self._calculate_hash(file_path)
                    version = DataVersion(version_id=uuid4(), version_tag=version_tag, data_hash=f"sha256:{data_hash}",
                                          row_count=len(df), symbols=df["symbol"].unique().tolist() if "symbol" in df.columns else [],
                                          start_date=pd.to_datetime(df["timestamp"].min()).to_pydatetime() if "timestamp" in df.columns else datetime.utcnow(),
                                          end_date=pd.to_datetime(df["timestamp"].max()).to_pydatetime() if "timestamp" in df.columns else datetime.utcnow(),
                                          source="unknown", file_path=str(file_path), file_size_bytes=file_path.stat().st_size,
                                          created_at=datetime.fromtimestamp(file_path.stat().st_mtime))
                    self._versions[version_tag] = version
                    versions.append(version)
                except Exception:
                    pass
        versions.sort(key=lambda v: v.created_at, reverse=True)
        return versions

    async def get_version_metadata(self, version_tag: str) -> Optional[DataVersion]:
        if version_tag in self._versions:
            return self._versions[version_tag]
        file_path = self.data_dir / f"{version_tag}.parquet"
        if file_path.exists():
            await self.list_versions()
            return self._versions.get(version_tag)
        return None

    async def _calculate_hash(self, file_path: Path) -> str:
        def _hash():
            sha256 = hashlib.sha256()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    sha256.update(chunk)
            return sha256.hexdigest()
        return await asyncio.get_event_loop().run_in_executor(None, _hash)

    async def _dvc_add(self, file_path: Path) -> None:
        try:
            await asyncio.get_event_loop().run_in_executor(None, lambda: subprocess.run(["dvc", "add", str(file_path)], capture_output=True, check=True))
        except (FileNotFoundError, subprocess.CalledProcessError):
            pass

    async def _dvc_checkout(self, version_tag: str) -> None:
        try:
            file_path = self.data_dir / f"{version_tag}.parquet"
            await asyncio.get_event_loop().run_in_executor(None, lambda: subprocess.run(["dvc", "checkout", str(file_path)], capture_output=True, check=True))
        except (FileNotFoundError, subprocess.CalledProcessError):
            pass
