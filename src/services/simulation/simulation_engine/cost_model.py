"""
成本模型引擎 / Cost Model Engine

计算交易成本(佣金、滑点、印花税等)
Calculates trading costs (commission, slippage, stamp duty, etc.)
"""
import logging
from typing import Dict, Any, Optional
from uuid import UUID

from src.services.simulation.simulation_engine.models import (
    CostConfig,
    CostModel,
    CommissionType,
    SlippageType,
)

logger = logging.getLogger(__name__)


# 预定义市场模板 / Predefined market templates
MARKET_TEMPLATES: Dict[str, CostConfig] = {
    "a_share": CostConfig(
        commission_type=CommissionType.PERCENTAGE,
        commission_rate=0.0003,  # 万三 / 0.03%
        commission_min=5.0,      # 最低5元 / Min 5 CNY
        slippage_type=SlippageType.PERCENTAGE,
        slippage_rate=0.001,     # 0.1%
        stamp_duty_rate=0.001,   # 印花税千一(仅卖出) / 0.1% sell only
        transfer_fee_rate=0.00002,  # 过户费万0.2 / 0.002%
    ),
    "us_stock": CostConfig(
        commission_type=CommissionType.PER_SHARE,
        commission_rate=0.005,   # $0.005/股 / per share
        commission_min=1.0,      # 最低$1 / Min $1
        slippage_type=SlippageType.PERCENTAGE,
        slippage_rate=0.0005,    # 0.05%
        stamp_duty_rate=0.0,     # 无印花税 / No stamp duty
        transfer_fee_rate=0.0,
    ),
    "crypto": CostConfig(
        commission_type=CommissionType.PERCENTAGE,
        commission_rate=0.001,   # 0.1%
        commission_min=0.0,
        slippage_type=SlippageType.PERCENTAGE,
        slippage_rate=0.002,     # 0.2%
        stamp_duty_rate=0.0,
        transfer_fee_rate=0.0,
    ),
    "futures": CostConfig(
        commission_type=CommissionType.PERCENTAGE,
        commission_rate=0.00005,  # 万0.5
        commission_min=0.0,
        slippage_type=SlippageType.FIXED,
        slippage_fixed=1.0,      # 1个tick
        stamp_duty_rate=0.0,
        transfer_fee_rate=0.0,
    ),
}


