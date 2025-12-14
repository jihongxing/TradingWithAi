"""
信号服务实现 / Signal Service Implementation

处理交易信号的生成和发布
Handles trading signal generation and publishing
"""

import asyncio
import logging
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional

from src.services.trading.base import BaseTradingService, CircuitBreaker, get_trace_id
from src.services.trading.signal_service.interfaces import (
    ISignalService,
    IModelClient,
)
from src.services.trading.signal_service.models import (
    TradingSignal,
    SignalAction,
    SignalConfig,
    SignalStatus,
)
from src.services.trading.signal_service.exceptions import (
    SignalNotFoundError,
    SignalGenerationError,
    ModelPredictionError,
    CircuitBreakerOpenError,
    LowConfidenceError,
)
from src.core.messaging.redis_stream import RedisStreamBus

logger = logging.getLogger(__name__)


class SignalService(BaseTradingService, ISignalService):
    """
    信号服务 / Signal Service
    
    提供交易信号生成、发布和管理功能
    Provides trading signal generation, publishing and management
    
    Features:
        - 模型预测集成 / Model prediction integration
        - 置信度熔断器 / Confidence circuit breaker
        - 信号发布到Redis Stream / Signal publishing to Redis Stream
        - 审计日志 / Audit logging
        
    Example:
        >>> service = SignalService(config=SignalConfig())
        >>> await service.start()
        >>> signal = await service.generate_signal(
        ...     symbol="AAPL",
        ...     model_id="lstm_v1",
        ...     market_data={"close": 150.0, "volume": 1000000}
        ... )
    """
    
    def __init__(
        self,
        config: Optional[SignalConfig] = None,
        model_client: Optional[IModelClient] = None,
        message_bus: Optional[RedisStreamBus] = None,
        version: str = "1.0.0"
    ):
        """
        初始化信号服务 / Initialize signal service
        
        Args:
            config: 信号配置 / Signal configuration
            model_client: 模型客户端 / Model client
            message_bus: 消息总线 / Message bus
            version: 服务版本 / Service version
        """
        super().__init__(version=version)
        
        self._config = config or SignalConfig()
        self._model_client = model_client or MockModelClient()
        self._message_bus = message_bus
        
        # 信号存储 / Signal storage
        self._signals: Dict[str, TradingSignal] = {}
        
        # 熔断器 / Circuit breaker
        self._circuit_breaker = CircuitBreaker(
            failure_threshold=5,
            recovery_timeout=30.0
        )
    
    @property
    def service_name(self) -> str:
        """服务名称 / Service name"""
        return "signal-service"
    
    async def _check_dependencies(self) -> Dict[str, Dict[str, Any]]:
        """
        检查依赖服务 / Check dependency services
        """
        checks = {}
        
        # 检查模型客户端 / Check model client
        try:
            await self._model_client.predict("health-check", {}, timeout=1.0)
            checks["model_client"] = {"status": "healthy"}
        except Exception as e:
            checks["model_client"] = {"status": "degraded", "error": str(e)}
        
        # 检查消息总线 / Check message bus
        if self._message_bus:
            try:
                await self._message_bus.publish("health-check", {"ping": True})
                checks["message_bus"] = {"status": "healthy"}
            except Exception as e:
                checks["message_bus"] = {"status": "unhealthy", "error": str(e)}
        else:
            checks["message_bus"] = {"status": "not_configured"}
        
        return checks
    
    async def _on_start(self) -> None:
        """启动时的钩子 / Hook on start"""
        if self._message_bus:
            await self._message_bus.connect()
    
    async def _on_stop(self) -> None:
        """停止时的钩子 / Hook on stop"""
        if self._message_bus:
            await self._message_bus.disconnect()
    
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
            
        Raises:
            CircuitBreakerOpenError: 熔断器已打开 / Circuit breaker is open
            LowConfidenceError: 置信度过低 / Confidence too low
            ModelPredictionError: 模型预测失败 / Model prediction failed
        """
        start_time = time.time()
        trace_id = get_trace_id()
        
        logger.info(
            f"Generating signal for {symbol} using model {model_id}",
            extra={"trace_id": trace_id}
        )
        
        # 检查熔断器 / Check circuit breaker
        if self._circuit_breaker.is_open:
            raise CircuitBreakerOpenError("Too many low confidence predictions")
        
        try:
            # 获取模型预测 / Get model prediction
            prediction = await self._model_client.predict(
                model_id=model_id,
                features=market_data,
                timeout=self._config.model_timeout_seconds
            )
            
            # 提取预测结果 / Extract prediction result
            direction = prediction.get("direction", 0)
            strength = prediction.get("strength", 0.0)
            confidence = prediction.get("confidence", 0.0)
            
            # 检查置信度阈值 / Check confidence threshold
            if self._config.circuit_breaker_enabled:
                if confidence < self._config.circuit_breaker_threshold:
                    self._circuit_breaker.record_failure()
                    raise LowConfidenceError(confidence, self._config.circuit_breaker_threshold)
            
            if confidence < self._config.confidence_threshold:
                # 低置信度，生成HOLD信号 / Low confidence, generate HOLD signal
                action = SignalAction.HOLD
                direction = 0
            else:
                # 根据方向确定动作 / Determine action based on direction
                if direction > 0:
                    action = SignalAction.BUY
                elif direction < 0:
                    action = SignalAction.SELL
                else:
                    action = SignalAction.HOLD
            
            # 创建信号 / Create signal
            signal = TradingSignal(
                symbol=symbol,
                action=action,
                direction=direction,
                strength=strength,
                confidence=confidence,
                model_id=model_id,
                model_version=prediction.get("model_version", ""),
                target_price=prediction.get("target_price"),
                stop_loss=prediction.get("stop_loss"),
                take_profit=prediction.get("take_profit"),
                expires_at=datetime.now(timezone.utc) + timedelta(seconds=self._config.signal_ttl_seconds),
                metadata={
                    "market_data": market_data,
                    "prediction_raw": prediction,
                    "trace_id": trace_id,
                }
            )
            
            # 存储信号 / Store signal
            self._signals[signal.signal_id] = signal
            
            # 记录成功 / Record success
            self._circuit_breaker.record_success()
            
            latency_ms = (time.time() - start_time) * 1000
            logger.info(
                f"Signal generated: {signal.signal_id} ({action.value}), latency={latency_ms:.2f}ms",
                extra={"trace_id": trace_id, "signal_id": signal.signal_id}
            )
            
            return signal
            
        except (LowConfidenceError, CircuitBreakerOpenError):
            raise
        except Exception as e:
            self._circuit_breaker.record_failure()
            logger.error(f"Signal generation failed: {e}", extra={"trace_id": trace_id})
            raise ModelPredictionError(model_id, str(e))
    
    async def get_signal(self, signal_id: str) -> Optional[TradingSignal]:
        """
        获取信号 / Get signal
        
        Args:
            signal_id: 信号ID / Signal ID
            
        Returns:
            Optional[TradingSignal]: 信号或None / Signal or None
        """
        return self._signals.get(signal_id)
    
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
        signals = list(self._signals.values())
        
        if symbol:
            signals = [s for s in signals if s.symbol == symbol]
        
        # 按时间倒序 / Sort by time descending
        signals.sort(key=lambda s: s.timestamp, reverse=True)
        
        return signals[:limit]
    
    async def publish_signal(self, signal: TradingSignal) -> bool:
        """
        发布信号到消息总线 / Publish signal to message bus
        
        Args:
            signal: 交易信号 / Trading signal
            
        Returns:
            bool: 是否成功发布 / Whether published successfully
        """
        if not self._message_bus:
            logger.warning("Message bus not configured, signal not published")
            return False
        
        try:
            await self._message_bus.publish(
                "trading_signals",
                signal.to_dict(),
                trace_id=get_trace_id()
            )
            
            # 更新信号状态 / Update signal status
            signal.status = SignalStatus.PUBLISHED
            
            logger.info(f"Signal published: {signal.signal_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to publish signal: {e}")
            return False
    
    async def generate_and_publish(
        self,
        symbol: str,
        model_id: str,
        market_data: Dict[str, Any]
    ) -> TradingSignal:
        """
        生成并发布信号 / Generate and publish signal
        
        Args:
            symbol: 标的代码 / Symbol code
            model_id: 模型ID / Model ID
            market_data: 市场数据 / Market data
            
        Returns:
            TradingSignal: 生成的交易信号 / Generated trading signal
        """
        signal = await self.generate_signal(symbol, model_id, market_data)
        
        # 只发布非HOLD信号 / Only publish non-HOLD signals
        if signal.action != SignalAction.HOLD:
            await self.publish_signal(signal)
        
        return signal


class MockModelClient(IModelClient):
    """
    模拟模型客户端 / Mock Model Client
    
    用于开发和测试环境
    For development and testing environments
    """
    
    async def predict(
        self,
        model_id: str,
        features: Dict[str, Any],
        timeout: float = 5.0
    ) -> Dict[str, Any]:
        """
        获取模型预测 / Get model prediction
        """
        # 模拟预测延迟 / Simulate prediction latency
        await asyncio.sleep(0.01)
        
        # 基于特征生成模拟预测 / Generate mock prediction based on features
        close_price = features.get("close", 100.0)
        volume = features.get("volume", 1000000)
        
        # 简单的模拟逻辑 / Simple mock logic
        import random
        direction = random.choice([-1, 0, 1])
        strength = random.uniform(0.3, 0.9)
        confidence = random.uniform(0.5, 0.95)
        
        return {
            "direction": direction,
            "strength": strength,
            "confidence": confidence,
            "target_price": close_price * (1 + direction * 0.05),
            "stop_loss": close_price * (1 - 0.02),
            "take_profit": close_price * (1 + 0.03),
            "model_version": "mock-1.0.0",
        }
