"""
审计日志服务 / Audit Logger Service

处理审计日志的记录、查询和完整性验证
Handles audit log recording, querying and integrity verification
"""

import hashlib
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from src.services.trading_gateway.interfaces import AuditLoggerInterface
from src.services.trading_gateway.models import AuditEntry
from src.services.trading_gateway.exceptions import AuditIntegrityError

logger = logging.getLogger(__name__)


class AuditLogger(AuditLoggerInterface):
    """
    审计日志器实现 / Audit Logger Implementation
    
    提供审计日志功能:
    - 记录所有订单操作 / Record all order operations
    - 包含操作前后状态 / Include before/after state
    - 生成哈希链 / Generate hash chain
    - 完整性验证 / Integrity verification
    
    Example:
        >>> audit_logger = AuditLogger()
        >>> entry = await audit_logger.log(
        ...     action="submit_order",
        ...     entity_type="order",
        ...     entity_id="order-123"
        ... )
    """
    
    def __init__(self, signing_key: Optional[str] = None):
        """
        初始化审计日志器 / Initialize audit logger
        
        Args:
            signing_key: 签名密钥(用于导出) / Signing key (for export)
        """
        self._signing_key = signing_key
        
        # In-memory storage / 内存存储
        self._entries: List[AuditEntry] = []
        self._sequence_counter = 0
        self._last_hash = ""

    
    # ========================================================================
    # Logging / 日志记录
    # ========================================================================
    
    async def log(
        self,
        action: str,
        entity_type: str,
        entity_id: str,
        before_state: Optional[Dict[str, Any]] = None,
        after_state: Optional[Dict[str, Any]] = None,
        details: Optional[Dict[str, Any]] = None,
        user_id: str = "",
        account_id: str = ""
    ) -> AuditEntry:
        """
        记录审计日志 / Log audit entry
        
        创建带哈希链的审计条目
        Creates audit entry with hash chain
        
        Args:
            action: 操作类型 / Action type
            entity_type: 实体类型 / Entity type
            entity_id: 实体ID / Entity ID
            before_state: 操作前状态 / State before action
            after_state: 操作后状态 / State after action
            details: 详细信息 / Details
            user_id: 用户ID / User ID
            account_id: 账户ID / Account ID
            
        Returns:
            AuditEntry: 审计条目 / Audit entry
        """
        # Increment sequence / 递增序号
        self._sequence_counter += 1
        
        # Create entry / 创建条目
        entry = AuditEntry(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            user_id=user_id,
            account_id=account_id,
            before_state=before_state or {},
            after_state=after_state or {},
            details=details or {},
            prev_hash=self._last_hash,
            sequence=self._sequence_counter,
        )
        
        # Compute and set hash / 计算并设置哈希
        entry.set_hash()
        self._last_hash = entry.hash
        
        # Store entry / 存储条目
        self._entries.append(entry)
        
        logger.debug(
            f"Audit log: {action} on {entity_type}/{entity_id}, "
            f"seq={entry.sequence}"
        )
        
        return entry
    
    # ========================================================================
    # Query / 查询
    # ========================================================================
    
    async def query(
        self,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        action: Optional[str] = None,
        user_id: Optional[str] = None,
        account_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[AuditEntry]:
        """
        查询审计日志 / Query audit logs
        
        Args:
            entity_type: 实体类型过滤 / Entity type filter
            entity_id: 实体ID过滤 / Entity ID filter
            action: 操作类型过滤 / Action filter
            user_id: 用户ID过滤 / User ID filter
            account_id: 账户ID过滤 / Account ID filter
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            limit: 返回数量限制 / Return limit
            offset: 偏移量 / Offset
            
        Returns:
            List[AuditEntry]: 审计条目列表 / Audit entry list
        """
        entries = self._entries.copy()
        
        # Apply filters / 应用过滤
        if entity_type:
            entries = [e for e in entries if e.entity_type == entity_type]
        
        if entity_id:
            entries = [e for e in entries if e.entity_id == entity_id]
        
        if action:
            entries = [e for e in entries if e.action == action]
        
        if user_id:
            entries = [e for e in entries if e.user_id == user_id]
        
        if account_id:
            entries = [e for e in entries if e.account_id == account_id]
        
        if start_time:
            entries = [e for e in entries if e.timestamp >= start_time]
        
        if end_time:
            entries = [e for e in entries if e.timestamp <= end_time]
        
        # Sort by sequence desc / 按序号降序
        entries.sort(key=lambda e: e.sequence, reverse=True)
        
        # Apply pagination / 应用分页
        return entries[offset:offset + limit]
    
    # ========================================================================
    # Export / 导出
    # ========================================================================
    
    async def export(
        self,
        start_time: datetime,
        end_time: datetime,
        format: str = "json",
        include_signature: bool = True
    ) -> Dict[str, Any]:
        """
        导出审计日志 / Export audit logs
        
        生成防篡改报告
        Generates tamper-evident report
        
        Args:
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            format: 导出格式 / Export format
            include_signature: 是否包含签名 / Whether to include signature
            
        Returns:
            Dict[str, Any]: 导出数据 / Export data
        """
        # Get entries in range / 获取范围内的条目
        entries = await self.query(
            start_time=start_time,
            end_time=end_time,
            limit=100000
        )
        
        # Sort by sequence asc for export / 按序号升序导出
        entries.sort(key=lambda e: e.sequence)
        
        export_data = {
            "export_id": f"audit_export_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "format": format,
            "entry_count": len(entries),
            "first_sequence": entries[0].sequence if entries else None,
            "last_sequence": entries[-1].sequence if entries else None,
            "entries": [e.to_dict() for e in entries],
        }
        
        # Add signature if requested / 如果请求则添加签名
        if include_signature:
            export_data["signature"] = self._sign_export(export_data)
        
        logger.info(f"Exported {len(entries)} audit entries")
        
        return export_data
    
    def _sign_export(self, data: Dict[str, Any]) -> str:
        """
        签名导出数据 / Sign export data
        
        Args:
            data: 导出数据 / Export data
            
        Returns:
            str: 签名 / Signature
        """
        # Create content hash / 创建内容哈希
        content = json.dumps(data.get("entries", []), sort_keys=True, default=str)
        content_hash = hashlib.sha256(content.encode()).hexdigest()
        
        # If signing key available, create HMAC / 如果有签名密钥则创建HMAC
        if self._signing_key:
            import hmac
            signature = hmac.new(
                self._signing_key.encode(),
                content_hash.encode(),
                hashlib.sha256
            ).hexdigest()
        else:
            signature = content_hash
        
        return signature
    
    # ========================================================================
    # Integrity Verification / 完整性验证
    # ========================================================================
    
    async def verify_integrity(
        self,
        start_sequence: Optional[int] = None,
        end_sequence: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        验证完整性 / Verify integrity
        
        验证哈希链完整性，检测篡改
        Verifies hash chain integrity, detects tampering
        
        Args:
            start_sequence: 开始序号 / Start sequence
            end_sequence: 结束序号 / End sequence
            
        Returns:
            Dict[str, Any]: 验证结果 / Verification result
        """
        # Get entries to verify / 获取要验证的条目
        entries = self._entries.copy()
        entries.sort(key=lambda e: e.sequence)
        
        if start_sequence is not None:
            entries = [e for e in entries if e.sequence >= start_sequence]
        
        if end_sequence is not None:
            entries = [e for e in entries if e.sequence <= end_sequence]
        
        if not entries:
            return {
                "valid": True,
                "entries_checked": 0,
                "errors": [],
            }
        
        errors = []
        prev_hash = ""
        
        # Find the entry before start to get prev_hash / 找到开始前的条目获取prev_hash
        if start_sequence and start_sequence > 1:
            prev_entries = [e for e in self._entries if e.sequence == start_sequence - 1]
            if prev_entries:
                prev_hash = prev_entries[0].hash
        
        for entry in entries:
            # Verify hash / 验证哈希
            if not entry.verify_hash():
                errors.append({
                    "sequence": entry.sequence,
                    "entry_id": entry.entry_id,
                    "error": "hash_mismatch",
                    "expected": entry.compute_hash(),
                    "actual": entry.hash,
                })
            
            # Verify chain / 验证链
            if entry.prev_hash != prev_hash:
                errors.append({
                    "sequence": entry.sequence,
                    "entry_id": entry.entry_id,
                    "error": "chain_broken",
                    "expected_prev": prev_hash,
                    "actual_prev": entry.prev_hash,
                })
            
            prev_hash = entry.hash
        
        result = {
            "valid": len(errors) == 0,
            "entries_checked": len(entries),
            "first_sequence": entries[0].sequence,
            "last_sequence": entries[-1].sequence,
            "errors": errors,
            "verified_at": datetime.now(timezone.utc).isoformat(),
        }
        
        if errors:
            logger.error(f"Audit integrity check failed: {len(errors)} errors")
            raise AuditIntegrityError(
                message=f"审计完整性验证失败 / Audit integrity verification failed: {len(errors)} errors",
                entry_id=errors[0].get("entry_id", ""),
            )
        
        logger.info(f"Audit integrity verified: {len(entries)} entries")
        
        return result