class CostModelEngine:
    """
    成本模型引擎 / Cost Model Engine
    
    计算交易成本，支持多种佣金和滑点模型
    Calculates trading costs with multiple commission and slippage models
    
    Features:
        - 固定/百分比/每股佣金 / Fixed/percentage/per-share commission
        - 固定/百分比/成交量滑点 / Fixed/percentage/volume-based slippage
        - 印花税和过户费 / Stamp duty and transfer fee
        - 预定义市场模板 / Predefined market templates
        
    Example:
        >>> engine = CostModelEngine()
        >>> costs = engine.calculate_costs(
        ...     price=10.5,
        ...     quantity=1000,
        ...     side="buy",
        ...     market_type="a_share"
        ... )
        >>> print(f"Commission: {costs['commission']}")
    """
    
    def __init__(self, default_config: Optional[CostConfig] = None):
        """
        初始化成本模型引擎 / Initialize cost model engine
        
        Args:
            default_config: 默认成本配置 / Default cost configuration
        """
        self._default_config = default_config or MARKET_TEMPLATES["a_share"]
        self._custom_models: Dict[UUID, CostModel] = {}
    
    def calculate_costs(
        self,
        price: float,
        quantity: float,
        side: str,
        config: Optional[CostConfig] = None,
        market_type: Optional[str] = None,
        volume: Optional[float] = None
    ) -> Dict[str, float]:
        """
        计算交易成本 / Calculate trading costs
        
        Args:
            price: 价格 / Price
            quantity: 数量 / Quantity
            side: 买卖方向 / Side (buy/sell)
            config: 成本配置(可选) / Cost config (optional)
            market_type: 市场类型(可选) / Market type (optional)
            volume: 市场成交量(用于成交量滑点) / Market volume
            
        Returns:
            Dict[str, float]: 成本明细 / Cost breakdown
        """
        # 确定使用的配置 / Determine config to use
        if config:
            cost_config = config
        elif market_type and market_type in MARKET_TEMPLATES:
            cost_config = MARKET_TEMPLATES[market_type]
        else:
            cost_config = self._default_config
        
        trade_value = price * quantity
        
        # 计算佣金 / Calculate commission
        commission = self._calculate_commission(
            trade_value=trade_value,
            quantity=quantity,
            config=cost_config
        )
        
        # 计算滑点 / Calculate slippage
        slippage = self._calculate_slippage(
            price=price,
            quantity=quantity,
            config=cost_config,
            volume=volume
        )
        
        # 计算印花税(仅卖出) / Calculate stamp duty (sell only)
        stamp_duty = 0.0
        if side == "sell" and cost_config.stamp_duty_rate > 0:
            stamp_duty = trade_value * cost_config.stamp_duty_rate
        
        # 计算过户费 / Calculate transfer fee
        transfer_fee = trade_value * cost_config.transfer_fee_rate
        
        # 总成本 / Total cost
        total_cost = commission + slippage + stamp_duty + transfer_fee
        
        return {
            "commission": round(commission, 4),
            "slippage": round(slippage, 4),
            "stamp_duty": round(stamp_duty, 4),
            "transfer_fee": round(transfer_fee, 4),
            "total_cost": round(total_cost, 4),
            "trade_value": round(trade_value, 4),
        }
    
    def _calculate_commission(
        self,
        trade_value: float,
        quantity: float,
        config: CostConfig
    ) -> float:
        """
        计算佣金 / Calculate commission
        
        Args:
            trade_value: 交易金额 / Trade value
            quantity: 数量 / Quantity
            config: 成本配置 / Cost config
            
        Returns:
            float: 佣金金额 / Commission amount
        """
        if config.commission_type == CommissionType.FIXED:
            commission = config.commission_fixed
        elif config.commission_type == CommissionType.PERCENTAGE:
            commission = trade_value * config.commission_rate
        elif config.commission_type == CommissionType.PER_SHARE:
            commission = quantity * config.commission_rate
        else:
            commission = 0.0
        
        # 应用最低佣金 / Apply minimum commission
        if config.commission_min > 0:
            commission = max(commission, config.commission_min)
        
        return commission
    
    def _calculate_slippage(
        self,
        price: float,
        quantity: float,
        config: CostConfig,
        volume: Optional[float] = None
    ) -> float:
        """
        计算滑点 / Calculate slippage
        
        Args:
            price: 价格 / Price
            quantity: 数量 / Quantity
            config: 成本配置 / Cost config
            volume: 市场成交量 / Market volume
            
        Returns:
            float: 滑点成本 / Slippage cost
        """
        if config.slippage_type == SlippageType.FIXED:
            # 固定滑点(价格单位) / Fixed slippage (price units)
            slippage = config.slippage_fixed * quantity
        elif config.slippage_type == SlippageType.PERCENTAGE:
            # 百分比滑点 / Percentage slippage
            slippage = price * quantity * config.slippage_rate
        elif config.slippage_type == SlippageType.VOLUME_BASED:
            # 基于成交量的滑点 / Volume-based slippage
            if volume and volume > 0:
                # 成交量占比越大，滑点越大 / Higher volume ratio = higher slippage
                volume_ratio = quantity / volume
                impact = volume_ratio * config.volume_impact_factor
                slippage = price * quantity * impact
            else:
                # 无成交量数据时使用百分比 / Use percentage if no volume
                slippage = price * quantity * config.slippage_rate
        else:
            slippage = 0.0
        
        return slippage
    
    def calculate_fill_price(
        self,
        price: float,
        side: str,
        config: Optional[CostConfig] = None,
        market_type: Optional[str] = None,
        volume: Optional[float] = None,
        quantity: float = 1.0
    ) -> float:
        """
        计算成交价格(含滑点) / Calculate fill price (with slippage)
        
        Args:
            price: 原始价格 / Original price
            side: 买卖方向 / Side (buy/sell)
            config: 成本配置 / Cost config
            market_type: 市场类型 / Market type
            volume: 市场成交量 / Market volume
            quantity: 数量 / Quantity
            
        Returns:
            float: 成交价格 / Fill price
        """
        # 确定使用的配置 / Determine config to use
        if config:
            cost_config = config
        elif market_type and market_type in MARKET_TEMPLATES:
            cost_config = MARKET_TEMPLATES[market_type]
        else:
            cost_config = self._default_config
        
        # 计算滑点金额 / Calculate slippage amount
        slippage_per_unit = self._calculate_slippage(
            price=price,
            quantity=1.0,
            config=cost_config,
            volume=volume
        )
        
        # 买入价格上滑，卖出价格下滑 / Buy slips up, sell slips down
        if side == "buy":
            fill_price = price + slippage_per_unit
        else:
            fill_price = price - slippage_per_unit
        
        return round(fill_price, 4)
    
    def get_market_template(self, market_type: str) -> Optional[CostConfig]:
        """
        获取市场模板 / Get market template
        
        Args:
            market_type: 市场类型 / Market type
            
        Returns:
            Optional[CostConfig]: 成本配置或None / Cost config or None
        """
        return MARKET_TEMPLATES.get(market_type)
    
    def list_market_templates(self) -> Dict[str, CostConfig]:
        """
        列出所有市场模板 / List all market templates
        
        Returns:
            Dict[str, CostConfig]: 市场模板字典 / Market template dict
        """
        return MARKET_TEMPLATES.copy()
    
    def register_custom_model(self, model: CostModel) -> None:
        """
        注册自定义成本模型 / Register custom cost model
        
        Args:
            model: 成本模型 / Cost model
        """
        self._custom_models[model.model_id] = model
        logger.info(f"Registered custom cost model: {model.name}")
    
    def get_custom_model(self, model_id: UUID) -> Optional[CostModel]:
        """
        获取自定义成本模型 / Get custom cost model
        
        Args:
            model_id: 模型ID / Model ID
            
        Returns:
            Optional[CostModel]: 成本模型或None / Cost model or None
        """
        return self._custom_models.get(model_id)
    
    def calculate_with_model(
        self,
        model_id: UUID,
        price: float,
        quantity: float,
        side: str,
        volume: Optional[float] = None
    ) -> Dict[str, float]:
        """
        使用指定模型计算成本 / Calculate costs with specified model
        
        Args:
            model_id: 模型ID / Model ID
            price: 价格 / Price
            quantity: 数量 / Quantity
            side: 买卖方向 / Side
            volume: 市场成交量 / Market volume
            
        Returns:
            Dict[str, float]: 成本明细 / Cost breakdown
        """
        model = self._custom_models.get(model_id)
        if not model:
            raise ValueError(f"Cost model {model_id} not found")
        
        return self.calculate_costs(
            price=price,
            quantity=quantity,
            side=side,
            config=model.config,
            volume=volume
        )
