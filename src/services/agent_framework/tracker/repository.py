"""
决策追踪器数据存储库 / Decision Tracker Repository

提供决策链的持久化存储。
Provides persistent storage for decision chains.
"""

import logging
from datetime import datetime
from typing import Any, List, Optional

from src.services.agent_framework.models import (
    AgentType,
    DecisionChain,
    DecisionRecord,
    DecisionState,
)

logger = logging.getLogger(__name__)


class DecisionTrackerRepository:
    """
    决策追踪器存储库 / Decision Tracker Repository
    
    使用PostgreSQL存储决策链和决策记录。
    Store decision chains and records using PostgreSQL.
    
    Attributes:
        db_session: 数据库会话 / Database session
    """
    
    def __init__(self, db_session: Any = None):
        """
        初始化存储库 / Initialize repository
        
        Args:
            db_session: 数据库会话 / Database session
        """
        self._db = db_session
    
    async def save_chain(self, chain: DecisionChain) -> bool:
        """
        保存决策链 / Save decision chain
        
        Args:
            chain: 决策链 / Decision chain
            
        Returns:
            是否成功保存 / Whether save was successful
        """
        if not self._db:
            return True
        
        try:
            query = """
                INSERT INTO decision_chains (
                    chain_id, state, initial_signal, final_order,
                    started_at, completed_at, total_duration_ms, created_at
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, $7, NOW()
                )
                ON CONFLICT (chain_id) DO UPDATE SET
                    state = EXCLUDED.state,
                    final_order = EXCLUDED.final_order,
                    completed_at = EXCLUDED.completed_at,
                    total_duration_ms = EXCLUDED.total_duration_ms
            """
            await self._db.execute(
                query,
                chain.chain_id,
                chain.state.value,
                chain.initial_signal,
                chain.final_order,
                chain.started_at,
                chain.completed_at,
                chain.total_duration_ms,
            )
            return True
        except Exception as e:
            logger.error(f"Failed to save decision chain: {e}")
            return False
    
    async def update_chain(self, chain: DecisionChain) -> bool:
        """
        更新决策链 / Update decision chain
        
        Args:
            chain: 决策链 / Decision chain
            
        Returns:
            是否成功更新 / Whether update was successful
        """
        return await self.save_chain(chain)
    
    async def get_chain(self, chain_id: str) -> Optional[DecisionChain]:
        """
        获取决策链 / Get decision chain
        
        Args:
            chain_id: 决策链ID / Decision chain ID
            
        Returns:
            决策链或None / Decision chain or None
        """
        if not self._db:
            return None
        
        try:
            # 获取链 / Get chain
            chain_query = """
                SELECT chain_id, state, initial_signal, final_order,
                       started_at, completed_at, total_duration_ms
                FROM decision_chains
                WHERE chain_id = $1
            """
            chain_row = await self._db.fetchrow(chain_query, chain_id)
            
            if not chain_row:
                return None
            
            # 获取决策记录 / Get decision records
            decisions_query = """
                SELECT decision_id, chain_id, agent_id, agent_type,
                       input_data, output_data, state, applied_rules,
                       confidence, reason, started_at, completed_at,
                       duration_ms, order_id
                FROM decision_records
                WHERE chain_id = $1
                ORDER BY started_at
            """
            decision_rows = await self._db.fetch(decisions_query, chain_id)
            
            decisions = [
                DecisionRecord(
                    decision_id=row["decision_id"],
                    correlation_id=row["chain_id"],
                    agent_id=row["agent_id"],
                    agent_type=AgentType(row["agent_type"]),
                    input_data=row["input_data"] or {},
                    output_data=row["output_data"] or {},
                    state=DecisionState(row["state"]),
                    applied_rules=row["applied_rules"] or [],
                    confidence=row["confidence"] or 0.0,
                    reason=row["reason"] or "",
                    started_at=row["started_at"],
                    completed_at=row["completed_at"],
                    duration_ms=row["duration_ms"] or 0.0,
                    order_id=row["order_id"],
                )
                for row in decision_rows
            ]
            
            return DecisionChain(
                chain_id=chain_row["chain_id"],
                decisions=decisions,
                state=DecisionState(chain_row["state"]),
                initial_signal=chain_row["initial_signal"] or {},
                final_order=chain_row["final_order"],
                started_at=chain_row["started_at"],
                completed_at=chain_row["completed_at"],
                total_duration_ms=chain_row["total_duration_ms"] or 0.0,
            )
            
        except Exception as e:
            logger.error(f"Failed to get decision chain: {e}")
            return None
    
    async def save_decision(self, record: DecisionRecord) -> bool:
        """
        保存决策记录 / Save decision record
        
        Args:
            record: 决策记录 / Decision record
            
        Returns:
            是否成功保存 / Whether save was successful
        """
        if not self._db:
            return True
        
        try:
            query = """
                INSERT INTO decision_records (
                    decision_id, chain_id, agent_id, agent_type,
                    input_data, output_data, state, applied_rules,
                    confidence, reason, started_at, completed_at,
                    duration_ms, order_id, created_at
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, NOW()
                )
                ON CONFLICT (decision_id) DO UPDATE SET
                    output_data = EXCLUDED.output_data,
                    state = EXCLUDED.state,
                    completed_at = EXCLUDED.completed_at,
                    duration_ms = EXCLUDED.duration_ms,
                    order_id = EXCLUDED.order_id
            """
            await self._db.execute(
                query,
                record.decision_id,
                record.correlation_id,
                record.agent_id,
                record.agent_type.value,
                record.input_data,
                record.output_data,
                record.state.value,
                record.applied_rules,
                record.confidence,
                record.reason,
                record.started_at,
                record.completed_at,
                record.duration_ms,
                record.order_id,
            )
            return True
        except Exception as e:
            logger.error(f"Failed to save decision record: {e}")
            return False
    
    async def query_chains(
        self,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        state: Optional[DecisionState] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[DecisionChain]:
        """
        查询决策链 / Query decision chains
        
        Args:
            agent_id: 智能体ID(可选) / Agent ID (optional)
            start_time: 开始时间(可选) / Start time (optional)
            end_time: 结束时间(可选) / End time (optional)
            state: 决策状态(可选) / Decision state (optional)
            limit: 返回数量限制 / Return limit
            offset: 偏移量 / Offset
            
        Returns:
            决策链列表 / List of decision chains
        """
        if not self._db:
            return []
        
        try:
            # 构建查询 / Build query
            conditions = []
            params = []
            param_idx = 1
            
            if agent_id:
                conditions.append(f"""
                    chain_id IN (
                        SELECT DISTINCT chain_id FROM decision_records
                        WHERE agent_id = ${param_idx}
                    )
                """)
                params.append(agent_id)
                param_idx += 1
            
            if start_time:
                conditions.append(f"started_at >= ${param_idx}")
                params.append(start_time)
                param_idx += 1
            
            if end_time:
                conditions.append(f"started_at <= ${param_idx}")
                params.append(end_time)
                param_idx += 1
            
            if state:
                conditions.append(f"state = ${param_idx}")
                params.append(state.value)
                param_idx += 1
            
            where_clause = " AND ".join(conditions) if conditions else "1=1"
            
            query = f"""
                SELECT chain_id FROM decision_chains
                WHERE {where_clause}
                ORDER BY started_at DESC
                LIMIT ${param_idx} OFFSET ${param_idx + 1}
            """
            params.extend([limit, offset])
            
            rows = await self._db.fetch(query, *params)
            
            # 获取完整链 / Get complete chains
            chains = []
            for row in rows:
                chain = await self.get_chain(row["chain_id"])
                if chain:
                    chains.append(chain)
            
            return chains
            
        except Exception as e:
            logger.error(f"Failed to query decision chains: {e}")
            return []
    
    async def link_decision_to_order(
        self,
        decision_id: str,
        order_id: str
    ) -> bool:
        """
        关联决策和订单 / Link decision to order
        
        建立决策记录和订单的双向关联。
        Establish bidirectional link between decision record and order.
        
        Args:
            decision_id: 决策ID / Decision ID
            order_id: 订单ID / Order ID
            
        Returns:
            是否成功关联 / Whether linking was successful
        """
        if not self._db:
            return True
        
        try:
            # 更新决策记录 / Update decision record
            await self._db.execute(
                "UPDATE decision_records SET order_id = $1 WHERE decision_id = $2",
                order_id,
                decision_id,
            )
            return True
        except Exception as e:
            logger.error(f"Failed to link decision to order: {e}")
            return False
