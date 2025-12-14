"""
REST券商适配器 / REST Broker Adapter

通过REST API连接券商的适配器实现
Adapter implementation for connecting to brokers via REST API
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

import httpx

from src.services.trading_gateway.adapters.base import BaseBrokerAdapter
from src.services.trading_gateway.models import (
    GatewayOrder,
    Position,
    ExecutionReport,
    BrokerConfig,
    OrderType,
    OrderSide,
    OrderStatus,
)
from src.services.trading_gateway.exceptions import (
    BrokerConnectionError,
    BrokerAuthenticationError,
    BrokerRateLimitError,
    OrderSubmissionError,
)

logger = logging.getLogger(__name__)


class RESTBrokerAdapter(BaseBrokerAdapter):
    """
    REST券商适配器 / REST Broker Adapter
    
    通过REST API与券商通信:
    - HTTP客户端管理 / HTTP client management
    - 认证处理 / Authentication handling
    - 请求重试 / Request retry
    - 速率限制 / Rate limiting
    
    Communicates with broker via REST API:
    - HTTP client management
    - Authentication handling
    - Request retry
    - Rate limiting
    
    Example:
        >>> config = BrokerConfig(
        ...     name="rest-broker",
        ...     protocol=BrokerProtocol.REST,
        ...     api_endpoint="https://api.broker.com",
        ...     credentials={"api_key": "xxx", "api_secret": "yyy"}
        ... )
        >>> adapter = RESTBrokerAdapter(config)
        >>> await adapter.connect()
    """
    
    def __init__(self, config: BrokerConfig):
        """
        初始化REST适配器 / Initialize REST adapter
        
        Args:
            config: 券商配置 / Broker configuration
        """
        super().__init__(config)
        
        self._client: Optional[httpx.AsyncClient] = None
        self._auth_token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None
        
        # Rate limiting / 速率限制
        self._request_count = 0
        self._rate_limit_reset_at: Optional[datetime] = None
    
    # ========================================================================
    # Connection Methods / 连接方法
    # ========================================================================
    
    async def _do_connect(self) -> bool:
        """
        执行REST连接 / Perform REST connection
        
        Returns:
            bool: 是否连接成功 / Whether connection successful
        """
        try:
            # Create HTTP client / 创建HTTP客户端
            timeout = httpx.Timeout(
                connect=self._config.connection_timeout_ms / 1000,
                read=30.0,
                write=30.0,
                pool=10.0
            )
            
            self._client = httpx.AsyncClient(
                base_url=self._config.api_endpoint,
                timeout=timeout,
                headers=self._get_default_headers(),
            )
            
            # Authenticate / 认证
            await self._authenticate()
            
            # Test connection / 测试连接
            await self._test_connection()
            
            return True
            
        except httpx.ConnectError as e:
            logger.error(f"Connection failed: {e}")
            raise BrokerConnectionError(
                message=f"Failed to connect to {self._config.api_endpoint}: {e}",
                broker_id=self.broker_id
            )
        except Exception as e:
            logger.error(f"Connection error: {e}")
            raise
    
    async def _do_disconnect(self) -> None:
        """
        执行REST断开 / Perform REST disconnection
        """
        if self._client:
            await self._client.aclose()
            self._client = None
        self._auth_token = None
    
    async def _do_reauthenticate(self) -> None:
        """
        执行重新认证 / Perform re-authentication
        """
        await self._authenticate()
    
    def _get_default_headers(self) -> Dict[str, str]:
        """
        获取默认请求头 / Get default headers
        
        Returns:
            Dict[str, str]: 请求头 / Headers
        """
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": f"TradingGateway/{self.broker_name}",
        }
        
        if self._auth_token:
            headers["Authorization"] = f"Bearer {self._auth_token}"
        
        return headers
    
    async def _authenticate(self) -> None:
        """
        执行认证 / Perform authentication
        
        从配置中获取凭据并获取访问令牌
        Gets credentials from config and obtains access token
        """
        credentials = self._config.credentials
        
        if not credentials:
            logger.warning("No credentials configured, skipping authentication")
            return
        
        api_key = credentials.get("api_key")
        api_secret = credentials.get("api_secret")
        
        if not api_key or not api_secret:
            logger.warning("Incomplete credentials, skipping authentication")
            return
        
        try:
            # This is a generic implementation
            # Subclasses should override for broker-specific auth
            # 这是通用实现，子类应重写为券商特定的认证
            response = await self._client.post(
                "/auth/token",
                json={
                    "api_key": api_key,
                    "api_secret": api_secret,
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                self._auth_token = data.get("access_token")
                expires_in = data.get("expires_in", 3600)
                self._token_expires_at = datetime.now(timezone.utc) + \
                    asyncio.timedelta(seconds=expires_in)
                logger.info("Authentication successful")
            else:
                raise BrokerAuthenticationError(
                    message=f"Authentication failed: {response.status_code}",
                    broker_id=self.broker_id
                )
                
        except httpx.HTTPError as e:
            # For testing/development, allow connection without auth
            logger.warning(f"Authentication endpoint not available: {e}")
    
    async def _test_connection(self) -> None:
        """
        测试连接 / Test connection
        """
        try:
            response = await self._client.get("/health")
            if response.status_code not in {200, 204}:
                logger.warning(f"Health check returned {response.status_code}")
        except httpx.HTTPError as e:
            logger.warning(f"Health check failed: {e}")
    
    # ========================================================================
    # Request Methods / 请求方法
    # ========================================================================
    
    async def _request(
        self,
        method: str,
        path: str,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        发送HTTP请求 / Send HTTP request
        
        Args:
            method: HTTP方法 / HTTP method
            path: 请求路径 / Request path
            json: JSON请求体 / JSON body
            params: 查询参数 / Query parameters
            
        Returns:
            Dict[str, Any]: 响应数据 / Response data
        """
        if not self._client:
            raise BrokerConnectionError(
                message="Not connected",
                broker_id=self.broker_id
            )
        
        # Check rate limit / 检查速率限制
        await self._check_rate_limit()
        
        # Update headers with auth token / 更新认证头
        headers = self._get_default_headers()
        
        try:
            response = await self._client.request(
                method=method,
                url=path,
                json=json,
                params=params,
                headers=headers,
            )
            
            self._request_count += 1
            
            # Handle rate limiting / 处理速率限制
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 60))
                raise BrokerRateLimitError(
                    broker_id=self.broker_id,
                    retry_after_ms=retry_after * 1000
                )
            
            # Handle auth errors / 处理认证错误
            if response.status_code == 401:
                await self._authenticate()
                # Retry once after re-auth
                response = await self._client.request(
                    method=method,
                    url=path,
                    json=json,
                    params=params,
                    headers=self._get_default_headers(),
                )
            
            response.raise_for_status()
            return response.json() if response.content else {}
            
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error: {e.response.status_code} - {e.response.text}")
            raise
    
    async def _check_rate_limit(self) -> None:
        """
        检查速率限制 / Check rate limit
        """
        if self._rate_limit_reset_at:
            if datetime.now(timezone.utc) < self._rate_limit_reset_at:
                wait_time = (self._rate_limit_reset_at - datetime.now(timezone.utc)).total_seconds()
                raise BrokerRateLimitError(
                    broker_id=self.broker_id,
                    retry_after_ms=int(wait_time * 1000)
                )
            else:
                self._rate_limit_reset_at = None
                self._request_count = 0
    
    # ========================================================================
    # Order Methods / 订单方法
    # ========================================================================
    
    async def submit_order(self, order: GatewayOrder) -> ExecutionReport:
        """
        提交订单 / Submit order
        
        Args:
            order: 订单 / Order
            
        Returns:
            ExecutionReport: 执行报告 / Execution report
        """
        try:
            # Convert order to broker format / 转换订单为券商格式
            order_data = self._convert_order_to_broker_format(order)
            
            # Send request / 发送请求
            response = await self._request("POST", "/orders", json=order_data)
            
            # Parse response / 解析响应
            broker_order_id = response.get("order_id", response.get("id", ""))
            status = self._parse_order_status(response.get("status", "new"))
            
            # Update order / 更新订单
            order.broker_order_id = broker_order_id
            order.status = status
            order.submitted_at = datetime.now(timezone.utc)
            self.add_pending_order(order)
            
            return ExecutionReport(
                order_id=order.order_id,
                broker_order_id=broker_order_id,
                exec_type="new",
                status=status,
                remaining_quantity=order.quantity,
            )
            
        except Exception as e:
            logger.error(f"Order submission failed: {e}")
            raise OrderSubmissionError(
                message=f"Failed to submit order: {e}",
                order_id=order.order_id
            )
    
    async def cancel_order(self, order_id: str, broker_order_id: str) -> ExecutionReport:
        """
        取消订单 / Cancel order
        
        Args:
            order_id: 订单ID / Order ID
            broker_order_id: 券商订单ID / Broker order ID
            
        Returns:
            ExecutionReport: 执行报告 / Execution report
        """
        try:
            response = await self._request("DELETE", f"/orders/{broker_order_id}")
            
            status = self._parse_order_status(response.get("status", "cancelled"))
            
            self.remove_pending_order(order_id)
            
            return ExecutionReport(
                order_id=order_id,
                broker_order_id=broker_order_id,
                exec_type="cancelled",
                status=status,
            )
            
        except Exception as e:
            logger.error(f"Order cancellation failed: {e}")
            return ExecutionReport(
                order_id=order_id,
                broker_order_id=broker_order_id,
                exec_type="rejected",
                status=OrderStatus.REJECTED,
                reject_reason=str(e),
            )
    
    async def modify_order(
        self,
        order_id: str,
        broker_order_id: str,
        quantity: Optional[float] = None,
        price: Optional[float] = None
    ) -> ExecutionReport:
        """
        修改订单 / Modify order
        
        Args:
            order_id: 订单ID / Order ID
            broker_order_id: 券商订单ID / Broker order ID
            quantity: 新数量 / New quantity
            price: 新价格 / New price
            
        Returns:
            ExecutionReport: 执行报告 / Execution report
        """
        try:
            modify_data = {}
            if quantity is not None:
                modify_data["quantity"] = quantity
            if price is not None:
                modify_data["price"] = price
            
            response = await self._request(
                "PATCH",
                f"/orders/{broker_order_id}",
                json=modify_data
            )
            
            status = self._parse_order_status(response.get("status", "submitted"))
            
            return ExecutionReport(
                order_id=order_id,
                broker_order_id=broker_order_id,
                exec_type="replaced",
                status=status,
            )
            
        except Exception as e:
            logger.error(f"Order modification failed: {e}")
            return ExecutionReport(
                order_id=order_id,
                broker_order_id=broker_order_id,
                exec_type="rejected",
                status=OrderStatus.REJECTED,
                reject_reason=str(e),
            )
    
    async def get_order_status(self, broker_order_id: str) -> ExecutionReport:
        """
        获取订单状态 / Get order status
        
        Args:
            broker_order_id: 券商订单ID / Broker order ID
            
        Returns:
            ExecutionReport: 执行报告 / Execution report
        """
        try:
            response = await self._request("GET", f"/orders/{broker_order_id}")
            
            return ExecutionReport(
                order_id=response.get("client_order_id", ""),
                broker_order_id=broker_order_id,
                exec_type="status",
                status=self._parse_order_status(response.get("status", "")),
                filled_quantity=float(response.get("filled_qty", 0)),
                filled_price=float(response.get("avg_fill_price", 0)),
                cumulative_quantity=float(response.get("filled_qty", 0)),
                average_price=float(response.get("avg_fill_price", 0)),
                remaining_quantity=float(response.get("remaining_qty", 0)),
            )
            
        except Exception as e:
            logger.error(f"Get order status failed: {e}")
            return ExecutionReport(
                order_id="",
                broker_order_id=broker_order_id,
                exec_type="rejected",
                status=OrderStatus.REJECTED,
                reject_reason=str(e),
            )
    
    async def get_positions(self) -> List[Position]:
        """
        获取持仓列表 / Get position list
        
        Returns:
            List[Position]: 持仓列表 / Position list
        """
        try:
            response = await self._request("GET", "/positions")
            
            positions = []
            for pos_data in response.get("positions", []):
                position = Position(
                    account_id=pos_data.get("account_id", ""),
                    broker_id=self.broker_id,
                    symbol=pos_data.get("symbol", ""),
                    quantity=float(pos_data.get("qty", 0)),
                    average_cost=float(pos_data.get("avg_cost", 0)),
                    market_price=float(pos_data.get("market_price", 0)),
                    unrealized_pnl=float(pos_data.get("unrealized_pnl", 0)),
                    realized_pnl=float(pos_data.get("realized_pnl", 0)),
                )
                positions.append(position)
            
            return positions
            
        except Exception as e:
            logger.error(f"Get positions failed: {e}")
            return []
    
    # ========================================================================
    # Helper Methods / 辅助方法
    # ========================================================================
    
    def _convert_order_to_broker_format(self, order: GatewayOrder) -> Dict[str, Any]:
        """
        转换订单为券商格式 / Convert order to broker format
        
        Args:
            order: 订单 / Order
            
        Returns:
            Dict[str, Any]: 券商格式订单 / Broker format order
        """
        return {
            "client_order_id": order.order_id,
            "symbol": order.symbol,
            "side": order.side.value,
            "type": order.order_type.value,
            "qty": order.quantity,
            "price": order.price,
            "stop_price": order.stop_price,
            "time_in_force": order.time_in_force.value,
        }
    
    def _parse_order_status(self, status: str) -> OrderStatus:
        """
        解析订单状态 / Parse order status
        
        Args:
            status: 状态字符串 / Status string
            
        Returns:
            OrderStatus: 订单状态 / Order status
        """
        status_map = {
            "new": OrderStatus.SUBMITTED,
            "submitted": OrderStatus.SUBMITTED,
            "accepted": OrderStatus.SUBMITTED,
            "partial": OrderStatus.PARTIAL_FILLED,
            "partial_filled": OrderStatus.PARTIAL_FILLED,
            "partially_filled": OrderStatus.PARTIAL_FILLED,
            "filled": OrderStatus.FILLED,
            "done": OrderStatus.FILLED,
            "cancelled": OrderStatus.CANCELLED,
            "canceled": OrderStatus.CANCELLED,
            "rejected": OrderStatus.REJECTED,
            "expired": OrderStatus.EXPIRED,
            "failed": OrderStatus.FAILED,
        }
        
        return status_map.get(status.lower(), OrderStatus.PENDING)
