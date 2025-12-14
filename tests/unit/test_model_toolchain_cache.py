"""
缓存管理单元测试 / Cache Management Unit Tests

测试缓存TTL强制执行和查找顺序
Tests cache TTL enforcement and lookup order
"""
import asyncio
import pytest
import tempfile
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import numpy as np

from src.services.model_toolchain.cache.key_builder import CacheKeyBuilder
from src.services.model_toolchain.cache.l1_cache import L1CacheManager
from src.services.model_toolchain.cache.l2_cache import L2CacheManager
from src.services.model_toolchain.cache.manager import CacheManager
from src.services.model_toolchain.models import CacheLevel, CacheConfig, CacheStats


class TestCacheKeyBuilder:
    """缓存键构建器测试 / Cache Key Builder Tests"""
    
    def test_build_l1_key(self):
        """测试L1键构建 / Test L1 key building"""
        model_id = uuid4()
        key = CacheKeyBuilder.build_l1_key(model_id, 1, "abc123")
        assert key == f"l1:pred:{model_id}:v1:abc123"
    
    def test_build_l2_key(self):
        """测试L2键构建 / Test L2 key building"""
        model_id = uuid4()
        key = CacheKeyBuilder.build_l2_key(model_id, 2, "def456")
        assert key == f"l2:pred:{model_id}:v2:def456"
    
    def test_build_l3_key(self):
        """测试L3键构建 / Test L3 key building"""
        model_id = uuid4()
        key = CacheKeyBuilder.build_l3_key(model_id, 1, "AAPL", "2023-10-27")
        assert key == f"l3:signal:{model_id}:v1:AAPL:2023-10-27"
    
    def test_compute_input_hash_dict(self):
        """测试字典输入哈希 / Test dict input hash"""
        data = {"a": 1, "b": 2}
        hash1 = CacheKeyBuilder.compute_input_hash(data)
        hash2 = CacheKeyBuilder.compute_input_hash({"b": 2, "a": 1})  # 不同顺序
        assert hash1 == hash2  # 排序后应相同 / Should be same after sorting
        assert len(hash1) == 64  # SHA256 hex length

    
    def test_compute_input_hash_numpy(self):
        """测试NumPy数组输入哈希 / Test NumPy array input hash"""
        data = np.array([1.0, 2.0, 3.0])
        hash1 = CacheKeyBuilder.compute_input_hash(data)
        hash2 = CacheKeyBuilder.compute_input_hash(np.array([1.0, 2.0, 3.0]))
        assert hash1 == hash2
    
    def test_parse_cache_key_l1(self):
        """测试解析L1缓存键 / Test parsing L1 cache key"""
        model_id = uuid4()
        key = f"l1:pred:{model_id}:v1:abc123"
        parsed = CacheKeyBuilder.parse_cache_key(key)
        assert parsed["level"] == "l1"
        assert parsed["model_id"] == str(model_id)
        assert parsed["version"] == 1
        assert parsed["input_hash"] == "abc123"


class TestL1CacheManager:
    """L1缓存管理器测试 / L1 Cache Manager Tests"""
    
    @pytest.fixture
    def mock_redis(self):
        """创建模拟Redis客户端 / Create mock Redis client"""
        redis = AsyncMock()
        redis.get = AsyncMock(return_value=None)
        redis.setex = AsyncMock(return_value=True)
        redis.delete = AsyncMock(return_value=1)
        redis.scan_iter = AsyncMock(return_value=iter([]))
        return redis
    
    @pytest.mark.asyncio
    async def test_cache_miss(self, mock_redis):
        """测试缓存未命中 / Test cache miss"""
        cache = L1CacheManager(mock_redis, default_ttl=300)
        model_id = uuid4()
        
        result = await cache.get(model_id, 1, "hash123")
        
        assert result is None
        assert cache.misses == 1
        assert cache.hits == 0
    
    @pytest.mark.asyncio
    async def test_cache_hit(self, mock_redis):
        """测试缓存命中 / Test cache hit"""
        import json
        mock_redis.get = AsyncMock(return_value=json.dumps({"prediction": 0.85}))
        cache = L1CacheManager(mock_redis, default_ttl=300)
        model_id = uuid4()
        
        result = await cache.get(model_id, 1, "hash123")
        
        assert result == {"prediction": 0.85}
        assert cache.hits == 1
        assert cache.misses == 0
    
    @pytest.mark.asyncio
    async def test_cache_set(self, mock_redis):
        """测试缓存设置 / Test cache set"""
        cache = L1CacheManager(mock_redis, default_ttl=300)
        model_id = uuid4()
        
        result = await cache.set(model_id, 1, "hash123", {"prediction": 0.85})
        
        assert result is True
        mock_redis.setex.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_cache_set_custom_ttl(self, mock_redis):
        """测试自定义TTL / Test custom TTL"""
        cache = L1CacheManager(mock_redis, default_ttl=300)
        model_id = uuid4()
        
        await cache.set(model_id, 1, "hash123", {"prediction": 0.85}, ttl=60)
        
        # 验证使用了自定义TTL / Verify custom TTL was used
        call_args = mock_redis.setex.call_args
        assert call_args[0][1] == 60  # TTL参数



