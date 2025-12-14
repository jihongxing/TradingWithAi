"""
审计服务数据存储库 / Audit Service Repository

提供审计日志的持久化存储。
Provides persistent storage for audit logs.
"""

import logging
from datetime import datetime
from typing import Any, List, Optional

from src.services.agent_framework.models import (
    AgentType,
    DecisionRecord,
    DecisionState,
)

logger = logging.getLogger(__name__)


class AuditRepository:
    """
    审计存储库 / Audit Repository
    
    使用PostgreSQL存储审计日志。
    Store audit logs using PostgreSQL.
    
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
    
    async def save_audit_log(self, record: DecisionRecord) -> bool:
        """
        保存审计日志 / Save audit log
        
        Args:
            record: 决策记录 / Decision record
            
        Returns:
            是否成功保存 / Whether save was successful
        """
        if not self._db:
            return True
        
        try:
            query = """
                INSERT INTO agent_audit_logs (
                    operation_type, agent_id, input_data, output_data,
                    applied_rules, decision_state, user_id,
                    is_manual_override, override_reason, created_at
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, $7, $8, $9, NOW()
                )
            """
            await self._db.execute(
                query,
                "decision",
                record.agent_id,
                record.input_data,
                record.output_data,
                record.applied_rules,
                record.state.value,
                None,  # user_id
                False,  # is_manual_override
                None,  # override_reason
            )
            return True
        except Exception as e:
            logger.error(f"Failed to save audit log: {e}")
            return False
    
    async def query_audit_logs(
        self,
        agent_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        decision_type: Optional[str] = None,
        outcome: Optional[DecisionState] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[DecisionRecord]:
        """
        查询审计日志 / Query audit logs
        
        Args:
            agent_id: 智能体ID(可选) / Agent ID (optional)
            start_time: 开始时间(可选) / Start time (optional)
            end_time: 结束时间(可选) / End time (optional)
            decision_type: 决策类型(可选) / Decision type (optional)
            outcome: 决策结果(可选) / Decision outcome (optional)
            limit: 返回数量限制 / Return limit
            offset: 偏移量 / Offset
            
        Returns:
            决策记录列表 / List of decision records
        """
        if not self._db:
            return []
        
        try:
            # 构建查询 / Build query
            conditions = []
            params = []
            param_idx = 1
            
            if agent_id:
                conditions.append(f"agent_id = ${param_idx}")
                params.append(agent_id)
                param_idx += 1
            
            if start_time:
                conditions.append(f"created_at >= ${param_idx}")
                params.append(start_time)
                param_idx += 1
            
            if end_time:
                conditions.append(f"created_at <= ${param_idx}")
                params.append(end_time)
                param_idx += 1
            
            if outcome:
                conditions.append(f"decision_state = ${param_idx}")
                params.append(outcome.value)
                param_idx += 1
            
            where_clause = " AND ".join(conditions) if conditions else "1=1"
            
            query = f"""
                SELECT id, operation_type, agent_id, input_data, output_data,
                       applied_rules, decision_state, created_at
                FROM agent_audit_logs
                WHERE {where_clause}
                ORDER BY created_at DESC
                LIMIT ${param_idx} OFFSET ${param_idx + 1}
            """
            params.extend([limit, offset])
            
            rows = await self._db.fetch(query, *params)
            
            records = []
            for row in rows:
                records.append(DecisionRecord(
                    decision_id=str(row["id"]),
                    agent_id=row["agent_id"],
                    agent_type=AgentType(decision_type) if decision_type else AgentType.SIGNAL,
                    input_data=row["input_data"] or {},
                    output_data=row["output_data"] or {},
                    state=DecisionState(row["decision_state"]) if row["decision_state"] else DecisionState.PENDING,
                    applied_rules=row["applied_rules"] or [],
                    started_at=row["created_at"],
                ))
            
            return records
            
        except Exception as e:
            logger.error(f"Failed to query audit logs: {e}")
            return []
    
    async def record_manual_override(
        self,
        agent_id: str,
        user_id: str,
        original_decision: DecisionRecord,
        override_action: str,
        reason: str
    ) -> bool:
        """
        记录手动覆盖 / Record manual override
        
        记录用户对智能体决策的手动覆盖。
        Record user's manual override of agent decision.
        
        Args:
            agent_id: 智能体ID / Agent ID
            user_id: 用户ID / User ID
            original_decision: 原始决策 / Original decision
            override_action: 覆盖操作 / Override action
            reason: 覆盖原因 / Override reason
            
        Returns:
            是否成功记录 / Whether recording was successful
        """
        if not self._db:
            return True
        
        try:
            query = """
                INSERT INTO agent_audit_logs (
                    operation_type, agent_id, input_data, output_data,
                    applied_rules, decision_state, user_id,
                    is_manual_override, override_reason, created_at
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, $7, $8, $9, NOW()
                )
            """
            await self._db.execute(
                query,
                "override",
                agent_id,
                original_decision.input_data,
                {"override_action": override_action},
                original_decision.applied_rules,
                original_decision.state.value,
                user_id,
                True,
                reason,
            )
            return True
        except Exception as e:
            logger.error(f"Failed to record manual override: {e}")
            return False
    
    async def get_decision_order_link(
        self,
        decision_id: Optional[str] = None,
        order_id: Optional[str] = None
    ) -> Optional[dict]:
        """
        获取决策-订单关联 / Get decision-order link
        
        获取决策和订单的双向关联。
        Get bidirectional link between decision and order.
        
        Args:
            decision_id: 决策ID(可选) / Decision ID (optional)
            order_id: 订单ID(可选) / Order ID (optional)
            
        Returns:
            关联信息或None / Link information or None
        """
        if not self._db:
            return None
        
        try:
            if decision_id:
                query = """
                    SELECT decision_id, chain_id, order_id
                    FROM decision_records
                    WHERE decision_id = $1
                """
                row = await self._db.fetchrow(query, decision_id)
            elif order_id:
                query = """
                    SELECT decision_id, chain_id, order_id
                    FROM decision_records
                    WHERE order_id = $1
                """
                row = await self._db.fetchrow(query, order_id)
            else:
                return None
            
            if row:
                return {
                    "decision_id": row["decision_id"],
                    "chain_id": row["chain_id"],
                    "order_id": row["order_id"],
                }
            return None
            
        except Exception as e:
            logger.error(f"Failed to get decision-order link: {e}")
            return None
