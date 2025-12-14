"""
审计日志查询服务测试 / Audit Log Query Service Tests

测试审计日志查询功能
Tests audit log query functionality
"""
import pytest
from datetime import datetime, timezone, timedelta
from uuid import uuid4, UUID

from hypothesis import given, strategies as st, settings

from src.core.audit.constants import OperationType
from src.core.audit.models import OperationAuditEvent
from src.core.audit.repository import InMemoryAuditRepository
from src.core.audit.query import AuditQueryService, MAX_PAGE_SIZE
from src.core.audit.exceptions import TraceNotFoundError


class TestAuditQueryService:
    """
    审计日志查询服务测试 / Audit log query service tests
    """
    
    @pytest.fixture
    def repository(self):
        """创建仓库实例 / Create repository instance"""
        return InMemoryAuditRepository()
    
    @pytest.fixture
    def query_service(self, repository):
        """创建查询服务实例 / Create query service instance"""
        return AuditQueryService(repository=repository)
    
    async def _create_test_logs(self, repository, count=10, **kwargs):
        """创建测试日志 / Create test logs"""
        base_time = datetime.now(timezone.utc)
        ids = []
        for i in range(count):
            event = OperationAuditEvent(
                user_id=kwargs.get("user_id", uuid4()),
                operation_type=kwargs.get("operation_type", OperationType.CREATE),
                resource_type=kwargs.get("resource_type", "strategy"),
                resource_id=f"strat-{i}",
                trace_id=kwargs.get("trace_id", str(uuid4())),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
                timestamp=base_time + timedelta(seconds=i),
            )
            log_id = await repository.create(event)
            ids.append(log_id)
        return ids
    
    @pytest.mark.asyncio
    @given(
        start_offset=st.integers(min_value=0, max_value=5),
        end_offset=st.integers(min_value=6, max_value=10),
    )
    @settings(max_examples=20)
    async def test_time_range_query_filtering(self, start_offset, end_offset):
        """
        **Feature: audit-log, Property 11: Time Range Query Filtering**
        **Validates: Requirements 5.1**
        
        时间范围查询必须返回范围内的所有日志
        Time range query must return all logs within range
        """
        repository = InMemoryAuditRepository()
        query_service = AuditQueryService(repository=repository)
        
        base_time = datetime.now(timezone.utc)
        
        # 创建不同时间的日志 / Create logs at different times
        for i in range(12):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"strat-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
                timestamp=base_time + timedelta(hours=i),
            )
            await repository.create(event)
        
        start_time = base_time + timedelta(hours=start_offset)
        end_time = base_time + timedelta(hours=end_offset)
        
        logs, total = await query_service.query_logs(
            start_time=start_time,
            end_time=end_time,
            page_size=100,
        )
        
        # 验证所有返回的日志都在时间范围内 / Verify all returned logs are within range
        for log in logs:
            assert start_time <= log.timestamp <= end_time
    
    @pytest.mark.asyncio
    @given(st.uuids())
    @settings(max_examples=20)
    async def test_user_query_filtering(self, user_id: UUID):
        """
        **Feature: audit-log, Property 12: User Query Filtering**
        **Validates: Requirements 5.2**
        
        用户查询必须返回该用户的所有日志
        User query must return all logs for that user
        """
        repository = InMemoryAuditRepository()
        query_service = AuditQueryService(repository=repository)
        
        # 创建目标用户的日志 / Create logs for target user
        for i in range(5):
            event = OperationAuditEvent(
                user_id=user_id,
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"strat-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
            )
            await repository.create(event)
        
        # 创建其他用户的日志 / Create logs for other users
        for i in range(3):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"other-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
            )
            await repository.create(event)
        
        logs, total = await query_service.query_logs(user_id=user_id)
        
        # 验证所有返回的日志都属于目标用户 / Verify all returned logs belong to target user
        assert total == 5
        for log in logs:
            assert log.user_id == user_id
    
    @pytest.mark.asyncio
    @given(st.sampled_from(["strategy", "model", "backtest", "order"]))
    @settings(max_examples=10)
    async def test_resource_type_query_filtering(self, resource_type: str):
        """
        **Feature: audit-log, Property 13: Resource Type Query Filtering**
        **Validates: Requirements 5.3**
        
        资源类型查询必须返回该类型的所有日志
        Resource type query must return all logs for that type
        """
        repository = InMemoryAuditRepository()
        query_service = AuditQueryService(repository=repository)
        
        # 创建目标资源类型的日志 / Create logs for target resource type
        for i in range(4):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type=resource_type,
                resource_id=f"res-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
            )
            await repository.create(event)
        
        # 创建其他资源类型的日志 / Create logs for other resource types
        for i in range(3):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="other_type",
                resource_id=f"other-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
            )
            await repository.create(event)
        
        logs, total = await query_service.query_logs(resource_type=resource_type)
        
        # 验证所有返回的日志都是目标资源类型 / Verify all returned logs are target resource type
        assert total == 4
        for log in logs:
            assert log.resource_type == resource_type
    
    @pytest.mark.asyncio
    @given(st.sampled_from([OperationType.CREATE, OperationType.UPDATE, OperationType.DELETE]))
    @settings(max_examples=10)
    async def test_operation_type_query_filtering(self, operation_type: OperationType):
        """
        **Feature: audit-log, Property 14: Operation Type Query Filtering**
        **Validates: Requirements 5.4**
        
        操作类型查询必须返回该类型的所有日志
        Operation type query must return all logs for that type
        """
        repository = InMemoryAuditRepository()
        query_service = AuditQueryService(repository=repository)
        
        # 创建目标操作类型的日志 / Create logs for target operation type
        for i in range(3):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=operation_type,
                resource_type="strategy",
                resource_id=f"strat-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
            )
            await repository.create(event)
        
        # 创建其他操作类型的日志 / Create logs for other operation types
        other_types = [t for t in OperationType if t != operation_type]
        for i, op_type in enumerate(other_types):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=op_type,
                resource_type="strategy",
                resource_id=f"other-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
            )
            await repository.create(event)
        
        logs, total = await query_service.query_logs(operation_type=operation_type.value)
        
        # 验证所有返回的日志都是目标操作类型 / Verify all returned logs are target operation type
        assert total == 3
        for log in logs:
            assert log.operation_type == operation_type.value
    
    @pytest.mark.asyncio
    @given(st.integers(min_value=1, max_value=200))
    @settings(max_examples=20)
    async def test_pagination_size_limit(self, requested_size: int):
        """
        **Feature: audit-log, Property 15: Pagination Size Limit**
        **Validates: Requirements 5.5**
        
        分页大小不能超过100
        Page size must not exceed 100
        """
        repository = InMemoryAuditRepository()
        query_service = AuditQueryService(repository=repository)
        
        # 创建足够多的日志 / Create enough logs
        for i in range(150):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"strat-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
            )
            await repository.create(event)
        
        logs, total = await query_service.query_logs(page_size=requested_size)
        
        # 验证返回数量不超过100 / Verify returned count does not exceed 100
        assert len(logs) <= MAX_PAGE_SIZE
    
    @pytest.mark.asyncio
    @given(st.uuids().map(str))
    @settings(max_examples=10)
    async def test_trace_query_consistency(self, trace_id: str):
        """
        **Feature: audit-log, Property 18: Trace Query Consistency**
        **Validates: Requirements 6.3**
        
        链路查询必须返回相同trace_id的所有日志
        Trace query must return all logs with same trace_id
        """
        repository = InMemoryAuditRepository()
        query_service = AuditQueryService(repository=repository)
        
        # 创建同一链路的日志 / Create logs in same trace
        for i in range(5):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"strat-{i}",
                trace_id=trace_id,
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
            )
            await repository.create(event)
        
        # 创建其他链路的日志 / Create logs in other traces
        for i in range(3):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"other-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
            )
            await repository.create(event)
        
        logs = await query_service.get_trace_logs(trace_id)
        
        # 验证所有返回的日志都有相同的trace_id / Verify all returned logs have same trace_id
        assert len(logs) == 5
        for log in logs:
            assert log.trace_id == trace_id
    
    @pytest.mark.asyncio
    async def test_trace_log_ordering(self, repository, query_service):
        """
        **Feature: audit-log, Property 19: Trace Log Ordering**
        **Validates: Requirements 6.4**
        
        链路日志必须按时间升序排列
        Trace logs must be ordered by timestamp ascending
        """
        trace_id = str(uuid4())
        base_time = datetime.now(timezone.utc)
        
        # 创建不同时间的日志 / Create logs at different times
        for i in range(5):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"strat-{i}",
                trace_id=trace_id,
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
                timestamp=base_time + timedelta(seconds=i),
            )
            await repository.create(event)
        
        logs = await query_service.get_trace_logs(trace_id)
        
        # 验证按时间升序排列 / Verify ascending order by time
        for i in range(len(logs) - 1):
            assert logs[i].timestamp <= logs[i + 1].timestamp
    
    @pytest.mark.asyncio
    async def test_trace_not_found(self, query_service):
        """
        测试链路不存在时抛出异常 / Test exception when trace not found
        """
        with pytest.raises(TraceNotFoundError):
            await query_service.get_trace_logs("non-existent-trace-id")
    
    @pytest.mark.asyncio
    async def test_get_trace_summary(self, repository, query_service):
        """
        测试获取链路摘要 / Test get trace summary
        """
        trace_id = str(uuid4())
        base_time = datetime.now(timezone.utc)
        
        # 创建日志 / Create logs
        for i in range(3):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"strat-{i}",
                trace_id=trace_id,
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
                timestamp=base_time + timedelta(seconds=i * 10),
            )
            await repository.create(event)
        
        summary = await query_service.get_trace_summary(trace_id)
        
        assert summary["trace_id"] == trace_id
        assert summary["log_count"] == 3
        assert summary["duration_ms"] >= 0
        assert "services" in summary
        assert "event_types" in summary
