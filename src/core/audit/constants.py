"""
审计日志常量定义 / Audit Log Constants

定义审计事件类型和操作类型
Defines audit event types and operation types
"""
from enum import Enum


class AuditEventType(str, Enum):
    """
    审计事件类型 / Audit event type
    
    Attributes:
        OPERATION: 操作事件 / Operation event
        LOGIN: 登录事件 / Login event
        LOGOUT: 登出事件 / Logout event
        TRADE: 交易事件 / Trade event
        SYSTEM: 系统事件 / System event
    """
    OPERATION = "operation"
    LOGIN = "login"
    LOGOUT = "logout"
    TRADE = "trade"
    SYSTEM = "system"


class OperationType(str, Enum):
    """
    操作类型 / Operation type
    
    Attributes:
        CREATE: 创建操作 / Create operation
        UPDATE: 更新操作 / Update operation
        DELETE: 删除操作 / Delete operation
        QUERY: 查询操作 / Query operation
    """
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"
    QUERY = "QUERY"


class TradeEventType(str, Enum):
    """
    交易事件类型 / Trade event type
    
    Attributes:
        SIGNAL_GENERATED: 信号生成 / Signal generated
        ORDER_CREATED: 订单创建 / Order created
        ORDER_STATUS_CHANGED: 订单状态变更 / Order status changed
        ORDER_EXECUTED: 订单执行 / Order executed
        RISK_INTERCEPTED: 风控拦截 / Risk intercepted
    """
    SIGNAL_GENERATED = "signal_generated"
    ORDER_CREATED = "order_created"
    ORDER_STATUS_CHANGED = "order_status_changed"
    ORDER_EXECUTED = "order_executed"
    RISK_INTERCEPTED = "risk_intercepted"


class SystemEventType(str, Enum):
    """
    系统事件类型 / System event type
    
    Attributes:
        CONFIG_CHANGED: 配置变更 / Config changed
        SERVICE_STARTED: 服务启动 / Service started
        SERVICE_STOPPED: 服务停止 / Service stopped
        TASK_EXECUTED: 任务执行 / Task executed
        MIGRATION_EXECUTED: 迁移执行 / Migration executed
    """
    CONFIG_CHANGED = "config_changed"
    SERVICE_STARTED = "service_started"
    SERVICE_STOPPED = "service_stopped"
    TASK_EXECUTED = "task_executed"
    MIGRATION_EXECUTED = "migration_executed"


class LoginMethod(str, Enum):
    """
    登录方式 / Login method
    
    Attributes:
        PASSWORD: 密码登录 / Password login
        SSO: 单点登录 / SSO login
        API_KEY: API密钥 / API key
        TOKEN: Token刷新 / Token refresh
    """
    PASSWORD = "password"
    SSO = "sso"
    API_KEY = "api_key"
    TOKEN = "token"


# 默认保留天数 / Default retention days
DEFAULT_RETENTION_DAYS = {
    AuditEventType.OPERATION: 180,
    AuditEventType.LOGIN: 365,
    AuditEventType.LOGOUT: 365,
    AuditEventType.TRADE: 3650,  # 10 years / 10年
    AuditEventType.SYSTEM: 90,
}

# 敏感字段列表 / Sensitive fields list
SENSITIVE_FIELDS = [
    "password",
    "token",
    "api_key",
    "secret",
    "credential",
    "authorization",
]

# 服务名称 / Service name
DEFAULT_SERVICE_NAME = "quant-platform"
