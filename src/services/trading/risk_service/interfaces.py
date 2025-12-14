"""
风控服务接口定义 / Risk Service Interface Definitions

定义风控服务的抽象接口
Defines abstract interfaces for risk service
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Dict, Any

from src.services.trading.risk_service.models import (
    RiskRule,
    RiskRuleType,
    RiskCheckResult,
    RiskAlert,
)


class IRiskService(ABC):
    """
    风控服务接口 / Risk Service Interface
    
    处理风险检查和规则管理
    Handles risk checking and rule management
    """
    
    @abstractmethod
    async def check_risk(
        self,
        account_id: str,
        symbol: str,
        side: str,
        quantity: float,
        price: float
    ) -> RiskCheckResult:
        """
        执行风控检查 / Execute risk check
        
        Args:
            account_id: 账户ID / Account ID
            symbol: 标的代码 / Symbol code
            side: 买卖方向 / Side (buy/sell)
            quantity: 数量 / Quantity
            price: 价格 / Price
            
        Returns:
            RiskCheckResult: 风控检查结果 / Risk check result
        """
        pass
    
    @abstractmethod
    async def get_account_status(self, account_id: str) -> Dict[str, Any]:
        """
        获取账户风控状态 / Get account risk status
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            Dict[str, Any]: 账户风控状态 / Account risk status
        """
        pass


class IRiskRuleRepository(ABC):
    """
    风控规则仓库接口 / Risk Rule Repository Interface
    
    处理风控规则的CRUD操作
    Handles CRUD operations for risk rules
    """
    
    @abstractmethod
    async def create(self, rule: RiskRule) -> RiskRule:
        """创建规则 / Create rule"""
        pass
    
    @abstractmethod
    async def get(self, rule_id: str) -> Optional[RiskRule]:
        """获取规则 / Get rule"""
        pass
    
    @abstractmethod
    async def update(self, rule: RiskRule) -> RiskRule:
        """更新规则 / Update rule"""
        pass
    
    @abstractmethod
    async def delete(self, rule_id: str) -> bool:
        """删除规则 / Delete rule"""
        pass
    
    @abstractmethod
    async def list_by_account(
        self,
        account_id: str,
        enabled_only: bool = True
    ) -> List[RiskRule]:
        """
        列出账户规则 / List account rules
        
        Args:
            account_id: 账户ID / Account ID
            enabled_only: 仅启用的规则 / Only enabled rules
            
        Returns:
            List[RiskRule]: 规则列表 / Rule list
        """
        pass
    
    @abstractmethod
    async def list_global_rules(self, enabled_only: bool = True) -> List[RiskRule]:
        """
        列出全局规则 / List global rules
        
        Args:
            enabled_only: 仅启用的规则 / Only enabled rules
            
        Returns:
            List[RiskRule]: 规则列表 / Rule list
        """
        pass


class IRiskStateManager(ABC):
    """
    风控状态管理器接口 / Risk State Manager Interface
    
    管理账户的风控状态(持仓、盈亏、交易频率)
    Manages account risk state (positions, P&L, trade frequency)
    """
    
    @abstractmethod
    async def get_position(self, account_id: str, symbol: str) -> float:
        """获取持仓 / Get position"""
        pass
    
    @abstractmethod
    async def update_position(
        self,
        account_id: str,
        symbol: str,
        delta: float
    ) -> float:
        """更新持仓 / Update position"""
        pass
    
    @abstractmethod
    async def get_daily_pnl(self, account_id: str) -> float:
        """获取日盈亏 / Get daily P&L"""
        pass
    
    @abstractmethod
    async def update_pnl(self, account_id: str, pnl_delta: float) -> float:
        """更新盈亏 / Update P&L"""
        pass
    
    @abstractmethod
    async def get_trade_count(self, account_id: str) -> int:
        """获取交易次数 / Get trade count"""
        pass
    
    @abstractmethod
    async def increment_trade_count(self, account_id: str) -> int:
        """增加交易次数 / Increment trade count"""
        pass
    
    @abstractmethod
    async def is_circuit_breaker_active(self, account_id: str) -> bool:
        """检查熔断器是否激活 / Check if circuit breaker is active"""
        pass
    
    @abstractmethod
    async def activate_circuit_breaker(
        self,
        account_id: str,
        reason: str
    ) -> None:
        """激活熔断器 / Activate circuit breaker"""
        pass


class IRuleEngine(ABC):
    """
    规则引擎接口 / Rule Engine Interface
    
    执行风控规则检查
    Executes risk rule checks
    """
    
    @abstractmethod
    async def execute_rules(
        self,
        rules: List[RiskRule],
        context: Dict[str, Any]
    ) -> RiskCheckResult:
        """
        执行规则列表 / Execute rule list
        
        Args:
            rules: 规则列表(按优先级排序) / Rule list (sorted by priority)
            context: 执行上下文 / Execution context
            
        Returns:
            RiskCheckResult: 检查结果 / Check result
        """
        pass
