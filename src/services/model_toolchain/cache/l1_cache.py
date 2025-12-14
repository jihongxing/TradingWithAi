"""
L1 Redis缓存管理器 / L1 Redis Cache Manager

提供基于Redis的热缓存功能，支持TTL配置
Provides Redis-based hot cache with configurable TTL
"""
import json
import logging
from typing import Any, Dict, Optional
from uuid import UUID

from ..exceptions import CacheError, ErrorCode
from .key_builder import CacheKeyBuilder


logger = logging.getLogger(__name__)


class L1CacheManager:
    """
    L1 Redis缓存管理器 / L1 Redis Cache Manager
    
    基于Redis的热缓存，用于存储最近的预测结果
    Redis-based hot cache for storing recent prediction results
    
    Attributes:
        redis_client: Redis客户端 / Redis client
        default_ttl: 默认TTL(秒) / Default TTL in seconds
    """
    
    def __init__(
        self,
        redis_client: Any,
        default_ttl: int = 300
    ):
        """
        初始化L1缓存管理器 / Initialize L1 cache manager
        
        Args:
            redis_client: Redis客户端(支持异步) / Redis client (async supported)
            default_ttl: 默认TTL(秒) / Default TTL in seconds
        """
        self._redis = redis_client
        self._default_ttl = default_ttl
        self._hits = 0
        self._misses = 0
    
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
        key = CacheKeyBuilder.build_l1_key(model_id, version, input_hash)
        
        try:
            data = await self._redis.get(key)
            if data is None:
                self._misses += 1
                logger.debug(f"L1 cache miss: {key}")
                return None
            
            self._hits += 1
            logger.debug(f"L1 cache hit: {key}")
            return json.loads(data)
            
        except Exception as e:
            logger.error(f"L1 cache get error: {e}")
            raise CacheError(
                message=f"Failed to get from L1 cache: {str(e)}",
                code=ErrorCode.CACHE_GET_FAILED,
                cache_key=key,
                operation="get"
            )
    
    async def set(
        self,
        model_id: UUID,
        version: int,
        input_hash: str,
        prediction: Dict[str, Any],
        ttl: Optional[int] = None
    ) -> bool:
        """
        设置缓存 / Set cache
        
        Args:
            model_id: 模型ID / Model ID
            version: 模型版本 / Model version
            input_hash: 输入哈希 / Input hash
            prediction: 预测结果 / Prediction result
            ttl: TTL(秒)，None则使用默认值 / TTL in seconds, None uses default
            
        Returns:
            bool: 是否成功 / Success status
        """
        key = CacheKeyBuilder.build_l1_key(model_id, version, input_hash)
        ttl_seconds = ttl if ttl is not None else self._default_ttl
        
        try:
            data = json.dumps(prediction)
            await self._redis.setex(key, ttl_seconds, data)
            logger.debug(f"L1 cache set: {key}, ttl={ttl_seconds}s")
            return True
            
        except Exception as e:
            logger.error(f"L1 cache set error: {e}")
            raise CacheError(
                message=f"Failed to set L1 cache: {str(e)}",
                code=ErrorCode.CACHE_SET_FAILED,
                cache_key=key,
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
            if version is not None:
                pattern = f"{CacheKeyBuilder.L1_PREFIX}:{model_id}:v{version}:*"
            else:
                pattern = f"{CacheKeyBuilder.L1_PREFIX}:{model_id}:*"
            
            # 扫描并删除匹配的键 / Scan and delete matching keys
            count = 0
            async for key in self._redis.scan_iter(match=pattern):
                await self._redis.delete(key)
                count += 1
            
            logger.info(f"L1 cache invalidated: {count} entries, pattern={pattern}")
            return count
            
        except Exception as e:
            logger.error(f"L1 cache invalidate error: {e}")
            raise CacheError(
                message=f"Failed to invalidate L1 cache: {str(e)}",
                code=ErrorCode.CACHE_INVALIDATE_FAILED,
                operation="invalidate"
            )
    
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
    
    def reset_stats(self) -> None:
        """重置统计 / Reset statistics"""
        self._hits = 0
        self._misses = 0
