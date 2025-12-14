/**
 * Trading API / 交易API
 * 连接后端交易网关服务 / Connect to backend trading gateway service
 */
import apiClient from './client'
import type { ApiResponse } from './client'
import type { Order, Position, Signal, Account } from '@/types/models'
import { OrderType, OrderSide, OrderStatus } from '@/types/enums'

// ============================================================================
// 类型定义 / Type Definitions
// ============================================================================

/**
 * 订单创建请求 / Order Create Request
 */
export interface OrderCreateRequest {
  account_id: string
  broker_id?: string
  symbol: string
  side: OrderSide | string
  order_type: OrderType | string
  quantity: number
  price?: number
  stop_price?: number
  time_in_force?: string
  strategy_id?: string
  signal_id?: string
}

/**
 * 订单查询参数 / Order Query Params
 */
export interface OrderQueryParams {
  account_id?: string
  broker_id?: string
  symbol?: string
  status?: OrderStatus | string
  limit?: number
}

/**
 * 订单响应数据 / Order Response Data
 */
export interface OrderData {
  order_id: string
  account_id: string
  symbol: string
  side: string
  order_type: string
  quantity: number
  price: number | null
  status: string
  filled_quantity: number
  filled_price: number
  broker_order_id: string
  signal_id: string
  strategy_id: string
  slippage: number
  commission: number
  reject_reason: string | null
  retry_count: number
  created_at: string
  submitted_at: string | null
  filled_at: string | null
  cancelled_at: string | null
}

/**
 * 持仓数据 / Position Data
 */
export interface PositionData {
  position_id: string
  account_id: string
  broker_id: string
  symbol: string
  quantity: number
  avg_cost: number
  market_value: number
  unrealized_pnl: number
  realized_pnl: number
  updated_at: string
}

// ============================================================================
// 订单API / Order API
// ============================================================================

/**
 * 获取订单列表 / Get order list
 * 使用交易网关API / Use trading gateway API
 */
export async function getOrders(params: OrderQueryParams = {}): Promise<{ items: OrderData[]; total: number }> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: { items: OrderData[]; total: number }
  }>('/trading/orders', { params })
  return response.data.data
}

/**
 * 获取订单详情 / Get order details
 */
export async function getOrder(orderId: string): Promise<OrderData> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: OrderData
  }>(`/trading/orders/${orderId}`)
  return response.data.data
}

/**
 * 创建订单 / Create order
 * 提交订单到交易网关 / Submit order to trading gateway
 */
export async function createOrder(data: OrderCreateRequest): Promise<OrderData> {
  const response = await apiClient.post<{
    success: boolean
    code: number
    message: string
    data: OrderData
  }>('/trading/orders', {
    account_id: data.account_id,
    broker_id: data.broker_id || 'default',
    symbol: data.symbol,
    side: data.side,
    order_type: data.order_type,
    quantity: data.quantity,
    price: data.price,
    stop_price: data.stop_price,
    time_in_force: data.time_in_force || 'day',
    strategy_id: data.strategy_id,
  })
  return response.data.data
}

/**
 * 取消订单 / Cancel order
 */
export async function cancelOrder(orderId: string): Promise<OrderData> {
  const response = await apiClient.delete<{
    success: boolean
    code: number
    message: string
    data: OrderData
  }>(`/trading/orders/${orderId}`)
  return response.data.data
}

/**
 * 修改订单 / Modify order
 */
export async function modifyOrder(
  orderId: string,
  data: { quantity?: number; price?: number }
): Promise<OrderData> {
  const response = await apiClient.patch<{
    success: boolean
    code: number
    message: string
    data: OrderData
  }>(`/trading/orders/${orderId}`, data)
  return response.data.data
}

/**
 * 批量提交订单 / Submit batch orders
 */
export async function submitBatchOrders(orders: OrderCreateRequest[]): Promise<{ orders: OrderData[] }> {
  const response = await apiClient.post<{
    success: boolean
    code: number
    message: string
    data: { orders: OrderData[] }
  }>('/trading/orders/batch', { orders })
  return response.data.data
}

// ============================================================================
// 持仓API / Position API
// ============================================================================

/**
 * 获取持仓列表 / Get position list
 */
