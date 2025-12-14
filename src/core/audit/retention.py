"""
保留策略服务 / Retention Policy Service

提供审计日志保留策略管理功能
Provides retention policy management for audit logs
"""
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional

from .constants import AuditEventType, DEFAULT_RETENTION_DAYS
from .repository import AuditRepositoryInterface
from .exceptions import RetentionPolicyError


class RetentionPolicy:
    """
    保留策略 / Retention policy
    
    定义特定事件类型的保留规则
    Defines retention rules for specific event type
    """
    
    def __init__(
        self,
        event_type: str,
        retention_days: int,
        archive_enabled: bool = True,
    ):
        """
        初始化保留策略 / Initialize retention policy
        
        Args:
            event_type: 事件类型 / Event type
            retention_days: 保留天数 / Retention days
            archive_enabled: 是否启用归档 / Archive enabled
        """
        self.event_type = event_type
        self.retention_days = retention_days
        self.archive_enabled = archive_enabled
    
    def get_cutoff_time(self) -> datetime:
        """
        获取截止时间 / Get cutoff time
        
        Returns:
            datetime: 截止时间 / Cutoff time
        """
        return datetime.now(timezone.utc) - timedelta(days=self.retention_days)


class RetentionPolicyService:
    """
    保留策略服务 / Retention policy service
    
    管理审计日志的保留策略
    Manages retention policies for audit logs
    """
    
    def __init__(
        self,
        repository: Optional[AuditRepositoryInterface] = None,
    ):
        """
        初始化保留策略服务 / Initialize retention policy service
        
        Args:
            repository: 审计仓库 / Audit repository
        """
        self._repository = repository
        self._policies: Dict[str, RetentionPolicy] = {}
        
        # 加载默认策略 / Load default policies
        self._load_default_policies()
    
    def _load_default_policies(self) -> None:
        """
        加载默认保留策略 / Load default retention policies
        """
        for event_type, days in DEFAULT_RETENTION_DAYS.items():
            self._policies[event_type.value] = RetentionPolicy(
                event_type=event_type.value,
                retention_days=days,
                archive_enabled=True,
            )
    
    def get_policy(self, event_type: str) -> Optional[RetentionPolicy]:
        """
        获取保留策略 / Get retention policy
        
        Args:
            event_type: 事件类型 / Event type
        
        Returns:
            Optional[RetentionPolicy]: 保留策略 / Retention policy
        """
        return self._policies.get(event_type)
    
    def get_all_policies(self) -> List[RetentionPolicy]:
        """
        获取所有保留策略 / Get all retention policies
        
        Returns:
            List[RetentionPolicy]: 保留策略列表 / List of retention policies
        """
        return list(self._policies.values())
    
    def update_policy(
        self,
        event_type: str,
        retention_days: int,
        archive_enabled: bool = True,
    ) -> RetentionPolicy:
        """
        更新保留策略 / Update retention policy
        
        Args:
            event_type: 事件类型 / Event type
            retention_days: 保留天数 / Retention days
            archive_enabled: 是否启用归档 / Archive enabled
        
        Returns:
            RetentionPolicy: 更新后的策略 / Updated policy
        
        Raises:
            RetentionPolicyError: 无效的事件类型 / Invalid event type
        """
        # 验证事件类型 / Validate event type
        valid_types = [e.value for e in AuditEventType]
        if event_type not in valid_types:
            raise RetentionPolicyError(
                event_type,
                f"Invalid event type. Must be one of: {valid_types}"
            )
        
        if retention_days < 1:
            raise RetentionPolicyError(
                event_type,
                "Retention days must be at least 1"
            )
        
        policy = RetentionPolicy(
            event_type=event_type,
            retention_days=retention_days,
            archive_enabled=archive_enabled,
        )
        
        self._policies[event_type] = policy
        return policy
    
    async def enforce_retention(self, event_type: Optional[str] = None) -> Dict[str, int]:
        """
        执行保留策略 / Enforce retention policy
        
        删除超过保留期限的日志
        Deletes logs that exceed retention period
        
        Args:
            event_type: 事件类型（可选，不指定则处理所有类型）
                       Event type (optional, processes all types if not specified)
        
        Returns:
            Dict[str, int]: 每种类型删除的数量 / Number deleted per type
        """
        if self._repository is None:
            return {}
        
        results = {}
        
        policies = [self._policies[event_type]] if event_type else self._policies.values()
        
        for policy in policies:
            cutoff_time = policy.get_cutoff_time()
            deleted = await self._repository.delete_before(
                before_time=cutoff_time,
                event_type=policy.event_type,
            )
            results[policy.event_type] = deleted
        
        return results
