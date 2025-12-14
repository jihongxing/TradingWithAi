"""
缓存键构建器 / Cache Key Builder

提供L1/L2/L3缓存键生成和输入哈希计算功能
Provides L1/L2/L3 cache key generation and input hash computation
"""
import hashlib
import json
from typing import Any, Dict, Union
from uuid import UUID

import numpy as np
import pandas as pd


class CacheKeyBuilder:
    """
    缓存键构建器 / Cache Key Builder
    
    生成多级缓存的键和计算输入数据哈希
    Generates keys for multi-level cache and computes input data hash
    """
    
    # 缓存键前缀 / Cache key prefixes
    L1_PREFIX = "l1:pred"
    L2_PREFIX = "l2:pred"
    L3_PREFIX = "l3:signal"
    
    @classmethod
    def build_l1_key(
        cls,
        model_id: UUID,
        version: int,
        input_hash: str
    ) -> str:
        """
        构建L1缓存键 / Build L1 cache key
        
        格式: l1:pred:{model_id}:v{version}:{input_hash}
        
        Args:
            model_id: 模型ID / Model ID
            version: 模型版本 / Model version
            input_hash: 输入哈希 / Input hash
            
        Returns:
            str: L1缓存键 / L1 cache key
        """
        return f"{cls.L1_PREFIX}:{model_id}:v{version}:{input_hash}"
    
    @classmethod
    def build_l2_key(
        cls,
        model_id: UUID,
        version: int,
        input_hash: str
    ) -> str:
        """
        构建L2缓存键 / Build L2 cache key
        
        格式: l2:pred:{model_id}:v{version}:{input_hash}
        
        Args:
            model_id: 模型ID / Model ID
            version: 模型版本 / Model version
            input_hash: 输入哈希 / Input hash
            
        Returns:
            str: L2缓存键 / L2 cache key
        """
        return f"{cls.L2_PREFIX}:{model_id}:v{version}:{input_hash}"

    
    @classmethod
    def build_l3_key(
        cls,
        model_id: UUID,
        version: int,
        symbol: str,
        date: str
    ) -> str:
        """
        构建L3缓存键 / Build L3 cache key
        
        格式: l3:signal:{model_id}:v{version}:{symbol}:{date}
        
        Args:
            model_id: 模型ID / Model ID
            version: 模型版本 / Model version
            symbol: 标的代码 / Symbol code
            date: 日期(YYYY-MM-DD) / Date
            
        Returns:
            str: L3缓存键 / L3 cache key
        """
        return f"{cls.L3_PREFIX}:{model_id}:v{version}:{symbol}:{date}"
    
    @classmethod
    def compute_input_hash(
        cls,
        input_data: Union[Dict[str, Any], np.ndarray, "pd.DataFrame"]
    ) -> str:
        """
        计算输入数据的SHA256哈希 / Compute SHA256 hash of input data
        
        Args:
            input_data: 输入数据 / Input data
            
        Returns:
            str: SHA256哈希值 / SHA256 hash value
        """
        if isinstance(input_data, np.ndarray):
            # NumPy数组转为字节 / Convert NumPy array to bytes
            data_bytes = input_data.tobytes()
        elif isinstance(input_data, pd.DataFrame):
            # DataFrame转为JSON字节 / Convert DataFrame to JSON bytes
            data_bytes = input_data.to_json().encode("utf-8")
        elif isinstance(input_data, dict):
            # 字典转为排序后的JSON字节 / Convert dict to sorted JSON bytes
            data_bytes = json.dumps(input_data, sort_keys=True).encode("utf-8")
        else:
            # 其他类型转为字符串 / Convert other types to string
            data_bytes = str(input_data).encode("utf-8")
        
        return hashlib.sha256(data_bytes).hexdigest()
    
    @classmethod
    def parse_cache_key(cls, key: str) -> Dict[str, Any]:
        """
        解析缓存键 / Parse cache key
        
        Args:
            key: 缓存键 / Cache key
            
        Returns:
            Dict[str, Any]: 解析后的键组件 / Parsed key components
        """
        parts = key.split(":")
        result = {"raw": key, "level": None}
        
        if key.startswith(cls.L1_PREFIX):
            result["level"] = "l1"
            if len(parts) >= 5:
                result["model_id"] = parts[2]
                result["version"] = int(parts[3].replace("v", ""))
                result["input_hash"] = parts[4]
        elif key.startswith(cls.L2_PREFIX):
            result["level"] = "l2"
            if len(parts) >= 5:
                result["model_id"] = parts[2]
                result["version"] = int(parts[3].replace("v", ""))
                result["input_hash"] = parts[4]
        elif key.startswith(cls.L3_PREFIX):
            result["level"] = "l3"
            if len(parts) >= 6:
                result["model_id"] = parts[2]
                result["version"] = int(parts[3].replace("v", ""))
                result["symbol"] = parts[4]
                result["date"] = parts[5]
        
        return result
