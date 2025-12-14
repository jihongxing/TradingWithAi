"""
交易网关接口定义 / Trading Gateway Interface Definitions

定义交易网关各组件的抽象接口
Defines abstract interfaces for trading gateway components
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Dict, Any, Callable, Awaitable

from src.services.trading_gateway.models import (
    GatewayOrder,
    Fill,
    Position,
    BrokerConfig,
    RiskLimit,
    ExecutionReport,
    AuditEntry,
    OrderStatus,
    OrderType,
    OrderSide,
    ConnectionStatus,
    RiskCheckRequest,
    RiskCheckResponse,
)


# ============================================================================
# Broker Adapter Interface / 券商适配器接口
# ============================================================================

class BrokerAdapterInterface(ABC):
    """
    券商适配器抽象接口 / Broker Adapter Abstract Interface
    
    所有券商适配器必须实现此接口
    All broker adapters must implement this interface
    
    Features:
        - 连接管理 / Connection management
        - 订单提交/取消/修改 / Order submit/cancel/modify
        - 订单状态查询 / Order status query
        - 持仓查询 / Position query
        - 会话恢复 / Session recovery
    """
    
    @property
    @abstractmethod
    def broker_id(self) -> str:
        """
        券商ID / Broker ID
        """
        pass
    
    @property
    @abstractmethod
    def broker_name(self) -> str:
        """
        券商名称 / Broker name
        """
        pass
    
    @property
    @abstractmethod
    def connection_status(self) -> ConnectionStatus:
        """
        连接状态 / Connection status
        """
        pass
    
    @abstractmethod
    async def connect(self) -> bool:
        """
        连接到券商 / Connect to broker
        
        Returns:
            bool: 是否连接成功 / Whether connection successful
        """
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """
        断开连接 / Disconnect
        """
        pass
    
    @abstractmethod
    async def is_connected(self) -> bool:
        """
        检查连接状态 / Check connection status
        
        Returns:
            bool: 是否已连接 / Whether connected
        """
        pass
    
    @abstractmethod
    async def submit_order(self, order: GatewayOrder) -> ExecutionReport:
        """
        提交订单 / Submit order
        
        Args:
            order: 订单 / Order
            
        Returns:
            ExecutionReport: 执行报告 / Execution report
        """
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str, broker_order_id: str) -> ExecutionReport:
        """
        取消订单 / Cancel order
        
        Args:
            order_id: 订单ID / Order ID
            broker_order_id: 券商订单ID / Broker order ID
            
        Returns:
            ExecutionReport: 执行报告 / Execution report
        """
        pass
    
    @abstractmethod
    async def modify_order(
        self,
        order_id: str,
        broker_order_id: str,
        quantity: Optional[float] = None,
        price: Optional[float] = None
    ) -> ExecutionReport:
        """
        修改订单 / Modify order
        
        Args:
            order_id: 订单ID / Order ID
            broker_order_id: 券商订单ID / Broker order ID
            quantity: 新数量 / New quantity
            price: 新价格 / New price
            
        Returns:
            ExecutionReport: 执行报告 / Execution report
        """
        pass
    
    @abstractmethod
    async def get_order_status(self, broker_order_id: str) -> ExecutionReport:
        """
        获取订单状态 / Get order status
        
        Args:
            broker_order_id: 券商订单ID / Broker order ID
            
        Returns:
            ExecutionReport: 执行报告 / Execution report
        """
        pass
    
    @abstractmethod
    async def get_positions(self) -> List[Position]:
        """
        获取持仓列表 / Get position list
        
        Returns:
            List[Position]: 持仓列表 / Position list
        """
        pass
    
    @abstractmethod
    async def recover_session(self) -> bool:
        """
        恢复会话 / Recover session
        
        Returns:
            bool: 是否恢复成功 / Whether recovery successful
        """
        pass
    
    @abstractmethod
    def serialize_order(self, order: GatewayOrder) -> Dict[str, Any]:
        """
        序列化订单 / Serialize order
        
        Args:
            order: 订单 / Order
            
        Returns:
            Dict[str, Any]: 序列化后的订单 / Serialized order
        """
        pass
    
    @abstractmethod
    def deserialize_order(self, data: Dict[str, Any]) -> GatewayOrder:
        """
        反序列化订单 / Deserialize order
        
        Args:
            data: 序列化数据 / Serialized data
            
        Returns:
            GatewayOrder: 订单 / Order
        """
        pass
    
    @abstractmethod
    def supports_order_type(self, order_type: OrderType) -> bool:
        """
        检查是否支持订单类型 / Check if order type is supported
        
        Args:
            order_type: 订单类型 / Order type
            
        Returns:
            bool: 是否支持 / Whether supported
        """
        pass


# ============================================================================
# Order Router Interface / 订单路由接口
# ============================================================================

class OrderRouterInterface(ABC):
    """
    订单路由器抽象接口 / Order Router Abstract Interface
    
    处理订单的验证、路由和管理
    Handles order validation, routing and management
    """
    
    @abstractmethod
    async def submit_order(self, order: GatewayOrder) -> GatewayOrder:
        """
        提交订单 / Submit order
        
        Args:
            order: 订单 / Order
            
        Returns:
            GatewayOrder: 更新后的订单 / Updated order
        """
        pass
    
    @abstractmethod
    async def submit_batch_orders(
        self,
        orders: List[GatewayOrder]
    ) -> List[GatewayOrder]:
        """
        批量提交订单 / Submit batch orders
        
        Args:
            orders: 订单列表 / Order list
            
        Returns:
            List[GatewayOrder]: 更新后的订单列表 / Updated order list
        """
        pass
    
    @abstractmethod
    async def cancel_order(self, order_id: str) -> GatewayOrder:
        """
        取消订单 / Cancel order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            GatewayOrder: 更新后的订单 / Updated order
        """
        pass
    
    @abstractmethod
    async def modify_order(
        self,
        order_id: str,
        quantity: Optional[float] = None,
        price: Optional[float] = None
    ) -> GatewayOrder:
        """
        修改订单 / Modify order
        
        Args:
            order_id: 订单ID / Order ID
            quantity: 新数量 / New quantity
            price: 新价格 / New price
            
        Returns:
            GatewayOrder: 更新后的订单 / Updated order
        """
        pass
    
    @abstractmethod
    async def get_order(self, order_id: str) -> Optional[GatewayOrder]:
        """
        获取订单 / Get order
        
        Args:
            order_id: 订单ID / Order ID
            
        Returns:
            Optional[GatewayOrder]: 订单或None / Order or None
        """
        pass
    
    @abstractmethod
    async def get_open_orders(
        self,
        account_id: Optional[str] = None,
        broker_id: Optional[str] = None,
        symbol: Optional[str] = None
    ) -> List[GatewayOrder]:
        """
        获取未完成订单 / Get open orders
        
        Args:
            account_id: 账户ID过滤 / Account ID filter
            broker_id: 券商ID过滤 / Broker ID filter
            symbol: 标的过滤 / Symbol filter
            
        Returns:
            List[GatewayOrder]: 订单列表 / Order list
        """
        pass
    
    @abstractmethod
    async def validate_order(self, order: GatewayOrder) -> List[str]:
        """
        验证订单 / Validate order
        
        Args:
            order: 订单 / Order
            
        Returns:
            List[str]: 验证错误列表(空表示通过) / Validation errors (empty = passed)
        """
        pass


# ============================================================================
# Risk Gateway Interface / 风控网关接口
# ============================================================================

class RiskGatewayInterface(ABC):
    """
    风控网关抽象接口 / Risk Gateway Abstract Interface
    
    处理订单的风控检查
    Handles risk checks for orders
    """
    
    @abstractmethod
    async def check_order(self, request: RiskCheckRequest) -> RiskCheckResponse:
        """
        检查订单风控 / Check order risk
        
        Args:
            request: 风控检查请求 / Risk check request
            
        Returns:
            RiskCheckResponse: 检查结果 / Check result
        """
        pass
    
    @abstractmethod
    async def get_risk_status(
        self,
        account_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取风控状态 / Get risk status
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            Dict[str, Any]: 风控状态 / Risk status
        """
        pass
    
    @abstractmethod
    async def update_limits(self, limits: List[RiskLimit]) -> None:
        """
        更新风控限制 / Update risk limits
        
        Args:
            limits: 风控限制列表 / Risk limit list
        """
        pass
    
    @abstractmethod
    async def reload_rules(self) -> None:
        """
        热加载风控规则 / Hot reload risk rules
        """
        pass
    
    @abstractmethod
    async def trigger_circuit_breaker(self, reason: str) -> None:
        """
        触发熔断器 / Trigger circuit breaker
        
        Args:
            reason: 触发原因 / Trigger reason
        """
        pass
    
    @abstractmethod
    async def reset_circuit_breaker(self) -> None:
        """
        重置熔断器 / Reset circuit breaker
        """
        pass
    
    @abstractmethod
    def is_circuit_breaker_open(self) -> bool:
        """
        检查熔断器是否打开 / Check if circuit breaker is open
        
        Returns:
            bool: 是否打开 / Whether open
        """
        pass
    
    @abstractmethod
    async def record_rejection(
        self,
        request: RiskCheckRequest,
        response: RiskCheckResponse
    ) -> None:
        """
        记录拒绝 / Record rejection
        
        Args:
            request: 风控检查请求 / Risk check request
            response: 检查结果 / Check result
        """
        pass


