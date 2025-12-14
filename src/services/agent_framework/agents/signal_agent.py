"""
信号智能体实现 / Signal Agent Implementation

负责接收模型预测并生成交易信号。
Responsible for receiving model predictions and generating trading signals.
"""

import logging
from datetime import datetime
from typing import Any, Dict, Optional
import uuid

from src.services.agent_framework.agents.base import BaseAgent
from src.services.agent_framework.exceptions import (
    AgentErrorCode,
    ProcessingError,
)
from src.services.agent_framework.models import (
    AgentConfig,
    AgentMessage,
    AgentType,
)

logger = logging.getLogger(__name__)


class SignalAgent(BaseAgent):
    """
    信号智能体 / Signal Agent
    
    处理模型预测信号，进行信号解析和增强。
    Process model prediction signals, perform signal parsing and enhancement.
    
    Attributes:
        config: 智能体配置 / Agent configuration
        model_service: 模型服务(可选) / Model service (optional)
    """
    
    def __init__(
        self,
        config: AgentConfig,
        model_service: Any = None
    ):
        """
        初始化信号智能体 / Initialize signal agent
        
        Args:
            config: 智能体配置 / Agent configuration
            model_service: 模型服务实例 / Model service instance
        """
        super().__init__(config)
        self._model_service = model_service
        
        # 信号增强配置 / Signal enhancement configuration
        self._min_confidence = config.parameters.get("min_confidence", 0.3)
        self._min_strength = config.parameters.get("min_strength", 0.1)
        self._enhancement_enabled = config.parameters.get("enhancement_enabled", True)
    
    async def _process_impl(self, message: AgentMessage) -> AgentMessage:
        """
        处理实现 / Processing implementation
        
        解析和增强信号消息。
        Parse and enhance signal message.
        
        Args:
            message: 输入消息 / Input message
            
        Returns:
            处理后的消息 / Processed message
        """
        payload = message.payload
        
        # 验证信号数据 / Validate signal data
        self._validate_signal(payload)
        
        # 解析信号 / Parse signal
        parsed_signal = self._parse_signal(payload)
        
        # 增强信号 / Enhance signal
        if self._enhancement_enabled:
            enhanced_signal = await self._enhance_signal(parsed_signal)
        else:
            enhanced_signal = parsed_signal
        
        # 检查信号质量 / Check signal quality
        if not self._check_signal_quality(enhanced_signal):
            logger.warning(
                f"Signal quality check failed for {enhanced_signal.get('symbol')}"
            )
            enhanced_signal["quality_passed"] = False
        else:
            enhanced_signal["quality_passed"] = True
        
        # 构建输出消息 / Build output message
        output_message = AgentMessage(
            message_id=str(uuid.uuid4()),
            source_agent=self.agent_id,
            target_agent=self._get_next_agent(),
            message_type="risk_check",
            payload=enhanced_signal,
            correlation_id=message.correlation_id,
            timestamp=datetime.utcnow(),
            metadata={
                "processed_by": self.agent_id,
                "processing_time": datetime.utcnow().isoformat(),
            },
        )
        
        logger.debug(
            f"Signal agent processed signal for {enhanced_signal.get('symbol')}: "
            f"direction={enhanced_signal.get('direction')}, "
            f"confidence={enhanced_signal.get('confidence')}"
        )
        
        return output_message
    
    def _validate_signal(self, payload: Dict[str, Any]) -> None:
        """
        验证信号数据 / Validate signal data
        
        验证信号数据的完整性。
        Validate signal data completeness.
        
        Args:
            payload: 信号数据 / Signal data
            
        Raises:
            ProcessingError: 验证失败 / Validation failed
        """
        required_fields = ["symbol", "direction", "confidence"]
        missing_fields = [f for f in required_fields if f not in payload]
        
        if missing_fields:
            raise ProcessingError(
                message=f"Missing required fields: {missing_fields}",
                code=AgentErrorCode.INVALID_INPUT,
                agent_id=self.agent_id,
                details={"missing_fields": missing_fields},
            )
        
        # 验证direction / Validate direction
        direction = payload.get("direction")
        if direction not in [-1, 0, 1]:
            raise ProcessingError(
                message=f"Invalid direction value: {direction}",
                code=AgentErrorCode.INVALID_INPUT,
                agent_id=self.agent_id,
                details={"direction": direction},
            )
        
        # 验证confidence / Validate confidence
        confidence = payload.get("confidence")
        if not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            raise ProcessingError(
                message=f"Invalid confidence value: {confidence}",
                code=AgentErrorCode.INVALID_INPUT,
                agent_id=self.agent_id,
                details={"confidence": confidence},
            )
    
    def _parse_signal(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        解析信号 / Parse signal
        
        将原始信号数据解析为标准格式。
        Parse raw signal data into standard format.
        
        Args:
            payload: 原始信号数据 / Raw signal data
            
        Returns:
            解析后的信号 / Parsed signal
        """
        return {
            "symbol": payload.get("symbol"),
            "timestamp": payload.get("timestamp", datetime.utcnow().isoformat()),
            "direction": payload.get("direction"),
            "strength": payload.get("strength", abs(payload.get("direction", 0))),
            "confidence": payload.get("confidence"),
            "model_id": payload.get("model_id", "unknown"),
            "model_version": payload.get("model_version", "unknown"),
            "features": payload.get("features", {}),
            "metadata": payload.get("metadata", {}),
        }
    
    async def _enhance_signal(self, signal: Dict[str, Any]) -> Dict[str, Any]:
        """
        增强信号 / Enhance signal
        
        使用模型服务增强信号数据。
        Enhance signal data using model service.
        
        Args:
            signal: 原始信号 / Original signal
            
        Returns:
            增强后的信号 / Enhanced signal
        """
        enhanced = signal.copy()
        
        # 如果有模型服务，获取额外特征 / Get additional features if model service available
        if self._model_service:
            try:
                additional_features = await self._model_service.get_features(
                    signal["symbol"],
                    signal["timestamp"]
                )
                enhanced["features"].update(additional_features)
            except Exception as e:
                logger.warning(f"Failed to get additional features: {e}")
        
        # 计算信号强度调整 / Calculate signal strength adjustment
        confidence = enhanced.get("confidence", 0)
        strength = enhanced.get("strength", 0)
        
        # 基于置信度调整强度 / Adjust strength based on confidence
        adjusted_strength = strength * confidence
        enhanced["adjusted_strength"] = adjusted_strength
        
        # 添加增强标记 / Add enhancement marker
        enhanced["enhanced"] = True
        enhanced["enhancement_time"] = datetime.utcnow().isoformat()
        
        return enhanced
    
    def _check_signal_quality(self, signal: Dict[str, Any]) -> bool:
        """
        检查信号质量 / Check signal quality
        
        检查信号是否满足最低质量要求。
        Check if signal meets minimum quality requirements.
        
        Args:
            signal: 信号数据 / Signal data
            
        Returns:
            是否通过质量检查 / Whether quality check passed
        """
        confidence = signal.get("confidence", 0)
        strength = signal.get("strength", 0)
        
        if confidence < self._min_confidence:
            return False
        
        if abs(strength) < self._min_strength:
            return False
        
        return True
    
    def _get_next_agent(self) -> str:
        """
        获取下一个智能体 / Get next agent
        
        获取决策链中的下一个智能体ID。
        Get next agent ID in decision chain.
        
        Returns:
            下一个智能体ID / Next agent ID
        """
        # 默认路由到风控智能体 / Default route to risk agent
        output_channels = self._config.output_channels
        if output_channels:
            return output_channels[0]
        return "risk_agent"
