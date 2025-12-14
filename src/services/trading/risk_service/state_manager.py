"""
风控状态管理器实现 / Risk State Manager Implementation

管理账户的风控状态(持仓、盈亏、交易频率)
Manages account risk state (positions, P&L, trade frequency)
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, Optional

from src.services.trading.risk_service.interfaces import IRiskStateManager

logger = logging.getLogger(__name__)


class InMemoryRiskStateManager(IRiskStateManager):
    """
    内存风控状态管理器 / In-Memory Risk State Manager
    
    用于开发和测试环境
    For development and testing environments
    """
    
    def __init__(self):
        """初始化状态管理器 / Initialize state manager"""
        # 持仓: {account_id: {symbol: quantity}}
        self._positions: Dict[str, Dict[str, float]] = {}
        # 日盈亏: {account_id: pnl}
        self._daily_pnl: Dict[str, float] = {}
        # 交易次数: {account_id: count}
        self._trade_counts: Dict[str, int] = {}
        # 熔断器状态: {account_id: {active: bool, reason: str, activated_at: datetime}}
        self._circuit_breakers: Dict[str, Dict[str, Any]] = {}
        # 累计亏损: {account_id: loss}
        self._cumulative_loss: Dict[str, float] = {}
        # 最后重置时间
        self._last_reset: Optional[datetime] = None
    
    async def get_position(self, account_id: str, symbol: str) -> float:
        """
        获取持仓 / Get position
        
        Args:
            account_id: 账户ID / Account ID
            symbol: 标的代码 / Symbol code
            
        Returns:
            float: 持仓数量 / Position quantity
        """
        return self._positions.get(account_id, {}).get(symbol, 0.0)
    
    async def update_position(
        self,
        account_id: str,
        symbol: str,
        delta: float
    ) -> float:
        """
        更新持仓 / Update position
        
        Args:
            account_id: 账户ID / Account ID
            symbol: 标的代码 / Symbol code
            delta: 变化量 / Delta
            
        Returns:
            float: 更新后的持仓 / Updated position
        """
        if account_id not in self._positions:
            self._positions[account_id] = {}
        
        current = self._positions[account_id].get(symbol, 0.0)
        new_position = current + delta
        self._positions[account_id][symbol] = new_position
        
        logger.debug(f"Updated position for {account_id}/{symbol}: {current} -> {new_position}")
        return new_position
    
    async def get_total_position(self, account_id: str) -> float:
        """
        获取总持仓 / Get total position
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            float: 总持仓数量 / Total position quantity
        """
        positions = self._positions.get(account_id, {})
        return sum(abs(pos) for pos in positions.values())
    
    async def get_all_positions(self, account_id: str) -> Dict[str, float]:
        """
        获取所有持仓 / Get all positions
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            Dict[str, float]: 持仓字典 / Position dictionary
        """
        return self._positions.get(account_id, {}).copy()
    
    async def get_daily_pnl(self, account_id: str) -> float:
        """
        获取日盈亏 / Get daily P&L
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            float: 日盈亏 / Daily P&L
        """
        await self._check_daily_reset()
        return self._daily_pnl.get(account_id, 0.0)
    
    async def update_pnl(self, account_id: str, pnl_delta: float) -> float:
        """
        更新盈亏 / Update P&L
        
        Args:
            account_id: 账户ID / Account ID
            pnl_delta: 盈亏变化 / P&L delta
            
        Returns:
            float: 更新后的日盈亏 / Updated daily P&L
        """
        await self._check_daily_reset()
        
        current = self._daily_pnl.get(account_id, 0.0)
        new_pnl = current + pnl_delta
        self._daily_pnl[account_id] = new_pnl
        
        # 更新累计亏损 / Update cumulative loss
        if pnl_delta < 0:
            current_loss = self._cumulative_loss.get(account_id, 0.0)
            self._cumulative_loss[account_id] = current_loss + abs(pnl_delta)
        
        logger.debug(f"Updated P&L for {account_id}: {current} -> {new_pnl}")
        return new_pnl
    
    async def get_cumulative_loss(self, account_id: str) -> float:
        """
        获取累计亏损 / Get cumulative loss
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            float: 累计亏损 / Cumulative loss
        """
        return self._cumulative_loss.get(account_id, 0.0)
    
    async def get_trade_count(self, account_id: str) -> int:
        """
        获取交易次数 / Get trade count
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            int: 交易次数 / Trade count
        """
        await self._check_daily_reset()
        return self._trade_counts.get(account_id, 0)
    
    async def increment_trade_count(self, account_id: str) -> int:
        """
        增加交易次数 / Increment trade count
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            int: 更新后的交易次数 / Updated trade count
        """
        await self._check_daily_reset()
        
        current = self._trade_counts.get(account_id, 0)
        new_count = current + 1
        self._trade_counts[account_id] = new_count
        
        logger.debug(f"Incremented trade count for {account_id}: {new_count}")
        return new_count
    
    async def is_circuit_breaker_active(self, account_id: str) -> bool:
        """
        检查熔断器是否激活 / Check if circuit breaker is active
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            bool: 是否激活 / Whether active
        """
        cb = self._circuit_breakers.get(account_id, {})
        return cb.get("active", False)
    
    async def activate_circuit_breaker(
        self,
        account_id: str,
        reason: str
    ) -> None:
        """
        激活熔断器 / Activate circuit breaker
        
        Args:
            account_id: 账户ID / Account ID
            reason: 激活原因 / Activation reason
        """
        self._circuit_breakers[account_id] = {
            "active": True,
            "reason": reason,
            "activated_at": datetime.now(timezone.utc),
        }
        logger.warning(f"Circuit breaker activated for {account_id}: {reason}")
    
    async def deactivate_circuit_breaker(self, account_id: str) -> None:
        """
        停用熔断器 / Deactivate circuit breaker
        
        Args:
            account_id: 账户ID / Account ID
        """
        if account_id in self._circuit_breakers:
            self._circuit_breakers[account_id]["active"] = False
            logger.info(f"Circuit breaker deactivated for {account_id}")
    
    async def get_circuit_breaker_info(self, account_id: str) -> Dict[str, Any]:
        """
        获取熔断器信息 / Get circuit breaker info
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            Dict[str, Any]: 熔断器信息 / Circuit breaker info
        """
        return self._circuit_breakers.get(account_id, {
            "active": False,
            "reason": "",
            "activated_at": None,
        })
    
    async def get_account_status(self, account_id: str) -> Dict[str, Any]:
        """
        获取账户完整状态 / Get complete account status
        
        Args:
            account_id: 账户ID / Account ID
            
        Returns:
            Dict[str, Any]: 账户状态 / Account status
        """
        return {
            "account_id": account_id,
            "positions": await self.get_all_positions(account_id),
            "total_position": await self.get_total_position(account_id),
            "daily_pnl": await self.get_daily_pnl(account_id),
            "cumulative_loss": await self.get_cumulative_loss(account_id),
            "trade_count": await self.get_trade_count(account_id),
            "circuit_breaker": await self.get_circuit_breaker_info(account_id),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    
    async def _check_daily_reset(self) -> None:
        """
        检查是否需要日重置 / Check if daily reset is needed
        """
        now = datetime.now(timezone.utc)
        
        if self._last_reset is None:
            self._last_reset = now
            return
        
        # 检查是否跨天 / Check if crossed midnight
        if now.date() > self._last_reset.date():
            logger.info("Performing daily reset of risk state")
            self._daily_pnl.clear()
            self._trade_counts.clear()
            self._cumulative_loss.clear()
            self._last_reset = now


class RedisRiskStateManager(IRiskStateManager):
    """
    Redis风控状态管理器 / Redis Risk State Manager
    
    生产环境使用，支持分布式和持久化
    For production, supports distributed and persistence
    """
    
    def __init__(self, redis_client):
        """
        初始化状态管理器 / Initialize state manager
        
        Args:
            redis_client: Redis客户端 / Redis client
        """
        self._redis = redis_client
        self._key_prefix = "risk:state:"
    
    def _key(self, *parts: str) -> str:
        """生成Redis键 / Generate Redis key"""
        return self._key_prefix + ":".join(parts)
    
    async def get_position(self, account_id: str, symbol: str) -> float:
        """获取持仓 / Get position"""
        key = self._key("positions", account_id, symbol)
        value = await self._redis.get(key)
        return float(value) if value else 0.0
    
    async def update_position(
        self,
        account_id: str,
        symbol: str,
        delta: float
    ) -> float:
        """更新持仓 / Update position"""
        key = self._key("positions", account_id, symbol)
        new_value = await self._redis.incrbyfloat(key, delta)
        return float(new_value)
    
    async def get_daily_pnl(self, account_id: str) -> float:
        """获取日盈亏 / Get daily P&L"""
        key = self._key("daily_pnl", account_id, self._today_str())
        value = await self._redis.get(key)
        return float(value) if value else 0.0
    
    async def update_pnl(self, account_id: str, pnl_delta: float) -> float:
        """更新盈亏 / Update P&L"""
        key = self._key("daily_pnl", account_id, self._today_str())
        new_value = await self._redis.incrbyfloat(key, pnl_delta)
        
        # 设置过期时间(2天) / Set expiration (2 days)
        await self._redis.expire(key, 172800)
        
        # 更新累计亏损 / Update cumulative loss
        if pnl_delta < 0:
            loss_key = self._key("cumulative_loss", account_id)
            await self._redis.incrbyfloat(loss_key, abs(pnl_delta))
        
        return float(new_value)
    
    async def get_trade_count(self, account_id: str) -> int:
        """获取交易次数 / Get trade count"""
        key = self._key("trade_count", account_id, self._today_str())
        value = await self._redis.get(key)
        return int(value) if value else 0
    
    async def increment_trade_count(self, account_id: str) -> int:
        """增加交易次数 / Increment trade count"""
        key = self._key("trade_count", account_id, self._today_str())
        new_value = await self._redis.incr(key)
        
        # 设置过期时间(2天) / Set expiration (2 days)
        await self._redis.expire(key, 172800)
        
        return int(new_value)
    
    async def is_circuit_breaker_active(self, account_id: str) -> bool:
        """检查熔断器是否激活 / Check if circuit breaker is active"""
        key = self._key("circuit_breaker", account_id)
        value = await self._redis.hget(key, "active")
        return value == "1" or value == b"1"
    
    async def activate_circuit_breaker(
        self,
        account_id: str,
        reason: str
    ) -> None:
        """激活熔断器 / Activate circuit breaker"""
        key = self._key("circuit_breaker", account_id)
        await self._redis.hset(key, mapping={
            "active": "1",
            "reason": reason,
            "activated_at": datetime.now(timezone.utc).isoformat(),
        })
        logger.warning(f"Circuit breaker activated for {account_id}: {reason}")
    
    def _today_str(self) -> str:
        """获取今日日期字符串 / Get today's date string"""
        return datetime.now(timezone.utc).strftime("%Y%m%d")
