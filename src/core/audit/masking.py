"""
数据脱敏服务 / Data Masking Service

提供敏感数据脱敏功能
Provides sensitive data masking functionality
"""
import re
from typing import Any, Dict, List, Optional, Set

from .constants import SENSITIVE_FIELDS


# 默认脱敏规则 / Default masking rules
DEFAULT_MASK_PATTERNS = {
    "email": (r"([a-zA-Z0-9_.+-]+)@([a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+)", r"***@\2"),
    "phone": (r"\d{3}[-.]?\d{4}[-.]?\d{4}", "***-****-****"),
    "ip": (r"\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}", "***.***.***.***"),
    "card": (r"\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}", "****-****-****-****"),
}


class DataMaskingService:
    """
    数据脱敏服务 / Data masking service
    
    对敏感字段进行脱敏处理
    Masks sensitive fields in data
    """
    
    def __init__(
        self,
        sensitive_fields: Optional[Set[str]] = None,
        mask_patterns: Optional[Dict[str, tuple]] = None,
    ):
        """
        初始化脱敏服务 / Initialize masking service
        
        Args:
            sensitive_fields: 敏感字段列表 / List of sensitive fields
            mask_patterns: 脱敏模式 / Masking patterns
        """
        self._sensitive_fields = sensitive_fields or set(SENSITIVE_FIELDS)
        self._mask_patterns = mask_patterns or DEFAULT_MASK_PATTERNS
    
    def mask_value(self, value: str, field_name: Optional[str] = None) -> str:
        """
        脱敏单个值 / Mask single value
        
        Args:
            value: 原始值 / Original value
            field_name: 字段名 / Field name
        
        Returns:
            str: 脱敏后的值 / Masked value
        """
        if not value:
            return value
        
        # 如果是敏感字段，完全脱敏 / If sensitive field, fully mask
        if field_name and self._is_sensitive_field(field_name):
            return "***MASKED***"
        
        # 应用模式脱敏 / Apply pattern masking
        masked = value
        for pattern_name, (pattern, replacement) in self._mask_patterns.items():
            masked = re.sub(pattern, replacement, masked)
        
        return masked
    
    def mask_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        脱敏字典数据 / Mask dictionary data
        
        Args:
            data: 原始字典 / Original dictionary
        
        Returns:
            Dict[str, Any]: 脱敏后的字典 / Masked dictionary
        """
        if not data:
            return data
        
        masked = {}
        for key, value in data.items():
            if self._is_sensitive_field(key):
                masked[key] = "***MASKED***"
            elif isinstance(value, dict):
                masked[key] = self.mask_dict(value)
            elif isinstance(value, list):
                masked[key] = self.mask_list(value, key)
            elif isinstance(value, str):
                # 不对非敏感字段的值应用模式脱敏，除非明确需要
                # Don't apply pattern masking to non-sensitive field values unless explicitly needed
                masked[key] = value
            else:
                masked[key] = value
        
        return masked
    
    def mask_list(self, data: List[Any], field_name: Optional[str] = None) -> List[Any]:
        """
        脱敏列表数据 / Mask list data
        
        Args:
            data: 原始列表 / Original list
            field_name: 字段名 / Field name
        
        Returns:
            List[Any]: 脱敏后的列表 / Masked list
        """
        if not data:
            return data
        
        masked = []
        for item in data:
            if isinstance(item, dict):
                masked.append(self.mask_dict(item))
            elif isinstance(item, str):
                masked.append(self.mask_value(item, field_name))
            else:
                masked.append(item)
        
        return masked
    
    def _is_sensitive_field(self, field_name: str) -> bool:
        """
        检查是否为敏感字段 / Check if field is sensitive
        
        Args:
            field_name: 字段名 / Field name
        
        Returns:
            bool: 是否敏感 / Whether sensitive
        """
        field_lower = field_name.lower()
        return any(
            sensitive in field_lower
            for sensitive in self._sensitive_fields
        )
    
    def add_sensitive_field(self, field_name: str) -> None:
        """
        添加敏感字段 / Add sensitive field
        
        Args:
            field_name: 字段名 / Field name
        """
        self._sensitive_fields.add(field_name.lower())
    
    def add_mask_pattern(self, name: str, pattern: str, replacement: str) -> None:
        """
        添加脱敏模式 / Add masking pattern
        
        Args:
            name: 模式名称 / Pattern name
            pattern: 正则表达式 / Regex pattern
            replacement: 替换值 / Replacement value
        """
        self._mask_patterns[name] = (pattern, replacement)


# 全局脱敏服务实例 / Global masking service instance
masking_service = DataMaskingService()
