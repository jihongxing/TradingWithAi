"""
审计仓库测试 / Audit Repository Tests

测试审计日志仓库的功能
Tests audit log repository functionality
"""
import pytest
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from hypothesis import given, strategies as st, settings

from src.core.audit.constants import AuditEventType, OperationType
from src.core.audit.models import OperationAuditEvent, LoginAuditEvent
from src.core.audit.repository import (
    InMemoryAuditRepository,
    QueryParams,
    AuditLogRecord,
)


class TestInMemoryAuditRepository:
    """
    内存审计仓库测试 / In-memory audit repository tests
    """
    
    @pytest.fixture
    def repository(self):
        """创建仓库实例 / Create repository instance"""
        return InMemoryAuditRepository()
    
    @pytest.fixture
    def sample_operation_event(self):
        """创建示例操作事件 / Create sample operation event"""
        return OperationAuditEvent(
            user_id=uuid4(),
            operation_type=OperationType.CREATE,
            resource_type="strategy",
            resource_id="strat-123",
            trace_id=str(uuid4()),
            request_id=str(uuid4()),
            ip_address="192.168.1.1",
        )
    
    @pytest.mark.asyncio
    async def test_create_and_get_by_id(self, repository, sample_operation_event):
        """
        测试创建和获取日志 / Test create and get log
        """
        log_id = await repository.create(sample_operation_event)
        
        record = await repository.get_by_id(log_id)
        
        assert record is not None
        assert record.id == log_id
        assert record.event_type == AuditEventType.OPERATION.value
        assert record.resource_type == "strategy"
    
    @pytest.mark.asyncio
    async def test_batch_create(self, repository):
        """
        测试批量创建 / Test batch create
        """
        events = [
            OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"strat-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
            )
            for i in range(5)
        ]
        
        ids = await repository.batch_create(events)
        
        assert len(ids) == 5
        for log_id in ids:
            record = await repository.get_by_id(log_id)
            assert record is not None
    
    @pytest.mark.asyncio
    @given(st.integers(min_value=1, max_value=20))
    @settings(max_examples=10)
    async def test_log_time_ordering(self, num_logs: int):
        """
        **Feature: audit-log, Property 5: Log Time Ordering**
        **Validates: Requirements 1.5**
        
        日志必须按时间顺序存储和返回
        Logs must be stored and returned in chronological order
        """
        repository = InMemoryAuditRepository()
        
        # 创建带有不同时间戳的日志 / Create logs with different timestamps
        base_time = datetime.now(timezone.utc)
        for i in range(num_logs):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"strat-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
                timestamp=base_time + timedelta(seconds=i),
            )
            await repository.create(event)
        
        # 查询所有日志 / Query all logs
        logs, total = await repository.query(QueryParams(page_size=100))
        
        assert total == num_logs
        
        # 验证按时间降序排列 / Verify descending order by time
        for i in range(len(logs) - 1):
            assert logs[i].timestamp >= logs[i + 1].timestamp
    
    @pytest.mark.asyncio
    async def test_query_by_event_type(self, repository):
        """
        测试按事件类型查询 / Test query by event type
        """
        # 创建不同类型的事件 / Create different event types
        op_event = OperationAuditEvent(
            user_id=uuid4(),
            operation_type=OperationType.CREATE,
            resource_type="strategy",
            resource_id="strat-1",
            trace_id=str(uuid4()),
            request_id=str(uuid4()),
            ip_address="192.168.1.1",
        )
        login_event = LoginAuditEvent(
            username="testuser",
            login_method="password",
            success=True,
            ip_address="192.168.1.1",
            trace_id=str(uuid4()),
            request_id=str(uuid4()),
        )
        
        await repository.create(op_event)
        await repository.create(login_event)
        
        # 查询操作事件 / Query operation events
        logs, total = await repository.query(QueryParams(event_type="operation"))
        
        assert total == 1
        assert logs[0].event_type == "operation"
    
    @pytest.mark.asyncio
    async def test_query_by_user_id(self, repository):
        """
        测试按用户ID查询 / Test query by user ID
        """
        user_id = uuid4()
        
        # 创建属于特定用户的事件 / Create events for specific user
        for i in range(3):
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
        
        # 创建其他用户的事件 / Create events for other users
        for i in range(2):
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
        
        # 查询特定用户的日志 / Query logs for specific user
        logs, total = await repository.query(QueryParams(user_id=user_id))
        
        assert total == 3
        for log in logs:
            assert log.user_id == user_id
    
    @pytest.mark.asyncio
    async def test_query_by_time_range(self, repository):
        """
        测试按时间范围查询 / Test query by time range
        """
        base_time = datetime.now(timezone.utc)
        
        # 创建不同时间的事件 / Create events at different times
        for i in range(5):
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
        
        # 查询时间范围内的日志 / Query logs within time range
        start_time = base_time + timedelta(hours=1)
        end_time = base_time + timedelta(hours=3)
        
        logs, total = await repository.query(QueryParams(
            start_time=start_time,
            end_time=end_time
        ))
        
        assert total == 3
        for log in logs:
            assert start_time <= log.timestamp <= end_time
    
    @pytest.mark.asyncio
    async def test_query_pagination(self, repository):
        """
        测试分页查询 / Test pagination query
        """
        # 创建多个事件 / Create multiple events
        for i in range(25):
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
        
        # 查询第一页 / Query first page
        logs_page1, total = await repository.query(QueryParams(page=1, page_size=10))
        assert len(logs_page1) == 10
        assert total == 25
        
        # 查询第二页 / Query second page
        logs_page2, _ = await repository.query(QueryParams(page=2, page_size=10))
        assert len(logs_page2) == 10
        
        # 查询第三页 / Query third page
        logs_page3, _ = await repository.query(QueryParams(page=3, page_size=10))
        assert len(logs_page3) == 5
    
    @pytest.mark.asyncio
    async def test_get_by_trace_id(self, repository):
        """
        测试按trace_id获取日志 / Test get logs by trace_id
        """
        trace_id = str(uuid4())
        
        # 创建同一链路的多个事件 / Create multiple events in same trace
        for i in range(3):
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
        
        # 创建其他链路的事件 / Create events in other traces
        for i in range(2):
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
        
        # 获取链路日志 / Get trace logs
        logs = await repository.get_by_trace_id(trace_id)
        
        assert len(logs) == 3
        for log in logs:
            assert log.trace_id == trace_id
    
    @pytest.mark.asyncio
    async def test_delete_before(self, repository):
        """
        测试删除指定时间之前的日志 / Test delete logs before specified time
        """
        base_time = datetime.now(timezone.utc)
        
        # 创建不同时间的事件 / Create events at different times
        for i in range(5):
            event = OperationAuditEvent(
                user_id=uuid4(),
                operation_type=OperationType.CREATE,
                resource_type="strategy",
                resource_id=f"strat-{i}",
                trace_id=str(uuid4()),
                request_id=str(uuid4()),
                ip_address="192.168.1.1",
                timestamp=base_time + timedelta(days=i),
            )
            await repository.create(event)
        
        # 删除3天前的日志 / Delete logs before 3 days
        deleted = await repository.delete_before(base_time + timedelta(days=3))
        
        assert deleted == 3
        
        # 验证剩余日志 / Verify remaining logs
        logs, total = await repository.query(QueryParams(page_size=100))
        assert total == 2
