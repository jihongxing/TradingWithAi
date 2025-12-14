"""
事件类型定义 / Event Type Definitions

定义系统中所有事件类型的枚举
Defines enumeration of all event types in the system
"""
from enum import Enum


class EventType(Enum):
    """
    事件类型枚举 / Event Type Enumeration
    
    命名规则: 领域.动作.状态 / Naming: domain.action.status
    
    Categories:
        - DATA_*: 数据相关事件 / Data-related events
        - MODEL_*: 模型相关事件 / Model-related events
        - SIGNAL_*: 信号相关事件 / Signal-related events
        - ORDER_*: 订单相关事件 / Order-related events
        - RISK_*: 风控相关事件 / Risk-related events
        - SYSTEM_*: 系统相关事件 / System-related events
    """
    # 数据事件 / Data events
    DATA_UPDATED = "data.updated"
    DATA_QUALITY_ALERT = "data.quality.alert"
    
    # 模型事件 / Model events
    MODEL_TRAINED = "model.trained"
    MODEL_DEPLOYED = "model.deployed"
    MODEL_PREDICTION_READY = "model.prediction.ready"
    
    # 信号事件 / Signal events
    SIGNAL_GENERATED = "signal.generated"
    SIGNAL_VALIDATED = "signal.validated"
    
    # 订单事件 / Order events
    ORDER_CREATED = "order.created"
    ORDER_SUBMITTED = "order.submitted"
    ORDER_FILLED = "order.filled"
    ORDER_REJECTED = "order.rejected"
    
    # 风控事件 / Risk events
    RISK_CHECK_PASSED = "risk.check.passed"
    RISK_CHECK_FAILED = "risk.check.failed"
    RISK_ALERT = "risk.alert"
    
    # 系统事件 / System events
    SYSTEM_HEALTH_CHECK = "system.health.check"
    SYSTEM_ERROR = "system.error"
