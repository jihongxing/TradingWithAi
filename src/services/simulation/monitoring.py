"""
模拟交易监控集成 / Simulation Trading Monitoring Integration

提供Prometheus指标导出和Grafana仪表板集成
Provides Prometheus metrics export and Grafana dashboard integration
"""
import logging
from datetime import datetime
from typing import Dict, Any, List, Optional
from uuid import UUID

logger = logging.getLogger(__name__)


# Prometheus指标名称 / Prometheus metric names
METRIC_SHADOW_PNL = "shadow_trading_pnl"
METRIC_SHADOW_ORDER_COUNT = "shadow_trading_order_count"
METRIC_SHADOW_LATENCY = "shadow_trading_latency_ms"
METRIC_SIMULATION_PROGRESS = "simulation_progress_pct"
METRIC_SIMULATION_DURATION = "simulation_duration_seconds"


class ShadowTradingMetricsExporter:
    """
    影子交易指标导出器 / Shadow Trading Metrics Exporter
    
    导出影子交易指标到Prometheus
    Exports shadow trading metrics to Prometheus
    
    Features:
        - 盈亏指标 / P&L metrics
        - 订单数量指标 / Order count metrics
        - 延迟指标 / Latency metrics
        - 风控事件指标 / Risk event metrics
        
    Example:
        >>> exporter = ShadowTradingMetricsExporter()
        >>> exporter.update_pnl("session-001", 5000.0)
        >>> metrics = exporter.get_metrics()
    """
    
    def __init__(self, prometheus_client: Optional[Any] = None):
        """
        初始化指标导出器 / Initialize metrics exporter
        
        Args:
            prometheus_client: Prometheus客户端 / Prometheus client
        """
        self._prometheus = prometheus_client
        self._metrics: Dict[str, Dict[str, Any]] = {}
    
    def update_pnl(
        self,
        session_id: str,
        pnl: float,
        strategy_id: str = "",
        labels: Optional[Dict[str, str]] = None
    ) -> None:
        """
        更新盈亏指标 / Update P&L metric
        
        Args:
            session_id: 会话ID / Session ID
            pnl: 盈亏金额 / P&L amount
            strategy_id: 策略ID / Strategy ID
            labels: 额外标签 / Additional labels
        """
        metric_key = f"{METRIC_SHADOW_PNL}:{session_id}"
        self._metrics[metric_key] = {
            "name": METRIC_SHADOW_PNL,
            "value": pnl,
            "labels": {
                "session_id": session_id,
                "strategy_id": strategy_id,
                **(labels or {}),
            },
            "timestamp": datetime.utcnow(),
        }
        
        if self._prometheus:
            try:
                self._prometheus.gauge(
                    METRIC_SHADOW_PNL,
                    pnl,
                    labels={"session_id": session_id, "strategy_id": strategy_id}
                )
            except Exception as e:
                logger.error(f"Failed to export PnL metric: {e}")
    
    def update_order_count(
        self,
        session_id: str,
        count: int,
        strategy_id: str = ""
    ) -> None:
        """
        更新订单数量指标 / Update order count metric
        
        Args:
            session_id: 会话ID / Session ID
            count: 订单数量 / Order count
            strategy_id: 策略ID / Strategy ID
        """
        metric_key = f"{METRIC_SHADOW_ORDER_COUNT}:{session_id}"
        self._metrics[metric_key] = {
            "name": METRIC_SHADOW_ORDER_COUNT,
            "value": count,
            "labels": {"session_id": session_id, "strategy_id": strategy_id},
            "timestamp": datetime.utcnow(),
        }
        
        if self._prometheus:
            try:
                self._prometheus.gauge(
                    METRIC_SHADOW_ORDER_COUNT,
                    count,
                    labels={"session_id": session_id, "strategy_id": strategy_id}
                )
            except Exception as e:
                logger.error(f"Failed to export order count metric: {e}")
    
    def update_latency(
        self,
        session_id: str,
        latency_ms: float,
        latency_type: str = "data"
    ) -> None:
        """
        更新延迟指标 / Update latency metric
        
        Args:
            session_id: 会话ID / Session ID
            latency_ms: 延迟毫秒数 / Latency in ms
            latency_type: 延迟类型 / Latency type (data/signal/total)
        """
        metric_key = f"{METRIC_SHADOW_LATENCY}:{session_id}:{latency_type}"
        self._metrics[metric_key] = {
            "name": METRIC_SHADOW_LATENCY,
            "value": latency_ms,
            "labels": {"session_id": session_id, "type": latency_type},
            "timestamp": datetime.utcnow(),
        }
        
        if self._prometheus:
            try:
                self._prometheus.histogram(
                    METRIC_SHADOW_LATENCY,
                    latency_ms,
                    labels={"session_id": session_id, "type": latency_type}
                )
            except Exception as e:
                logger.error(f"Failed to export latency metric: {e}")
    
    def get_metrics(self) -> List[Dict[str, Any]]:
        """
        获取所有指标 / Get all metrics
        
        Returns:
            List[Dict[str, Any]]: 指标列表 / Metric list
        """
        return list(self._metrics.values())
    
    def clear_metrics(self, session_id: Optional[str] = None) -> None:
        """
        清除指标 / Clear metrics
        
        Args:
            session_id: 会话ID(可选，不指定则清除全部) / Session ID
        """
        if session_id:
            keys_to_remove = [k for k in self._metrics if session_id in k]
            for key in keys_to_remove:
                del self._metrics[key]
        else:
            self._metrics.clear()


