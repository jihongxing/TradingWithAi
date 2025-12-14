"""
交易成本服务 / Trading Cost Service

提供佣金计算、滑点模型、市场冲击模型等交易成本估算功能
Provides commission calculation, slippage models, market impact models,
and total cost estimation

Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 4.3
"""

import logging
import math
from typing import Any, Dict, List, Optional

from src.adapters.markets.interfaces import CostModelInterface
from src.adapters.markets.models import (
    MarketType,
    FeeType,
    SlippageModelType,
    ImpactModelType,
    FeeStructure,
    CostModelConfig,
    CostEstimate,
)

logger = logging.getLogger(__name__)


class CostModelService(CostModelInterface):
    """
    交易成本模型服务 / Trading Cost Model Service
    
    实现各种交易成本计算模型
    Implements various trading cost calculation models
    
    Requirements: 3.1, 3.2, 3.3, 3.4
    """
    
    # 大单警告阈值(占日均成交量比例) / Large order warning threshold
    LARGE_ORDER_THRESHOLD = 0.1  # 10%
    
    def calculate_commission(
        self,
        quantity: float,
        price: float,
        direction: str,
        config: CostModelConfig,
    ) -> float:
        """
        计算佣金 / Calculate commission
        
        支持固定费用、百分比、阶梯、每股等多种计费方式
        Supports fixed, percentage, tiered, and per-share fee types
        
        Args:
            quantity: 交易数量 / Trade quantity
            price: 交易价格 / Trade price
            direction: 交易方向 (buy/sell) / Trade direction
            config: 成本模型配置 / Cost model configuration
            
        Returns:
            float: 佣金金额 / Commission amount
            
        Requirements: 3.2
        """
        trade_value = quantity * price
        commission_config = config.commission
        
        # 根据费用类型计算 / Calculate based on fee type
        if commission_config.fee_type == FeeType.FIXED:
            commission = commission_config.rate
            
        elif commission_config.fee_type == FeeType.PERCENTAGE:
            commission = trade_value * commission_config.rate
            
        elif commission_config.fee_type == FeeType.PER_SHARE:
            commission = quantity * commission_config.rate
            
        elif commission_config.fee_type == FeeType.TIERED:
            commission = self._calculate_tiered_fee(trade_value, commission_config)
            
        else:
            commission = trade_value * commission_config.rate
        
        # 应用最低/最高限制 / Apply min/max limits
        if commission_config.min_fee > 0:
            commission = max(commission, commission_config.min_fee)
        
        if commission_config.max_fee and commission_config.max_fee > 0:
            commission = min(commission, commission_config.max_fee)
        
        return commission
    
    def _calculate_tiered_fee(
        self,
        trade_value: float,
        fee_config: FeeStructure,
    ) -> float:
        """
        计算阶梯费用 / Calculate tiered fee
        
        Args:
            trade_value: 交易金额 / Trade value
            fee_config: 费用配置 / Fee configuration
            
        Returns:
            float: 费用金额 / Fee amount
        """
        if not fee_config.tiers:
            return trade_value * fee_config.rate
        
        # 按阈值排序 / Sort by threshold
        tiers = sorted(fee_config.tiers, key=lambda x: x.get("threshold", 0))
        
        total_fee = 0.0
        remaining = trade_value
        prev_threshold = 0.0
        
        for tier in tiers:
            threshold = tier.get("threshold", float("inf"))
            rate = tier.get("rate", 0.0)
            
            if remaining <= 0:
                break
            
            tier_amount = min(remaining, threshold - prev_threshold)
            total_fee += tier_amount * rate
            remaining -= tier_amount
            prev_threshold = threshold
        
        # 剩余部分使用最后一档费率 / Use last tier rate for remaining
        if remaining > 0 and tiers:
            total_fee += remaining * tiers[-1].get("rate", 0.0)
        
        return total_fee
    
    def calculate_slippage(
        self,
        quantity: float,
        price: float,
        avg_volume: float,
        config: CostModelConfig,
    ) -> float:
        """
        计算滑点 / Calculate slippage
        
        支持固定、线性、平方根等滑点模型
        Supports fixed, linear, and square-root slippage models
        
        Args:
            quantity: 交易数量 / Trade quantity
            price: 交易价格 / Trade price
            avg_volume: 平均成交量 / Average volume
            config: 成本模型配置 / Cost model configuration
            
        Returns:
            float: 滑点成本 / Slippage cost
            
        Requirements: 3.3
        """
        if avg_volume <= 0:
            avg_volume = quantity * 10  # 默认假设 / Default assumption
        
        # 参与率 / Participation rate
        participation = quantity / avg_volume
        params = config.slippage_params
        
        if config.slippage_model == SlippageModelType.FIXED:
            # 固定滑点(基点) / Fixed slippage (basis points)
            slippage_bps = params.get("fixed_bps", 5.0)
            slippage_rate = slippage_bps / 10000
            
        elif config.slippage_model == SlippageModelType.LINEAR:
            # 线性滑点: slippage = alpha * participation / Linear slippage
            alpha = params.get("alpha", 0.1)
            slippage_rate = alpha * participation
            
        elif config.slippage_model == SlippageModelType.SQRT:
            # 平方根滑点: slippage = alpha * sqrt(participation) / Square-root slippage
            alpha = params.get("alpha", 0.1)
            slippage_rate = alpha * math.sqrt(participation)
            
        elif config.slippage_model == SlippageModelType.VOLUME_BASED:
            # 基于成交量的滑点 / Volume-based slippage
            base_bps = params.get("base_bps", 5.0)
            volume_factor = params.get("volume_factor", 0.5)
            slippage_rate = (base_bps / 10000) * (1 + volume_factor * participation)
            
        else:
            slippage_rate = 0.0005  # 默认5bps / Default 5bps
        
        return quantity * price * slippage_rate

    
    def calculate_market_impact(
        self,
        quantity: float,
        price: float,
        avg_volume: float,
        volatility: float,
        config: CostModelConfig,
    ) -> float:
        """
        计算市场冲击 / Calculate market impact
        
        支持线性、平方根、Almgren-Chriss等冲击模型
        Supports linear, square-root, and Almgren-Chriss impact models
        
        Args:
            quantity: 交易数量 / Trade quantity
            price: 交易价格 / Trade price
            avg_volume: 平均成交量 / Average volume
            volatility: 波动率(年化) / Volatility (annualized)
            config: 成本模型配置 / Cost model configuration
            
        Returns:
            float: 市场冲击成本 / Market impact cost
            
        Requirements: 3.4
        """
        if avg_volume <= 0:
            avg_volume = quantity * 10
        
        if volatility <= 0:
            volatility = 0.2  # 默认20%年化波动率 / Default 20% annual volatility
        
        # 参与率 / Participation rate
        participation = quantity / avg_volume
        params = config.impact_params
        
        if config.impact_model == ImpactModelType.LINEAR:
            # 线性冲击: impact = eta * participation * sigma / Linear impact
            eta = params.get("eta", 0.1)
            impact_rate = eta * participation * volatility
            
        elif config.impact_model == ImpactModelType.SQRT:
            # 平方根冲击: impact = eta * sqrt(participation) * sigma / Square-root impact
            eta = params.get("eta", 0.1)
            impact_rate = eta * math.sqrt(participation) * volatility
            
        elif config.impact_model == ImpactModelType.ALMGREN_CHRISS:
            # Almgren-Chriss模型 / Almgren-Chriss model
            # 临时冲击 + 永久冲击 / Temporary + Permanent impact
            gamma = params.get("gamma", 0.1)  # 永久冲击系数 / Permanent impact coefficient
            eta = params.get("eta", 0.1)  # 临时冲击系数 / Temporary impact coefficient
            
            # 永久冲击 / Permanent impact
            permanent = gamma * participation * volatility
            
            # 临时冲击 / Temporary impact
            temporary = eta * math.sqrt(participation) * volatility
            
            impact_rate = permanent + temporary
            
        elif config.impact_model == ImpactModelType.POWER_LAW:
            # 幂律模型: impact = eta * participation^beta * sigma / Power-law model
            eta = params.get("eta", 0.1)
            beta = params.get("beta", 0.5)
            impact_rate = eta * (participation ** beta) * volatility
            
        else:
            impact_rate = 0.001  # 默认10bps / Default 10bps
        
        return quantity * price * impact_rate
    
    def estimate_total_cost(
        self,
        symbol: str,
        quantity: float,
        price: float,
        direction: str,
        config: CostModelConfig,
        avg_volume: Optional[float] = None,
        volatility: Optional[float] = None,
    ) -> CostEstimate:
        """
        估算总成本 / Estimate total cost
        
        综合计算佣金、印花税、过户费、滑点、市场冲击
        Calculates commission, stamp duty, transfer fee, slippage, and market impact
        
        Args:
            symbol: 标的代码 / Symbol code
            quantity: 交易数量 / Trade quantity
            price: 交易价格 / Trade price
            direction: 交易方向 / Trade direction
            config: 成本模型配置 / Cost model configuration
            avg_volume: 平均成交量 / Average volume
            volatility: 波动率 / Volatility
            
        Returns:
            CostEstimate: 成本估算结果 / Cost estimate result
            
        Requirements: 3.1, 4.3
        """
        trade_value = quantity * price
        warnings = []
        
        # 1. 计算佣金 / Calculate commission
        commission = self.calculate_commission(quantity, price, direction, config)
        
        # 2. 计算印花税(如果适用) / Calculate stamp duty if applicable
        stamp_duty = 0.0
        if config.stamp_duty:
            # 印花税通常只在卖出时收取(A股) / Usually only on sell (CN stocks)
            if direction == "sell" or config.market_type != MarketType.CN_STOCK:
                stamp_duty = self._calculate_fee(trade_value, config.stamp_duty)
        
        # 3. 计算过户费(如果适用) / Calculate transfer fee if applicable
        transfer_fee = 0.0
        if config.transfer_fee:
            transfer_fee = self._calculate_fee(trade_value, config.transfer_fee)
        
        # 4. 计算滑点 / Calculate slippage
        slippage = 0.0
        if avg_volume and avg_volume > 0:
            slippage = self.calculate_slippage(quantity, price, avg_volume, config)
        
        # 5. 计算市场冲击 / Calculate market impact
        market_impact = 0.0
        if avg_volume and volatility:
            market_impact = self.calculate_market_impact(
                quantity, price, avg_volume, volatility, config
            )
        
        # 6. 大单警告 / Large order warning
        if avg_volume and quantity / avg_volume > self.LARGE_ORDER_THRESHOLD:
            warnings.append(
                f"Large order: {quantity/avg_volume:.1%} of average daily volume"
            )
        
        # 7. 成本占比警告 / Cost ratio warning
        total_cost = commission + stamp_duty + transfer_fee + slippage + market_impact
        cost_ratio = total_cost / trade_value if trade_value > 0 else 0
        
        if cost_ratio > 0.01:  # 超过1%
            warnings.append(f"High cost ratio: {cost_ratio:.2%}")
        
        # 构建结果 / Build result
        estimate = CostEstimate(
            symbol=symbol,
            quantity=quantity,
            price=price,
            direction=direction,
            commission=commission,
            stamp_duty=stamp_duty,
            transfer_fee=transfer_fee,
            slippage=slippage,
            market_impact=market_impact,
            total_cost=total_cost,
            cost_ratio=cost_ratio,
            warnings=warnings,
            cost_model_id=config.id,
            cost_model_name=config.name,
        )
        
        return estimate
    
    def _calculate_fee(self, trade_value: float, fee_config: FeeStructure) -> float:
        """
        计算费用 / Calculate fee
        """
        if fee_config.fee_type == FeeType.FIXED:
            fee = fee_config.rate
        elif fee_config.fee_type == FeeType.PERCENTAGE:
            fee = trade_value * fee_config.rate
        elif fee_config.fee_type == FeeType.TIERED:
            fee = self._calculate_tiered_fee(trade_value, fee_config)
        else:
            fee = trade_value * fee_config.rate
        
        if fee_config.min_fee > 0:
            fee = max(fee, fee_config.min_fee)
        if fee_config.max_fee and fee_config.max_fee > 0:
            fee = min(fee, fee_config.max_fee)
        
        return fee


