"""
风控规则仓库实现 / Risk Rule Repository Implementation

处理风控规则的持久化操作
Handles persistence operations for risk rules
"""

import logging
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
import uuid

from src.services.trading.risk_service.interfaces import IRiskRuleRepository
from src.services.trading.risk_service.models import (
    RiskRule,
    RiskRuleType,
    RiskRuleStatus,
)
from src.services.trading.risk_service.exceptions import RuleNotFoundError

logger = logging.getLogger(__name__)


class InMemoryRiskRuleRepository(IRiskRuleRepository):
    """
    内存风控规则仓库 / In-Memory Risk Rule Repository
    
    用于开发和测试环境
    For development and testing environments
    """
    
    def __init__(self):
        """初始化仓库 / Initialize repository"""
        self._rules: Dict[str, RiskRule] = {}
        self._audit_log: List[Dict[str, Any]] = []
    
    async def create(self, rule: RiskRule) -> RiskRule:
        """
        创建规则 / Create rule
        
        Args:
            rule: 风控规则 / Risk rule
            
        Returns:
            RiskRule: 创建的规则 / Created rule
        """
        if not rule.rule_id:
            rule.rule_id = str(uuid.uuid4())
        
        rule.created_at = datetime.now(timezone.utc)
        rule.updated_at = datetime.now(timezone.utc)
        
        self._rules[rule.rule_id] = rule
        
        # 记录审计日志 / Record audit log
        self._log_audit("CREATE", rule)
        
        logger.info(f"Created risk rule: {rule.rule_id} ({rule.name})")
        return rule
    
    async def get(self, rule_id: str) -> Optional[RiskRule]:
        """
        获取规则 / Get rule
        
        Args:
            rule_id: 规则ID / Rule ID
            
        Returns:
            Optional[RiskRule]: 规则或None / Rule or None
        """
        return self._rules.get(rule_id)
    
    async def update(self, rule: RiskRule) -> RiskRule:
        """
        更新规则 / Update rule
        
        Args:
            rule: 风控规则 / Risk rule
            
        Returns:
            RiskRule: 更新后的规则 / Updated rule
            
        Raises:
            RuleNotFoundError: 规则不存在 / Rule not found
        """
        if rule.rule_id not in self._rules:
            raise RuleNotFoundError(rule.rule_id)
        
        rule.updated_at = datetime.now(timezone.utc)
        self._rules[rule.rule_id] = rule
        
        # 记录审计日志 / Record audit log
        self._log_audit("UPDATE", rule)
        
        logger.info(f"Updated risk rule: {rule.rule_id}")
        return rule
    
    async def delete(self, rule_id: str) -> bool:
        """
        删除规则 / Delete rule
        
        Args:
            rule_id: 规则ID / Rule ID
            
        Returns:
            bool: 是否成功删除 / Whether deleted successfully
        """
        if rule_id not in self._rules:
            return False
        
        rule = self._rules.pop(rule_id)
        
        # 记录审计日志 / Record audit log
        self._log_audit("DELETE", rule)
        
        logger.info(f"Deleted risk rule: {rule_id}")
        return True
    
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
            List[RiskRule]: 规则列表(按优先级排序) / Rule list (sorted by priority)
        """
        rules = [
            rule for rule in self._rules.values()
            if rule.account_id == account_id
        ]
        
        if enabled_only:
            rules = [r for r in rules if r.status == RiskRuleStatus.ENABLED]
        
        # 按优先级排序 / Sort by priority
        return sorted(rules, key=lambda r: r.priority)
    
    async def list_global_rules(self, enabled_only: bool = True) -> List[RiskRule]:
        """
        列出全局规则 / List global rules
        
        Args:
            enabled_only: 仅启用的规则 / Only enabled rules
            
        Returns:
            List[RiskRule]: 规则列表(按优先级排序) / Rule list (sorted by priority)
        """
        rules = [
            rule for rule in self._rules.values()
            if not rule.account_id  # 空account_id表示全局规则 / Empty = global
        ]
        
        if enabled_only:
            rules = [r for r in rules if r.status == RiskRuleStatus.ENABLED]
        
        # 按优先级排序 / Sort by priority
        return sorted(rules, key=lambda r: r.priority)
    
    async def list_all(
        self,
        account_id: Optional[str] = None,
        rule_type: Optional[RiskRuleType] = None,
        enabled_only: bool = True
    ) -> List[RiskRule]:
        """
        列出所有规则 / List all rules
        
        Args:
            account_id: 账户ID过滤 / Account ID filter
            rule_type: 规则类型过滤 / Rule type filter
            enabled_only: 仅启用的规则 / Only enabled rules
            
        Returns:
            List[RiskRule]: 规则列表 / Rule list
        """
        rules = list(self._rules.values())
        
        if account_id is not None:
            rules = [r for r in rules if r.account_id == account_id or not r.account_id]
        
        if rule_type is not None:
            rules = [r for r in rules if r.rule_type == rule_type]
        
        if enabled_only:
            rules = [r for r in rules if r.status == RiskRuleStatus.ENABLED]
        
        return sorted(rules, key=lambda r: r.priority)
    
    def _log_audit(self, action: str, rule: RiskRule) -> None:
        """
        记录审计日志 / Record audit log
        
        Args:
            action: 操作类型 / Action type
            rule: 风控规则 / Risk rule
        """
        self._audit_log.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": action,
            "rule_id": rule.rule_id,
            "rule_name": rule.name,
            "rule_type": rule.rule_type.value,
            "account_id": rule.account_id,
            "parameters": rule.parameters,
            "created_by": rule.created_by,
        })
    
    async def get_audit_log(
        self,
        rule_id: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        获取审计日志 / Get audit log
        
        Args:
            rule_id: 规则ID过滤 / Rule ID filter
            limit: 返回数量限制 / Return limit
            
        Returns:
            List[Dict[str, Any]]: 审计日志列表 / Audit log list
        """
        logs = self._audit_log
        
        if rule_id:
            logs = [log for log in logs if log.get("rule_id") == rule_id]
        
        return logs[-limit:]