class RealTimePnLStreamer:
    """
    实时盈亏流 / Real-time P&L Streamer
    
    通过WebSocket推送实时盈亏更新
    Pushes real-time P&L updates via WebSocket
    
    Example:
        >>> streamer = RealTimePnLStreamer()
        >>> await streamer.broadcast_pnl("session-001", 5000.0)
    """
    
    def __init__(self, websocket_manager: Optional[Any] = None):
        """
        初始化实时盈亏流 / Initialize real-time P&L streamer
        
        Args:
            websocket_manager: WebSocket管理器 / WebSocket manager
        """
        self._ws_manager = websocket_manager
        self._subscribers: Dict[str, List[Any]] = {}
    
    async def subscribe(self, session_id: str, websocket: Any) -> None:
        """
        订阅会话盈亏更新 / Subscribe to session P&L updates
        
        Args:
            session_id: 会话ID / Session ID
            websocket: WebSocket连接 / WebSocket connection
        """
        if session_id not in self._subscribers:
            self._subscribers[session_id] = []
        self._subscribers[session_id].append(websocket)
    
    async def unsubscribe(self, session_id: str, websocket: Any) -> None:
        """
        取消订阅 / Unsubscribe
        
        Args:
            session_id: 会话ID / Session ID
            websocket: WebSocket连接 / WebSocket connection
        """
        if session_id in self._subscribers:
            self._subscribers[session_id] = [
                ws for ws in self._subscribers[session_id] if ws != websocket
            ]
    
    async def broadcast_pnl(
        self,
        session_id: str,
        pnl_data: Dict[str, Any]
    ) -> None:
        """
        广播盈亏更新 / Broadcast P&L update
        
        Args:
            session_id: 会话ID / Session ID
            pnl_data: 盈亏数据 / P&L data
        """
        if session_id not in self._subscribers:
            return
        
        message = {
            "type": "pnl_update",
            "session_id": session_id,
            "data": pnl_data,
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        for websocket in self._subscribers[session_id]:
            try:
                await websocket.send_json(message)
            except Exception as e:
                logger.error(f"Failed to send PnL update: {e}")


class SignalTimingMetrics:
    """
    信号时序指标 / Signal Timing Metrics
    
    计算和暴露信号时序相关指标
    Calculates and exposes signal timing metrics
    """
    
    def __init__(self):
        """初始化信号时序指标 / Initialize signal timing metrics"""
        self._signal_data: Dict[str, List[Dict[str, Any]]] = {}
    
    def record_signal(
        self,
        session_id: str,
        signal_id: str,
        signal_price: float,
        market_price: float,
        signal_time: datetime,
        market_time: datetime
    ) -> Dict[str, float]:
        """
        记录信号并计算时序指标 / Record signal and calculate timing metrics
        
        Args:
            session_id: 会话ID / Session ID
            signal_id: 信号ID / Signal ID
            signal_price: 信号价格 / Signal price
            market_price: 市场价格 / Market price
            signal_time: 信号时间 / Signal time
            market_time: 市场时间 / Market time
            
        Returns:
            Dict[str, float]: 时序指标 / Timing metrics
        """
        # 计算价格偏差 / Calculate price deviation
        price_deviation = abs(market_price - signal_price) / signal_price
        
        # 计算时间延迟 / Calculate time delay
        time_delay_ms = (market_time - signal_time).total_seconds() * 1000
        
        metrics = {
            "price_deviation": price_deviation,
            "time_delay_ms": time_delay_ms,
            "signal_price": signal_price,
            "market_price": market_price,
        }
        
        # 存储数据 / Store data
        if session_id not in self._signal_data:
            self._signal_data[session_id] = []
        
        self._signal_data[session_id].append({
            "signal_id": signal_id,
            "metrics": metrics,
            "timestamp": datetime.utcnow(),
        })
        
        return metrics
    
    def get_session_metrics(self, session_id: str) -> Dict[str, Any]:
        """
        获取会话的信号时序统计 / Get session signal timing statistics
        
        Args:
            session_id: 会话ID / Session ID
            
        Returns:
            Dict[str, Any]: 统计信息 / Statistics
        """
        data = self._signal_data.get(session_id, [])
        if not data:
            return {"count": 0}
        
        deviations = [d["metrics"]["price_deviation"] for d in data]
        delays = [d["metrics"]["time_delay_ms"] for d in data]
        
        return {
            "count": len(data),
            "avg_price_deviation": sum(deviations) / len(deviations),
            "max_price_deviation": max(deviations),
            "avg_time_delay_ms": sum(delays) / len(delays),
            "max_time_delay_ms": max(delays),
        }


# Grafana仪表板模板 / Grafana Dashboard Template
GRAFANA_DASHBOARD_TEMPLATE = {
    "title": "Shadow Trading Overview",
    "panels": [
        {
            "title": "P&L Curve",
            "type": "graph",
            "targets": [
                {"expr": f"{METRIC_SHADOW_PNL}{{session_id='$session_id'}}"}
            ],
        },
        {
            "title": "Order Count",
            "type": "stat",
            "targets": [
                {"expr": f"{METRIC_SHADOW_ORDER_COUNT}{{session_id='$session_id'}}"}
            ],
        },
        {
            "title": "Data Latency",
            "type": "graph",
            "targets": [
                {"expr": f"histogram_quantile(0.95, {METRIC_SHADOW_LATENCY}{{session_id='$session_id'}})"}
            ],
        },
        {
            "title": "Risk Events",
            "type": "table",
            "targets": [
                {"expr": "shadow_trading_risk_events{session_id='$session_id'}"}
            ],
        },
    ],
    "variables": [
        {
            "name": "session_id",
            "type": "query",
            "query": f"label_values({METRIC_SHADOW_PNL}, session_id)",
        },
    ],
}


def get_grafana_dashboard_json() -> Dict[str, Any]:
    """
    获取Grafana仪表板JSON / Get Grafana dashboard JSON
    
    Returns:
        Dict[str, Any]: 仪表板配置 / Dashboard configuration
    """
    return GRAFANA_DASHBOARD_TEMPLATE