class TestL2CacheManager:
    """L2缓存管理器测试 / L2 Cache Manager Tests"""
    
    @pytest.fixture
    def temp_cache_dir(self):
        """创建临时缓存目录 / Create temporary cache directory"""
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    @pytest.mark.asyncio
    async def test_cache_miss(self, temp_cache_dir):
        """测试缓存未命中 / Test cache miss"""
        cache = L2CacheManager(cache_dir=temp_cache_dir, retention_days=7)
        model_id = uuid4()
        
        result = await cache.get(model_id, 1, "hash123")
        
        assert result is None
        assert cache.misses == 1
    
    @pytest.mark.asyncio
    async def test_cache_set_and_get(self, temp_cache_dir):
        """测试缓存设置和获取 / Test cache set and get"""
        cache = L2CacheManager(cache_dir=temp_cache_dir, retention_days=7)
        model_id = uuid4()
        prediction = {"prediction": 0.85, "confidence": 0.92}
        
        # 设置缓存 / Set cache
        result = await cache.set(model_id, 1, "hash123", prediction)
        assert result is True
        
        # 获取缓存 / Get cache
        cached = await cache.get(model_id, 1, "hash123")
        assert cached == prediction
        assert cache.hits == 1
    
    @pytest.mark.asyncio
    async def test_cache_invalidate(self, temp_cache_dir):
        """测试缓存失效 / Test cache invalidation"""
        cache = L2CacheManager(cache_dir=temp_cache_dir, retention_days=7)
        model_id = uuid4()
        
        # 设置多个缓存 / Set multiple caches
        await cache.set(model_id, 1, "hash1", {"a": 1})
        await cache.set(model_id, 1, "hash2", {"b": 2})
        await cache.set(model_id, 2, "hash3", {"c": 3})
        
        # 失效特定版本 / Invalidate specific version
        count = await cache.invalidate(model_id, version=1)
        assert count == 2
        
        # 验证版本1已失效 / Verify version 1 is invalidated
        assert await cache.get(model_id, 1, "hash1") is None
        # 版本2仍然存在 / Version 2 still exists
        assert await cache.get(model_id, 2, "hash3") == {"c": 3}


