"""
交易信号契约 / Trading Signal Contract

定义交易信号的标准格式
Defines standard format for trading signals
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any
import uuid

from .base import SerializableMixin


@dataclass
class Signal(SerializableMixin):
    """
    交易信号标准格式 / Standard Trading Signal Format
    
    用途: 统一模型输出和策略输入的信号格式
    Purpose: Unify signal format between model output and strategy input
    
    Fields:
        signal_id: 信号唯一ID / Signal unique ID (auto-generated)
        timestamp: 信号生成时间 / Signal generation time
        symbol: 标的代码 / Symbol code
        direction: 方向 1=买, -1=卖, 0=持有 / Direction: 1=buy, -1=sell, 0=hold
        strength: 信号强度 0-1 / Signal strength: 0-1
        confidence: 置信度 0-1 / Confidence: 0-1
        model_id: 产生信号的模型ID / Model ID that generated signal
        model_version: 模型版本 / Model version
        metadata: 元数据 / Metadata
        
    Example:
        >>> from datetime import datetime
        >>> signal = Signal(
        ...     symbol="AAPL",
        ...     timestamp=datetime.utcnow(),
        ...     direction=1,
        ...     strength=0.8,
        ...     confidence=0.9,
        ...     model_id="lstm_v1",
        ...     model_version="1.0.0"
        ... )
    """
    # 必填字段 / Required fields
    symbol: str
    timestamp: datetime
    direction: int  # 1=buy, -1=sell, 0=hold
    strength: float  # 0-1
    confidence: float  # 0-1
    
    # 自动生成字段 / Auto-generated fields
    signal_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # 可选字段 / Optional fields
    model_id: str = ""
    model_version: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
