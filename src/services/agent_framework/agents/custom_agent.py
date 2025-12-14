"""
自定义智能体实现 / Custom Agent Implementation

支持用户自定义处理逻辑的智能体。
Agent that supports user-defined processing logic.
"""

import logging
from datetime import datetime
from typing import Any, Dict, Optional
import uuid

from src.services.agent_framework.agents.base import BaseAgent
from src.services.agent_framework.exceptions import (
    AgentErrorCode,
    ProcessingError,
    SandboxError,
)
from src.services.agent_framework.models import (
    AgentConfig,
    AgentMessage,
)
from src.services.agent_framework.sandbox.executor import SandboxConfig, SandboxExecutor

logger = logging.getLogger(__name__)


class CustomAgent(BaseAgent):
    """
    自定义智能体 / Custom Agent
    
    在沙箱环境中执行用户自定义代码。
    Execute user-defined code in sandbox environment.
    
    Attributes:
        config: 智能体配置 / Agent configuration
        sandbox: 沙箱执行器 / Sandbox executor
        custom_code: 自定义代码 / Custom code
    """
    
    def __init__(
        self,
        config: AgentConfig,
        custom_code: Optional[str] = None,
        sandbox_config: Optional[SandboxConfig] = None
    ):
        """
        初始化自定义智能体 / Initialize custom agent
        
        Args:
            config: 智能体配置 / Agent configuration
            custom_code: 自定义代码 / Custom code
            sandbox_config: 沙箱配置 / Sandbox configuration
        """
        super().__init__(config)
        
        self._custom_code = custom_code or config.parameters.get("custom_code", "")
        self._function_name = config.parameters.get("function_name", "process")
        self._fallback_enabled = config.parameters.get("fallback_enabled", True)
        
        # 初始化沙箱 / Initialize sandbox
        self._sandbox = SandboxExecutor(sandbox_config)
        
        # 验证代码 / Validate code
        if self._custom_code:
            errors = self._sandbox.validate_code(self._custom_code)
            if errors:
                logger.warning(f"Custom code validation warnings: {errors}")
    
    async def _process_impl(self, message: AgentMessage) -> AgentMessage:
        """
        处理实现 / Processing implementation
        
        在沙箱中执行自定义代码。
        Execute custom code in sandbox.
        
        Args:
            message: 输入消息 / Input message
            
        Returns:
            处理后的消息 / Processed message
        """
        if not self._custom_code:
            return self._default_process(message)
        
        try:
            # 准备输入数据 / Prepare input data
            input_data = {
                "message_id": message.message_id,
                "source_agent": message.source_agent,
                "message_type": message.message_type,
                "payload": message.payload,
                "correlation_id": message.correlation_id,
                "metadata": message.metadata,
            }
            
            # 在沙箱中执行 / Execute in sandbox
            result = await self._sandbox.execute(
                code=self._custom_code,
                function_name=self._function_name,
                args=(input_data,),
            )
            
            # 验证结果 / Validate result
            if not isinstance(result, dict):
                raise ProcessingError(
                    message="Custom code must return a dictionary",
                    code=AgentErrorCode.INVALID_INPUT,
                    agent_id=self.agent_id,
                )
            
            # 构建输出消息 / Build output message
            output_message = AgentMessage(
                message_id=str(uuid.uuid4()),
                source_agent=self.agent_id,
                target_agent=result.get("target_agent", self._get_next_agent()),
                message_type=result.get("message_type", "custom_processed"),
                payload=result.get("payload", {}),
                correlation_id=message.correlation_id,
                timestamp=datetime.utcnow(),
                metadata={
                    "processed_by": self.agent_id,
                    "custom_agent": True,
                    **result.get("metadata", {}),
                },
            )
            
            logger.debug(f"Custom agent {self.agent_id} processed message successfully")
            return output_message
            
        except SandboxError as e:
            logger.error(f"Sandbox error in custom agent {self.agent_id}: {e}")
            
            if self._fallback_enabled:
                logger.info(f"Using fallback processing for agent {self.agent_id}")
                return self._default_process(message)
            
            raise ProcessingError(
                message=f"Custom code execution failed: {str(e)}",
                code=AgentErrorCode.PROCESSING_FAILED,
                agent_id=self.agent_id,
                details={"sandbox_error": e.to_dict()},
            )
        
        except Exception as e:
            logger.error(f"Error in custom agent {self.agent_id}: {e}")
            
            if self._fallback_enabled:
                logger.info(f"Using fallback processing for agent {self.agent_id}")
                return self._default_process(message)
            
            raise ProcessingError(
                message=f"Custom agent processing failed: {str(e)}",
                code=AgentErrorCode.PROCESSING_FAILED,
                agent_id=self.agent_id,
                details={"error": str(e)},
            )
    
    def _default_process(self, message: AgentMessage) -> AgentMessage:
        """
        默认处理 / Default processing
        
        当自定义代码不可用或失败时的回退处理。
        Fallback processing when custom code is unavailable or fails.
        
        Args:
            message: 输入消息 / Input message
            
        Returns:
            处理后的消息 / Processed message
        """
        return AgentMessage(
            message_id=str(uuid.uuid4()),
            source_agent=self.agent_id,
            target_agent=self._get_next_agent(),
            message_type="passthrough",
            payload=message.payload,
            correlation_id=message.correlation_id,
            timestamp=datetime.utcnow(),
            metadata={
                "processed_by": self.agent_id,
                "fallback": True,
            },
        )
    
    def _get_next_agent(self) -> str:
        """
        获取下一个智能体 / Get next agent
        
        Returns:
            下一个智能体ID / Next agent ID
        """
        output_channels = self._config.output_channels
        if output_channels:
            return output_channels[0]
        return ""
    
    def update_code(self, code: str) -> bool:
        """
        更新自定义代码 / Update custom code
        
        Args:
            code: 新的自定义代码 / New custom code
            
        Returns:
            是否成功更新 / Whether update was successful
        """
        errors = self._sandbox.validate_code(code)
        if errors:
            logger.error(f"Code validation failed: {errors}")
            return False
        
        self._custom_code = code
        logger.info(f"Updated custom code for agent {self.agent_id}")
        return True
    
    def get_code_checksum(self) -> str:
        """
        获取代码校验和 / Get code checksum
        
        Returns:
            代码校验和 / Code checksum
        """
        return self._sandbox.compute_checksum(self._custom_code)
