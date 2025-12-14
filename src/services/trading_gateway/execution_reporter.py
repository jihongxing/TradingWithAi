"""
执行报告服务 / Execution Reporter Service

处理执行报告的接收、处理和分发
Handles execution report receiving, processing and distribution
"""

import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List, Callable, Awaitable

from src.services.trading_gateway.interfaces import ExecutionReporterInterface
from src.services.trading_gateway.models import (
    ExecutionReport,
    GatewayOrder,
    Fill,
    OrderStatus,
    OrderSide,
)
from src.services.trading_gateway.repository import (
    IOrderRepository,
    IFillRepository,
)

logger = logging.getLogger(__name__)


# Type alias for callback / 回调类型别名
ExecutionCallback = Callable[[ExecutionReport], Awaitable[None]]


class ExecutionReporter(ExecutionReporterInterface):
    """
    执行报告器实现 / Execution Reporter Implementation
    
    提供执行报告处理功能:
    - 处理状态变更 / Process status changes
    - 计算部分成交 / Calculate partial fills
    - 订阅者通知 / Subscriber notification
    - 历史导出 / History export
    
    Example:
        >>> reporter = ExecutionReporter(order_repo, fill_repo)
        >>> await reporter.handle_report(report)
        >>> sub_id = await reporter.subscribe(callback)
    """
    
    def __init__(
        self,
        order_repository: IOrderRepository,
        fill_repository: IFillRepository
    ):
        """
        初始化执行报告器 / Initialize execution reporter
        
        Args:
            order_repository: 订单仓库 / Order repository
            fill_repository: 成交仓库 / Fill repository
        """
        self._order_repo = order_repository
        self._fill_repo = fill_repository
        
        # Subscribers / 订阅者
        self._subscribers: Dict[str, Dict[str, Any]] = {}
        
        # Report history / 报告历史
        self._report_history: List[ExecutionReport] = []
        self._max_history_size = 10000

    
    # ========================================================================
    # Report Handling / 报告处理
    # ========================================================================
    
    async def handle_report(self, report: ExecutionReport) -> None:
        """
        处理执行报告 / Handle execution report
        
        更新订单状态并通知订阅者
        Updates order status and notifies subscribers
        
        Args:
            report: 执行报告 / Execution report
        """
        # Get order / 获取订单
        order = await self._order_repo.get(report.order_id)
        if not order:
            logger.warning(f"Order not found for report: {report.order_id}")
            return
        
        # Update order based on report / 根据报告更新订单
        order = await self._update_order_from_report(order, report)
        
        # Create fill if applicable / 如果适用则创建成交记录
        if report.exec_type in {"fill", "partial_fill"} and report.filled_quantity > 0:
            fill = await self._create_fill_from_report(order, report)
            logger.info(f"Created fill: {fill.fill_id} for order {order.order_id}")
        
        # Store report in history / 存储报告到历史
        self._report_history.append(report)
        if len(self._report_history) > self._max_history_size:
            self._report_history = self._report_history[-self._max_history_size:]
        
        # Notify subscribers / 通知订阅者
        await self._notify_subscribers(report)
        
        logger.info(
            f"Handled execution report: {report.report_id}, "
            f"order={report.order_id}, status={report.status.value}"
        )
    
    async def _update_order_from_report(
        self,
        order: GatewayOrder,
        report: ExecutionReport
    ) -> GatewayOrder:
        """
        根据报告更新订单 / Update order from report
        
        Args:
            order: 订单 / Order
            report: 执行报告 / Execution report
            
        Returns:
            GatewayOrder: 更新后的订单 / Updated order
        """
        # Update status / 更新状态
        order.status = report.status
        
        # Update fill info / 更新成交信息
        if report.cumulative_quantity > 0:
            order.filled_quantity = report.cumulative_quantity
            order.average_fill_price = report.average_price
            order.remaining_quantity = order.quantity - order.filled_quantity
        
        # Update timestamps / 更新时间戳
        if report.status == OrderStatus.FILLED:
            order.filled_at = datetime.now(timezone.utc)
        elif report.status == OrderStatus.CANCELLED:
            order.cancelled_at = datetime.now(timezone.utc)
        
        # Update reject reason / 更新拒绝原因
        if report.reject_reason:
            order.reject_reason = report.reject_reason
        
        # Update commission / 更新手续费
        if report.commission > 0:
            order.commission += report.commission
        
        order.updated_at = datetime.now(timezone.utc)
        
        # Persist / 持久化
        return await self._order_repo.update(order)
    
    async def _create_fill_from_report(
        self,
        order: GatewayOrder,
        report: ExecutionReport
    ) -> Fill:
        """
        根据报告创建成交记录 / Create fill from report
        
        Args:
            order: 订单 / Order
            report: 执行报告 / Execution report
            
        Returns:
            Fill: 成交记录 / Fill record
        """
        fill = Fill(
            order_id=order.order_id,
            broker_fill_id=report.broker_exec_id,
            symbol=order.symbol,
            side=order.side,
            quantity=report.filled_quantity,
            price=report.filled_price,
            commission=report.commission,
            timestamp=report.timestamp,
            account_id=order.account_id,
            broker_id=order.broker_id,
            is_partial=report.exec_type == "partial_fill",
        )
        
        return await self._fill_repo.create(fill)
    
    # ========================================================================
    # Partial Fill Calculation / 部分成交计算
    # ========================================================================
    
    def calculate_partial_fill(
        self,
        order: GatewayOrder,
        new_fill_qty: float,
        new_fill_price: float
    ) -> Dict[str, float]:
        """
        计算部分成交 / Calculate partial fill
        
        计算剩余数量和平均成交价
        Calculates remaining quantity and average fill price
        
        Args:
            order: 订单 / Order
            new_fill_qty: 新成交数量 / New fill quantity
            new_fill_price: 新成交价格 / New fill price
            
        Returns:
            Dict[str, float]: 计算结果 / Calculation result
        """
        # Calculate new cumulative quantity / 计算新的累计数量
        new_cumulative_qty = order.filled_quantity + new_fill_qty
        
        # Calculate new average price / 计算新的平均价格
        if order.filled_quantity > 0:
            total_value = (order.average_fill_price * order.filled_quantity +
                         new_fill_price * new_fill_qty)
            new_avg_price = total_value / new_cumulative_qty
        else:
            new_avg_price = new_fill_price
        
        # Calculate remaining / 计算剩余
        remaining_qty = order.quantity - new_cumulative_qty
        
        return {
            "cumulative_quantity": new_cumulative_qty,
            "average_price": new_avg_price,
            "remaining_quantity": remaining_qty,
            "fill_ratio": new_cumulative_qty / order.quantity if order.quantity > 0 else 0,
            "is_complete": remaining_qty <= 0,
        }
    
    # ========================================================================
    # Subscription / 订阅
    # ========================================================================
    
    async def subscribe(
        self,
        callback: ExecutionCallback,
        filter_criteria: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        订阅执行报告 / Subscribe to execution reports
        
        Args:
            callback: 回调函数 / Callback function
            filter_criteria: 过滤条件 / Filter criteria
            
        Returns:
            str: 订阅ID / Subscription ID
        """
        subscription_id = str(uuid.uuid4())
        
        self._subscribers[subscription_id] = {
            "callback": callback,
            "filter": filter_criteria or {},
            "created_at": datetime.now(timezone.utc),
        }
        
        logger.info(f"New subscription: {subscription_id}")
        return subscription_id
    
    async def unsubscribe(self, subscription_id: str) -> None:
        """
        取消订阅 / Unsubscribe
        
        Args:
            subscription_id: 订阅ID / Subscription ID
        """
        if subscription_id in self._subscribers:
            del self._subscribers[subscription_id]
            logger.info(f"Unsubscribed: {subscription_id}")
    
    async def _notify_subscribers(self, report: ExecutionReport) -> None:
        """
        通知订阅者 / Notify subscribers
        
        Args:
            report: 执行报告 / Execution report
        """
        for sub_id, sub_info in list(self._subscribers.items()):
            try:
                # Check filter / 检查过滤条件
                if self._matches_filter(report, sub_info.get("filter", {})):
                    callback = sub_info["callback"]
                    await callback(report)
            except Exception as e:
                logger.error(f"Error notifying subscriber {sub_id}: {e}")
    
    def _matches_filter(
        self,
        report: ExecutionReport,
        filter_criteria: Dict[str, Any]
    ) -> bool:
        """
        检查报告是否匹配过滤条件 / Check if report matches filter
        
        Args:
            report: 执行报告 / Execution report
            filter_criteria: 过滤条件 / Filter criteria
            
        Returns:
            bool: 是否匹配 / Whether matches
        """
        if not filter_criteria:
            return True
        
        # Check order_id filter / 检查订单ID过滤
        if "order_id" in filter_criteria:
            if report.order_id != filter_criteria["order_id"]:
                return False
        
        # Check status filter / 检查状态过滤
        if "status" in filter_criteria:
            if report.status.value not in filter_criteria["status"]:
                return False
        
        # Check exec_type filter / 检查执行类型过滤
        if "exec_type" in filter_criteria:
            if report.exec_type not in filter_criteria["exec_type"]:
                return False
        
        return True
    
    # ========================================================================
    # History / 历史
    # ========================================================================
    
    async def get_execution_history(
        self,
        order_id: Optional[str] = None,
        account_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[ExecutionReport]:
        """
        获取执行历史 / Get execution history
        
        Args:
            order_id: 订单ID过滤 / Order ID filter
            account_id: 账户ID过滤 / Account ID filter
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            limit: 返回数量限制 / Return limit
            
        Returns:
            List[ExecutionReport]: 执行报告列表 / Execution report list
        """
        reports = self._report_history.copy()
        
        # Apply filters / 应用过滤
        if order_id:
            reports = [r for r in reports if r.order_id == order_id]
        
        if start_time:
            reports = [r for r in reports if r.timestamp >= start_time]
        
        if end_time:
            reports = [r for r in reports if r.timestamp <= end_time]
        
        # Sort by timestamp desc / 按时间戳降序
        reports.sort(key=lambda r: r.timestamp, reverse=True)
        
        return reports[:limit]
    
    async def export_history(
        self,
        account_id: str,
        start_time: datetime,
        end_time: datetime,
        format: str = "json"
    ) -> Dict[str, Any]:
        """
        导出执行历史 / Export execution history
        
        Args:
            account_id: 账户ID / Account ID
            start_time: 开始时间 / Start time
            end_time: 结束时间 / End time
            format: 导出格式 / Export format
            
        Returns:
            Dict[str, Any]: 导出数据 / Export data
        """
        # Get fills for the period / 获取期间的成交
        fills = await self._fill_repo.list(
            account_id=account_id,
            start_time=start_time,
            end_time=end_time,
            limit=10000
        )
        
        # Get reports from history / 从历史获取报告
        reports = await self.get_execution_history(
            account_id=account_id,
            start_time=start_time,
            end_time=end_time,
            limit=10000
        )
        
        export_data = {
            "export_id": f"export_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}",
            "account_id": account_id,
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "format": format,
            "summary": {
                "total_fills": len(fills),
                "total_reports": len(reports),
            },
            "fills": [f.to_dict() for f in fills],
            "reports": [r.to_dict() for r in reports],
        }
        
        logger.info(f"Exported execution history: {export_data['export_id']}")
        
        return export_data
