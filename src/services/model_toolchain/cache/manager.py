"""
统一缓存管理器 / Unified Cache Manager

提供L1→L2→L3级联查找的统一缓存接口
Provides unified cache interface with L1→L2→L3 cascade lookup
"""
import logging
from typing import Any, Dict, Optional, Tuple, Union
from uuid import UUID

import numpy as np
import pandas as pd

from ..models import CacheLevel, CacheStats, CacheConfig
from ..interfaces import CacheManagerInterface
from .key_builder import CacheKeyBuilder
from .l1_cache import L1CacheManager
from .l2_cache import L2CacheManager


logger = logging.getLogger(__name__)


class CacheManager(CacheManagerInterface):
    """
    统一缓存管理器 / Unified Cache Manager
    
    实现L1→L2→L3级联查找逻辑
    Implements L1→L2→L3 cascade lookup logic
    
    Attributes:
        l1_cache: L1 Redis缓存 / L1 Redis cache
        l2_cache: L2 SSD缓存 / L2 SSD cache
        l3_repository: L3预计算结果仓库 / L3 precomputed results repository
        config: 缓存配置 / Cache configuration
    """
    
    def __init__(
        self,
        l1_cache: Optional[L1CacheManager] = None,
        l2_cache: Optional[L2CacheManager] = None,
        l3_repository: Optional[Any] = None,
        config: Optional[CacheConfig] = None
    ):
        """
        初始化缓存管理器 / Initialize cache manager
        
        Args:
            l1_cache: L1缓存管理器 / L1 cache manager
            l2_cache: L2缓存管理器 / L2 cache manager
            l3_repository: L3预计算仓库 / L3 precomputed repository
            config: 缓存配置 / Cache configuration
        """
        self._l1 = l1_cache
        self._l2 = l2_cache
        self._l3 = l3_repository
        self._config = config or CacheConfig()
        self._total_requests = 0
        self._l1_hits = 0
        self._l2_hits = 0
        self._l3_hits = 0
        self._misses = 0

    
    async def get(
        self,
        model_id: UUID,
        version: int,
        input_hash: str
    ) -> Optional[Tuple[Dict[str, Any], CacheLevel]]:
        """
        级联查找缓存 / Cascade lookup cache
        
        查找顺序: L1 → L2 → L3
        Lookup order: L1 → L2 → L3
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            input_hash: 输入哈希 / Input hash
            
        Returns:
            Optional[Tuple[Dict[str, Any], CacheLevel]]: (缓存数据, 缓存级别) / (cached data, cache level)
        """
        self._total_requests += 1
        
        # Step 1: 查找L1缓存 / Lookup L1 cache
        if self._config.l1_enabled and self._l1:
            try:
                result = await self._l1.get(model_id, version, input_hash)
                if result is not None:
                    self._l1_hits += 1
                    logger.debug(f"Cache hit at L1: model={model_id}, v={version}")
                    return (result, CacheLevel.L1)
            except Exception as e:
                logger.warning(f"L1 cache lookup failed: {e}")
        
        # Step 2: 查找L2缓存 / Lookup L2 cache
        if self._config.l2_enabled and self._l2:
            try:
                result = await self._l2.get(model_id, version, input_hash)
                if result is not None:
                    self._l2_hits += 1
                    logger.debug(f"Cache hit at L2: model={model_id}, v={version}")
                    # 回填L1缓存 / Backfill L1 cache
                    if self._config.l1_enabled and self._l1:
                        try:
                            await self._l1.set(model_id, version, input_hash, result)
                        except Exception:
                            pass
                    return (result, CacheLevel.L2)
            except Exception as e:
                logger.warning(f"L2 cache lookup failed: {e}")
        
        # Step 3: 查找L3预计算结果 / Lookup L3 precomputed results
        if self._config.l3_enabled and self._l3:
            try:
                result = await self._l3.get(model_id, version, input_hash)
                if result is not None:
                    self._l3_hits += 1
                    logger.debug(f"Cache hit at L3: model={model_id}, v={version}")
                    # 回填L1和L2缓存 / Backfill L1 and L2 cache
                    await self._backfill_caches(model_id, version, input_hash, result)
                    return (result, CacheLevel.L3)
            except Exception as e:
                logger.warning(f"L3 cache lookup failed: {e}")
        
        self._misses += 1
        logger.debug(f"Cache miss: model={model_id}, v={version}")
        return None
    
    async def _backfill_caches(
        self,
        model_id: UUID,
        version: int,
        input_hash: str,
        data: Dict[str, Any]
    ) -> None:
        """
        回填上层缓存 / Backfill upper level caches
        """
        if self._config.l1_enabled and self._l1:
            try:
                await self._l1.set(model_id, version, input_hash, data)
            except Exception:
                pass
        
        if self._config.l2_enabled and self._l2:
            try:
                await self._l2.set(model_id, version, input_hash, data)
            except Exception:
                pass

    
    async def set(
        self,
        model_id: UUID,
        version: int,
        input_hash: str,
        prediction: Dict[str, Any],
        level: CacheLevel = CacheLevel.L1
    ) -> bool:
        """
        设置缓存 / Set cache
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            input_hash: 输入哈希 / Input hash
            prediction: 预测结果 / Prediction result
            level: 缓存级别 / Cache level
            
        Returns:
            bool: 是否成功 / Success status
        """
        success = False
        
        if level == CacheLevel.L1 and self._config.l1_enabled and self._l1:
            try:
                success = await self._l1.set(model_id, version, input_hash, prediction)
            except Exception as e:
                logger.error(f"Failed to set L1 cache: {e}")
        
        elif level == CacheLevel.L2 and self._config.l2_enabled and self._l2:
            try:
                success = await self._l2.set(model_id, version, input_hash, prediction)
            except Exception as e:
                logger.error(f"Failed to set L2 cache: {e}")
        
        # L3是预计算的，不支持直接设置 / L3 is precomputed, direct set not supported
        
        return success
    
    async def invalidate(
        self,
        model_id: UUID,
        version: Optional[int] = None
    ) -> int:
        """
        使缓存失效 / Invalidate cache
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号(可选) / Version number (optional)
            
        Returns:
            int: 清除的缓存数量 / Number of invalidated entries
        """
        total_count = 0
        
        if self._config.l1_enabled and self._l1:
            try:
                count = await self._l1.invalidate(model_id, version)
                total_count += count
            except Exception as e:
                logger.error(f"Failed to invalidate L1 cache: {e}")
        
        if self._config.l2_enabled and self._l2:
            try:
                count = await self._l2.invalidate(model_id, version)
                total_count += count
            except Exception as e:
                logger.error(f"Failed to invalidate L2 cache: {e}")
        
        logger.info(f"Cache invalidated: {total_count} entries for model={model_id}")
        return total_count
    
    async def get_stats(self) -> CacheStats:
        """
        获取缓存统计 / Get cache statistics
        
        Returns:
            CacheStats: 缓存统计 / Cache statistics
        """
        return CacheStats(
            total_requests=self._total_requests,
            l1_hits=self._l1_hits,
            l2_hits=self._l2_hits,
            l3_hits=self._l3_hits,
            misses=self._misses
        )
    
    def compute_input_hash(
        self,
        input_data: Union[Dict[str, Any], np.ndarray, pd.DataFrame]
    ) -> str:
        """
        计算输入数据哈希 / Compute input data hash
        
        Args:
            input_data: 输入数据 / Input data
            
        Returns:
            str: SHA256哈希 / SHA256 hash
        """
        return CacheKeyBuilder.compute_input_hash(input_data)
    
    def reset_stats(self) -> None:
        """重置统计 / Reset statistics"""
        self._total_requests = 0
        self._l1_hits = 0
        self._l2_hits = 0
        self._l3_hits = 0
        self._misses = 0
