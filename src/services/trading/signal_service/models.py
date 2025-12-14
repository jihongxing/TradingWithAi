"""
信号服务数据模型 / Signal Service Data Models

定义交易信号相关的数据结构
Defines data structures for trading signals
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from enum import Enum
import uuid

from pydantic import BaseModel, Field, field_validator


class SignalAction(str, Enum):
    """
    信号动作枚举 / Signal Action Enum
    
    定义交易信号的动作类型
    Defines action types for trading signals
    """
    BUY = "buy"           # 买入 / Buy
    SELL = "sell"         # 卖出 / Sell
    HOLD = "hold"         # 持有 / Hold
    CLOSE_LONG = "close_long"   # 平多 / Close long
    CLOSE_SHORT = "close_short" # 平空 / Close short


class SignalStatus(str, Enum):
    """
    信号状态枚举 / Signal Status Enum
    
    定义交易信号的状态
    Defines status of trading signals
    """
    PENDING = "pending"       # 待处理 / Pending
    PUBLISHED = "published"   # 已发布 / Published
    PROCESSED = "processed"   # 已处理 / Processed
    REJECTED = "rejected"     # 已拒绝 / Rejected
    EXPIRED = "expired"       # 已过期 / Expired


@dataclass
class TradingSignal:
    """
    交易信号数据模型 / Trading Signal Data Model
    
    表示一个交易信号的完整信息
    Represents complete information of a trading signal
    
    Attributes:
        signal_id: 信号唯一ID / Signal unique ID
        symbol: 标的代码 / Symbol code
        action: 信号动作 / Signal action
        direction: 方向 1=买, -1=卖, 0=持有 / Direction
        strength: 信号强度 0-1 / Signal strength
        confidence: 置信度 0-1 / Confidence
        target_price: 目标价格 / Target price
        stop_loss: 止损价格 / Stop loss price
        take_profit: 止盈价格 / Take profit price
        quantity_ratio: 建议仓位比例 / Suggested position ratio
        model_id: 产生信号的模型ID / Model ID
        model_version: 模型版本 / Model version
        strategy_id: 策略ID / Strategy ID
        account_id: 账户ID / Account ID
        status: 信号状态 / Signal status
        timestamp: 信号生成时间 / Signal generation time
        expires_at: 信号过期时间 / Signal expiration time
        metadata: 元数据 / Metadata
    """
    # 必填字段 / Required fields
    symbol: str
    action: SignalAction
    direction: int  # 1=buy, -1=sell, 0=hold
    strength: float  # 0-1
    confidence: float  # 0-1
    
    # 自动生成字段 / Auto-generated fields
    signal_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # 可选字段 / Optional fields
    target_price: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    quantity_ratio: float = 1.0
    
    # 关联字段 / Related fields
    model_id: str = ""
    model_version: str = ""
    strategy_id: str = ""
    account_id: str = ""
    
    # 状态字段 / Status fields
    status: SignalStatus = SignalStatus.PENDING
    expires_at: Optional[datetime] = None
    
    # 元数据 / Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        转换为字典 / Convert to dictionary
        """
        return {
            "signal_id": self.signal_id,
            "symbol": self.symbol,
            "action": self.action.value,
            "direction": self.direction,
            "strength": self.strength,
            "confidence": self.confidence,
            "target_price": self.target_price,
            "stop_loss": self.stop_loss,
            "take_profit": self.take_profit,
            "quantity_ratio": self.quantity_ratio,
            "model_id": self.model_id,
            "model_version": self.model_version,
            "strategy_id": self.strategy_id,
            "account_id": self.account_id,
            "status": self.status.value,
            "timestamp": self.timestamp.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TradingSignal":
        """
        从字典创建 / Create from dictionary
        """
        return cls(
            signal_id=data.get("signal_id", str(uuid.uuid4())),
            symbol=data["symbol"],
            action=SignalAction(data["action"]),
            direction=data["direction"],
            strength=data["strength"],
            confidence=data["confidence"],
            target_price=data.get("target_price"),
            stop_loss=data.get("stop_loss"),
            take_profit=data.get("take_profit"),
            quantity_ratio=data.get("quantity_ratio", 1.0),
            model_id=data.get("model_id", ""),
            model_version=data.get("model_version", ""),
            strategy_id=data.get("strategy_id", ""),
            account_id=data.get("account_id", ""),
            status=SignalStatus(data.get("status", "pending")),
            timestamp=datetime.fromisoformat(data["timestamp"]) if isinstance(data.get("timestamp"), str) else data.get("timestamp", datetime.now(timezone.utc)),
            expires_at=datetime.fromisoformat(data["expires_at"]) if data.get("expires_at") else None,
            metadata=data.get("metadata", {}),
        )


class SignalConfig(BaseModel):
    """
    信号配置 / Signal Configuration
    
    配置信号生成的参数
    Configures parameters for signal generation
    """
    # 置信度阈值 / Confidence threshold
    confidence_threshold: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
        description="最低置信度阈值 / Minimum confidence threshold"
    )
    
    # 信号强度阈值 / Signal strength threshold
    strength_threshold: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="最低信号强度阈值 / Minimum signal strength threshold"
    )
    
    # 信号有效期(秒) / Signal validity period (seconds)
    signal_ttl_seconds: int = Field(
        default=300,
        ge=1,
        description="信号有效期(秒) / Signal TTL in seconds"
    )
    
    # 熔断器配置 / Circuit breaker config
    circuit_breaker_enabled: bool = Field(
        default=True,
        description="是否启用熔断器 / Whether circuit breaker is enabled"
    )
    
    circuit_breaker_threshold: float = Field(
        default=0.3,
        ge=0.0,
        le=1.0,
        description="熔断器触发阈值 / Circuit breaker trigger threshold"
    )
    
    # 模型超时配置 / Model timeout config
    model_timeout_seconds: float = Field(
        default=5.0,
        ge=0.1,
        description="模型预测超时(秒) / Model prediction timeout in seconds"
    )
    
    # 重试配置 / Retry config
    max_retries: int = Field(
        default=3,
        ge=0,
        description="最大重试次数 / Maximum retry attempts"
    )
    
    @field_validator("confidence_threshold", "strength_threshold", "circuit_breaker_threshold")
    @classmethod
    def validate_threshold(cls, v: float) -> float:
        """验证阈值范围 / Validate threshold range"""
        if not 0.0 <= v <= 1.0:
            raise ValueError("Threshold must be between 0 and 1")
        return v
