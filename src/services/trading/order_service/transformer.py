"""
订单转换器实现 / Order Transformer Implementation

将交易信号转换为订单
Transforms trading signals to orders
"""

import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from src.services.trading.signal_service.models import TradingSignal, SignalAction
from src.services.trading.order_service.models import (
    Order,
    OrderType,
    OrderSide,
    ShadowOrder,
)
from src.services.trading.order_service.exceptions import OrderTransformationError

logger = logging.getLogger(__name__)


class OrderTransformer:
    """
    订单转换器 / Order Transformer
    
    将交易信号转换为订单格式
    Transforms trading signals to order format
    
    Features:
        - 信号到订单的映射 / Signal to order mapping
        - 数量计算 / Quantity calculation
        - 价格调整 / Price adjustment
        
    Example:
        >>> transformer = OrderTransformer()
        >>> order = transformer.transform_signal(
        ...     signal=signal,
        ...     account_id="acc-001",
        ...     base_quantity=100.0
        ... )
    """
    
    def __init__(
        self,
        default_order_type: OrderType = OrderType.MARKET,
        slippage_tolerance: float = 0.001  # 0.1%
    ):
        """
        初始化转换器 / Initialize transformer
        
        Args:
            default_order_type: 默认订单类型 / Default order type
            slippage_tolerance: 滑点容忍度 / Slippage tolerance
        """
        self._default_order_type = default_order_type
        self._slippage_tolerance = slippage_tolerance
    
    def transform_signal(
        self,
        signal: TradingSignal,
        account_id: str,
        base_quantity: float,
        current_price: Optional[float] = None,
        order_type: Optional[OrderType] = None
    ) -> Order:
        """
        将信号转换为订单 / Transform signal to order
        
        Args:
            signal: 交易信号 / Trading signal
            account_id: 账户ID / Account ID
            base_quantity: 基础数量 / Base quantity
            current_price: 当前价格 / Current price
            order_type: 订单类型 / Order type
            
        Returns:
            Order: 转换后的订单 / Transformed order
            
        Raises:
            OrderTransformationError: 转换失败 / Transformation failed
        """
        try:
            # 确定订单方向 / Determine order side
            side = self._determine_side(signal)
            if side is None:
                raise OrderTransformationError(
                    signal.signal_id,
                    f"Cannot transform HOLD signal to order"
                )
            
            # 计算订单数量 / Calculate order quantity
            quantity = self._calculate_quantity(signal, base_quantity)
            
            # 确定订单类型和价格 / Determine order type and price
            final_order_type = order_type or self._default_order_type
            price = self._calculate_price(signal, current_price, final_order_type)
            
            # 创建订单 / Create order
            order = Order(
                account_id=account_id,
                symbol=signal.symbol,
                side=side,
                order_type=final_order_type,
                quantity=quantity,
                price=price,
                signal_id=signal.signal_id,
                strategy_id=signal.strategy_id,
                metadata={
                    "signal_action": signal.action.value,
                    "signal_strength": signal.strength,
                    "signal_confidence": signal.confidence,
                    "model_id": signal.model_id,
                }
            )
            
            logger.info(
                f"Transformed signal {signal.signal_id} to order: "
                f"{side.value} {quantity} {signal.symbol}"
            )
            
            return order
            
        except OrderTransformationError:
            raise
        except Exception as e:
            raise OrderTransformationError(signal.signal_id, str(e))
    
    def transform_to_shadow_order(
        self,
        signal: TradingSignal,
        account_id: str,
        strategy_id: str,
        base_quantity: float,
        current_price: float
    ) -> ShadowOrder:
        """
        将信号转换为影子订单 / Transform signal to shadow order
        
        Args:
            signal: 交易信号 / Trading signal
            account_id: 账户ID / Account ID
            strategy_id: 策略ID / Strategy ID
            base_quantity: 基础数量 / Base quantity
            current_price: 当前价格 / Current price
            
        Returns:
            ShadowOrder: 影子订单 / Shadow order
        """
        side = self._determine_side(signal)
        if side is None:
            raise OrderTransformationError(
                signal.signal_id,
                "Cannot transform HOLD signal to shadow order"
            )
        
        quantity = self._calculate_quantity(signal, base_quantity)
        
        # 模拟成交价(考虑滑点) / Simulated fill price (with slippage)
        slippage_factor = 1 + self._slippage_tolerance if side == OrderSide.BUY else 1 - self._slippage_tolerance
        simulated_fill_price = current_price * slippage_factor
        
        shadow_order = ShadowOrder(
            account_id=account_id,
            strategy_id=strategy_id,
            symbol=signal.symbol,
            side=side,
            quantity=quantity,
            signal_price=signal.target_price or current_price,
            market_price=current_price,
            simulated_fill_price=simulated_fill_price,
            signal_id=signal.signal_id,
            metadata={
                "signal_action": signal.action.value,
                "signal_strength": signal.strength,
                "signal_confidence": signal.confidence,
            }
        )
        
        logger.info(
            f"Transformed signal {signal.signal_id} to shadow order: "
            f"{side.value} {quantity} {signal.symbol} @ {simulated_fill_price}"
        )
        
        return shadow_order
    
    def _determine_side(self, signal: TradingSignal) -> Optional[OrderSide]:
        """
        确定订单方向 / Determine order side
        
        Args:
            signal: 交易信号 / Trading signal
            
        Returns:
            Optional[OrderSide]: 订单方向或None / Order side or None
        """
        action_to_side = {
            SignalAction.BUY: OrderSide.BUY,
            SignalAction.SELL: OrderSide.SELL,
            SignalAction.CLOSE_LONG: OrderSide.SELL,
            SignalAction.CLOSE_SHORT: OrderSide.BUY,
        }
        
        return action_to_side.get(signal.action)
    
    def _calculate_quantity(
        self,
        signal: TradingSignal,
        base_quantity: float
    ) -> float:
        """
        计算订单数量 / Calculate order quantity
        
        根据信号强度和配置的比例调整数量
        Adjusts quantity based on signal strength and configured ratio
        
        Args:
            signal: 交易信号 / Trading signal
            base_quantity: 基础数量 / Base quantity
            
        Returns:
            float: 计算后的数量 / Calculated quantity
        """
        # 根据信号强度和比例调整 / Adjust based on strength and ratio
        quantity = base_quantity * signal.quantity_ratio * signal.strength
        
        # 确保最小数量 / Ensure minimum quantity
        return max(quantity, 1.0)
    
    def _calculate_price(
        self,
        signal: TradingSignal,
        current_price: Optional[float],
        order_type: OrderType
    ) -> Optional[float]:
        """
        计算订单价格 / Calculate order price
        
        Args:
            signal: 交易信号 / Trading signal
            current_price: 当前价格 / Current price
            order_type: 订单类型 / Order type
            
        Returns:
            Optional[float]: 订单价格(市价单为None) / Order price (None for market)
        """
        if order_type == OrderType.MARKET:
            return None
        
        # 限价单使用目标价格或当前价格 / Limit order uses target or current price
        if signal.target_price:
            return signal.target_price
        
        return current_price


def transform_signal_to_order(
    signal: TradingSignal,
    account_id: str,
    base_quantity: float,
    current_price: Optional[float] = None
) -> Order:
    """
    便捷函数：将信号转换为订单 / Convenience function: transform signal to order
    
    Args:
        signal: 交易信号 / Trading signal
        account_id: 账户ID / Account ID
        base_quantity: 基础数量 / Base quantity
        current_price: 当前价格 / Current price
        
    Returns:
        Order: 转换后的订单 / Transformed order
    """
    transformer = OrderTransformer()
    return transformer.transform_signal(
        signal=signal,
        account_id=account_id,
        base_quantity=base_quantity,
        current_price=current_price
    )
