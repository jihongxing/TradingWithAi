"""
数据契约基础类 / Data Contract Base Classes

提供序列化/反序列化的通用功能
Provides common serialization/deserialization functionality
"""
from dataclasses import asdict, fields
from datetime import datetime
from typing import TypeVar, Type, Dict, Any, get_type_hints, Union, get_origin, get_args
import json

T = TypeVar('T', bound='SerializableMixin')


class SerializableMixin:
    """
    序列化混入类 / Serialization Mixin
    
    用途: 为数据契约提供 JSON 序列化能力
    Purpose: Provide JSON serialization capability for data contracts
    
    Methods:
        to_dict(): 转换为字典 / Convert to dictionary
        to_json(): 序列化为JSON字符串 / Serialize to JSON string
        from_dict(): 从字典创建实例 / Create instance from dictionary
        from_json(): 从JSON字符串创建实例 / Create instance from JSON string
    """
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        
        处理 datetime 类型转换为 ISO 8601 格式
        Handles datetime conversion to ISO 8601 format
        
        Returns:
            Dict[str, Any]: 包含所有字段的字典 / Dictionary containing all fields
        """
        result = asdict(self)
        for key, value in result.items():
            if isinstance(value, datetime):
                # 转换为ISO 8601格式 / Convert to ISO 8601 format
                result[key] = value.isoformat()
        return result
    
    def to_json(self) -> str:
        """
        序列化为 JSON 字符串 / Serialize to JSON string
        
        Returns:
            str: JSON格式字符串 / JSON formatted string
        """
        return json.dumps(self.to_dict(), ensure_ascii=False)
    
    @classmethod
    def from_dict(cls: Type[T], data: Dict[str, Any]) -> T:
        """
        从字典创建实例 / Create instance from dictionary
        
        自动处理 datetime 字段的解析
        Automatically handles datetime field parsing
        
        Args:
            data: 包含字段数据的字典 / Dictionary containing field data
            
        Returns:
            T: 数据契约实例 / Data contract instance
        """
        # 获取字段类型信息 / Get field type information
        field_types = {f.name: f.type for f in fields(cls)}
        type_hints = get_type_hints(cls)
        
        processed = {}
        for key, value in data.items():
            if key in field_types:
                field_type = type_hints.get(key, field_types[key])
                
                # 处理Optional类型 / Handle Optional types
                origin = get_origin(field_type)
                if origin is Union:
                    args = get_args(field_type)
                    # 获取非None的类型 / Get non-None type
                    field_type = next((a for a in args if a is not type(None)), field_type)
                
                # 处理datetime类型 / Handle datetime type
                if field_type == datetime and isinstance(value, str):
                    processed[key] = datetime.fromisoformat(value)
                else:
                    processed[key] = value
        
        return cls(**processed)
    
    @classmethod
    def from_json(cls: Type[T], json_str: str) -> T:
        """
        从 JSON 字符串创建实例 / Create instance from JSON string
        
        Args:
            json_str: JSON格式字符串 / JSON formatted string
            
        Returns:
            T: 数据契约实例 / Data contract instance
        """
        return cls.from_dict(json.loads(json_str))