# ============================================================================
# 默认成本模型模板 / Default Cost Model Templates
# ============================================================================

class DefaultCostModels:
    """
    默认成本模型模板 / Default Cost Model Templates
    
    提供各市场的默认成本模型配置
    Provides default cost model configurations for each market
    
    Requirements: 3.5
    """
    
    @staticmethod
    def cn_stock_default() -> CostModelConfig:
        """
        A股默认成本模型 / CN Stock default cost model
        
        - 佣金: 万分之三，最低5元 / Commission: 0.03%, min 5 CNY
        - 印花税: 千分之一(卖出) / Stamp duty: 0.1% (sell only)
        - 过户费: 万分之0.2 / Transfer fee: 0.002%
        """
        return CostModelConfig(
            name="CN Stock Default",
            market_type=MarketType.CN_STOCK,
            commission=FeeStructure(
                fee_type=FeeType.PERCENTAGE,
                rate=0.0003,  # 万三 / 0.03%
                min_fee=5.0,
                currency="CNY",
            ),
            stamp_duty=FeeStructure(
                fee_type=FeeType.PERCENTAGE,
                rate=0.001,  # 千一 / 0.1%
                currency="CNY",
            ),
            transfer_fee=FeeStructure(
                fee_type=FeeType.PERCENTAGE,
                rate=0.00002,  # 万分之0.2 / 0.002%
                currency="CNY",
            ),
            slippage_model=SlippageModelType.LINEAR,
            slippage_params={"alpha": 0.1},
            impact_model=ImpactModelType.SQRT,
            impact_params={"eta": 0.1},
            is_default=True,
        )
    
    @staticmethod
    def us_stock_default() -> CostModelConfig:
        """
        美股默认成本模型 / US Stock default cost model
        
        - 佣金: 每股$0.005，最低$1 / Commission: $0.005/share, min $1
        - 无印花税 / No stamp duty
        """
        return CostModelConfig(
            name="US Stock Default",
            market_type=MarketType.US_STOCK,
            commission=FeeStructure(
                fee_type=FeeType.PER_SHARE,
                rate=0.005,  # $0.005/股 / $0.005/share
                min_fee=1.0,
                currency="USD",
            ),
            slippage_model=SlippageModelType.SQRT,
            slippage_params={"alpha": 0.05},
            impact_model=ImpactModelType.ALMGREN_CHRISS,
            impact_params={"gamma": 0.05, "eta": 0.1},
            is_default=True,
        )
    
    @staticmethod
    def crypto_default() -> CostModelConfig:
        """
        加密货币默认成本模型 / Crypto default cost model
        
        - 佣金: 0.1% (Maker/Taker) / Commission: 0.1%
        - 无印花税 / No stamp duty
        """
        return CostModelConfig(
            name="Crypto Default",
            market_type=MarketType.CRYPTO,
            commission=FeeStructure(
                fee_type=FeeType.PERCENTAGE,
                rate=0.001,  # 0.1%
                currency="USDT",
            ),
            slippage_model=SlippageModelType.VOLUME_BASED,
            slippage_params={"base_bps": 10.0, "volume_factor": 1.0},
            impact_model=ImpactModelType.SQRT,
            impact_params={"eta": 0.15},
            is_default=True,
        )
    
    @staticmethod
    def get_default(market_type: MarketType) -> CostModelConfig:
        """
        获取市场默认成本模型 / Get default cost model for market
        
        Args:
            market_type: 市场类型 / Market type
            
        Returns:
            CostModelConfig: 默认成本模型 / Default cost model
        """
        defaults = {
            MarketType.CN_STOCK: DefaultCostModels.cn_stock_default,
            MarketType.US_STOCK: DefaultCostModels.us_stock_default,
            MarketType.CRYPTO: DefaultCostModels.crypto_default,
        }
        
        factory = defaults.get(market_type)
        if factory:
            return factory()
        
        # 返回通用默认 / Return generic default
        return CostModelConfig(
            name=f"{market_type.value} Default",
            market_type=market_type,
            commission=FeeStructure(
                fee_type=FeeType.PERCENTAGE,
                rate=0.001,
            ),
            is_default=True,
        )
