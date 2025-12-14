"""
交易网关服务 / Trading Gateway Service

交易网关的主入口，协调各组件
Main entry point for trading gateway, coordinates components
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from src.services.trading_gateway.interfaces import (
    TradingGatewayInterface,
    BrokerAdapterInterface,
)
from src.services.trading_gateway.models import (
    BrokerConfig,
    BrokerProtocol,
    ConnectionStatus,
)
from src.services.trading_gateway.repository import IBrokerConfigRepository
from src.services.trading_gateway.adapters.mock import MockBrokerAdapter
from src.services.trading_gateway.adapters.rest import RESTBrokerAdapter
from src.services.trading_gateway.exceptions import (
    BrokerNotFoundError,
    GatewayNotReadyError,
    BackpressureActiveError,
)

logger = logging.getLogger(__name__)


class TradingGateway(TradingGatewayInterface):
    """
    交易网关实现 / Trading Gateway Implementation
    
    提供交易网关核心功能:
    - 券商管理 / Broker management
    - 连接测试 / Connection testing
    - 健康监控 / Health monitoring
    - 背压控制 / Backpressure control
    - 告警触发 / Alert triggering
    
    Example:
        >>> gateway = TradingGateway(broker_config_repo)
        >>> await gateway.start()
        >>> broker_id = await gateway.add_broker(config)
    """
    
    def __init__(
        self,
        broker_config_repository: IBrokerConfigRepository,
        max_pending_orders: int = 1000,
        alert_callback: Optional[callable] = None
    ):
        """
        初始化交易网关 / Initialize trading gateway
        
        Args:
            broker_config_repository: 券商配置仓库 / Broker config repository
            max_pending_orders: 最大待处理订单数 / Max pending orders
            alert_callback: 告警回调 / Alert callback
        """
        self._broker_config_repo = broker_config_repository
        self._max_pending_orders = max_pending_orders
        self._alert_callback = alert_callback
        
        # Broker adapters / 券商适配器
        self._broker_adapters: Dict[str, BrokerAdapterInterface] = {}
        
        # Gateway state / 网关状态
        self._is_running = False
        self._started_at: Optional[datetime] = None
        
        # Backpressure / 背压
        self._backpressure_active = False
        self._pending_order_count = 0
        
        # Metrics / 指标
        self._metrics = {
            "orders_submitted": 0,
            "orders_filled": 0,
            "orders_cancelled": 0,
            "orders_rejected": 0,
            "total_latency_ms": 0.0,
            "request_count": 0,
            "error_count": 0,
        }

    
    # ========================================================================
    # Lifecycle / 生命周期
    # ========================================================================
    
    async def start(self) -> None:
        """
        启动网关 / Start gateway
        
        加载所有启用的券商配置并建立连接
        Loads all enabled broker configs and establishes connections
        """
        if self._is_running:
            logger.warning("Gateway already running")
            return
        
        logger.info("Starting trading gateway...")
        
        # Load enabled broker configs / 加载启用的券商配置
        configs = await self._broker_config_repo.list(is_enabled=True)
        
        for config in configs:
            try:
                await self._create_and_connect_adapter(config)
            except Exception as e:
                logger.error(f"Failed to connect broker {config.name}: {e}")
        
        self._is_running = True
        self._started_at = datetime.now(timezone.utc)
        
        logger.info(
            f"Trading gateway started with {len(self._broker_adapters)} brokers"
        )
    
    async def stop(self) -> None:
        """
        停止网关 / Stop gateway
        
        断开所有券商连接
        Disconnects all broker connections
        """
        if not self._is_running:
            return
        
        logger.info("Stopping trading gateway...")
        
        # Disconnect all brokers / 断开所有券商
        for broker_id, adapter in list(self._broker_adapters.items()):
            try:
                await adapter.disconnect()
            except Exception as e:
                logger.error(f"Error disconnecting broker {broker_id}: {e}")
        
        self._broker_adapters.clear()
        self._is_running = False
        
        logger.info("Trading gateway stopped")
    
    # ========================================================================
    # Broker Management / 券商管理
    # ========================================================================
    
    async def add_broker(self, config: BrokerConfig) -> str:
        """
        添加券商 / Add broker
        
        无需重启即可添加新券商
        Adds new broker without restart
        
        Args:
            config: 券商配置 / Broker config
            
        Returns:
            str: 券商ID / Broker ID
        """
        # Save config / 保存配置
        config = await self._broker_config_repo.create(config)
        
        # Create and connect adapter / 创建并连接适配器
        if config.is_enabled:
            await self._create_and_connect_adapter(config)
        
        logger.info(f"Added broker: {config.name} ({config.broker_id})")
        return config.broker_id
    
    async def remove_broker(self, broker_id: str) -> None:
        """
        移除券商 / Remove broker
        
        优雅关闭券商连接
        Gracefully shuts down broker connection
        
        Args:
            broker_id: 券商ID / Broker ID
        """
        adapter = self._broker_adapters.get(broker_id)
        
        if adapter:
            # Check for pending orders / 检查待处理订单
            pending = adapter.get_pending_orders()
            if pending:
                logger.warning(
                    f"Removing broker {broker_id} with {len(pending)} pending orders"
                )
            
            # Disconnect / 断开连接
            await adapter.disconnect()
            del self._broker_adapters[broker_id]
        
        # Soft delete config / 软删除配置
        await self._broker_config_repo.delete(broker_id)
        
        logger.info(f"Removed broker: {broker_id}")
    
    async def _create_and_connect_adapter(self, config: BrokerConfig) -> None:
        """
        创建并连接适配器 / Create and connect adapter
        
        Args:
            config: 券商配置 / Broker config
        """
        # Create adapter based on protocol / 根据协议创建适配器
        if config.protocol == BrokerProtocol.MOCK:
            adapter = MockBrokerAdapter(config)
        elif config.protocol == BrokerProtocol.REST:
            adapter = RESTBrokerAdapter(config)
        else:
            raise ValueError(f"Unsupported protocol: {config.protocol}")
        
        # Connect / 连接
        await adapter.connect()
        
        self._broker_adapters[config.broker_id] = adapter
    
    def get_broker_adapter(self, broker_id: str) -> BrokerAdapterInterface:
        """
        获取券商适配器 / Get broker adapter
        
        Args:
            broker_id: 券商ID / Broker ID
            
        Returns:
            BrokerAdapterInterface: 券商适配器 / Broker adapter
        """
        adapter = self._broker_adapters.get(broker_id)
        if not adapter:
            raise BrokerNotFoundError(broker_id)
        return adapter
    
    # ========================================================================
    # Connection Testing / 连接测试
    # ========================================================================
    
    async def test_broker_connection(self, broker_id: str) -> Dict[str, Any]:
        """
        测试券商连接 / Test broker connection
        
        Args:
            broker_id: 券商ID / Broker ID
            
        Returns:
            Dict[str, Any]: 测试结果 / Test result
        """
        start_time = datetime.now(timezone.utc)
        
        adapter = self._broker_adapters.get(broker_id)
        if not adapter:
            return {
                "broker_id": broker_id,
                "success": False,
                "error": "Broker not found",
                "latency_ms": 0,
            }
        
        try:
            is_connected = await adapter.is_connected()
            
            if not is_connected:
                # Try to reconnect / 尝试重连
                await adapter.connect()
                is_connected = await adapter.is_connected()
            
            latency_ms = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            
            return {
                "broker_id": broker_id,
                "success": is_connected,
                "connection_status": adapter.connection_status.value,
                "latency_ms": latency_ms,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            
        except Exception as e:
            latency_ms = (datetime.now(timezone.utc) - start_time).total_seconds() * 1000
            return {
                "broker_id": broker_id,
                "success": False,
                "error": str(e),
                "latency_ms": latency_ms,
            }
    
    async def get_broker_status(self, broker_id: str) -> Dict[str, Any]:
        """
        获取券商状态 / Get broker status
        
        Args:
            broker_id: 券商ID / Broker ID
            
        Returns:
            Dict[str, Any]: 券商状态 / Broker status
        """
        adapter = self._broker_adapters.get(broker_id)
        if not adapter:
            raise BrokerNotFoundError(broker_id)
        
        pending_orders = adapter.get_pending_orders()
        
        return {
            "broker_id": broker_id,
            "broker_name": adapter.broker_name,
            "connection_status": adapter.connection_status.value,
            "is_connected": adapter.connection_status == ConnectionStatus.CONNECTED,
            "pending_orders": len(pending_orders),
            "config": adapter.config.to_dict(),
        }
    
    # ========================================================================
    # Health Monitoring / 健康监控
    # ========================================================================
    
    async def get_health_metrics(self) -> Dict[str, Any]:
        """
        获取健康指标 / Get health metrics
        
        返回延迟、吞吐量、错误率等指标
        Returns latency, throughput, error rate metrics
        
        Returns:
            Dict[str, Any]: 健康指标 / Health metrics
        """
        # Calculate average latency / 计算平均延迟
        avg_latency = 0.0
        if self._metrics["request_count"] > 0:
            avg_latency = self._metrics["total_latency_ms"] / self._metrics["request_count"]
        
        # Calculate error rate / 计算错误率
        error_rate = 0.0
        total_orders = (self._metrics["orders_submitted"] + 
                       self._metrics["orders_rejected"])
        if total_orders > 0:
            error_rate = self._metrics["error_count"] / total_orders
        
        # Get broker statuses / 获取券商状态
        broker_statuses = {}
        for broker_id, adapter in self._broker_adapters.items():
            broker_statuses[broker_id] = {
                "name": adapter.broker_name,
                "status": adapter.connection_status.value,
                "pending_orders": len(adapter.get_pending_orders()),
            }
        
        uptime_seconds = 0
        if self._started_at:
            uptime_seconds = (datetime.now(timezone.utc) - self._started_at).total_seconds()
        
        return {
            "is_running": self._is_running,
            "started_at": self._started_at.isoformat() if self._started_at else None,
            "uptime_seconds": uptime_seconds,
            "backpressure_active": self._backpressure_active,
            "pending_order_count": self._pending_order_count,
            "metrics": {
                "orders_submitted": self._metrics["orders_submitted"],
                "orders_filled": self._metrics["orders_filled"],
                "orders_cancelled": self._metrics["orders_cancelled"],
                "orders_rejected": self._metrics["orders_rejected"],
                "average_latency_ms": avg_latency,
                "error_rate": error_rate,
                "request_count": self._metrics["request_count"],
            },
            "brokers": broker_statuses,
            "broker_count": len(self._broker_adapters),
        }
    
    # ========================================================================
    # Backpressure / 背压
    # ========================================================================
    
    async def apply_backpressure(self, enabled: bool) -> None:
        """
        应用背压 / Apply backpressure
        
        Args:
            enabled: 是否启用 / Whether enabled
        """
        self._backpressure_active = enabled
        
        if enabled:
            logger.warning("Backpressure activated")
            await self.trigger_alert(
                alert_type="backpressure",
                message="背压已激活 / Backpressure activated",
                severity="warning"
            )
        else:
            logger.info("Backpressure deactivated")
    
    def is_backpressure_active(self) -> bool:
        """
        检查背压是否激活 / Check if backpressure is active
        
        Returns:
            bool: 是否激活 / Whether active
        """
        return self._backpressure_active
    
    def check_backpressure(self) -> None:
        """
        检查是否需要背压 / Check if backpressure needed
        
        Raises:
            BackpressureActiveError: 背压激活时 / When backpressure active
        """
        if self._backpressure_active:
            raise BackpressureActiveError()
        
        # Auto-activate if too many pending orders / 待处理订单过多时自动激活
        if self._pending_order_count >= self._max_pending_orders:
            asyncio.create_task(self.apply_backpressure(True))
            raise BackpressureActiveError()
    
    # ========================================================================
    # Alerting / 告警
    # ========================================================================
    
    async def trigger_alert(
        self,
        alert_type: str,
        message: str,
        severity: str = "warning",
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        触发告警 / Trigger alert
        
        Args:
            alert_type: 告警类型 / Alert type
            message: 告警消息 / Alert message
            severity: 严重程度 / Severity
            details: 详细信息 / Details
        """
        alert = {
            "type": alert_type,
            "message": message,
            "severity": severity,
            "details": details or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        
        logger.log(
            logging.WARNING if severity == "warning" else logging.ERROR,
            f"Alert triggered: {alert_type} - {message}"
        )
        
        # Call callback if set / 如果设置了回调则调用
        if self._alert_callback:
            try:
                await self._alert_callback(alert)
            except Exception as e:
                logger.error(f"Alert callback failed: {e}")
    
    # ========================================================================
    # Metrics Update / 指标更新
    # ========================================================================
    
    def record_order_submitted(self, latency_ms: float) -> None:
        """记录订单提交 / Record order submitted"""
        self._metrics["orders_submitted"] += 1
        self._metrics["total_latency_ms"] += latency_ms
        self._metrics["request_count"] += 1
        self._pending_order_count += 1
    
    def record_order_filled(self) -> None:
        """记录订单成交 / Record order filled"""
        self._metrics["orders_filled"] += 1
        self._pending_order_count = max(0, self._pending_order_count - 1)
    
    def record_order_cancelled(self) -> None:
        """记录订单取消 / Record order cancelled"""
        self._metrics["orders_cancelled"] += 1
        self._pending_order_count = max(0, self._pending_order_count - 1)
    
    def record_order_rejected(self) -> None:
        """记录订单拒绝 / Record order rejected"""
        self._metrics["orders_rejected"] += 1
        self._metrics["error_count"] += 1
    
    def record_error(self) -> None:
        """记录错误 / Record error"""
        self._metrics["error_count"] += 1
