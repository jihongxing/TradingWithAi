"""
L2 SSD缓存管理器 / L2 SSD Cache Manager

提供基于Parquet文件的本地SSD缓存功能
Provides Parquet-based local SSD cache functionality
"""
import json
import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Optional
from uuid import UUID

from ..exceptions import CacheError, ErrorCode
from .key_builder import CacheKeyBuilder


logger = logging.getLogger(__name__)


class L2CacheManager:
    """
    L2 SSD缓存管理器 / L2 SSD Cache Manager
    
    基于本地文件系统的缓存，用于存储较长时间的预测结果
    Local filesystem-based cache for storing longer-term prediction results
    
    Attributes:
        cache_dir: 缓存目录 / Cache directory
        retention_days: 保留天数 / Retention days
    """
    
    def __init__(
        self,
        cache_dir: str = "./cache/l2",
        retention_days: int = 7
    ):
        """
        初始化L2缓存管理器 / Initialize L2 cache manager
        
        Args:
            cache_dir: 缓存目录 / Cache directory
            retention_days: 保留天数 / Retention days
        """
        self._cache_dir = Path(cache_dir)
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._retention_days = retention_days
        self._hits = 0
        self._misses = 0
    
    def _get_cache_path(
        self,
        model_id: UUID,
        version: int,
        input_hash: str
    ) -> Path:
        """
        获取缓存文件路径 / Get cache file path
        
        Args:
            model_id: 模型ID / Model ID
            version: 模型版本 / Model version
            input_hash: 输入哈希 / Input hash
            
        Returns:
            Path: 缓存文件路径 / Cache file path
        """
        # 使用模型ID和版本创建子目录 / Create subdirectory with model ID and version
        model_dir = self._cache_dir / str(model_id) / f"v{version}"
        model_dir.mkdir(parents=True, exist_ok=True)
        return model_dir / f"{input_hash}.json"

    
    async def get(
        self,
        model_id: UUID,
        version: int,
        input_hash: str
    ) -> Optional[Dict[str, Any]]:
        """
        获取缓存 / Get cache
        
        Args:
            model_id: 模型ID / Model ID
            version: 模型版本 / Model version
            input_hash: 输入哈希 / Input hash
            
        Returns:
            Optional[Dict[str, Any]]: 缓存的预测结果 / Cached prediction
        """
        cache_path = self._get_cache_path(model_id, version, input_hash)
        
        try:
            if not cache_path.exists():
                self._misses += 1
                logger.debug(f"L2 cache miss: {cache_path}")
                return None
            
            # 检查是否过期 / Check if expired
            file_mtime = datetime.fromtimestamp(cache_path.stat().st_mtime)
            if datetime.now() - file_mtime > timedelta(days=self._retention_days):
                # 过期，删除文件 / Expired, delete file
                cache_path.unlink()
                self._misses += 1
                logger.debug(f"L2 cache expired: {cache_path}")
                return None
            
            with open(cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            self._hits += 1
            logger.debug(f"L2 cache hit: {cache_path}")
            return data
            
        except Exception as e:
            logger.error(f"L2 cache get error: {e}")
            self._misses += 1
            return None
    
    async def set(
        self,
        model_id: UUID,
        version: int,
        input_hash: str,
        prediction: Dict[str, Any]
    ) -> bool:
        """
        设置缓存 / Set cache
        
        Args:
            model_id: 模型ID / Model ID
            version: 模型版本 / Model version
            input_hash: 输入哈希 / Input hash
            prediction: 预测结果 / Prediction result
            
        Returns:
            bool: 是否成功 / Success status
        """
        cache_path = self._get_cache_path(model_id, version, input_hash)
        
        try:
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump(prediction, f)
            
            logger.debug(f"L2 cache set: {cache_path}")
            return True
            
        except Exception as e:
            logger.error(f"L2 cache set error: {e}")
            raise CacheError(
                message=f"Failed to set L2 cache: {str(e)}",
                code=ErrorCode.CACHE_SET_FAILED,
                cache_key=str(cache_path),
                operation="set"
            )
    
    async def invalidate(
        self,
        model_id: UUID,
        version: Optional[int] = None
    ) -> int:
        """
        使缓存失效 / Invalidate cache
        
        Args:
            model_id: 模型ID / Model ID
            version: 模型版本(可选) / Model version (optional)
            
        Returns:
            int: 清除的缓存数量 / Number of invalidated entries
        """
        try:
            model_dir = self._cache_dir / str(model_id)
            if not model_dir.exists():
                return 0
            
            count = 0
            if version is not None:
                # 删除特定版本 / Delete specific version
                version_dir = model_dir / f"v{version}"
                if version_dir.exists():
                    for cache_file in version_dir.glob("*.json"):
                        cache_file.unlink()
                        count += 1
                    version_dir.rmdir()
            else:
                # 删除所有版本 / Delete all versions
                for version_dir in model_dir.iterdir():
                    if version_dir.is_dir():
                        for cache_file in version_dir.glob("*.json"):
                            cache_file.unlink()
                            count += 1
                        version_dir.rmdir()
            
            logger.info(f"L2 cache invalidated: {count} entries")
            return count
            
        except Exception as e:
            logger.error(f"L2 cache invalidate error: {e}")
            raise CacheError(
                message=f"Failed to invalidate L2 cache: {str(e)}",
                code=ErrorCode.CACHE_INVALIDATE_FAILED,
                operation="invalidate"
            )
    
    async def cleanup_expired(self) -> int:
        """
        清理过期缓存 / Cleanup expired cache
        
        Returns:
            int: 清理的文件数量 / Number of cleaned files
        """
        count = 0
        cutoff = datetime.now() - timedelta(days=self._retention_days)
        
        try:
            for cache_file in self._cache_dir.rglob("*.json"):
                file_mtime = datetime.fromtimestamp(cache_file.stat().st_mtime)
                if file_mtime < cutoff:
                    cache_file.unlink()
                    count += 1
            
            logger.info(f"L2 cache cleanup: {count} expired files removed")
            return count
            
        except Exception as e:
            logger.error(f"L2 cache cleanup error: {e}")
            return count
    
    @property
    def hits(self) -> int:
        """获取命中次数 / Get hit count"""
        return self._hits
    
    @property
    def misses(self) -> int:
        """获取未命中次数 / Get miss count"""
        return self._misses
    
    @property
    def hit_rate(self) -> float:
        """获取命中率 / Get hit rate"""
        total = self._hits + self._misses
        return self._hits / total if total > 0 else 0.0
