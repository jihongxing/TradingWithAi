"""
虚拟账户管理器 / Virtual Account Manager

管理模拟交易中的虚拟账户
Manages virtual accounts in simulation trading
"""
import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from uuid import UUID, uuid4

from src.services.simulation.simulation_engine.models import (
    VirtualAccount,
    Position,
    PositionSide,
)

logger = logging.getLogger(__name__)


class VirtualAccountManager:
    """
    虚拟账户管理器 / Virtual Account Manager
    
    提供虚拟账户的创建、持仓管理、盈亏计算等功能
    Provides account creation, position management, P&L calculation
    
    Features:
        - 账户创建和初始化 / Account creation and initialization
        - 持仓管理(增/改/平) / Position management (add/update/close)
        - 实时盈亏计算 / Real-time P&L calculation
        - 状态持久化到Redis / State persistence to Redis
        
    Example:
        >>> manager = VirtualAccountManager()
        >>> account = await manager.create_account(
        ...     session_id=uuid4(),
        ...     initial_capital=1000000.0
        ... )
        >>> await manager.add_position(
        ...     account.account_id,
        ...     symbol="000001.SZ",
        ...     quantity=1000,
        ...     price=10.5,
        ...     side="long"
        ... )
    """
    
    def __init__(self, redis_client: Optional[Any] = None):
        """
        初始化虚拟账户管理器 / Initialize virtual account manager
        
        Args:
            redis_client: Redis客户端(可选) / Redis client (optional)
        """
        self._redis = redis_client
        self._accounts: Dict[UUID, VirtualAccount] = {}
        self._lock = asyncio.Lock()
    
    async def create_account(
        self,
        session_id: UUID,
        initial_capital: float,
        account_id: Optional[UUID] = None
    ) -> VirtualAccount:
        """
        创建虚拟账户 / Create virtual account
        
        Args:
            session_id: 会话ID / Session ID
            initial_capital: 初始资金 / Initial capital
            account_id: 账户ID(可选) / Account ID (optional)
            
        Returns:
            VirtualAccount: 创建的虚拟账户 / Created virtual account
        """
        async with self._lock:
            account = VirtualAccount(
                account_id=account_id or uuid4(),
                session_id=session_id,
                initial_capital=initial_capital,
                cash=initial_capital,
                total_value=initial_capital,
            )
            
            self._accounts[account.account_id] = account
            
            # 持久化到Redis / Persist to Redis
            await self._save_to_redis(account)
            
            logger.info(
                f"Created virtual account {account.account_id} "
                f"with initial capital {initial_capital}"
            )
            
            return account
    
    async def get_account(self, account_id: UUID) -> Optional[VirtualAccount]:
        """
        获取虚拟账户 / Get virtual account
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            Optional[VirtualAccount]: 虚拟账户或None / Account or None
        """
        # 先从内存获取 / First try memory
        if account_id in self._accounts:
            return self._accounts[account_id]
        
        # 从Redis恢复 / Restore from Redis
        account = await self._load_from_redis(account_id)
        if account:
            self._accounts[account_id] = account
        
        return account
    
    async def add_position(
        self,
        account_id: UUID,
        symbol: str,
        quantity: float,
        price: float,
        side: str = "long",
        commission: float = 0.0,
        slippage: float = 0.0
    ) -> Position:
        """
        添加或更新持仓 / Add or update position
        
        Args:
            account_id: 账户ID / Account ID
            symbol: 标的代码 / Symbol code
            quantity: 数量 / Quantity
            price: 价格 / Price
            side: 方向 / Side (long/short)
            commission: 佣金 / Commission
            slippage: 滑点成本 / Slippage cost
            
        Returns:
            Position: 更新后的持仓 / Updated position
        """
        async with self._lock:
            account = await self.get_account(account_id)
            if not account:
                raise ValueError(f"Account {account_id} not found")
            
            # 计算交易成本 / Calculate trading cost
            trade_value = quantity * price
            total_cost = trade_value + commission + slippage
            
            # 检查现金是否足够 / Check if cash is sufficient
            if total_cost > account.cash:
                raise ValueError(
                    f"Insufficient cash: need {total_cost}, have {account.cash}"
                )
            
            # 更新现金 / Update cash
            account.cash -= total_cost
            account.total_commission += commission
            account.total_slippage += slippage
            
            # 更新持仓 / Update position
            if symbol in account.positions:
                position = account.positions[symbol]
                # 计算新的平均成本 / Calculate new average cost
                old_value = position.quantity * position.avg_cost
                new_value = quantity * price
                total_quantity = position.quantity + quantity
                
                if total_quantity > 0:
                    position.avg_cost = (old_value + new_value) / total_quantity
                    position.quantity = total_quantity
                else:
                    position.avg_cost = 0
                    position.quantity = 0
                
                position.update_market_value(price)
            else:
                position = Position(
                    symbol=symbol,
                    quantity=quantity,
                    avg_cost=price,
                    side=PositionSide(side),
                    last_price=price,
                    market_value=quantity * price,
                )
                account.positions[symbol] = position
            
            # 更新账户总值 / Update account total value
            account.calculate_total_value()
            account.updated_at = datetime.utcnow()
            account.version += 1
            
            # 持久化 / Persist
            await self._save_to_redis(account)
            
            logger.info(
                f"Added position: {symbol} qty={quantity} price={price} "
                f"account={account_id}"
            )
            
            return position
    
    async def close_position(
        self,
        account_id: UUID,
        symbol: str,
        quantity: float,
        price: float,
        commission: float = 0.0,
        slippage: float = 0.0,
        stamp_duty: float = 0.0
    ) -> float:
        """
        平仓 / Close position
        
        Args:
            account_id: 账户ID / Account ID
            symbol: 标的代码 / Symbol code
            quantity: 平仓数量 / Close quantity
            price: 平仓价格 / Close price
            commission: 佣金 / Commission
            slippage: 滑点成本 / Slippage cost
            stamp_duty: 印花税 / Stamp duty
            
        Returns:
            float: 实现盈亏 / Realized P&L
        """
        async with self._lock:
            account = await self.get_account(account_id)
            if not account:
                raise ValueError(f"Account {account_id} not found")
            
            if symbol not in account.positions:
                raise ValueError(f"No position for {symbol}")
            
            position = account.positions[symbol]
            
            if quantity > position.quantity:
                raise ValueError(
                    f"Close quantity {quantity} exceeds position {position.quantity}"
                )
            
            # 计算实现盈亏 / Calculate realized P&L
            if position.side == PositionSide.LONG:
                realized_pnl = (price - position.avg_cost) * quantity
            else:
                realized_pnl = (position.avg_cost - price) * quantity
            
            # 扣除交易成本 / Deduct trading costs
            total_cost = commission + slippage + stamp_duty
            realized_pnl -= total_cost
            
            # 更新持仓 / Update position
            position.quantity -= quantity
            position.realized_pnl += realized_pnl
            
            # 更新现金 / Update cash
            trade_value = quantity * price
            account.cash += trade_value - total_cost
            account.realized_pnl += realized_pnl
            account.total_commission += commission
            account.total_slippage += slippage
            
            # 如果持仓为0，删除持仓 / Remove position if quantity is 0
            if position.quantity <= 0:
                del account.positions[symbol]
            else:
                position.update_market_value(price)
            
            # 更新账户总值 / Update account total value
            account.calculate_total_value()
            account.updated_at = datetime.utcnow()
            account.version += 1
            
            # 持久化 / Persist
            await self._save_to_redis(account)
            
            logger.info(
                f"Closed position: {symbol} qty={quantity} price={price} "
                f"pnl={realized_pnl:.2f} account={account_id}"
            )
            
            return realized_pnl
    
    async def update_market_prices(
        self,
        account_id: UUID,
        prices: Dict[str, float]
    ) -> VirtualAccount:
        """
        更新市场价格并重新计算盈亏 / Update market prices and recalculate P&L
        
        Args:
            account_id: 账户ID / Account ID
            prices: 价格字典 {symbol: price} / Price dict
            
        Returns:
            VirtualAccount: 更新后的账户 / Updated account
        """
        async with self._lock:
            account = await self.get_account(account_id)
            if not account:
                raise ValueError(f"Account {account_id} not found")
            
            # 更新每个持仓的市值 / Update market value for each position
            for symbol, position in account.positions.items():
                if symbol in prices:
                    position.update_market_value(prices[symbol])
            
            # 重新计算账户总值 / Recalculate account total value
            account.calculate_total_value()
            account.updated_at = datetime.utcnow()
            
            return account
    
    async def get_position(
        self,
        account_id: UUID,
        symbol: str
    ) -> Optional[Position]:
        """
        获取持仓 / Get position
        
        Args:
            account_id: 账户ID / Account ID
            symbol: 标的代码 / Symbol code
            
        Returns:
            Optional[Position]: 持仓或None / Position or None
        """
        account = await self.get_account(account_id)
        if not account:
            return None
        return account.positions.get(symbol)
    
    async def get_all_positions(
        self,
        account_id: UUID
    ) -> Dict[str, Position]:
        """
        获取所有持仓 / Get all positions
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            Dict[str, Position]: 持仓字典 / Position dict
        """
        account = await self.get_account(account_id)
        if not account:
            return {}
        return account.positions
    
    async def get_cash(self, account_id: UUID) -> float:
        """
        获取现金余额 / Get cash balance
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            float: 现金余额 / Cash balance
        """
        account = await self.get_account(account_id)
        if not account:
            return 0.0
        return account.cash
    
    async def get_total_value(self, account_id: UUID) -> float:
        """
        获取账户总值 / Get account total value
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            float: 账户总值 / Total value
        """
        account = await self.get_account(account_id)
        if not account:
            return 0.0
        return account.calculate_total_value()
    
    async def get_pnl(self, account_id: UUID) -> Dict[str, float]:
        """
        获取盈亏信息 / Get P&L information
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            Dict[str, float]: 盈亏信息 / P&L info
        """
        account = await self.get_account(account_id)
        if not account:
            return {"realized": 0.0, "unrealized": 0.0, "total": 0.0}
        
        account.calculate_total_value()
        total_pnl = account.total_value - account.initial_capital
        
        return {
            "realized": account.realized_pnl,
            "unrealized": account.unrealized_pnl,
            "total": total_pnl,
            "return_rate": account.get_return_rate(),
        }
    
    async def save_state(self, account_id: UUID) -> bool:
        """
        保存账户状态到Redis / Save account state to Redis
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            bool: 是否成功 / Success
        """
        account = await self.get_account(account_id)
        if not account:
            return False
        return await self._save_to_redis(account)
    
    async def restore_state(self, account_id: UUID) -> Optional[VirtualAccount]:
        """
        从Redis恢复账户状态 / Restore account state from Redis
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            Optional[VirtualAccount]: 恢复的账户或None / Restored account or None
        """
        account = await self._load_from_redis(account_id)
        if account:
            self._accounts[account_id] = account
        return account
    
    async def _save_to_redis(self, account: VirtualAccount) -> bool:
        """
        保存到Redis / Save to Redis
        
        Args:
            account: 虚拟账户 / Virtual account
            
        Returns:
            bool: 是否成功 / Success
        """
        if not self._redis:
            return True  # 无Redis时跳过 / Skip if no Redis
        
        try:
            key = f"simulation:account:{account.account_id}"
            data = account.model_dump_json()
            await self._redis.set(key, data)
            await self._redis.expire(key, 86400 * 7)  # 7天过期 / 7 days TTL
            return True
        except Exception as e:
            logger.error(f"Failed to save account to Redis: {e}")
            return False
    
    async def _load_from_redis(self, account_id: UUID) -> Optional[VirtualAccount]:
        """
        从Redis加载 / Load from Redis
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            Optional[VirtualAccount]: 账户或None / Account or None
        """
        if not self._redis:
            return None
        
        try:
            key = f"simulation:account:{account_id}"
            data = await self._redis.get(key)
            if data:
                return VirtualAccount.model_validate_json(data)
            return None
        except Exception as e:
            logger.error(f"Failed to load account from Redis: {e}")
            return None
    
    async def delete_account(self, account_id: UUID) -> bool:
        """
        删除账户 / Delete account
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            bool: 是否成功 / Success
        """
        async with self._lock:
            if account_id in self._accounts:
                del self._accounts[account_id]
            
            if self._redis:
                try:
                    key = f"simulation:account:{account_id}"
                    await self._redis.delete(key)
                except Exception as e:
                    logger.error(f"Failed to delete account from Redis: {e}")
                    return False
            
            return True