class TestCacheManager:
    """统一缓存管理器测试 / Unified Cache Manager Tests"""
    
    @pytest.fixture
    def mock_l1_cache(self):
        """创建模拟L1缓存 / Create mock L1 cache"""
        cache = AsyncMock(spec=L1CacheManager)
        cache.get = AsyncMock(return_value=None)
        cache.set = AsyncMock(return_value=True)
        return cache
    
    @pytest.fixture
    def mock_l2_cache(self):
        """创建模拟L2缓存 / Create mock L2 cache"""
        cache = AsyncMock(spec=L2CacheManager)
        cache.get = AsyncMock(return_value=None)
        cache.set = AsyncMock(return_value=True)
        return cache
    
    @pytest.mark.asyncio
    async def test_cascade_lookup_l1_hit(self, mock_l1_cache, mock_l2_cache):
        """
        Property 7: 缓存查找顺序 / Cache Lookup Order
        
        验证: L1命中时不查找L2
        Validates: When L1 hits, L2 is not queried
        """
        mock_l1_cache.get = AsyncMock(return_value={"prediction": 0.85})
        
        manager = CacheManager(
            l1_cache=mock_l1_cache,
            l2_cache=mock_l2_cache,
            config=CacheConfig(l1_enabled=True, l2_enabled=True)
        )
        model_id = uuid4()
        
        result = await manager.get(model_id, 1, "hash123")
        
        assert result is not None
        assert result[0] == {"prediction": 0.85}
        assert result[1] == CacheLevel.L1
        mock_l1_cache.get.assert_called_once()
        mock_l2_cache.get.assert_not_called()  # L2不应被调用 / L2 should not be called

    
    @pytest.mark.asyncio
    async def test_cascade_lookup_l2_hit(self, mock_l1_cache, mock_l2_cache):
        """
        测试L2命中时回填L1 / Test L2 hit backfills L1
        """
        mock_l1_cache.get = AsyncMock(return_value=None)
        mock_l2_cache.get = AsyncMock(return_value={"prediction": 0.75})
        
        manager = CacheManager(
            l1_cache=mock_l1_cache,
            l2_cache=mock_l2_cache,
            config=CacheConfig(l1_enabled=True, l2_enabled=True)
        )
        model_id = uuid4()
        
        result = await manager.get(model_id, 1, "hash123")
        
        assert result is not None
        assert result[0] == {"prediction": 0.75}
        assert result[1] == CacheLevel.L2
        # 验证回填L1 / Verify L1 backfill
        mock_l1_cache.set.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_cascade_lookup_miss(self, mock_l1_cache, mock_l2_cache):
        """测试全部未命中 / Test all cache miss"""
        mock_l1_cache.get = AsyncMock(return_value=None)
        mock_l2_cache.get = AsyncMock(return_value=None)
        
        manager = CacheManager(
            l1_cache=mock_l1_cache,
            l2_cache=mock_l2_cache,
            config=CacheConfig(l1_enabled=True, l2_enabled=True, l3_enabled=False)
        )
        model_id = uuid4()
        
        result = await manager.get(model_id, 1, "hash123")
        
        assert result is None
        stats = await manager.get_stats()
        assert stats.misses == 1
    
    @pytest.mark.asyncio
    async def test_disabled_cache_level(self, mock_l1_cache, mock_l2_cache):
        """测试禁用缓存级别 / Test disabled cache level"""
        mock_l2_cache.get = AsyncMock(return_value={"prediction": 0.75})
        
        manager = CacheManager(
            l1_cache=mock_l1_cache,
            l2_cache=mock_l2_cache,
            config=CacheConfig(l1_enabled=False, l2_enabled=True)  # L1禁用
        )
        model_id = uuid4()
        
        result = await manager.get(model_id, 1, "hash123")
        
        assert result is not None
        assert result[1] == CacheLevel.L2
        mock_l1_cache.get.assert_not_called()  # L1不应被调用 / L1 should not be called
    
    @pytest.mark.asyncio
    async def test_cache_stats(self, mock_l1_cache, mock_l2_cache):
        """测试缓存统计 / Test cache statistics"""
        mock_l1_cache.get = AsyncMock(side_effect=[
            {"prediction": 0.85},  # 第一次命中
            None,  # 第二次未命中
        ])
        mock_l2_cache.get = AsyncMock(return_value={"prediction": 0.75})
        
        manager = CacheManager(
            l1_cache=mock_l1_cache,
            l2_cache=mock_l2_cache,
            config=CacheConfig(l1_enabled=True, l2_enabled=True)
        )
        model_id = uuid4()
        
        # 第一次请求 - L1命中 / First request - L1 hit
        await manager.get(model_id, 1, "hash1")
        # 第二次请求 - L2命中 / Second request - L2 hit
        await manager.get(model_id, 1, "hash2")
        
        stats = await manager.get_stats()
        assert stats.total_requests == 2
        assert stats.l1_hits == 1
        assert stats.l2_hits == 1
        assert stats.hit_rate == 1.0
    
    def test_compute_input_hash(self):
        """测试输入哈希计算 / Test input hash computation"""
        manager = CacheManager()
        
        hash1 = manager.compute_input_hash({"a": 1, "b": 2})
        hash2 = manager.compute_input_hash({"b": 2, "a": 1})
        
        assert hash1 == hash2
        assert len(hash1) == 64