class PostgresRiskRuleRepository(IRiskRuleRepository):
    """
    PostgreSQL风控规则仓库 / PostgreSQL Risk Rule Repository
    
    生产环境使用的持久化仓库
    Persistent repository for production environment
    """
    
    def __init__(self, db_pool):
        """
        初始化仓库 / Initialize repository
        
        Args:
            db_pool: 数据库连接池 / Database connection pool
        """
        self._pool = db_pool
    
    async def create(self, rule: RiskRule) -> RiskRule:
        """创建规则 / Create rule"""
        query = """
            INSERT INTO risk_rules (
                id, name, rule_type, priority, parameters, account_id,
                status, expression, description, created_at, updated_at, created_by
            ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
            RETURNING id
        """
        
        if not rule.rule_id:
            rule.rule_id = str(uuid.uuid4())
        
        now = datetime.now(timezone.utc)
        rule.created_at = now
        rule.updated_at = now
        
        async with self._pool.acquire() as conn:
            import json
            await conn.execute(
                query,
                rule.rule_id,
                rule.name,
                rule.rule_type.value,
                rule.priority,
                json.dumps(rule.parameters),
                rule.account_id or None,
                rule.status.value,
                rule.expression,
                rule.description,
                rule.created_at,
                rule.updated_at,
                rule.created_by or None,
            )
        
        logger.info(f"Created risk rule in PostgreSQL: {rule.rule_id}")
        return rule
    
    async def get(self, rule_id: str) -> Optional[RiskRule]:
        """获取规则 / Get rule"""
        query = """
            SELECT id, name, rule_type, priority, parameters, account_id,
                   status, expression, description, created_at, updated_at, created_by
            FROM risk_rules
            WHERE id = $1 AND deleted_at IS NULL
        """
        
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, rule_id)
            if row:
                return self._row_to_rule(row)
        return None
    
    async def update(self, rule: RiskRule) -> RiskRule:
        """更新规则 / Update rule"""
        query = """
            UPDATE risk_rules SET
                name = $2, priority = $3, parameters = $4, status = $5,
                expression = $6, description = $7, updated_at = $8
            WHERE id = $1 AND deleted_at IS NULL
        """
        
        rule.updated_at = datetime.now(timezone.utc)
        
        async with self._pool.acquire() as conn:
            import json
            result = await conn.execute(
                query,
                rule.rule_id,
                rule.name,
                rule.priority,
                json.dumps(rule.parameters),
                rule.status.value,
                rule.expression,
                rule.description,
                rule.updated_at,
            )
            if result == "UPDATE 0":
                raise RuleNotFoundError(rule.rule_id)
        
        return rule
    
    async def delete(self, rule_id: str) -> bool:
        """删除规则(软删除) / Delete rule (soft delete)"""
        query = """
            UPDATE risk_rules SET deleted_at = $2
            WHERE id = $1 AND deleted_at IS NULL
        """
        
        async with self._pool.acquire() as conn:
            result = await conn.execute(query, rule_id, datetime.now(timezone.utc))
            return result != "UPDATE 0"
    
    async def list_by_account(
        self,
        account_id: str,
        enabled_only: bool = True
    ) -> List[RiskRule]:
        """列出账户规则 / List account rules"""
        query = """
            SELECT id, name, rule_type, priority, parameters, account_id,
                   status, expression, description, created_at, updated_at, created_by
            FROM risk_rules
            WHERE account_id = $1 AND deleted_at IS NULL
        """
        
        if enabled_only:
            query += " AND status = 'enabled'"
        
        query += " ORDER BY priority ASC"
        
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, account_id)
            return [self._row_to_rule(row) for row in rows]
    
    async def list_global_rules(self, enabled_only: bool = True) -> List[RiskRule]:
        """列出全局规则 / List global rules"""
        query = """
            SELECT id, name, rule_type, priority, parameters, account_id,
                   status, expression, description, created_at, updated_at, created_by
            FROM risk_rules
            WHERE account_id IS NULL AND deleted_at IS NULL
        """
        
        if enabled_only:
            query += " AND status = 'enabled'"
        
        query += " ORDER BY priority ASC"
        
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query)
            return [self._row_to_rule(row) for row in rows]
    
    def _row_to_rule(self, row) -> RiskRule:
        """
        将数据库行转换为规则对象 / Convert database row to rule object
        """
        import json
        return RiskRule(
            rule_id=str(row["id"]),
            name=row["name"],
            rule_type=RiskRuleType(row["rule_type"]),
            priority=row["priority"],
            parameters=json.loads(row["parameters"]) if isinstance(row["parameters"], str) else row["parameters"],
            account_id=row["account_id"] or "",
            status=RiskRuleStatus(row["status"]),
            expression=row["expression"] or "",
            description=row["description"] or "",
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            created_by=row["created_by"] or "",
        )
