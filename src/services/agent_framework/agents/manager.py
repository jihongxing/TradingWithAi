"""
智能体管理器实现 / Agent Manager Implementation

负责智能体的注册、部署和生命周期管理。
Responsible for agent registration, deployment, and lifecycle management.
"""

import logging
from typing import Any, Dict, List, Optional, Type

from src.services.agent_framework.agents.base import BaseAgent
from src.services.agent_framework.coordinator.service import CoordinatorService
from src.services.agent_framework.exceptions import (
    AgentErrorCode,
    DeploymentError,
    ValidationError,
)
from src.services.agent_framework.interfaces import (
    AgentInterface,
    AgentManagerInterface,
)
from src.services.agent_framework.models import AgentConfig, AgentState, AgentType

logger = logging.getLogger(__name__)


class AgentManager(AgentManagerInterface):
    """
    智能体管理器 / Agent Manager
    
    管理智能体的完整生命周期。
    Manages the complete lifecycle of agents.
    
    Attributes:
        coordinator: 协调器服务 / Coordinator service
        agents: 已注册的智能体 / Registered agents
        configs: 智能体配置 / Agent configurations
    """
    
    def __init__(
        self,
        coordinator: Optional[CoordinatorService] = None,
        agent_factories: Optional[Dict[AgentType, Type[BaseAgent]]] = None
    ):
        """
        初始化智能体管理器 / Initialize agent manager
        
        Args:
            coordinator: 协调器服务实例 / Coordinator service instance
            agent_factories: 智能体工厂映射 / Agent factory mapping
        """
        self._coordinator = coordinator or CoordinatorService()
        self._agents: Dict[str, BaseAgent] = {}
        self._configs: Dict[str, AgentConfig] = {}
        self._agent_factories = agent_factories or {}
        self._deployed_agents: set = set()
    
    def register_factory(
        self,
        agent_type: AgentType,
        factory: Type[BaseAgent]
    ) -> None:
        """
        注册智能体工厂 / Register agent factory
        
        注册用于创建特定类型智能体的工厂类。
        Register factory class for creating specific agent types.
        
        Args:
            agent_type: 智能体类型 / Agent type
            factory: 工厂类 / Factory class
        """
        self._agent_factories[agent_type] = factory
        logger.info(f"Registered factory for agent type: {agent_type.value}")
    
    async def register(self, config: AgentConfig) -> str:
        """
        注册智能体 / Register agent
        
        验证并注册新的智能体配置。
        Validate and register a new agent configuration.
        
        Args:
            config: 智能体配置 / Agent configuration
            
        Returns:
            智能体ID / Agent ID
            
        Raises:
            ValidationError: 配置验证失败 / Configuration validation failed
        """
        # 验证配置 / Validate configuration
        errors = self._validate_config(config)
        if errors:
            raise ValidationError(
                message=f"Configuration validation failed: {'; '.join(errors)}",
                code=AgentErrorCode.SCHEMA_VALIDATION_FAILED,
                agent_id=config.agent_id,
                details={"errors": errors},
            )
        
        # 检查是否已存在 / Check if already exists
        if config.agent_id in self._configs:
            raise ValidationError(
                message=f"Agent {config.agent_id} already registered",
                code=AgentErrorCode.AGENT_ALREADY_EXISTS,
                agent_id=config.agent_id,
            )
        
        # 创建智能体实例 / Create agent instance
        agent = self._create_agent(config)
        
        # 注册配置和实例 / Register config and instance
        self._configs[config.agent_id] = config
        self._agents[config.agent_id] = agent
        
        # 注册通道 / Register channel
        channel = f"agent:{config.agent_id}"
        self._coordinator.register_agent_channel(config.agent_id, channel)
        
        logger.info(f"Registered agent: {config.agent_id} ({config.agent_type.value})")
        return config.agent_id
    
    async def deploy(self, agent_id: str) -> bool:
        """
        部署智能体 / Deploy agent
        
        部署已注册的智能体，建立通信通道。
        Deploy a registered agent and establish communication channels.
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            是否成功部署 / Whether deployment was successful
            
        Raises:
            DeploymentError: 部署失败 / Deployment failed
        """
        if agent_id not in self._agents:
            raise DeploymentError(
                message=f"Agent {agent_id} not found",
                code=AgentErrorCode.AGENT_NOT_FOUND,
                agent_id=agent_id,
            )
        
        if agent_id in self._deployed_agents:
            raise DeploymentError(
                message=f"Agent {agent_id} already deployed",
                code=AgentErrorCode.ALREADY_DEPLOYED,
                agent_id=agent_id,
            )
        
        agent = self._agents[agent_id]
        config = self._configs[agent_id]
        
        try:
            # 启动智能体 / Start agent
            await agent.start()
            
            # 订阅输入通道 / Subscribe to input channels
            for channel in config.input_channels:
                await self._coordinator.subscribe_agent(
                    agent_id,
                    agent.process
                )
            
            # 注册实例用于负载均衡 / Register instance for load balancing
            instance_id = f"{agent_id}_0"
            self._coordinator.register_agent_instance(agent_id, instance_id)
            
            self._deployed_agents.add(agent_id)
            logger.info(f"Deployed agent: {agent_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to deploy agent {agent_id}: {e}")
            raise DeploymentError(
                message=f"Failed to deploy agent: {str(e)}",
                code=AgentErrorCode.DEPLOYMENT_FAILED,
                agent_id=agent_id,
                details={"error": str(e)},
            )
    
    async def undeploy(self, agent_id: str) -> bool:
        """
        卸载智能体 / Undeploy agent
        
        卸载已部署的智能体。
        Undeploy a deployed agent.
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            是否成功卸载 / Whether undeployment was successful
            
        Raises:
            DeploymentError: 卸载失败 / Undeployment failed
        """
        if agent_id not in self._agents:
            raise DeploymentError(
                message=f"Agent {agent_id} not found",
                code=AgentErrorCode.AGENT_NOT_FOUND,
                agent_id=agent_id,
            )
        
        if agent_id not in self._deployed_agents:
            raise DeploymentError(
                message=f"Agent {agent_id} not deployed",
                code=AgentErrorCode.NOT_DEPLOYED,
                agent_id=agent_id,
            )
        
        agent = self._agents[agent_id]
        
        try:
            # 停止智能体 / Stop agent
            await agent.stop()
            
            # 注销实例 / Unregister instance
            instance_id = f"{agent_id}_0"
            self._coordinator.unregister_agent_instance(agent_id, instance_id)
            
            self._deployed_agents.discard(agent_id)
            logger.info(f"Undeployed agent: {agent_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to undeploy agent {agent_id}: {e}")
            raise DeploymentError(
                message=f"Failed to undeploy agent: {str(e)}",
                code=AgentErrorCode.DEPLOYMENT_FAILED,
                agent_id=agent_id,
                details={"error": str(e)},
            )
    
    async def get_agent(self, agent_id: str) -> Optional[AgentInterface]:
        """
        获取智能体实例 / Get agent instance
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            智能体实例或None / Agent instance or None
        """
        return self._agents.get(agent_id)
    
    async def list_agents(self) -> List[AgentConfig]:
        """
        列出所有智能体 / List all agents
        
        Returns:
            智能体配置列表 / List of agent configurations
        """
        return list(self._configs.values())
    
    async def get_agent_status(self, agent_id: str) -> Dict[str, Any]:
        """
        获取智能体状态 / Get agent status
        
        获取智能体的详细状态信息。
        Get detailed status information for an agent.
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            状态信息字典 / Status information dictionary
        """
        if agent_id not in self._agents:
            return {"error": "Agent not found"}
        
        agent = self._agents[agent_id]
        config = self._configs[agent_id]
        state = await agent.get_state()
        
        return {
            "agent_id": agent_id,
            "agent_type": config.agent_type.value,
            "name": config.name,
            "state": state.value,
            "deployed": agent_id in self._deployed_agents,
            "pending_messages": agent.get_pending_count(),
            "recent_decisions": [
                d.to_dict() for d in agent.get_decision_history(10)
            ],
        }
    
    async def pause_agent(self, agent_id: str) -> bool:
        """
        暂停智能体 / Pause agent
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            是否成功暂停 / Whether pause was successful
        """
        agent = self._agents.get(agent_id)
        if not agent:
            return False
        return await agent.pause()
    
    async def resume_agent(self, agent_id: str) -> bool:
        """
        恢复智能体 / Resume agent
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            是否成功恢复 / Whether resume was successful
        """
        agent = self._agents.get(agent_id)
        if not agent:
            return False
        return await agent.resume()
    
    async def unregister(self, agent_id: str) -> bool:
        """
        注销智能体 / Unregister agent
        
        完全移除智能体。
        Completely remove an agent.
        
        Args:
            agent_id: 智能体ID / Agent ID
            
        Returns:
            是否成功注销 / Whether unregistration was successful
        """
        if agent_id not in self._agents:
            return False
        
        # 先卸载 / Undeploy first
        if agent_id in self._deployed_agents:
            await self.undeploy(agent_id)
        
        # 注销通道 / Unregister channel
        self._coordinator.unregister_agent_channel(agent_id)
        
        # 移除配置和实例 / Remove config and instance
        del self._agents[agent_id]
        del self._configs[agent_id]
        
        logger.info(f"Unregistered agent: {agent_id}")
        return True
    
    def _validate_config(self, config: AgentConfig) -> List[str]:
        """
        验证配置 / Validate configuration
        
        验证智能体配置的完整性和有效性。
        Validate agent configuration completeness and validity.
        
        Args:
            config: 智能体配置 / Agent configuration
            
        Returns:
            错误消息列表 / List of error messages
        """
        errors = []
        
        # 验证必填字段 / Validate required fields
        if not config.agent_id:
            errors.append("agent_id is required")
        if not config.name:
            errors.append("name is required")
        
        # 验证agent_id格式 / Validate agent_id format
        if config.agent_id and not config.agent_id.replace("-", "").replace("_", "").isalnum():
            errors.append("agent_id must contain only alphanumeric characters, hyphens, and underscores")
        
        # 验证timeout_ms / Validate timeout_ms
        if config.timeout_ms < 100:
            errors.append("timeout_ms must be at least 100")
        if config.timeout_ms > 60000:
            errors.append("timeout_ms must be at most 60000")
        
        # 验证retry_count / Validate retry_count
        if config.retry_count < 0:
            errors.append("retry_count must be non-negative")
        if config.retry_count > 10:
            errors.append("retry_count must be at most 10")
        
        # 验证通道配置 / Validate channel configuration
        for channel in config.input_channels + config.output_channels:
            if not channel or not isinstance(channel, str):
                errors.append("Channel names must be non-empty strings")
                break
        
        return errors
    
    def _create_agent(self, config: AgentConfig) -> BaseAgent:
        """
        创建智能体 / Create agent
        
        使用工厂创建智能体实例。
        Create agent instance using factory.
        
        Args:
            config: 智能体配置 / Agent configuration
            
        Returns:
            智能体实例 / Agent instance
            
        Raises:
            ValidationError: 无法创建智能体 / Cannot create agent
        """
        factory = self._agent_factories.get(config.agent_type)
        
        if factory:
            return factory(config)
        
        # 使用默认实现 / Use default implementation
        from src.services.agent_framework.agents.signal_agent import SignalAgent
        from src.services.agent_framework.agents.risk_agent import RiskAgent
        from src.services.agent_framework.agents.execution_agent import ExecutionAgent
        from src.services.agent_framework.agents.custom_agent import CustomAgent
        
        default_factories = {
            AgentType.SIGNAL: SignalAgent,
            AgentType.RISK: RiskAgent,
            AgentType.EXECUTION: ExecutionAgent,
            AgentType.CUSTOM: CustomAgent,
        }
        
        factory = default_factories.get(config.agent_type)
        if factory:
            return factory(config)
        
        raise ValidationError(
            message=f"No factory registered for agent type: {config.agent_type.value}",
            code=AgentErrorCode.INVALID_AGENT_TYPE,
            agent_id=config.agent_id,
        )
    
    async def close(self) -> None:
        """
        关闭管理器 / Close manager
        
        停止所有智能体并清理资源。
        Stop all agents and clean up resources.
        """
        # 卸载所有已部署的智能体 / Undeploy all deployed agents
        for agent_id in list(self._deployed_agents):
            try:
                await self.undeploy(agent_id)
            except Exception as e:
                logger.error(f"Error undeploying agent {agent_id}: {e}")
        
        # 关闭协调器 / Close coordinator
        await self._coordinator.close()
        
        self._agents.clear()
        self._configs.clear()
        
        logger.info("Agent manager closed")
