"""
信号服务接口定义 / Signal Service Interface Definitions

定义信号服务的抽象接口
Defines abstract interfaces for signal service
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Dict, Any

from src.services.trading.signal_service.models import (
    TradingSignal,
    SignalConfig,
)


class ISignalService(ABC):
    """
    信号服务接口 / Signal Service Interface
    
    处理交易信号的生成和管理
    Handles trading signal generation and management
    """
    
    @abstractmethod
    async def generate_signal(
        self,
        symbol: str,
        model_id: str,
        market_data: Dict[str, Any]
    ) -> TradingSignal:
        """
        生成交易信号 / Generate trading signal
        
        Args:
            symbol: 标的代码 / Symbol code
            model_id: 模型ID / Model ID
            market_data: 市场数据 / Market data
            
        Returns:
            TradingSignal: 生成的交易信号 / Generated trading signal
        """
        pass
    
    @abstractmethod
    async def get_signal(self, signal_id: str) -> Optional[TradingSignal]:
        """
        获取信号 / Get signal
        
        Args:
            signal_id: 信号ID / Signal ID
            
        Returns:
            Optional[TradingSignal]: 信号或None / Signal or None
        """
        pass
    
    @abstractmethod
    async def get_latest_signals(
        self,
        symbol: Optional[str] = None,
        limit: int = 10
    ) -> List[TradingSignal]:
        """
        获取最新信号 / Get latest signals
        
        Args:
            symbol: 标的代码过滤 / Symbol filter
            limit: 返回数量限制 / Return limit
            
        Returns:
            List[TradingSignal]: 信号列表 / Signal list
        """
        pass
    
    @abstractmethod
    async def publish_signal(self, signal: TradingSignal) -> bool:
        """
        发布信号到消息总线 / Publish signal to message bus
        
        Args:
            signal: 交易信号 / Trading signal
            
        Returns:
            bool: 是否成功发布 / Whether published successfully
        """
        pass


class IModelClient(ABC):
    """
    模型客户端接口 / Model Client Interface
    
    与模型服务通信获取预测结果
    Communicates with model service to get predictions
    """
    
    @abstractmethod
    async def predict(
        self,
        model_id: str,
        features: Dict[str, Any],
        timeout: float = 5.0
    ) -> Dict[str, Any]:
        """
        获取模型预测 / Get model prediction
        
        Args:
            model_id: 模型ID / Model ID
            features: 特征数据 / Feature data
            timeout: 超时时间(秒) / Timeout in seconds
            
        Returns:
            Dict[str, Any]: 预测结果 / Prediction result
        """
        pass


class IMarketDataConsumer(ABC):
    """
    市场数据消费者接口 / Market Data Consumer Interface
    
    从Kafka消费市场数据
    Consumes market data from Kafka
    """
    
    @abstractmethod
    async def start(self) -> None:
        """启动消费者 / Start consumer"""
        pass
    
    @abstractmethod
    async def stop(self) -> None:
        """停止消费者 / Stop consumer"""
        pass
    
    @abstractmethod
    async def subscribe(self, topics: List[str]) -> None:
        """
        订阅主题 / Subscribe to topics
        
        Args:
            topics: 主题列表 / Topic list
        """
        pass
