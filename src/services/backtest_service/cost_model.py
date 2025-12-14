"""
成本模型服务 / Cost Model Service

提供交易成本计算功能
Provides trading cost calculation functionality
"""
import logging
from typing import Dict, List, Tuple

from .interfaces import ICostModelService
from .models import (
    MarketType,
    CommissionConfig,
    SlippageConfig,
    CostTemplate,
)
from .exceptions import CostModelError

logger = logging.getLogger(__name__)


# 预定义的市场成本模板 / Predefined market cost templates
DEFAULT_TEMPLATES: Dict[MarketType, CostTemplate] = {
    MarketType.A_SHARE: CostTemplate(
        market_type=MarketType.A_SHARE,
        name="A股默认 / A-Share Default",
        commission=CommissionConfig(
            rate=0.0003,  # 万三 / 0.03%
            min_fee=5.0,  # 最低5元 / Minimum 5 CNY
            fixed_fee=0.0,
            per_share=0.0
        ),
        slippage=SlippageConfig(
            rate=0.001,  # 0.1%
            fixed=0.0
        ),
        stamp_duty_rate=0.001,  # 印花税千一(仅卖出) / 0.1% stamp duty (sell only)
        transfer_fee_rate=0.00002,  # 过户费万0.2 / 0.002% transfer fee
        description="A股市场默认成本配置 / Default cost config for A-share market"
    ),
    MarketType.US_STOCK: CostTemplate(
        market_type=MarketType.US_STOCK,
        name="美股默认 / US Stock Default",
        commission=CommissionConfig(
            rate=0.0,
            min_fee=1.0,  # 最低$1 / Minimum $1
            fixed_fee=0.0,
            per_share=0.005  # $0.005/股 / $0.005 per share
        ),
        slippage=SlippageConfig(
            rate=0.0005,  # 0.05%
            fixed=0.0
        ),
        stamp_duty_rate=0.0,  # 无印花税 / No stamp duty
        transfer_fee_rate=0.0,
        description="美股市场默认成本配置 / Default cost config for US stock market"
    ),
    MarketType.CRYPTO: CostTemplate(
        market_type=MarketType.CRYPTO,
        name="加密货币默认 / Crypto Default",
        commission=CommissionConfig(
            rate=0.001,  # 0.1% maker/taker
            min_fee=0.0,
            fixed_fee=0.0,
            per_share=0.0
        ),
        slippage=SlippageConfig(
            rate=0.002,  # 0.2%
            fixed=0.0
        ),
        stamp_duty_rate=0.0,
        transfer_fee_rate=0.0,
        description="加密货币市场默认成本配置 / Default cost config for crypto market"
    ),
    MarketType.FUTURES: CostTemplate(
        market_type=MarketType.FUTURES,
        name="期货默认 / Futures Default",
        commission=CommissionConfig(
            rate=0.00025,  # 万2.5
            min_fee=0.0,
            fixed_fee=0.0,
            per_share=0.0
        ),
        slippage=SlippageConfig(
            rate=0.0005,  # 0.05%
            fixed=0.0
        ),
        stamp_duty_rate=0.0,
        transfer_fee_rate=0.0,
        description="期货市场默认成本配置 / Default cost config for futures market"
    ),
}


