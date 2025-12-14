"""
智能体框架主服务 / Agent Framework Main Service

提供智能体框架的统一入口点。
Provides unified entry point for agent framework.
"""

import logging
from typing import Any, Dict, List, Optional

from src.services.agent_framework.agents.manager import AgentManager
from src.services.agent_framework.audit.service import AuditService
from src.services.agent_framework.coordinator.service import CoordinatorService
from src.services.agent_framework.models import (
    AgentConfig,
    AgentMessage,
    AgentType,
    DecisionChain,
    DecisionRecord,
    DecisionState,
)
from src.services.agent_framework.monitoring.metrics import (
    AlertManager,
    HealthChecker,
    MetricsCollector,
)
from src.services.agent_framework.tracker.service import DecisionTracker

logger = logging.getLogger(__name__)


class AgentFrameworkService:
    """
    智能体框架服务 / Agent Framework Service
    
    整合所有智能体框架组件的主服务。
    Main service integrating all agent framework components.
    
    Attributes:
        agent_manager: 智能体管理器 / Agent manager
        coordinator: 协调器 / Coordinator
        decision_tracker: 决策追踪器 / Decision tracker
        audit_service: 审计服务 / Audit service
        metrics_collector: 指标收集器 / Metrics collector
    """
    
    def __init__(
        self,
        redis_client: Any = None,
        db_session: Any = None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        初始化智能体框架服务 / Initialize agent framework service
        
        Args:
            redis_client: Redis客户端 / Redis client
            db_session: 数据库会话 / Database session
            config: 配置参数 / Configuration parameters
        """
        self._config = config or {}
        
        # 初始化协调器 / Initialize coordinator
        self._coordinator = CoordinatorService(
            redis_client=redis_client,
            on_failure_callback=self._on_message_failure,
        )
        
        # 初始化智能体管理器 / Initialize agent manager
        self._agent_manager = AgentManager(coordinator=self._coordinator)
        
        # 初始化决策追踪器 / Initialize decision tracker
        self._decision_tracker = DecisionTracker()
        
        # 初始化审计服务 / Initialize audit service
        self._audit_service = AuditService()
        
        # 初始化监控组件 / Initialize monitoring components
        self._metrics_collector = MetricsCollector()
        self._health_checker = HealthChecker(
            agent_manager=self._agent_manager,
            coordinator=self._coordinator,
        )
        self._alert_manager = AlertManager(
            metrics_collector=self._metrics_collector,
            on_alert=self._on_alert,
        )
        
        logger.info("Agent framework service initialized")
    
    @property
    def agent_manager(self) -> AgentManager:
        """获取智能体管理器 / Get agent manager"""
        return self._agent_manager
    
    @property
    def coordinator(self) -> CoordinatorService:
        """获取协调器 / Get coordinator"""
        return self._coordinator
    
    @property
    def decision_tracker(self) -> DecisionTracker:
        """获取决策追踪器 / Get decision tracker"""
        return self._decision_tracker
    
    @property
    def audit_service(self) -> AuditService:
        """获取审计服务 / Get audit service"""
        return self._audit_service
    
    @property
    def metrics_collector(self) -> MetricsCollector:
        """获取指标收集器 / Get metrics collector"""
        return self._metrics_collector
    
    async def register_agent(self, config: AgentConfig) -> str:
        """
        注册智能体 / Register agent
        
        Args:
            config: 智能体配置 / Agent configuration
            
        Returns:
            智能体ID / Agent ID
        """
        agent_id = await self._agent_manager.register(config)
        self._metrics_collector.set_gauge(
            "active_agents",
            len(await self._agent_manager.list_agents())
        )
        return agent_id
    
    async def deploy_agent(self, agent_id: str) -> bool:
        """
        部署智能体 / Deploy agent
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            是否成功 / Whether successful
        """
        return await self._agent_manager.deploy(agent_id)
    
    async def process_signal(self, signal: Dict[str, Any]) -> str:
        """
        处理信号 / Process signal
        
        将信号通过智能体链处理。
        Process signal through agent chain.
        
        Args:
            signal: 信号数据 / Signal data
            
        Returns:
            决策链ID / Decision chain ID
        """
        import uuid
        from datetime import datetime
        
        # 开始决策链 / Start decision chain
        chain_id = await self._decision_tracker.start_chain(signal)
        
        # 创建消息 / Create message
        message = AgentMessage(
            message_id=str(uuid.uuid4()),
            source_agent="framework",
            target_agent="signal_agent",
            message_type="signal",
            payload=signal,
            correlation_id=chain_id,
            timestamp=datetime.utcnow(),
        )
        
        # 路由到信号智能体 / Route to signal agent
        try:
            await self._coordinator.route(message)
            logger.info(f"Signal routed to agent chain, chain_id={chain_id}")
        except Exception as e:
            logger.error(f"Failed to route signal: {e}")
            await self._decision_tracker.complete_chain(
                chain_id,
                DecisionState.FAILED
            )
        
        return chain_id
    
    async def get_decision_chain(self, chain_id: str) -> Optional[DecisionChain]:
        """
        获取决策链 / Get decision chain
        
        Args:
            chain_id: 决策链ID / Decision chain ID
            
        Returns:
            决策链或None / Decision chain or None
        """
        return await self._decision_tracker.get_chain(chain_id)
    
    async def get_health(self) -> Dict[str, Any]:
        """
        获取健康状态 / Get health status
        
        Returns:
            健康状态信息 / Health status information
        """
        return await self._health_checker.check_health()
    
    async def get_metrics(self) -> Dict[str, Any]:
        """
        获取指标 / Get metrics
        
        Returns:
            指标数据 / Metrics data
        """
        return self._metrics_collector.get_metrics_dict()
    
    async def check_alerts(self) -> List[Dict[str, Any]]:
        """
        检查告警 / Check alerts
        
        Returns:
            告警列表 / List of alerts
        """
        return await self._alert_manager.check_alerts()
    
    async def _on_message_failure(
        self,
        target_agent: str,
        message: AgentMessage,
        error: Exception
    ) -> None:
        """
        消息失败回调 / Message failure callback
        
        Args:
            target_agent: 目标智能体 / Target agent
            message: 失败的消息 / Failed message
            error: 错误 / Error
        """
        logger.error(
            f"Message delivery failed: target={target_agent}, "
            f"message_id={message.message_id}, error={error}"
        )
        
        self._metrics_collector.increment_counter(
            "agent_messages_failed",
            labels={"agent_id": target_agent}
        )
        
        # 记录到审计 / Record to audit
        record = DecisionRecord(
            correlation_id=message.correlation_id,
            agent_id=target_agent,
            agent_type=AgentType.SIGNAL,
            input_data=message.payload,
            state=DecisionState.FAILED,
            reason=str(error),
        )
        await self._audit_service.record(record)
    
    async def _on_alert(self, alert: Dict[str, Any]) -> None:
        """
        告警回调 / Alert callback
        
        Args:
            alert: 告警信息 / Alert information
        """
        logger.warning(f"Alert triggered: {alert}")
        # 这里可以添加通知逻辑 / Notification logic can be added here
    
    async def close(self) -> None:
        """
        关闭服务 / Close service
        
        清理所有资源。
        Clean up all resources.
        """
        await self._agent_manager.close()
        await self._coordinator.close()
        logger.info("Agent framework service closed")


# 创建默认服务实例 / Create default service instance
_default_service: Optional[AgentFrameworkService] = None


def get_agent_framework_service() -> AgentFrameworkService:
    """
    获取智能体框架服务实例 / Get agent framework service instance
    
    Returns:
        服务实例 / Service instance
    """
    global _default_service
    if _default_service is None:
        _default_service = AgentFrameworkService()
    return _default_service


async def init_agent_framework_service(
    redis_client: Any = None,
    db_session: Any = None,
    config: Optional[Dict[str, Any]] = None
) -> AgentFrameworkService:
    """
    初始化智能体框架服务 / Initialize agent framework service
    
    Args:
        redis_client: Redis客户端 / Redis client
        db_session: 数据库会话 / Database session
        config: 配置参数 / Configuration parameters
        
    Returns:
        服务实例 / Service instance
    """
    global _default_service
    _default_service = AgentFrameworkService(
        redis_client=redis_client,
        db_session=db_session,
        config=config,
    )
    return _default_service
