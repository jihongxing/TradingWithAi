"""
持仓管理服务 / Position Manager Service

处理持仓的更新、查询和对账
Handles position updates, queries and reconciliation
"""

import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from src.services.trading_gateway.interfaces import (
    PositionManagerInterface,
    BrokerAdapterInterface,
)
from src.services.trading_gateway.models import (
    Position,
    Fill,
    OrderSide,
)
from src.services.trading_gateway.repository import IPositionRepository
from src.services.trading_gateway.exceptions import (
    PositionNotFoundError,
    PositionReconciliationError,
)

logger = logging.getLogger(__name__)


class PositionManager(PositionManagerInterface):
    """
    持仓管理器实现 / Position Manager Implementation
    
    提供持仓管理功能:
    - 根据成交更新持仓 / Update position from fills
    - 持仓查询 / Position query
    - 持仓对账 / Position reconciliation
    - 快照导出 / Snapshot export
    
    Example:
        >>> manager = PositionManager(position_repo, broker_adapters)
        >>> fill = Fill(...)
        >>> position = await manager.update_position(fill)
    """
    
    def __init__(
        self,
        position_repository: IPositionRepository,
        broker_adapters: Optional[Dict[str, BrokerAdapterInterface]] = None
    ):
        """
        初始化持仓管理器 / Initialize position manager
        
        Args:
            position_repository: 持仓仓库 / Position repository
            broker_adapters: 券商适配器映射 / Broker adapter mapping
        """
        self._position_repo = position_repository
        self._broker_adapters: Dict[str, BrokerAdapterInterface] = broker_adapters or {}
    
    def register_broker(self, broker_id: str, adapter: BrokerAdapterInterface) -> None:
        """
        注册券商适配器 / Register broker adapter
        
        Args:
            broker_id: 券商ID / Broker ID
            adapter: 券商适配器 / Broker adapter
        """
        self._broker_adapters[broker_id] = adapter

    
    # ========================================================================
    # Position Update / 持仓更新
    # ========================================================================
    
    async def update_position(self, fill: Fill) -> Position:
        """
        根据成交更新持仓 / Update position from fill
        
        计算新的持仓数量和平均成本
        Calculates new position quantity and average cost
        
        Args:
            fill: 成交记录 / Fill record
            
        Returns:
            Position: 更新后的持仓 / Updated position
        """
        # Get or create position / 获取或创建持仓
        position = await self._position_repo.get(
            account_id=fill.account_id,
            symbol=fill.symbol,
            broker_id=fill.broker_id
        )
        
        if not position:
            position = Position(
                account_id=fill.account_id,
                broker_id=fill.broker_id,
                symbol=fill.symbol,
            )
        
        # Update position from fill / 根据成交更新持仓
        position.update_from_fill(fill)
        
        # Persist / 持久化
        position = await self._position_repo.upsert(position)
        
        logger.info(
            f"Position updated: {fill.account_id}/{fill.symbol}, "
            f"qty={position.quantity}, avg_cost={position.average_cost:.4f}"
        )
        
        return position
    
    # ========================================================================
    # Position Query / 持仓查询
    # ========================================================================
    
    async def get_position(
        self,
        account_id: str,
        symbol: str,
        broker_id: Optional[str] = None
    ) -> Optional[Position]:
        """
        获取持仓 / Get position
        
        Args:
            account_id: 账户ID / Account ID
            symbol: 标的代码 / Symbol code
            broker_id: 券商ID / Broker ID
            
        Returns:
            Optional[Position]: 持仓或None / Position or None
        """
        return await self._position_repo.get(
            account_id=account_id,
            symbol=symbol,
            broker_id=broker_id
        )
    
    async def get_positions(
        self,
        account_id: Optional[str] = None,
        broker_id: Optional[str] = None
    ) -> List[Position]:
        """
        获取持仓列表 / Get position list
        
        返回持仓及市值和未实现盈亏
        Returns positions with market value and unrealized P&L
        
        Args:
            account_id: 账户ID过滤 / Account ID filter
            broker_id: 券商ID过滤 / Broker ID filter
            
        Returns:
            List[Position]: 持仓列表 / Position list
        """
        return await self._position_repo.list(
            account_id=account_id,
            broker_id=broker_id
        )
    
    # ========================================================================
    # Position Reconciliation / 持仓对账
    # ========================================================================
    
    async def reconcile_positions(
        self,
        account_id: str,
        broker_id: str
    ) -> Dict[str, Any]:
        """
        对账持仓 / Reconcile positions
        
        比较本地持仓与券商记录，标记差异
        Compares local positions with broker records, flags discrepancies
        
        Args:
            account_id: 账户ID / Account ID
            broker_id: 券商ID / Broker ID
            
        Returns:
            Dict[str, Any]: 对账结果 / Reconciliation result
        """
        adapter = self._broker_adapters.get(broker_id)
        if not adapter:
            raise PositionReconciliationError(
                message=f"券商适配器不存在 / Broker adapter not found: {broker_id}"
            )
        
        # Get local positions / 获取本地持仓
        local_positions = await self._position_repo.list(
            account_id=account_id,
            broker_id=broker_id
        )
        local_map = {p.symbol: p for p in local_positions}
        
        # Get broker positions / 获取券商持仓
        broker_positions = await adapter.get_positions()
        broker_map = {p.symbol: p for p in broker_positions}
        
        # Find discrepancies / 查找差异
        discrepancies = []
        matched = []
        
        all_symbols = set(local_map.keys()) | set(broker_map.keys())
        
        for symbol in all_symbols:
            local_pos = local_map.get(symbol)
            broker_pos = broker_map.get(symbol)
            
            if local_pos and broker_pos:
                # Compare quantities / 比较数量
                qty_diff = abs(local_pos.quantity - broker_pos.quantity)
                if qty_diff > 0.0001:  # Tolerance for floating point
                    discrepancies.append({
                        "symbol": symbol,
                        "type": "quantity_mismatch",
                        "local_quantity": local_pos.quantity,
                        "broker_quantity": broker_pos.quantity,
                        "difference": local_pos.quantity - broker_pos.quantity,
                    })
                else:
                    matched.append(symbol)
            elif local_pos and not broker_pos:
                discrepancies.append({
                    "symbol": symbol,
                    "type": "missing_at_broker",
                    "local_quantity": local_pos.quantity,
                    "broker_quantity": 0,
                })
            elif broker_pos and not local_pos:
                discrepancies.append({
                    "symbol": symbol,
                    "type": "missing_locally",
                    "local_quantity": 0,
                    "broker_quantity": broker_pos.quantity,
                })
        
        result = {
            "account_id": account_id,
            "broker_id": broker_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "total_positions": len(all_symbols),
            "matched": len(matched),
            "discrepancies": discrepancies,
            "has_discrepancies": len(discrepancies) > 0,
        }
        
        if discrepancies:
            logger.warning(
                f"Position reconciliation found {len(discrepancies)} discrepancies "
                f"for {account_id}/{broker_id}"
            )
        else:
            logger.info(f"Position reconciliation passed for {account_id}/{broker_id}")
        
        return result
    
    # ========================================================================
    # Snapshot Export / 快照导出
    # ========================================================================
    
    async def export_snapshot(
        self,
        account_id: Optional[str] = None,
        as_of: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """
        导出持仓快照 / Export position snapshot
        
        生成时点持仓报告
        Generates point-in-time position report
        
        Args:
            account_id: 账户ID / Account ID
            as_of: 截止时间 / As of time
            
        Returns:
            Dict[str, Any]: 快照数据 / Snapshot data
        """
        as_of = as_of or datetime.now(timezone.utc)
        
        # Get positions / 获取持仓
        positions = await self._position_repo.list(account_id=account_id)
        
        # Calculate totals / 计算汇总
        total_market_value = 0.0
        total_unrealized_pnl = 0.0
        total_realized_pnl = 0.0
        
        position_data = []
        for pos in positions:
            position_data.append(pos.to_dict())
            total_market_value += pos.market_value
            total_unrealized_pnl += pos.unrealized_pnl
            total_realized_pnl += pos.realized_pnl
        
        snapshot = {
            "snapshot_id": f"snapshot_{as_of.strftime('%Y%m%d_%H%M%S')}",
            "as_of": as_of.isoformat(),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "account_id": account_id,
            "summary": {
                "total_positions": len(positions),
                "total_market_value": total_market_value,
                "total_unrealized_pnl": total_unrealized_pnl,
                "total_realized_pnl": total_realized_pnl,
                "total_pnl": total_unrealized_pnl + total_realized_pnl,
            },
            "positions": position_data,
        }
        
        logger.info(f"Exported position snapshot: {snapshot['snapshot_id']}")
        
        return snapshot