class CostModelService(ICostModelService):
    """
    成本模型服务实现 / Cost Model Service Implementation
    
    提供交易成本计算功能，包括佣金、滑点、印花税等
    Provides trading cost calculation including commission, slippage, stamp duty
    """
    
    def __init__(self, custom_templates: Dict[MarketType, CostTemplate] = None):
        """
        初始化成本模型服务 / Initialize cost model service
        
        Args:
            custom_templates: 自定义模板(可选) / Custom templates (optional)
        """
        self._templates = DEFAULT_TEMPLATES.copy()
        if custom_templates:
            self._templates.update(custom_templates)
    
    def calculate_commission(
        self,
        trade_value: float,
        quantity: float,
        config: CommissionConfig
    ) -> float:
        """
        计算佣金 / Calculate commission
        
        支持多种计算方式:
        1. 按比例计算 (rate)
        2. 按每股计算 (per_share)
        3. 固定费用 (fixed_fee)
        4. 最低费用保证 (min_fee)
        
        Supports multiple calculation methods:
        1. Percentage-based (rate)
        2. Per-share based (per_share)
        3. Fixed fee (fixed_fee)
        4. Minimum fee guarantee (min_fee)
        
        Args:
            trade_value: 交易金额 / Trade value
            quantity: 交易数量 / Trade quantity
            config: 佣金配置 / Commission configuration
            
        Returns:
            float: 佣金金额 / Commission amount
        """
        if trade_value < 0 or quantity < 0:
            raise CostModelError(
                "Trade value and quantity must be non-negative",
                cost_type="commission",
                trade_value=trade_value
            )
        
        commission = 0.0
        
        # 按比例计算 / Percentage-based calculation
        if config.rate > 0:
            commission += trade_value * config.rate
        
        # 按每股计算 / Per-share calculation
        if config.per_share > 0:
            commission += quantity * config.per_share
        
        # 加上固定费用 / Add fixed fee
        commission += config.fixed_fee
        
        # 应用最低费用 / Apply minimum fee
        if config.min_fee > 0 and commission < config.min_fee:
            commission = config.min_fee
        
        logger.debug(
            f"Calculated commission: {commission:.4f} "
            f"(value={trade_value:.2f}, qty={quantity:.2f})"
        )
        
        return round(commission, 4)
    
    def calculate_slippage(
        self,
        price: float,
        side: str,
        config: SlippageConfig
    ) -> Tuple[float, float]:
        """
        计算滑点 / Calculate slippage
        
        买入时价格上滑，卖出时价格下滑
        Price slips up for buy, down for sell
        
        Args:
            price: 原始价格 / Original price
            side: 买卖方向 ("buy"/"sell") / Side
            config: 滑点配置 / Slippage configuration
            
        Returns:
            Tuple[float, float]: (调整后价格, 滑点成本) / (Adjusted price, slippage cost)
        """
        if price <= 0:
            raise CostModelError(
                "Price must be positive",
                cost_type="slippage",
                trade_value=price
            )
        
        side_lower = side.lower()
        if side_lower not in ("buy", "sell"):
            raise CostModelError(
                f"Invalid side: {side}. Must be 'buy' or 'sell'",
                cost_type="slippage"
            )
        
        # 计算滑点金额 / Calculate slippage amount
        slippage_amount = price * config.rate + config.fixed
        
        # 根据方向调整价格 / Adjust price based on direction
        # 买入: 价格上滑(不利) / Buy: price slips up (unfavorable)
        # 卖出: 价格下滑(不利) / Sell: price slips down (unfavorable)
        if side_lower == "buy":
            adjusted_price = price + slippage_amount
        else:
            adjusted_price = price - slippage_amount
        
        # 确保价格不为负 / Ensure price is not negative
        adjusted_price = max(adjusted_price, 0.0001)
        
        # 滑点成本 = |调整后价格 - 原始价格| / Slippage cost = |adjusted - original|
        slippage_cost = abs(adjusted_price - price)
        
        logger.debug(
            f"Calculated slippage: price {price:.4f} -> {adjusted_price:.4f} "
            f"(cost={slippage_cost:.4f}, side={side})"
        )
        
        return round(adjusted_price, 4), round(slippage_cost, 4)
    
    def calculate_stamp_duty(
        self,
        trade_value: float,
        side: str,
        rate: float
    ) -> float:
        """
        计算印花税 / Calculate stamp duty
        
        仅卖出时收取(A股规则)
        Only charged on sell (A-share rule)
        
        Args:
            trade_value: 交易金额 / Trade value
            side: 买卖方向 / Side
            rate: 印花税率 / Stamp duty rate
            
        Returns:
            float: 印花税金额 / Stamp duty amount
        """
        if trade_value < 0:
            raise CostModelError(
                "Trade value must be non-negative",
                cost_type="stamp_duty",
                trade_value=trade_value
            )
        
        # 仅卖出收取 / Only charge on sell
        if side.lower() != "sell":
            return 0.0
        
        stamp_duty = trade_value * rate
        
        logger.debug(f"Calculated stamp duty: {stamp_duty:.4f} (value={trade_value:.2f})")
        
        return round(stamp_duty, 4)
    
    def calculate_total_cost(
        self,
        price: float,
        quantity: float,
        side: str,
        commission_config: CommissionConfig,
        slippage_config: SlippageConfig,
        stamp_duty_rate: float = 0.0
    ) -> Dict[str, float]:
        """
        计算总交易成本 / Calculate total trading cost
        
        整合所有成本计算，返回详细的成本明细
        Integrates all cost calculations, returns detailed cost breakdown
        
        Args:
            price: 价格 / Price
            quantity: 数量 / Quantity
            side: 买卖方向 / Side
            commission_config: 佣金配置 / Commission config
            slippage_config: 滑点配置 / Slippage config
            stamp_duty_rate: 印花税率 / Stamp duty rate
            
        Returns:
            Dict[str, float]: 成本明细 / Cost breakdown
        """
        # 1. 计算滑点调整后的执行价格 / Calculate slippage-adjusted execution price
        execution_price, slippage_cost_per_unit = self.calculate_slippage(
            price, side, slippage_config
        )
        
        # 2. 计算交易总值(使用执行价格) / Calculate gross value (using execution price)
        gross_value = execution_price * quantity
        
        # 3. 计算佣金 / Calculate commission
        commission = self.calculate_commission(gross_value, quantity, commission_config)
        
        # 4. 计算印花税 / Calculate stamp duty
        stamp_duty = self.calculate_stamp_duty(gross_value, side, stamp_duty_rate)
        
        # 5. 计算总滑点成本 / Calculate total slippage cost
        slippage_cost = slippage_cost_per_unit * quantity
        
        # 6. 计算总成本 / Calculate total cost
        total_cost = commission + slippage_cost + stamp_duty
        
        # 7. 计算净值 / Calculate net value
        # 买入: 支出 = 交易值 + 成本 / Buy: outflow = value + cost
        # 卖出: 收入 = 交易值 - 成本 / Sell: inflow = value - cost
        if side.lower() == "buy":
            net_value = gross_value + total_cost
        else:
            net_value = gross_value - total_cost
        
        result = {
            "original_price": round(price, 4),
            "execution_price": round(execution_price, 4),
            "quantity": round(quantity, 4),
            "gross_value": round(gross_value, 4),
            "commission": round(commission, 4),
            "slippage_cost": round(slippage_cost, 4),
            "stamp_duty": round(stamp_duty, 4),
            "total_cost": round(total_cost, 4),
            "net_value": round(net_value, 4),
            "side": side.lower()
        }
        
        logger.debug(f"Total cost calculation: {result}")
        
        return result
    
    def get_template(self, market_type: MarketType) -> CostTemplate:
        """
        获取市场成本模板 / Get market cost template
        
        Args:
            market_type: 市场类型 / Market type
            
        Returns:
            CostTemplate: 成本模板 / Cost template
        """
        if market_type not in self._templates:
            # 返回自定义市场的默认模板 / Return default template for custom market
            return CostTemplate(
                market_type=market_type,
                name=f"Custom - {market_type.value}",
                commission=CommissionConfig(),
                slippage=SlippageConfig(),
                stamp_duty_rate=0.0,
                description="自定义市场默认配置 / Default config for custom market"
            )
        
        return self._templates[market_type]
    
    def list_templates(self) -> List[CostTemplate]:
        """
        列出所有成本模板 / List all cost templates
        
        Returns:
            List[CostTemplate]: 模板列表 / List of templates
        """
        return list(self._templates.values())
    
    def create_custom_template(
        self,
        market_type: MarketType,
        name: str,
        commission: CommissionConfig = None,
        slippage: SlippageConfig = None,
        stamp_duty_rate: float = 0.0,
        description: str = ""
    ) -> CostTemplate:
        """
        创建自定义成本模板 / Create custom cost template
        
        可以基于现有模板进行覆盖
        Can override based on existing template
        
        Args:
            market_type: 市场类型 / Market type
            name: 模板名称 / Template name
            commission: 佣金配置(可选) / Commission config (optional)
            slippage: 滑点配置(可选) / Slippage config (optional)
            stamp_duty_rate: 印花税率 / Stamp duty rate
            description: 描述 / Description
            
        Returns:
            CostTemplate: 创建的模板 / Created template
        """
        # 获取基础模板 / Get base template
        base_template = self.get_template(market_type)
        
        template = CostTemplate(
            market_type=market_type,
            name=name,
            commission=commission or base_template.commission,
            slippage=slippage or base_template.slippage,
            stamp_duty_rate=stamp_duty_rate if stamp_duty_rate > 0 else base_template.stamp_duty_rate,
            description=description or f"Custom template based on {base_template.name}"
        )
        
        logger.info(f"Created custom template: {name} for {market_type.value}")
        
        return template
