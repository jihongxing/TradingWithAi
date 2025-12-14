"""
智能体配置序列化 / Agent Configuration Serialization

提供智能体配置的序列化和反序列化功能。
Provides serialization and deserialization for agent configurations.
"""

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from src.services.agent_framework.exceptions import (
    AgentErrorCode,
    ValidationError,
)
from src.services.agent_framework.models import AgentConfig, AgentType


@dataclass
class AgentPackage:
    """
    智能体配置打包格式 / Agent Configuration Package Format
    
    用于序列化和反序列化智能体配置。
    Used for serializing and deserializing agent configurations.
    
    Attributes:
        agent_id: 智能体唯一标识 / Unique agent identifier
        agent_type: 智能体类型 / Agent type
        name: 智能体名称 / Agent name
        description: 智能体描述 / Agent description
        input_channels: 输入通道列表 / List of input channels
        output_channels: 输出通道列表 / List of output channels
        timeout_ms: 处理超时时间(毫秒) / Processing timeout in milliseconds
        retry_count: 重试次数 / Number of retries
        parameters: 自定义参数 / Custom parameters
        custom_code: 自定义代码(用于自定义智能体) / Custom code (for custom agents)
        code_checksum: 代码校验和 / Code checksum
        dependencies: 依赖信息 / Dependency information
    """
    agent_id: str
    agent_type: str
    name: str
    description: str = ""
    input_channels: List[str] = field(default_factory=list)
    output_channels: List[str] = field(default_factory=list)
    timeout_ms: int = 5000
    retry_count: int = 3
    parameters: Dict[str, Any] = field(default_factory=dict)
    custom_code: str = ""
    code_checksum: str = ""
    dependencies: Dict[str, str] = field(default_factory=dict)
    
    def to_json(self) -> str:
        """
        序列化为JSON / Serialize to JSON
        
        将配置序列化为JSON字符串。
        Serialize configuration to JSON string.
        
        Returns:
            JSON字符串 / JSON string
        """
        return json.dumps({
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "name": self.name,
            "description": self.description,
            "input_channels": self.input_channels,
            "output_channels": self.output_channels,
            "timeout_ms": self.timeout_ms,
            "retry_count": self.retry_count,
            "parameters": self.parameters,
            "custom_code": self.custom_code,
            "code_checksum": self.code_checksum,
            "dependencies": self.dependencies,
        }, indent=2, ensure_ascii=False)
    
    @classmethod
    def from_json(cls, json_str: str) -> "AgentPackage":
        """
        从JSON反序列化 / Deserialize from JSON
        
        从JSON字符串反序列化配置。
        Deserialize configuration from JSON string.
        
        Args:
            json_str: JSON字符串 / JSON string
            
        Returns:
            AgentPackage实例 / AgentPackage instance
            
        Raises:
            ValidationError: JSON解析失败 / JSON parsing failed
        """
        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            raise ValidationError(
                message=f"Invalid JSON format: {str(e)}",
                code=AgentErrorCode.INVALID_CONFIG,
                details={"error": str(e)},
            )
        
        return cls(
            agent_id=data.get("agent_id", ""),
            agent_type=data.get("agent_type", ""),
            name=data.get("name", ""),
            description=data.get("description", ""),
            input_channels=data.get("input_channels", []),
            output_channels=data.get("output_channels", []),
            timeout_ms=data.get("timeout_ms", 5000),
            retry_count=data.get("retry_count", 3),
            parameters=data.get("parameters", {}),
            custom_code=data.get("custom_code", ""),
            code_checksum=data.get("code_checksum", ""),
            dependencies=data.get("dependencies", {}),
        )
    
    def validate_checksum(self) -> bool:
        """
        验证代码校验和 / Validate code checksum
        
        验证自定义代码的校验和是否正确。
        Validate if custom code checksum is correct.
        
        Returns:
            校验和是否有效 / Whether checksum is valid
        """
        if not self.custom_code:
            return True
        computed = hashlib.sha256(self.custom_code.encode()).hexdigest()
        return computed == self.code_checksum
    
    def compute_checksum(self) -> str:
        """
        计算代码校验和 / Compute code checksum
        
        计算自定义代码的SHA256校验和。
        Compute SHA256 checksum of custom code.
        
        Returns:
            校验和字符串 / Checksum string
        """
        if not self.custom_code:
            return ""
        return hashlib.sha256(self.custom_code.encode()).hexdigest()
    
    def update_checksum(self) -> None:
        """
        更新代码校验和 / Update code checksum
        
        重新计算并更新代码校验和。
        Recompute and update code checksum.
        """
        self.code_checksum = self.compute_checksum()
    
    def to_agent_config(self) -> AgentConfig:
        """
        转换为AgentConfig / Convert to AgentConfig
        
        将AgentPackage转换为AgentConfig。
        Convert AgentPackage to AgentConfig.
        
        Returns:
            AgentConfig实例 / AgentConfig instance
        """
        return AgentConfig(
            agent_id=self.agent_id,
            agent_type=AgentType(self.agent_type),
            name=self.name,
            description=self.description,
            input_channels=self.input_channels,
            output_channels=self.output_channels,
            timeout_ms=self.timeout_ms,
            retry_count=self.retry_count,
            parameters=self.parameters,
        )
    
    @classmethod
    def from_agent_config(
        cls,
        config: AgentConfig,
        custom_code: str = "",
        dependencies: Optional[Dict[str, str]] = None
    ) -> "AgentPackage":
        """
        从AgentConfig创建 / Create from AgentConfig
        
        从AgentConfig创建AgentPackage。
        Create AgentPackage from AgentConfig.
        
        Args:
            config: 智能体配置 / Agent configuration
            custom_code: 自定义代码 / Custom code
            dependencies: 依赖信息 / Dependency information
            
        Returns:
            AgentPackage实例 / AgentPackage instance
        """
        package = cls(
            agent_id=config.agent_id,
            agent_type=config.agent_type.value,
            name=config.name,
            description=config.description,
            input_channels=config.input_channels,
            output_channels=config.output_channels,
            timeout_ms=config.timeout_ms,
            retry_count=config.retry_count,
            parameters=config.parameters,
            custom_code=custom_code,
            dependencies=dependencies or {},
        )
        package.update_checksum()
        return package
    
    def validate(self) -> List[str]:
        """
        验证配置 / Validate configuration
        
        验证配置的完整性和有效性。
        Validate configuration completeness and validity.
        
        Returns:
            错误消息列表(空列表表示验证通过) / List of error messages (empty if valid)
        """
        errors = []
        
        # 验证必填字段 / Validate required fields
        if not self.agent_id:
            errors.append("agent_id is required")
        if not self.agent_type:
            errors.append("agent_type is required")
        if not self.name:
            errors.append("name is required")
        
        # 验证agent_type / Validate agent_type
        valid_types = [t.value for t in AgentType]
        if self.agent_type and self.agent_type not in valid_types:
            errors.append(f"agent_type must be one of: {valid_types}")
        
        # 验证timeout_ms / Validate timeout_ms
        if self.timeout_ms < 100:
            errors.append("timeout_ms must be at least 100")
        if self.timeout_ms > 60000:
            errors.append("timeout_ms must be at most 60000")
        
        # 验证retry_count / Validate retry_count
        if self.retry_count < 0:
            errors.append("retry_count must be non-negative")
        if self.retry_count > 10:
            errors.append("retry_count must be at most 10")
        
        # 验证自定义代码校验和 / Validate custom code checksum
        if self.custom_code and not self.validate_checksum():
            errors.append("code_checksum does not match custom_code")
        
        return errors


def serialize_config(config: AgentConfig) -> str:
    """
    序列化智能体配置 / Serialize agent configuration
    
    将AgentConfig序列化为JSON字符串。
    Serialize AgentConfig to JSON string.
    
    Args:
        config: 智能体配置 / Agent configuration
        
    Returns:
        JSON字符串 / JSON string
    """
    package = AgentPackage.from_agent_config(config)
    return package.to_json()


def deserialize_config(json_str: str) -> AgentConfig:
    """
    反序列化智能体配置 / Deserialize agent configuration
    
    从JSON字符串反序列化AgentConfig。
    Deserialize AgentConfig from JSON string.
    
    Args:
        json_str: JSON字符串 / JSON string
        
    Returns:
        AgentConfig实例 / AgentConfig instance
        
    Raises:
        ValidationError: 验证失败 / Validation failed
    """
    package = AgentPackage.from_json(json_str)
    errors = package.validate()
    if errors:
        raise ValidationError(
            message=f"Configuration validation failed: {'; '.join(errors)}",
            code=AgentErrorCode.SCHEMA_VALIDATION_FAILED,
            details={"errors": errors},
        )
    return package.to_agent_config()
