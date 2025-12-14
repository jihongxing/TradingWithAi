"""
执行智能体实现 / Execution Agent Implementation

负责将通过风控的信号转化为订单指令。
Responsible for converting risk-approved signals into order instructions.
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


class ExecutionAgent(BaseAgent):
    """
    执行智能体 / Execution Agent
    
    生成订单指令并提交到订单服务。
    Generate order instructions and submit to order service.
    
    Attributes:
        config: 智能体配置 / Agent configuration
        order_service: 订单服务(可选) / Order service (optional)
    """
    
    def __init__(
        self,
        config: AgentConfig,
        order_service: Any = None
    ):
        """
        初始化执行智能体 / Initialize execution agent
        
        Args:
            config: 智能体配置 / Agent configuration
            order_service: 订单服务实例 / Order service instance
        """
        super().__init__(config)
        self._order_service = order_service
        
        # 执行配置 / Execution configuration
        self._default_strategy = config.parameters.get("default_strategy", "market")
        self._slippage_tolerance = config.parameters.get("slippage_tolerance", 0.001)
        self._min_order_size = config.parameters.get("min_order_size", 0.01)
    
    async def _process_impl(self, message: AgentMessage) -> AgentMessage:
        """
        处理实现 / Processing implementation
        
        生成并提交订单。
        Generate and submit order.
        
        Args:
            message: 输入消息 / Input message
            
        Returns:
            处理后的消息 / Processed message
        """
        payload = message.payload
        
        # 验证输入 / Validate input
        if not payload.get("passed", False):
            raise ProcessingError(
                message="Signal not approved by risk agent",
                code=AgentErrorCode.INVALID_INPUT,
                agent_id=self.agent_id,
                details={"reason": payload.get("reason", "Unknown")},
            )
        
        signal = payload.get("signal", {})
        adjusted_size = payload.get("adjusted_size", 0)
        
        # 检查最小订单大小 / Check minimum order size
        if abs(adjusted_size) < self._min_order_size:
            logger.info(
                f"Order size {adjusted_size} below minimum {self._min_order_size}, skipping"
            )
            return self._create_skip_message(message, "Order size below minimum")
        
        # 选择执行策略 / Select execution strategy
        execution_strategy = self._select_execution_strategy(signal, adjusted_size)
        
        # 生成订单 / Generate order
        order = self._generate_order(signal, adjusted_size, execution_strategy)
        
        # 提交订单 / Submit order
        if self._order_service:
            try:
                order_result = await self._order_service.submit(order)
                order["order_id"] = order_result.get("order_id", order["order_id"])
                order["status"] = order_result.get("status", "submitted")
            except Exception as e:
                logger.error(f"Failed to submit order: {e}")
                order["status"] = "failed"
                order["error"] = str(e)
        else:
            order["status"] = "simulated"
        
        # 构建输出消息 / Build output message
        output_payload = {
            "order": order,
            "signal": signal,
            "execution_strategy": execution_strategy,
            "metadata": {
                "execution_agent_id": self.agent_id,
                "execution_time": datetime.utcnow().isoformat(),
            },
        }
        
        output_message = AgentMessage(
            message_id=str(uuid.uuid4()),
            source_agent=self.agent_id,
            target_agent=self._get_next_agent(),
            message_type="order_submitted",
            payload=output_payload,
            correlation_id=message.correlation_id,
            timestamp=datetime.utcnow(),
            metadata={
                "processed_by": self.agent_id,
                "order_id": order["order_id"],
            },
        )
        
        logger.info(
            f"Generated order for {signal.get('symbol')}: "
            f"side={order['side']}, quantity={order['quantity']}, "
            f"strategy={execution_strategy}"
        )
        
        return output_message
    
    def _select_execution_strategy(
        self,
        signal: Dict[str, Any],
        size: float
    ) -> str:
        """
        选择执行策略 / Select execution strategy
        
        根据信号特征选择最佳执行策略。
        Select best execution strategy based on signal characteristics.
        
        Args:
            signal: 信号数据 / Signal data
            size: 订单大小 / Order size
            
        Returns:
            执行策略名称 / Execution strategy name
        """
        urgency = signal.get("urgency", "medium")
        confidence = signal.get("confidence", 0.5)
        
        # 高紧急度使用市价单 / High urgency uses market order
        if urgency == "high" or confidence > 0.8:
            return "market"
        
        # 大订单使用TWAP / Large orders use TWAP
        if abs(size) > 0.05:
            return "twap"
        
        # 中等紧急度使用限价单 / Medium urgency uses limit order
        if urgency == "medium":
            return "limit"
        
        # 低紧急度使用VWAP / Low urgency uses VWAP
        return "vwap"
    
    def _generate_order(
        self,
        signal: Dict[str, Any],
        size: float,
        strategy: str
    ) -> Dict[str, Any]:
        """
        生成订单 / Generate order
        
        根据信号和策略生成订单。
        Generate order based on signal and strategy.
        
        Args:
            signal: 信号数据 / Signal data
            size: 订单大小 / Order size
            strategy: 执行策略 / Execution strategy
            
        Returns:
            订单数据 / Order data
        """
        direction = signal.get("direction", 0)
        symbol = signal.get("symbol", "")
        
        # 确定买卖方向 / Determine buy/sell side
        if direction > 0:
            side = "buy"
        elif direction < 0:
            side = "sell"
        else:
            side = "hold"
        
        # 计算数量 / Calculate quantity
        quantity = abs(size)
        
        # 确定订单类型 / Determine order type
        if strategy in ("market", "twap", "vwap"):
            order_type = "market"
            price = None
        else:
            order_type = "limit"
            # 使用当前价格加滑点 / Use current price with slippage
            current_price = signal.get("current_price", signal.get("close", 0))
            if side == "buy":
                price = current_price * (1 + self._slippage_tolerance)
            else:
                price = current_price * (1 - self._slippage_tolerance)
        
        order = {
            "order_id": str(uuid.uuid4()),
            "symbol": symbol,
            "side": side,
            "order_type": order_type,
            "quantity": quantity,
            "price": price,
            "time_in_force": "day",
            "execution_strategy": strategy,
            "signal_id": signal.get("signal_id", ""),
            "model_id": signal.get("model_id", ""),
            "model_version": signal.get("model_version", ""),
            "created_at": datetime.utcnow().isoformat(),
            "metadata": {
                "confidence": signal.get("confidence", 0),
                "strength": signal.get("strength", 0),
            },
        }
        
        return order
    
    def _create_skip_message(
        self,
        original_message: AgentMessage,
        reason: str
    ) -> AgentMessage:
        """
        创建跳过消息 / Create skip message
        
        当订单被跳过时创建响应消息。
        Create response message when order is skipped.
        
        Args:
            original_message: 原始消息 / Original message
            reason: 跳过原因 / Skip reason
            
        Returns:
            跳过消息 / Skip message
        """
        return AgentMessage(
            message_id=str(uuid.uuid4()),
            source_agent=self.agent_id,
            target_agent=original_message.source_agent,
            message_type="order_skipped",
            payload={
                "skipped": True,
                "reason": reason,
                "signal": original_message.payload.get("signal", {}),
            },
            correlation_id=original_message.correlation_id,
            timestamp=datetime.utcnow(),
            metadata={
                "processed_by": self.agent_id,
            },
        )
    
    def _get_next_agent(self) -> str:
        """
        获取下一个智能体 / Get next agent
        
        获取决策链中的下一个智能体ID。
        Get next agent ID in decision chain.
        
        Returns:
            下一个智能体ID / Next agent ID
        """
        output_channels = self._config.output_channels
        if output_channels:
            return output_channels[0]
        return "order_service"
