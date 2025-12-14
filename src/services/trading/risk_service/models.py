"""
风控服务数据模型 / Risk Service Data Models

定义风控规则和检查结果的数据结构
Defines data structures for risk rules and check results
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List
from enum import Enum
import uuid

from pydantic import BaseModel, Field


class RiskRuleType(str, Enum):
    """
    风控规则类型枚举 / Risk Rule Type Enum
    
    定义支持的风控规则类型
    Defines supported risk rule types
    """
    SINGLE_LOSS_LIMIT = "single_loss_limit"       # 单笔亏损限制 / Single loss limit
    POSITION_LIMIT = "position_limit"             # 总持仓限制 / Total position limit
    SYMBOL_POSITION_LIMIT = "symbol_position_limit"  # 单标的持仓限制 / Symbol position limit
    DAILY_TRADE_LIMIT = "daily_trade_limit"       # 日交易次数限制 / Daily trade limit
    MAX_DRAWDOWN = "max_drawdown"                 # 最大回撤限制 / Max drawdown limit
    DAILY_LOSS_LIMIT = "daily_loss_limit"         # 日亏损限制 / Daily loss limit
    ORDER_SIZE_LIMIT = "order_size_limit"         # 订单大小限制 / Order size limit
    CONCENTRATION_LIMIT = "concentration_limit"   # 集中度限制 / Concentration limit
    CUSTOM = "custom"                             # 自定义规则 / Custom rule


class RiskRuleStatus(str, Enum):
    """
    风控规则状态枚举 / Risk Rule Status Enum
    """
    ENABLED = "enabled"     # 启用 / Enabled
    DISABLED = "disabled"   # 禁用 / Disabled


@dataclass
class RiskRule:
    """
    风控规则数据模型 / Risk Rule Data Model
    
    表示一条风控规则的完整信息
    Represents complete information of a risk rule
    
    Attributes:
        rule_id: 规则唯一ID / Rule unique ID
        name: 规则名称 / Rule name
        rule_type: 规则类型 / Rule type
        priority: 优先级(数字越小优先级越高) / Priority (lower = higher)
        parameters: 规则参数 / Rule parameters
        account_id: 账户ID(空表示全局规则) / Account ID (empty = global)
        status: 规则状态 / Rule status
        expression: 自定义规则表达式 / Custom rule expression
        created_at: 创建时间 / Creation time
        updated_at: 更新时间 / Update time
        created_by: 创建人 / Created by
    """
    # 必填字段 / Required fields
    name: str
    rule_type: RiskRuleType
    parameters: Dict[str, Any]
    
    # 自动生成字段 / Auto-generated fields
    rule_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # 可选字段 / Optional fields
    priority: int = 100
    account_id: str = ""  # 空表示全局规则 / Empty means global rule
    status: RiskRuleStatus = RiskRuleStatus.ENABLED
    expression: str = ""  # 自定义规则表达式 / Custom rule expression
    created_by: str = ""
    description: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "rule_id": self.rule_id,
            "name": self.name,
            "rule_type": self.rule_type.value,
            "priority": self.priority,
            "parameters": self.parameters,
            "account_id": self.account_id,
            "status": self.status.value,
            "expression": self.expression,
            "description": self.description,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "created_by": self.created_by,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RiskRule":
        """从字典创建 / Create from dictionary"""
        return cls(
            rule_id=data.get("rule_id", str(uuid.uuid4())),
            name=data["name"],
            rule_type=RiskRuleType(data["rule_type"]),
            priority=data.get("priority", 100),
            parameters=data["parameters"],
            account_id=data.get("account_id", ""),
            status=RiskRuleStatus(data.get("status", "enabled")),
            expression=data.get("expression", ""),
            description=data.get("description", ""),
            created_at=datetime.fromisoformat(data["created_at"]) if isinstance(data.get("created_at"), str) else data.get("created_at", datetime.now(timezone.utc)),
            updated_at=datetime.fromisoformat(data["updated_at"]) if isinstance(data.get("updated_at"), str) else data.get("updated_at", datetime.now(timezone.utc)),
            created_by=data.get("created_by", ""),
        )


@dataclass
class RuleCheckDetail:
    """
    规则检查详情 / Rule Check Detail
    
    单条规则的检查结果详情
    Check result detail for a single rule
    """
    rule_id: str
    rule_name: str
    rule_type: RiskRuleType
    passed: bool
    message: str
    current_value: Optional[float] = None
    limit_value: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "rule_type": self.rule_type.value,
            "passed": self.passed,
            "message": self.message,
            "current_value": self.current_value,
            "limit_value": self.limit_value,
            "metadata": self.metadata,
        }


@dataclass
class RiskCheckResult:
    """
    风控检查结果 / Risk Check Result
    
    完整的风控检查结果
    Complete risk check result
    
    Attributes:
        check_id: 检查ID / Check ID
        account_id: 账户ID / Account ID
        passed: 是否通过 / Whether passed
        rule_details: 规则检查详情列表 / Rule check detail list
        rejected_rules: 被拒绝的规则ID列表 / Rejected rule ID list
        timestamp: 检查时间 / Check time
        latency_ms: 检查耗时(毫秒) / Check latency in ms
    """
    account_id: str
    passed: bool
    rule_details: List[RuleCheckDetail]
    
    # 自动生成字段 / Auto-generated fields
    check_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # 计算字段 / Computed fields
    rejected_rules: List[str] = field(default_factory=list)
    latency_ms: float = 0.0
    
    # 请求上下文 / Request context
    symbol: str = ""
    side: str = ""
    quantity: float = 0.0
    price: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "check_id": self.check_id,
            "account_id": self.account_id,
            "passed": self.passed,
            "rule_details": [d.to_dict() for d in self.rule_details],
            "rejected_rules": self.rejected_rules,
            "timestamp": self.timestamp.isoformat(),
            "latency_ms": self.latency_ms,
            "symbol": self.symbol,
            "side": self.side,
            "quantity": self.quantity,
            "price": self.price,
        }


@dataclass
class RiskAlert:
    """
    风控告警 / Risk Alert
    
    风控检查触发的告警信息
    Alert triggered by risk check
    """
    alert_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    account_id: str = ""
    alert_type: str = ""  # rejection, circuit_breaker, warning
    severity: str = "medium"  # low, medium, high, critical
    rule_id: str = ""
    rule_name: str = ""
    message: str = ""
    details: Dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    acknowledged: bool = False
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典 / Convert to dictionary"""
        return {
            "alert_id": self.alert_id,
            "account_id": self.account_id,
            "alert_type": self.alert_type,
            "severity": self.severity,
            "rule_id": self.rule_id,
            "rule_name": self.rule_name,
            "message": self.message,
            "details": self.details,
            "timestamp": self.timestamp.isoformat(),
            "acknowledged": self.acknowledged,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None,
            "acknowledged_by": self.acknowledged_by,
        }


class RiskRuleCreate(BaseModel):
    """
    创建风控规则请求 / Create Risk Rule Request
    """
    name: str = Field(..., min_length=1, max_length=100, description="规则名称")
    rule_type: RiskRuleType = Field(..., description="规则类型")
    priority: int = Field(default=100, ge=1, le=1000, description="优先级")
    parameters: Dict[str, Any] = Field(..., description="规则参数")
    account_id: str = Field(default="", description="账户ID(空为全局)")
    expression: str = Field(default="", description="自定义规则表达式")
    description: str = Field(default="", max_length=500, description="规则描述")


class RiskRuleUpdate(BaseModel):
    """
    更新风控规则请求 / Update Risk Rule Request
    """
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    priority: Optional[int] = Field(None, ge=1, le=1000)
    parameters: Optional[Dict[str, Any]] = None
    status: Optional[RiskRuleStatus] = None
    expression: Optional[str] = None
    description: Optional[str] = Field(None, max_length=500)
