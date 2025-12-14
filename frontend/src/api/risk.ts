/**
 * Risk Management API / 风控管理API
 * 连接后端风控服务 / Connect to backend risk service
 */
import apiClient from './client'
import type { ApiResponse } from './client'
import type { RiskRule, RiskEvent } from '@/types/models'
import { RiskLevel, RiskRuleType, RiskAction } from '@/types/enums'

// ============================================================================
// 类型定义 / Type Definitions
// ============================================================================

/**
 * 风控规则类型 / Risk Rule Type (后端定义)
 */
export type BackendRiskRuleType = 
  | 'position_limit'
  | 'order_limit'
  | 'loss_limit'
  | 'concentration'
  | 'custom'

/**
 * 风控规则状态 / Risk Rule Status
 */
export type RiskRuleStatus = 'active' | 'inactive' | 'testing'

/**
 * 创建风控规则请求 / Create Risk Rule Request
 */
export interface RiskRuleCreateRequest {
  name: string
  rule_type: BackendRiskRuleType | RiskRuleType
  priority: number
  parameters: Record<string, unknown>
  account_id?: string
  expression?: string
  description?: string
}

/**
 * 更新风控规则请求 / Update Risk Rule Request
 */
export interface RiskRuleUpdateRequest {
  name?: string
  priority?: number
  parameters?: Record<string, unknown>
  status?: RiskRuleStatus
  expression?: string
  description?: string
}

/**
 * 风控规则数据 / Risk Rule Data
 */
export interface RiskRuleData {
  rule_id: string
  name: string
  rule_type: string
  priority: number
  parameters: Record<string, unknown>
  account_id: string
  expression: string
  description: string
  status: RiskRuleStatus
  created_at: string
  updated_at: string
}

/**
 * 风控检查请求 / Risk Check Request
 */
export interface RiskCheckRequest {
  account_id: string
  symbol: string
  side: string
  quantity: number
  price: number
}

/**
 * 风控检查结果 / Risk Check Result
 */
export interface RiskCheckResult {
  check_id: string
  account_id: string
  passed: boolean
  rule_details: Array<{
    rule_id: string
    rule_name: string
    passed: boolean
    message: string
  }>
  rejected_rules: string[]
  latency_ms: number
  timestamp: string
  symbol: string
  side: string
  quantity: number
  price: number
}

/**
 * 账户风控状态 / Account Risk Status
 */
export interface AccountRiskStatus {
  account_id: string
  circuit_breaker_active: boolean
  total_exposure: number
  daily_loss: number
  position_count: number
  pending_orders: number
  risk_level: string
  last_check_time: string
}

// ============================================================================
// 风控规则API / Risk Rule API
// ============================================================================

/**
 * 获取风控规则列表 / Get risk rules
 */
export async function getRiskRules(params?: {
  account_id?: string
  rule_type?: string
  enabled_only?: boolean
}): Promise<{ items: RiskRuleData[]; total: number }> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: { items: RiskRuleData[]; total: number }
  }>('/risk/rules', { params })
  return response.data.data
}

/**
 * 获取单个风控规则 / Get single risk rule
 */
export async function getRiskRule(ruleId: string): Promise<RiskRuleData> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: RiskRuleData
  }>(`/risk/rules/${ruleId}`)
  return response.data.data
}

/**
 * 创建风控规则 / Create risk rule
 */
export async function createRiskRule(data: RiskRuleCreateRequest): Promise<RiskRuleData> {
  const response = await apiClient.post<{
    success: boolean
    code: number
    message: string
    data: RiskRuleData
  }>('/risk/rules', data)
  return response.data.data
}

/**
 * 更新风控规则 / Update risk rule
 */
export async function updateRiskRule(
  ruleId: string,
  data: RiskRuleUpdateRequest
): Promise<RiskRuleData> {
  const response = await apiClient.put<{
    success: boolean
    code: number
    message: string
    data: RiskRuleData
  }>(`/risk/rules/${ruleId}`, data)
  return response.data.data
}

/**
 * 删除风控规则 / Delete risk rule
 */
export async function deleteRiskRule(ruleId: string): Promise<void> {
  await apiClient.delete(`/risk/rules/${ruleId}`)
}

/**
 * 热重载规则 / Hot reload rules
 */
export async function reloadRiskRules(): Promise<{ reloaded_count: number }> {
  const response = await apiClient.post<{
    success: boolean
    code: number
    message: string
    data: { reloaded_count: number }
  }>('/risk/rules/reload')
  return response.data.data
}

// ============================================================================
// 风控检查API / Risk Check API
// ============================================================================

/**
 * 执行风控检查 / Execute risk check
 */
export async function checkRisk(data: RiskCheckRequest): Promise<RiskCheckResult> {
  const response = await apiClient.post<{
    success: boolean
    code: number
    message: string
    data: RiskCheckResult
  }>('/risk/check', data)
  return response.data.data
}