# ============================================================================
# Position Manager Interface / 持仓管理接口
# ============================================================================

class PositionManagerInterface(ABC):
    """
    持仓管理器抽象接口 / Position Manager Abstract Interface
    
    处理持仓的更新和查询
    Handles position updates and queries
    """
    
    @abstractmethod
    async def update_position(self, fill: Fill) -> Position:
        """
        根据成交更新持仓 / Update position from fill
        
        Args:
            fill: 成交记录 / Fill record
            
        Returns:
            Position: 更新后的持仓 / Updated position
        """
        pass
    
    @abstractmethod
    async def get_position(
        self,
        account_id: str,
        symbol: str,
        broker_id: Optional[str] = None
    ) -> Optional[Position]:
        """
        获取持仓 / Get position
        
        Args:
            account_id: 账户ID / Account ID
            symbol: 标的代码 / Symbol code
            broker_id: 券商ID / Broker ID
            
        Returns:
            Optional[Position]: 持仓或None / Position or None
        """
        pass
    
    @abstractmethod
    async def get_positions(
        self,
        account_id: Optional[str] = None,
        broker_id: Optional[str] = None
    ) -> List[Position]:
        """
        获取持仓列表 / Get position list
        
        Args:
            account_id: 账户ID过滤 / Account ID filter
            broker_id: 券商ID过滤 / Broker ID filter
            
        Returns:
            List[Position]: 持仓列表 / Position list
        """
        pass
    
    @abstractmethod
    async def reconcile_positions(
        self,
        account_id: str,
        broker_id: str
    ) -> Dict[str, Any]:
        """
        对账持仓 / Reconcile positions
        
        Args:
            account_id: 账户ID / Account ID
            broker_id: 券商ID / Broker ID
            
        Returns:
            Dict[str, Any]: 对账结果 / Reconciliation result
        """
        pass
    
    @abstractmethod
    async def export_snapshot(
        self,
        account_id: Optional[str] = None,
        as_of: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        导出持仓快照 / Export position snapshot
        
        Args:
            account_id: 账户ID / Account ID
            as_of: 截止时间 / As of time
            
        Returns:
            Dict[str, Any]: 快照数据 / Snapshot data
        """
        pass


# ============================================================================
# Execution Reporter Interface / 执行报告接口
# ============================================================================

class ExecutionReporterInterface(ABC):
    """
    执行报告器抽象接口 / Execution Reporter Abstract Interface
    
    处理执行报告的接收和分发
    Handles execution report receiving and distribution
    """
    
    @abstractmethod
    async def handle_report(self, report: ExecutionReport) -> None:
        """
        处理执行报告 / Handle execution report
        
        Args:
            report: 执行报告 / Execution report
        """
        pass
    
    @abstractmethod
    async def subscribe(
        self,
        callback: Callable[[ExecutionReport], Awaitable[None]],
        filter_criteria: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        订阅执行报告 / Subscribe to execution reports
        
        Args:
            callback: 回调函数 / Callback function
            filter_criteria: 过滤条件 / Filter criteria
            
        Returns:
            str: 订阅ID / Subscription ID
        """
        pass
    
    @abstractmethod
    async def unsubscribe(self, subscription_id: str) -> None:
        """
        取消订阅 / Unsubscribe
        
        Args:
            subscription_id: 订阅ID / Subscription ID
        """
        pass
    
    @abstractmethod
    async def get_execution_history(
        self,
        order_id: Optional[str] = None,
        account_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[ExecutionReport]:
        """
        获取执行历史 / Get execution history
        
        Args:
            order_id: 订单ID过滤 / Order ID filter
            account_id: 账户ID过滤 / Account ID filter
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            limit: 返回数量限制 / Return limit
            
        Returns:
            List[ExecutionReport]: 执行报告列表 / Execution report list
        """
        pass
    
    @abstractmethod
    async def export_history(
        self,
        account_id: str,
        start_time: datetime,
        end_time: datetime,
        format: str = "json"
    ) -> Dict[str, Any]:
        """
        导出执行历史 / Export execution history
        
        Args:
            account_id: 账户ID / Account ID
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            format: 导出格式 / Export format
            
        Returns:
            Dict[str, Any]: 导出数据 / Export data
        """
        pass


# ============================================================================
# Trading Gateway Interface / 交易网关接口
# ============================================================================

class TradingGatewayInterface(ABC):
    """
    交易网关抽象接口 / Trading Gateway Abstract Interface
    
    交易网关的主入口，协调各组件
    Main entry point for trading gateway, coordinates components
    """
    
    @abstractmethod
    async def start(self) -> None:
        """
        启动网关 / Start gateway
        """
        pass
    
    @abstractmethod
    async def stop(self) -> None:
        """
        停止网关 / Stop gateway
        """
        pass
    
    @abstractmethod
    async def add_broker(self, config: BrokerConfig) -> str:
        """
        添加券商 / Add broker
        
        Args:
            config: 券商配置 / Broker config
            
        Returns:
            str: 券商ID / Broker ID
        """
        pass
    
    @abstractmethod
    async def remove_broker(self, broker_id: str) -> None:
        """
        移除券商 / Remove broker
        
        Args:
            broker_id: 券商ID / Broker ID
        """
        pass
    
    @abstractmethod
    async def get_broker_status(self, broker_id: str) -> Dict[str, Any]:
        """
        获取券商状态 / Get broker status
        
        Args:
            broker_id: 券商ID / Broker ID
            
        Returns:
            Dict[str, Any]: 券商状态 / Broker status
        """
        pass
    
    @abstractmethod
    async def test_broker_connection(self, broker_id: str) -> Dict[str, Any]:
        """
        测试券商连接 / Test broker connection
        
        Args:
            broker_id: 券商ID / Broker ID
            
        Returns:
            Dict[str, Any]: 测试结果 / Test result
        """
        pass
    
    @abstractmethod
    async def get_health_metrics(self) -> Dict[str, Any]:
        """
        获取健康指标 / Get health metrics
        
        Returns:
            Dict[str, Any]: 健康指标 / Health metrics
        """
        pass
    
    @abstractmethod
    async def apply_backpressure(self, enabled: bool) -> None:
        """
        应用背压 / Apply backpressure
        
        Args:
            enabled: 是否启用 / Whether enabled
        """
        pass
    
    @abstractmethod
    def is_backpressure_active(self) -> bool:
        """
        检查背压是否激活 / Check if backpressure is active
        
        Returns:
            bool: 是否激活 / Whether active
        """
        pass
    
    @abstractmethod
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
        pass


# ============================================================================
# Audit Logger Interface / 审计日志接口
# ============================================================================

class AuditLoggerInterface(ABC):
    """
    审计日志器抽象接口 / Audit Logger Abstract Interface
    
    处理审计日志的记录和查询
    Handles audit log recording and querying
    """
    
    @abstractmethod
    async def log(
        self,
        action: str,
        entity_type: str,
        entity_id: str,
        before_state: Optional[Dict[str, Any]] = None,
        after_state: Optional[Dict[str, Any]] = None,
        details: Optional[Dict[str, Any]] = None,
        user_id: str = "",
        account_id: str = ""
    ) -> AuditEntry:
        """
        记录审计日志 / Log audit entry
        
        Args:
            action: 操作类型 / Action type
            entity_type: 实体类型 / Entity type
            entity_id: 实体ID / Entity ID
            before_state: 操作前状态 / State before action
            after_state: 操作后状态 / State after action
            details: 详细信息 / Details
            user_id: 用户ID / User ID
            account_id: 账户ID / Account ID
            
        Returns:
            AuditEntry: 审计条目 / Audit entry
        """
        pass
    
    @abstractmethod
    async def query(
        self,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        action: Optional[str] = None,
        user_id: Optional[str] = None,
        account_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[AuditEntry]:
        """
        查询审计日志 / Query audit logs
        
        Args:
            entity_type: 实体类型过滤 / Entity type filter
            entity_id: 实体ID过滤 / Entity ID filter
            action: 操作类型过滤 / Action filter
            user_id: 用户ID过滤 / User ID filter
            account_id: 账户ID过滤 / Account ID filter
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            limit: 返回数量限制 / Return limit
            offset: 偏移量 / Offset
            
        Returns:
            List[AuditEntry]: 审计条目列表 / Audit entry list
        """
        pass
    
    @abstractmethod
    async def export(
        self,
        start_time: datetime,
        end_time: datetime,
        format: str = "json",
        include_signature: bool = True
    ) -> Dict[str, Any]:
        """
        导出审计日志 / Export audit logs
        
        Args:
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            format: 导出格式 / Export format
            include_signature: 是否包含签名 / Whether to include signature
            
        Returns:
            Dict[str, Any]: 导出数据 / Export data
        """
        pass
    
    @abstractmethod
    async def verify_integrity(
        self,
        start_sequence: Optional[int] = None,
        end_sequence: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        验证完整性 / Verify integrity
        
        Args:
            start_sequence: 开始序号 / Start sequence
            end_sequence: 结束序号 / End sequence
            
        Returns:
            Dict[str, Any]: 验证结果 / Verification result
        """
        pass
