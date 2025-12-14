"""
缓存适配器 / Cache Adapter

提供预测结果缓存功能，支持Redis后端
Provides prediction result caching functionality with Redis backend
"""
import hashlib
import json
import logging
import time
from datetime import datetime
from typing import Any, Dict, Optional, Union
from uuid import UUID

import numpy as np
import pandas as pd

from src.services.model_service.interfaces import ICacheService
from src.services.model_service.exceptions import ModelCacheError

logger = logging.getLogger(__name__)


# 默认TTL配置 / Default TTL configuration
DEFAULT_TTL_TRADING = 1      # 交易环境: 1秒 / Trading: 1 second
DEFAULT_TTL_RESEARCH = 3600  # 研究环境: 1小时 / Research: 1 hour
DEFAULT_MAX_CACHE_SIZE = 10000  # 最大缓存条目数 / Max cache entries


class RedisCacheAdapter(ICacheService):
    """
    Redis缓存适配器 / Redis Cache Adapter
    
    提供基于Redis的预测缓存功能
    Provides Redis-based prediction caching functionality
    
    Note: 当前实现为内存模拟模式，实际部署时需要连接真实Redis服务
    Current implementation is in-memory mock mode, actual deployment requires real Redis
    """
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        db: int = 0,
        password: Optional[str] = None,
        default_ttl: int = DEFAULT_TTL_RESEARCH,
        max_cache_size: int = DEFAULT_MAX_CACHE_SIZE,
        environment: str = "research"
    ):
        """
        初始化缓存适配器 / Initialize cache adapter
        
        Args:
            host: Redis主机 / Redis host
            port: Redis端口 / Redis port
            db: Redis数据库 / Redis database
            password: Redis密码 / Redis password
            default_ttl: 默认TTL(秒) / Default TTL in seconds
            max_cache_size: 最大缓存大小 / Max cache size
            environment: 环境(research/trading) / Environment
        """
        self._host = host
        self._port = port
        self._db = db
        self._password = password
        self._environment = environment
        
        # 根据环境设置默认TTL / Set default TTL based on environment
        if environment == "trading":
            self._default_ttl = DEFAULT_TTL_TRADING
        else:
            self._default_ttl = default_ttl
        
        self._max_cache_size = max_cache_size
        
        # 内存缓存(模拟Redis) / In-memory cache (simulating Redis)
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._access_times: Dict[str, float] = {}  # LRU tracking
        
        # 统计信息 / Statistics
        self._hits = 0
        self._misses = 0
        
        logger.info(f"Redis cache adapter initialized for {environment} environment, TTL={self._default_ttl}s")
    
    def _generate_key(
        self,
        model_id: UUID,
        version: int,
        input_hash: str
    ) -> str:
        """
        生成缓存键 / Generate cache key
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            input_hash: 输入哈希 / Input hash
            
        Returns:
            str: 缓存键 / Cache key
        """
        return f"pred:{model_id}:{version}:{input_hash}"
    
    def generate_cache_key(
        self,
        model_id: UUID,
        version: int,
        input_data: Union[Dict[str, Any], np.ndarray, pd.DataFrame]
    ) -> str:
        """
        生成缓存键(包含输入数据哈希) / Generate cache key with input data hash
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            input_data: 输入数据 / Input data
            
        Returns:
            str: 缓存键 / Cache key
        """
        # 序列化输入数据 / Serialize input data
        if isinstance(input_data, np.ndarray):
            data_str = input_data.tobytes()
        elif isinstance(input_data, pd.DataFrame):
            data_str = input_data.to_json().encode()
        elif isinstance(input_data, dict):
            data_str = json.dumps(input_data, sort_keys=True, default=str).encode()
        else:
            data_str = str(input_data).encode()
        
        input_hash = hashlib.md5(data_str).hexdigest()
        return self._generate_key(model_id, version, input_hash)
    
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
            version: 版本号 / Version number
            input_hash: 输入哈希 / Input hash
            
        Returns:
            Optional[Dict[str, Any]]: 缓存的预测结果 / Cached prediction
        """
        key = self._generate_key(model_id, version, input_hash)
        
        if key not in self._cache:
            self._misses += 1
            return None
        
        entry = self._cache[key]
        
        # 检查TTL / Check TTL
        if entry["expires_at"] and entry["expires_at"] < time.time():
            del self._cache[key]
            if key in self._access_times:
                del self._access_times[key]
            self._misses += 1
            return None
        
        # 更新访问时间(LRU) / Update access time (LRU)
        self._access_times[key] = time.time()
        self._hits += 1
        
        logger.debug(f"Cache hit for key: {key}")
        return entry["value"]
    
    async def set(
        self,
        model_id: UUID,
        version: int,
        input_hash: str,
        prediction: Dict[str, Any],
        ttl_seconds: Optional[int] = None
    ) -> bool:
        """
        设置缓存 / Set cache
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            input_hash: 输入哈希 / Input hash
            prediction: 预测结果 / Prediction result
            ttl_seconds: 过期时间(秒) / TTL in seconds
            
        Returns:
            bool: 是否成功 / Success status
        """
        try:
            # 检查缓存大小，执行LRU淘汰 / Check cache size, perform LRU eviction
            if len(self._cache) >= self._max_cache_size:
                await self._evict_lru()
            
            key = self._generate_key(model_id, version, input_hash)
            ttl = ttl_seconds if ttl_seconds is not None else self._default_ttl
            
            self._cache[key] = {
                "value": prediction,
                "created_at": time.time(),
                "expires_at": time.time() + ttl if ttl > 0 else None
            }
            self._access_times[key] = time.time()
            
            logger.debug(f"Cache set for key: {key}, TTL={ttl}s")
            return True
            
        except Exception as e:
            logger.error(f"Failed to set cache: {e}")
            return False
    
    async def _evict_lru(self) -> None:
        """
        执行LRU淘汰 / Perform LRU eviction
        
        淘汰最近最少使用的缓存条目
        Evicts least recently used cache entries
        """
        if not self._access_times:
            return
        
        # 找到最旧的条目 / Find oldest entry
        oldest_key = min(self._access_times, key=self._access_times.get)
        
        if oldest_key in self._cache:
            del self._cache[oldest_key]
        if oldest_key in self._access_times:
            del self._access_times[oldest_key]
        
        logger.debug(f"Evicted LRU cache entry: {oldest_key}")
    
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
        prefix = f"pred:{model_id}:"
        if version is not None:
            prefix = f"pred:{model_id}:{version}:"
        
        keys_to_delete = [k for k in self._cache.keys() if k.startswith(prefix)]
        
        for key in keys_to_delete:
            del self._cache[key]
            if key in self._access_times:
                del self._access_times[key]
        
        count = len(keys_to_delete)
        logger.info(f"Invalidated {count} cache entries for model {model_id}")
        return count
    
    async def get_hit_rate(self) -> float:
        """
        获取缓存命中率 / Get cache hit rate
        
        Returns:
            float: 命中率(0-1) / Hit rate
        """
        total = self._hits + self._misses
        if total == 0:
            return 0.0
        return self._hits / total
    
    async def get_stats(self) -> Dict[str, Any]:
        """
        获取缓存统计信息 / Get cache statistics
        
        Returns:
            Dict[str, Any]: 统计信息 / Statistics
        """
        return {
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": await self.get_hit_rate(),
            "size": len(self._cache),
            "max_size": self._max_cache_size,
            "environment": self._environment,
            "default_ttl": self._default_ttl
        }
    
    async def clear(self) -> int:
        """
        清空缓存 / Clear cache
        
        Returns:
            int: 清除的条目数 / Number of cleared entries
        """
        count = len(self._cache)
        self._cache.clear()
        self._access_times.clear()
        self._hits = 0
        self._misses = 0
        
        logger.info(f"Cleared {count} cache entries")
        return count