/**
 * 获取账户风控状态 / Get account risk status
 */
export async function getAccountRiskStatus(accountId: string): Promise<AccountRiskStatus> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: AccountRiskStatus
  }>(`/risk/status/${accountId}`)
  return response.data.data
}

// ============================================================================
// 交易网关风控API / Trading Gateway Risk API
// ============================================================================

/**
 * 获取交易网关风控状态 / Get trading gateway risk status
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

/**
 * 更新交易网关风控限制 / Update trading gateway risk limits
 */
export async function updateTradingRiskLimits(data: {
  name: string
  limit_type: string
  max_value: number
  account_id?: string
  symbol?: string
}): Promise<Record<string, unknown>> {
  const response = await apiClient.post<{
    success: boolean
    code: number
    message: string
    data: Record<string, unknown>
  }>('/trading/risk/limits', data)
  return response.data.data
}

/**
 * 重置熔断器 / Reset circuit breaker
 */
export async function resetCircuitBreaker(): Promise<void> {
  await apiClient.post('/trading/risk/circuit-breaker/reset')
}

// ============================================================================
// 兼容旧API / Legacy API Compatibility
// ============================================================================

/**
 * 获取风控指标 / Get risk metrics
 * @deprecated 使用 getAccountRiskStatus 代替
 */
export async function getRiskMetrics(): Promise<{
  total_position_value: number
  max_position_pct: number
  current_drawdown: number
  daily_trades: number
  daily_pnl: number
  var_95: number
  concentration_top5: number
}> {
  // 返回模拟数据，后端暂无此接口 / Return mock data, backend doesn't have this endpoint yet
  return {
    total_position_value: 0,
    max_position_pct: 0,
    current_drawdown: 0,
    daily_trades: 0,
    daily_pnl: 0,
    var_95: 0,
    concentration_top5: 0,
  }
}

/**
 * 获取熔断状态 / Get circuit breaker status
 * @deprecated 使用 getTradingRiskStatus 代替
 */
export async function getCircuitBreakerStatus(): Promise<{
  is_active: boolean
  triggered_at?: string
  reason?: string
  auto_resume_at?: string
}> {
  try {
    const status = await getTradingRiskStatus()
    return {
      is_active: Boolean(status.circuit_breaker_active),
      triggered_at: status.triggered_at as string | undefined,
      reason: status.reason as string | undefined,
    }
  } catch {
    return { is_active: false }
  }
}

/**
 * 触发熔断 / Trigger circuit breaker
 * @deprecated 后端暂无此接口
 */
export async function triggerCircuitBreaker(reason: string): Promise<{
  is_active: boolean
  triggered_at?: string
  reason?: string
}> {
  console.warn('triggerCircuitBreaker is not implemented in backend')
  return { is_active: true, reason }
}

/**
 * 获取风控事件 / Get risk events
 * @deprecated 后端暂无此接口
 */
export async function getRiskEvents(
  page = 1,
  pageSize = 20,
  level?: RiskLevel
): Promise<{
  items: RiskEvent[]
  total: number
  page: number
  page_size: number
  has_next: boolean
  has_prev: boolean
}> {
  // 返回空数据，后端暂无此接口 / Return empty data, backend doesn't have this endpoint yet
  return {
    items: [],
    total: 0,
    page,
    page_size: pageSize,
    has_next: false,
    has_prev: false,
  }
}

/**
 * 确认风控事件 / Acknowledge risk event
 * @deprecated 后端暂无此接口
 */
export async function acknowledgeRiskEvent(id: string): Promise<RiskEvent> {
  console.warn('acknowledgeRiskEvent is not implemented in backend')
  throw new Error('Not implemented')
}

/**
 * 获取拦截订单 / Get blocked orders
 * @deprecated 后端暂无此接口
 */
export async function getBlockedOrders(page = 1, pageSize = 20): Promise<{
  items: Array<{
    id: string
    order_id: string
    rule_id: string
    rule_name: string
    reason: string
    created_at: string
    reviewed: boolean
  }>
  total: number
  page: number
  page_size: number
  has_next: boolean
  has_prev: boolean
}> {
  return {
    items: [],
    total: 0,
    page,
    page_size: pageSize,
    has_next: false,
    has_prev: false,
  }
}

/**
 * 审批拦截订单 / Approve blocked order
 * @deprecated 后端暂无此接口
 */
export async function approveBlockedOrder(id: string): Promise<void> {
  console.warn('approveBlockedOrder is not implemented in backend')
}

/**
 * 更新规则优先级 / Update rule priority
 * @deprecated 使用 updateRiskRule 代替
 */
export async function updateRulePriority(ruleIds: string[]): Promise<RiskRule[]> {
  console.warn('updateRulePriority: use updateRiskRule instead')
  return []
}
