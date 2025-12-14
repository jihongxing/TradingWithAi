"""
审计服务属性测试 / Audit Service Property Tests

使用Hypothesis验证审计服务的正确性属性
Uses Hypothesis to verify correctness properties of audit service
"""
import asyncio
import tempfile
from datetime import datetime, timedelta
from typing import Any, Dict, List

import pytest
from hypothesis import given, settings, assume, HealthCheck
from hypothesis import strategies as st

from src.services.audit_service.service import AuditService
from src.services.audit_service.models import (
    AuditLogEntry,
    AuditLogFilter,
    AuditExportConfig,
    AuditEventType,
    RetentionConfig,
)


# ============================================================================
# Hypothesis Strategies / 测试策略
# ============================================================================

@st.composite
def audit_log_entry(draw):
    """
    生成审计日志条目 / Generate audit log entry
    """
    event_types = list(AuditEventType)
    
    return AuditLogEntry(
        id=draw(st.text(min_size=8, max_size=36, alphabet=st.characters(whitelist_categories=('L', 'N')))),
        event_type=draw(st.sampled_from(event_types)),
        user_id=draw(st.one_of(
            st.none(),
            st.text(min_size=4, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N')))
        )),
        resource_type=draw(st.sampled_from(["secret", "code", "model", "user"])),
        resource_id=draw(st.one_of(
            st.none(),
            st.text(min_size=4, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N')))
        )),
        action=draw(st.sampled_from(["read", "write", "delete", "execute", "analyze"])),
        result=draw(st.sampled_from(["success", "failure", "error"])),
        details=draw(st.dictionaries(
            keys=st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L',))),
            values=st.one_of(st.integers(), st.text(max_size=20)),
            max_size=3
        )),
        ip_address=draw(st.one_of(
            st.none(),
            st.just("192.168.1.1")
        )),
        duration_ms=draw(st.one_of(st.none(), st.integers(min_value=1, max_value=10000))),
        timestamp=draw(st.datetimes(
            min_value=datetime(2024, 1, 1),
            max_value=datetime(2025, 12, 31)
        ))
    )


@st.composite
def audit_log_filter(draw):
    """
    生成审计日志过滤器 / Generate audit log filter
    """
    event_types = list(AuditEventType)
    
    return AuditLogFilter(
        event_types=draw(st.one_of(
            st.none(),
            st.lists(st.sampled_from(event_types), min_size=1, max_size=3, unique=True)
        )),
        user_ids=draw(st.one_of(
            st.none(),
            st.lists(
                st.text(min_size=4, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
                min_size=1,
                max_size=3,
                unique=True
            )
        )),
        resource_types=draw(st.one_of(
            st.none(),
            st.lists(st.sampled_from(["secret", "code", "model", "user"]), min_size=1, max_size=2, unique=True)
        )),
        start_time=draw(st.one_of(
            st.none(),
            st.datetimes(min_value=datetime(2024, 1, 1), max_value=datetime(2025, 6, 30))
        )),
        end_time=draw(st.one_of(
            st.none(),
            st.datetimes(min_value=datetime(2025, 1, 1), max_value=datetime(2025, 12, 31))
        )),
        result=draw(st.one_of(st.none(), st.sampled_from(["success", "failure", "error"])))
    )


# ============================================================================
# Property 14: Audit Log Filtering and Export
# **Feature: core-components-integration, Property 14: Audit Log Filtering and Export**
# **Validates: Requirements 10.3, 10.4**
# ============================================================================

class TestAuditLogFiltering:
    """
    审计日志过滤测试 / Audit Log Filtering Tests
    """
    
    @given(entries=st.lists(audit_log_entry(), min_size=1, max_size=20))
    @settings(max_examples=100, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_query_returns_all_logs_without_filter(self, entries: List[AuditLogEntry]):
        """
        测试无过滤条件返回所有日志 / Test query returns all logs without filter
        
        Property: 无过滤条件时，查询应返回所有日志
        Without filter, query should return all logs
        """
        async def run_test():
            service = AuditService()
            
            # 添加日志 / Add logs
            for entry in entries:
                await service.log(entry)
            
            # 查询无过滤 / Query without filter
            result = await service.query(filter=None, page=1, page_size=100)
            
            # 验证返回所有日志 / Verify all logs returned
            assert result["total"] == len(entries)
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(
        entries=st.lists(audit_log_entry(), min_size=5, max_size=20),
        filter=audit_log_filter()
    )
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_filter_reduces_or_maintains_count(self, entries: List[AuditLogEntry], filter: AuditLogFilter):
        """
        测试过滤减少或保持日志数量 / Test filter reduces or maintains log count
        
        Property: 应用过滤后，结果数量应小于等于总数
        After applying filter, result count should be <= total
        """
        async def run_test():
            service = AuditService()
            
            for entry in entries:
                await service.log(entry)
            
            # 查询带过滤 / Query with filter
            result = await service.query(filter=filter, page=1, page_size=100)
            
            # 验证过滤后数量 / Verify filtered count
            assert result["total"] <= len(entries)
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(
        entries=st.lists(audit_log_entry(), min_size=10, max_size=30),
        page_size=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_pagination_works_correctly(self, entries: List[AuditLogEntry], page_size: int):
        """
        测试分页正确工作 / Test pagination works correctly
        
        Property: 分页应该正确分割结果
        Pagination should correctly split results
        """
        async def run_test():
            service = AuditService()
            
            for entry in entries:
                await service.log(entry)
            
            # 获取第一页 / Get first page
            page1 = await service.query(filter=None, page=1, page_size=page_size)
            
            # 验证分页属性 / Verify pagination properties
            assert len(page1["items"]) <= page_size
            assert page1["page"] == 1
            assert page1["page_size"] == page_size
            assert page1["total"] == len(entries)
            
            # 验证has_next / Verify has_next
            expected_has_next = len(entries) > page_size
            assert page1["has_next"] == expected_has_next
            assert page1["has_prev"] is False
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(
        event_type=st.sampled_from(list(AuditEventType)),
        n_matching=st.integers(min_value=1, max_value=10),
        n_other=st.integers(min_value=0, max_value=10)
    )
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_event_type_filter_accuracy(self, event_type: AuditEventType, n_matching: int, n_other: int):
        """
        测试事件类型过滤准确性 / Test event type filter accuracy
        
        Property: 按事件类型过滤应只返回匹配的日志
        Filtering by event type should only return matching logs
        """
        async def run_test():
            service = AuditService()
            
            # 添加匹配的日志 / Add matching logs
            for i in range(n_matching):
                await service.log(AuditLogEntry(
                    id=f"match_{i}",
                    event_type=event_type,
                    resource_type="test",
                    action="test"
                ))
            
            # 添加不匹配的日志 / Add non-matching logs
            other_types = [et for et in AuditEventType if et != event_type]
            for i in range(n_other):
                await service.log(AuditLogEntry(
                    id=f"other_{i}",
                    event_type=other_types[i % len(other_types)],
                    resource_type="test",
                    action="test"
                ))
            
            # 按事件类型过滤 / Filter by event type
            filter = AuditLogFilter(event_types=[event_type])
            result = await service.query(filter=filter, page=1, page_size=100)
            
            # 验证只返回匹配的日志 / Verify only matching logs returned
            assert result["total"] == n_matching
            for item in result["items"]:
                assert item["event_type"] == event_type.value
        
        asyncio.get_event_loop().run_until_complete(run_test())


class TestAuditLogExport:
    """
    审计日志导出测试 / Audit Log Export Tests
    """
    
    @given(
        entries=st.lists(audit_log_entry(), min_size=1, max_size=20),
        format=st.sampled_from(["json", "csv"])
    )
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_export_returns_non_empty_string(self, entries: List[AuditLogEntry], format: str):
        """
        测试导出返回非空字符串 / Test export returns non-empty string
        
        Property: 导出应返回非空字符串
        Export should return non-empty string
        """
        async def run_test():
            service = AuditService()
            
            for entry in entries:
                await service.log(entry)
            
            config = AuditExportConfig(format=format)
            result = await service.export(config)
            
            assert isinstance(result, str)
            assert len(result) > 0
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(entries=st.lists(audit_log_entry(), min_size=1, max_size=10))
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_json_export_is_valid_json(self, entries: List[AuditLogEntry]):
        """
        测试JSON导出是有效的JSON / Test JSON export is valid JSON
        
        Property: JSON导出应该是可解析的JSON
        JSON export should be parseable JSON
        """
        import json
        
        async def run_test():
            service = AuditService()
            
            for entry in entries:
                await service.log(entry)
            
            config = AuditExportConfig(format="json")
            result = await service.export(config)
            
            # 验证是有效的JSON / Verify is valid JSON
            parsed = json.loads(result)
            assert isinstance(parsed, list)
            assert len(parsed) == len(entries)
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(entries=st.lists(audit_log_entry(), min_size=1, max_size=10))
    @settings(max_examples=50, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_csv_export_has_header(self, entries: List[AuditLogEntry]):
        """
        测试CSV导出包含表头 / Test CSV export has header
        
        Property: CSV导出应该包含表头行
        CSV export should contain header row
        """
        async def run_test():
            service = AuditService()
            
            for entry in entries:
                await service.log(entry)
            
            config = AuditExportConfig(format="csv")
            result = await service.export(config)
            
            # 验证包含表头 / Verify contains header
            lines = result.strip().split("\n")
            assert len(lines) >= 1  # 至少有表头 / At least has header
            
            header = lines[0]
            assert "id" in header
            assert "event_type" in header
            assert "timestamp" in header
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(
        entries=st.lists(audit_log_entry(), min_size=5, max_size=20),
        max_records=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_export_respects_max_records(self, entries: List[AuditLogEntry], max_records: int):
        """
        测试导出遵守最大记录数限制 / Test export respects max records limit
        
        Property: 导出记录数不应超过max_records
        Export record count should not exceed max_records
        """
        import json
        
        async def run_test():
            service = AuditService()
            
            for entry in entries:
                await service.log(entry)
            
            config = AuditExportConfig(format="json", max_records=max_records)
            result = await service.export(config)
            
            parsed = json.loads(result)
            assert len(parsed) <= max_records
        
        asyncio.get_event_loop().run_until_complete(run_test())


class TestAuditLogRetention:
    """
    审计日志保留测试 / Audit Log Retention Tests
    """
    
    @given(
        retention_days=st.integers(min_value=1, max_value=30),
        n_old=st.integers(min_value=1, max_value=10),
        n_new=st.integers(min_value=1, max_value=10)
    )
    @settings(max_examples=30, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_archive_separates_old_and_new_logs(self, retention_days: int, n_old: int, n_new: int):
        """
        测试归档分离新旧日志 / Test archive separates old and new logs
        
        Property: 归档应该只移除超过保留期限的日志
        Archive should only remove logs exceeding retention period
        """
        async def run_test():
            with tempfile.TemporaryDirectory() as tmpdir:
                config = RetentionConfig(
                    retention_days=retention_days,
                    archive_path=tmpdir,
                    archive_before_delete=True
                )
                service = AuditService(retention_config=config)
                
                # 添加旧日志 / Add old logs
                old_time = datetime.utcnow() - timedelta(days=retention_days + 10)
                for i in range(n_old):
                    await service.log(AuditLogEntry(
                        id=f"old_{i}",
                        event_type=AuditEventType.SECRET_ACCESS,
                        resource_type="test",
                        action="test",
                        timestamp=old_time
                    ))
                
                # 添加新日志 / Add new logs
                new_time = datetime.utcnow() - timedelta(days=retention_days - 1)
                for i in range(n_new):
                    await service.log(AuditLogEntry(
                        id=f"new_{i}",
                        event_type=AuditEventType.SECRET_ACCESS,
                        resource_type="test",
                        action="test",
                        timestamp=new_time
                    ))
                
                # 执行归档 / Execute archive
                result = await service.archive_old_logs()
                
                # 验证归档结果 / Verify archive result
                assert result["archived_count"] == n_old
                assert result["remaining_count"] == n_new
        
        asyncio.get_event_loop().run_until_complete(run_test())
    
    @given(n_logs=st.integers(min_value=1, max_value=10))
    @settings(max_examples=20, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
    def test_stats_counts_correctly(self, n_logs: int):
        """
        测试统计计数正确 / Test stats counts correctly
        
        Property: 统计应该正确计算日志数量
        Stats should correctly count log numbers
        """
        async def run_test():
            service = AuditService()
            
            for i in range(n_logs):
                await service.log(AuditLogEntry(
                    id=f"log_{i}",
                    event_type=AuditEventType.SECRET_ACCESS,
                    resource_type="test",
                    action="test"
                ))
            
            stats = await service.get_stats()
            
            assert stats["total_events"] == n_logs
        
        asyncio.get_event_loop().run_until_complete(run_test())
