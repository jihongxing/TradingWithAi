"""
交易网关WebSocket路由 / Trading Gateway WebSocket Routes

提供实时交易更新的WebSocket端点
Provides WebSocket endpoints for real-time trading updates
"""

import asyncio
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Set, List
from enum import Enum

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query

logger = logging.getLogger(__name__)

router = APIRouter(tags=["trading-websocket"])


# ==================== 枚举和常量 / Enums and Constants ====================

class SubscriptionType(str, Enum):
    """
    订阅类型枚举 / Subscription Type Enum
    """
    ORDER_UPDATES = "order_updates"           # 订单状态更新 / Order status updates
    EXECUTION_REPORTS = "execution_reports"   # 执行报告 / Execution reports
    POSITION_UPDATES = "position_updates"     # 持仓更新 / Position updates
    RISK_ALERTS = "risk_alerts"               # 风控告警 / Risk alerts
    ALL = "all"                               # 所有更新 / All updates


class MessageType(str, Enum):
    """
    消息类型枚举 / Message Type Enum
    """
    SUBSCRIBE = "subscribe"
    UNSUBSCRIBE = "unsubscribe"
    PING = "ping"
    PONG = "pong"
    ORDER_UPDATE = "order_update"
    EXECUTION_REPORT = "execution_report"
    POSITION_UPDATE = "position_update"
    RISK_ALERT = "risk_alert"
    ERROR = "error"
    ACK = "ack"


# ==================== 连接管理器 / Connection Manager ====================