export async function getPositions(
  accountId?: string,
  brokerId?: string
): Promise<{ items: PositionData[]; total: number }> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: { items: PositionData[]; total: number }
  }>('/trading/positions', {
    params: { account_id: accountId, broker_id: brokerId },
  })
  return response.data.data
}

/**
 * 获取单个持仓 / Get single position
 */
export async function getPosition(
  symbol: string,
  accountId: string,
  brokerId?: string
): Promise<PositionData> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: PositionData
  }>(`/trading/positions/${symbol}`, {
    params: { account_id: accountId, broker_id: brokerId },
  })
  return response.data.data
}

/**
 * 对账持仓 / Reconcile positions
 */
export async function reconcilePositions(
  accountId: string,
  brokerId: string
): Promise<Record<string, unknown>> {
  const response = await apiClient.post<{
    success: boolean
    code: number
    message: string
    data: Record<string, unknown>
  }>('/trading/positions/reconcile', null, {
    params: { account_id: accountId, broker_id: brokerId },
  })
  return response.data.data
}

/**
 * 导出持仓快照 / Export position snapshot
 */
export async function exportPositionSnapshot(accountId?: string): Promise<Record<string, unknown>> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: Record<string, unknown>
  }>('/trading/positions/snapshot', {
    params: { account_id: accountId },
  })
  return response.data.data
}

/**
 * 平仓 / Close position
 * 通过创建反向订单实现 / Implemented by creating reverse order
 */
export async function closePosition(
  symbol: string,
  accountId: string,
  quantity?: number
): Promise<OrderData> {
  // 获取当前持仓 / Get current position
  const position = await getPosition(symbol, accountId)
  
  // 创建反向订单 / Create reverse order
  return createOrder({
    account_id: accountId,
    symbol,
    side: position.quantity > 0 ? 'sell' : 'buy',
    order_type: 'market',
    quantity: quantity || Math.abs(position.quantity),
  })
}

// ============================================================================
// 券商API / Broker API
// ============================================================================

/**
 * 添加券商 / Add broker
 */
export async function addBroker(data: {
  name: string
  protocol: string
  api_endpoint: string
  credentials?: Record<string, string>
  is_paper_trading?: boolean
}): Promise<{ broker_id: string }> {
  const response = await apiClient.post<{
    success: boolean
    code: number
    message: string
    data: { broker_id: string }
  }>('/trading/brokers', data)
  return response.data.data
}

/**
 * 移除券商 / Remove broker
 */
export async function removeBroker(brokerId: string): Promise<void> {
  await apiClient.delete(`/trading/brokers/${brokerId}`)
}

/**
 * 获取券商状态 / Get broker status
 */
export async function getBrokerStatus(brokerId: string): Promise<Record<string, unknown>> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: Record<string, unknown>
  }>(`/trading/brokers/${brokerId}/status`)
  return response.data.data
}

/**
 * 测试券商连接 / Test broker connection
 */
export async function testBrokerConnection(brokerId: string): Promise<Record<string, unknown>> {
  const response = await apiClient.post<{
    success: boolean
    code: number
    message: string
    data: Record<string, unknown>
  }>(`/trading/brokers/${brokerId}/test`)
  return response.data.data
}

// ============================================================================
// 交易网关健康API / Trading Gateway Health API
// ============================================================================

/**
 * 获取交易网关健康状态 / Get trading gateway health
 */
export async function getTradingHealth(): Promise<Record<string, unknown>> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: Record<string, unknown>
  }>('/trading/health')
  return response.data.data
}

/**
 * 获取交易风控状态 / Get trading risk status
 */
export async function getTradingRiskStatus(accountId?: string): Promise<Record<string, unknown>> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: Record<string, unknown>
  }>('/trading/risk/status', {
    params: { account_id: accountId },
  })
  return response.data.data
}

// ============================================================================
// 审计API / Audit API
// ============================================================================

/**
 * 查询审计日志 / Query audit logs
 */
export async function queryAuditLogs(params?: {
  entity_type?: string
  entity_id?: string
  action?: string
  limit?: number
  offset?: number
}): Promise<{ items: Record<string, unknown>[]; total: number }> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: { items: Record<string, unknown>[]; total: number }
  }>('/trading/audit', { params })
  return response.data.data
}