class ConnectionManager:
    """
    WebSocket连接管理器 / WebSocket Connection Manager
    
    管理所有活跃的WebSocket连接和订阅
    Manages all active WebSocket connections and subscriptions
    
    Features:
        - 连接生命周期管理 / Connection lifecycle management
        - 订阅管理 / Subscription management
        - 消息广播 / Message broadcasting
        - 心跳检测 / Heartbeat detection
    """
    
    def __init__(self):
        """初始化连接管理器 / Initialize connection manager"""
        # 活跃连接: connection_id -> WebSocket
        self._connections: Dict[str, WebSocket] = {}
        
        # 订阅映射: subscription_type -> Set[connection_id]
        self._subscriptions: Dict[SubscriptionType, Set[str]] = {
            sub_type: set() for sub_type in SubscriptionType
        }
        
        # 连接元数据: connection_id -> metadata
        self._metadata: Dict[str, Dict[str, Any]] = {}
        
        # 账户过滤: connection_id -> account_id (可选)
        self._account_filters: Dict[str, Optional[str]] = {}
    
    async def connect(
        self,
        websocket: WebSocket,
        account_id: Optional[str] = None
    ) -> str:
        """
        接受新连接 / Accept new connection
        
        Args:
            websocket: WebSocket连接 / WebSocket connection
            account_id: 账户ID过滤 / Account ID filter
            
        Returns:
            str: 连接ID / Connection ID
        """
        await websocket.accept()
        
        connection_id = str(uuid.uuid4())
        self._connections[connection_id] = websocket
        self._metadata[connection_id] = {
            "connected_at": datetime.now(timezone.utc).isoformat(),
            "subscriptions": [],
            "message_count": 0,
        }
        self._account_filters[connection_id] = account_id
        
        logger.info(f"WebSocket connected: {connection_id}, account={account_id}")
        
        # 发送连接确认 / Send connection acknowledgment
        await self._send_message(websocket, {
            "type": MessageType.ACK.value,
            "connection_id": connection_id,
            "message": "Connected to trading gateway",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        
        return connection_id
    
    def disconnect(self, connection_id: str) -> None:
        """
        断开连接 / Disconnect
        
        Args:
            connection_id: 连接ID / Connection ID
        """
        if connection_id in self._connections:
            del self._connections[connection_id]
        
        # 移除所有订阅 / Remove all subscriptions
        for sub_set in self._subscriptions.values():
            sub_set.discard(connection_id)
        
        if connection_id in self._metadata:
            del self._metadata[connection_id]
        
        if connection_id in self._account_filters:
            del self._account_filters[connection_id]
        
        logger.info(f"WebSocket disconnected: {connection_id}")
    
    def subscribe(
        self,
        connection_id: str,
        subscription_type: SubscriptionType
    ) -> bool:
        """
        添加订阅 / Add subscription
        
        Args:
            connection_id: 连接ID / Connection ID
            subscription_type: 订阅类型 / Subscription type
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        if connection_id not in self._connections:
            return False
        
        if subscription_type == SubscriptionType.ALL:
            # 订阅所有类型 / Subscribe to all types
            for sub_type in SubscriptionType:
                if sub_type != SubscriptionType.ALL:
                    self._subscriptions[sub_type].add(connection_id)
        else:
            self._subscriptions[subscription_type].add(connection_id)
        
        # 更新元数据 / Update metadata
        if connection_id in self._metadata:
            subs = self._metadata[connection_id].get("subscriptions", [])
            if subscription_type.value not in subs:
                subs.append(subscription_type.value)
        
        logger.debug(f"Subscription added: {connection_id} -> {subscription_type.value}")
        return True
    
    def unsubscribe(
        self,
        connection_id: str,
        subscription_type: SubscriptionType
    ) -> bool:
        """
        移除订阅 / Remove subscription
        
        Args:
            connection_id: 连接ID / Connection ID
            subscription_type: 订阅类型 / Subscription type
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        if subscription_type == SubscriptionType.ALL:
            for sub_set in self._subscriptions.values():
                sub_set.discard(connection_id)
        else:
            self._subscriptions[subscription_type].discard(connection_id)
        
        logger.debug(f"Subscription removed: {connection_id} -> {subscription_type.value}")
        return True
    
    async def broadcast(
        self,
        subscription_type: SubscriptionType,
        message: Dict[str, Any],
        account_id: Optional[str] = None
    ) -> int:
        """
        广播消息 / Broadcast message
        
        Args:
            subscription_type: 订阅类型 / Subscription type
            message: 消息内容 / Message content
            account_id: 账户ID过滤 / Account ID filter
            
        Returns:
            int: 发送成功的连接数 / Number of successful sends
        """
        subscribers = self._subscriptions.get(subscription_type, set())
        sent_count = 0
        
        for connection_id in list(subscribers):
            # 检查账户过滤 / Check account filter
            conn_account = self._account_filters.get(connection_id)
            if conn_account and account_id and conn_account != account_id:
                continue
            
            websocket = self._connections.get(connection_id)
            if websocket:
                try:
                    await self._send_message(websocket, message)
                    sent_count += 1
                    
                    # 更新消息计数 / Update message count
                    if connection_id in self._metadata:
                        self._metadata[connection_id]["message_count"] += 1
                        
                except Exception as e:
                    logger.warning(f"Failed to send to {connection_id}: {e}")
                    self.disconnect(connection_id)
        
        return sent_count
    
    async def send_to_connection(
        self,
        connection_id: str,
        message: Dict[str, Any]
    ) -> bool:
        """
        发送消息到指定连接 / Send message to specific connection
        
        Args:
            connection_id: 连接ID / Connection ID
            message: 消息内容 / Message content
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        websocket = self._connections.get(connection_id)
        if not websocket:
            return False
        
        try:
            await self._send_message(websocket, message)
            return True
        except Exception as e:
            logger.warning(f"Failed to send to {connection_id}: {e}")
            return False
    
    async def _send_message(
        self,
        websocket: WebSocket,
        message: Dict[str, Any]
    ) -> None:
        """
        发送消息 / Send message
        
        Args:
            websocket: WebSocket连接 / WebSocket connection
            message: 消息内容 / Message content
        """
        await websocket.send_json(message)
    
    def get_stats(self) -> Dict[str, Any]:
        """
        获取统计信息 / Get statistics
        
        Returns:
            Dict[str, Any]: 统计信息 / Statistics
        """
        return {
            "total_connections": len(self._connections),
            "subscriptions": {
                sub_type.value: len(subscribers)
                for sub_type, subscribers in self._subscriptions.items()
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }


# 全局连接管理器实例 / Global connection manager instance
manager = ConnectionManager()


# ==================== 消息处理 / Message Handling ====================

async def handle_client_message(
    connection_id: str,
    websocket: WebSocket,
    message: Dict[str, Any]
) -> None:
    """
    处理客户端消息 / Handle client message
    
    Args:
        connection_id: 连接ID / Connection ID
        websocket: WebSocket连接 / WebSocket connection
        message: 消息内容 / Message content
    """
    msg_type = message.get("type", "")
    
    if msg_type == MessageType.SUBSCRIBE.value:
        # 处理订阅请求 / Handle subscribe request
        sub_types = message.get("subscriptions", [])
        for sub_type_str in sub_types:
            try:
                sub_type = SubscriptionType(sub_type_str)
                manager.subscribe(connection_id, sub_type)
            except ValueError:
                await manager.send_to_connection(connection_id, {
                    "type": MessageType.ERROR.value,
                    "message": f"Invalid subscription type: {sub_type_str}",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
        
        await manager.send_to_connection(connection_id, {
            "type": MessageType.ACK.value,
            "message": f"Subscribed to: {sub_types}",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
    
    elif msg_type == MessageType.UNSUBSCRIBE.value:
        # 处理取消订阅请求 / Handle unsubscribe request
        sub_types = message.get("subscriptions", [])
        for sub_type_str in sub_types:
            try:
                sub_type = SubscriptionType(sub_type_str)
                manager.unsubscribe(connection_id, sub_type)
            except ValueError:
                pass
        
        await manager.send_to_connection(connection_id, {
            "type": MessageType.ACK.value,
            "message": f"Unsubscribed from: {sub_types}",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
    
    elif msg_type == MessageType.PING.value:
        # 处理心跳 / Handle heartbeat
        await manager.send_to_connection(connection_id, {
            "type": MessageType.PONG.value,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
    
    else:
        await manager.send_to_connection(connection_id, {
            "type": MessageType.ERROR.value,
            "message": f"Unknown message type: {msg_type}",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })


# ==================== 广播函数 / Broadcast Functions ====================

async def broadcast_order_update(order_data: Dict[str, Any]) -> int:
    """
    广播订单更新 / Broadcast order update
    
    Args:
        order_data: 订单数据 / Order data
        
    Returns:
        int: 发送成功的连接数 / Number of successful sends
    """
    message = {
        "type": MessageType.ORDER_UPDATE.value,
        "data": order_data,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    
    return await manager.broadcast(
        SubscriptionType.ORDER_UPDATES,
        message,
        account_id=order_data.get("account_id")
    )


async def broadcast_execution_report(report_data: Dict[str, Any]) -> int:
    """
    广播执行报告 / Broadcast execution report
    
    Args:
        report_data: 执行报告数据 / Execution report data
        
    Returns:
        int: 发送成功的连接数 / Number of successful sends
    """
    message = {
        "type": MessageType.EXECUTION_REPORT.value,
        "data": report_data,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    
    return await manager.broadcast(
        SubscriptionType.EXECUTION_REPORTS,
        message
    )


async def broadcast_position_update(position_data: Dict[str, Any]) -> int:
    """
    广播持仓更新 / Broadcast position update
    
    Args:
        position_data: 持仓数据 / Position data
        
    Returns:
        int: 发送成功的连接数 / Number of successful sends
    """
    message = {
        "type": MessageType.POSITION_UPDATE.value,
        "data": position_data,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    
    return await manager.broadcast(
        SubscriptionType.POSITION_UPDATES,
        message,
        account_id=position_data.get("account_id")
    )


async def broadcast_risk_alert(alert_data: Dict[str, Any]) -> int:
    """
    广播风控告警 / Broadcast risk alert
    
    Args:
        alert_data: 告警数据 / Alert data
        
    Returns:
        int: 发送成功的连接数 / Number of successful sends
    """
    message = {
        "type": MessageType.RISK_ALERT.value,
        "data": alert_data,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    
    return await manager.broadcast(
        SubscriptionType.RISK_ALERTS,
        message,
        account_id=alert_data.get("account_id")
    )


# ==================== WebSocket端点 / WebSocket Endpoints ====================

@router.websocket("/api/v1/trading/ws")
async def trading_websocket(
    websocket: WebSocket,
    account_id: Optional[str] = Query(None, description="账户ID过滤 / Account ID filter")
):
    """
    交易网关WebSocket端点 / Trading Gateway WebSocket Endpoint
    
    提供实时交易更新:
    - 订单状态更新 / Order status updates
    - 执行报告 / Execution reports
    - 持仓更新 / Position updates
    - 风控告警 / Risk alerts
    
    消息格式 / Message Format:
    
    订阅请求 / Subscribe Request:
    ```json
    {
        "type": "subscribe",
        "subscriptions": ["order_updates", "execution_reports", "position_updates"]
    }
    ```
    
    取消订阅 / Unsubscribe:
    ```json
    {
        "type": "unsubscribe",
        "subscriptions": ["order_updates"]
    }
    ```
    
    心跳 / Heartbeat:
    ```json
    {"type": "ping"}
    ```
    
    订单更新推送 / Order Update Push:
    ```json
    {
        "type": "order_update",
        "data": {...},
        "timestamp": "2024-12-13T10:30:00Z"
    }
    ```
    """
    connection_id = await manager.connect(websocket, account_id)
    
    try:
        while True:
            # 接收客户端消息 / Receive client message
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                await handle_client_message(connection_id, websocket, message)
            except json.JSONDecodeError:
                await manager.send_to_connection(connection_id, {
                    "type": MessageType.ERROR.value,
                    "message": "Invalid JSON format",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })
                
    except WebSocketDisconnect:
        manager.disconnect(connection_id)
    except Exception as e:
        logger.error(f"WebSocket error for {connection_id}: {e}")
        manager.disconnect(connection_id)


@router.get("/api/v1/trading/ws/stats")
async def get_websocket_stats() -> Dict[str, Any]:
    """
    获取WebSocket统计信息 / Get WebSocket Statistics
    
    返回当前连接数和订阅统计
    Returns current connection count and subscription statistics
    """
    return {
        "success": True,
        "code": 200,
        "message": "获取成功 / Retrieved",
        "data": manager.get_stats(),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
