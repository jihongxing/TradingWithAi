/**
 * Backtests API / 回测API
 * 连接后端回测服务 / Connect to backend backtest service
 */
import apiClient from './client'
import type { ApiResponse, PaginatedResponse } from './client'

// ============================================================================
// 类型定义 / Type Definitions
// ============================================================================

/**
 * 市场类型 / Market Type
 */
export type MarketType = 'a_share' | 'us_stock' | 'hk_stock' | 'crypto' | 'futures'

/**
 * 回测状态 / Backtest Status
 */
export type BacktestStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'

/**
 * 创建回测请求 / Create Backtest Request
 */
export interface BacktestCreateRequest {
  strategy_id: string
  symbols: string[]
  start_date: string
  end_date: string
  initial_capital?: number
  market_type?: MarketType
  commission_rate?: number
  commission_min_fee?: number
  slippage_rate?: number
  stamp_duty_rate?: number
  benchmark?: string
  timeout_seconds?: number
  model_id?: string
  model_version?: number
  parameters?: Record<string, unknown>
}

/**
 * 回测指标 / Backtest Metrics
 */
export interface BacktestMetrics {
  total_return: number
  annual_return: number
  sharpe_ratio: number
  sortino_ratio: number
  calmar_ratio: number
  max_drawdown: number
  volatility: number
  win_rate: number
  profit_factor: number
  total_trades: number
  gross_return: number
  net_return: number
  total_commission: number
  total_slippage: number
  total_stamp_duty: number
}

/**
 * 版本绑定 / Version Binding
 */
export interface VersionBinding {
  strategy_version: string
  data_version: string
  model_version: string | null
  model_id: string | null
}

/**
 * 回测结果 / Backtest Result
 */
export interface BacktestResult {
  backtest_id: string
  strategy_id: string
  symbols: string[]
  start_date: string
  end_date: string
  initial_capital: number
  market_type: MarketType
  status: BacktestStatus
  created_at: string
  completed_at: string | null
  execution_time_ms: number | null
  error_message: string | null
  version_binding: VersionBinding
  metrics?: BacktestMetrics
}

/**
 * 回测进度 / Backtest Progress
 */
export interface BacktestProgress {
  backtest_id: string
  status: BacktestStatus
  progress_pct: number
  current_date: string | null
  elapsed_time_ms: number
  estimated_remaining_ms: number | null
  processed_bars: number
  total_bars: number
  message: string | null
}

/**
 * 成本模板 / Cost Template
 */
export interface CostTemplate {
  market_type: MarketType
  name: string
  commission: {
    rate: number
    min_fee: number
    fixed_fee: number
    per_share: number
  }
  slippage: {
    rate: number
    fixed: number
  }
  stamp_duty_rate: number
  description: string
}

// ============================================================================
// API 函数 / API Functions
// ============================================================================

/**
 * 创建回测 / Create backtest
 */
export async function createBacktest(data: BacktestCreateRequest): Promise<BacktestResult> {
  const response = await apiClient.post<{
    success: boolean
    code: number
    message: string
    data: { backtest_id: string; status: string; created_at: string }
  }>('/backtests', data)
  
  // 返回基本信息 / Return basic info
  return {
    backtest_id: response.data.data.backtest_id,
    strategy_id: data.strategy_id,
    symbols: data.symbols,
    start_date: data.start_date,
    end_date: data.end_date,
    initial_capital: data.initial_capital || 1000000,
    market_type: data.market_type || 'a_share',
    status: response.data.data.status as BacktestStatus,
    created_at: response.data.data.created_at,
    completed_at: null,
    execution_time_ms: null,
    error_message: null,
    version_binding: {
      strategy_version: '',
      data_version: '',
      model_version: null,
      model_id: null,
    },
  }
}

/**
 * 获取回测详情 / Get backtest details
 */
export async function getBacktest(backtestId: string): Promise<BacktestResult> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: BacktestResult
  }>(`/backtests/${backtestId}`)
  return response.data.data
}

/**
 * 获取回测进度 / Get backtest progress
 */
export async function getBacktestProgress(backtestId: string): Promise<BacktestProgress> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: BacktestProgress
  }>(`/backtests/${backtestId}/progress`)
  return response.data.data
}

/**
 * 获取回测列表 / Get backtest list
 */
export async function listBacktests(params?: {
  strategy_id?: string
  status?: BacktestStatus
  start_date?: string
  end_date?: string
  page?: number
  page_size?: number
}): Promise<PaginatedResponse<BacktestResult>> {
  const response = await apiClient.get<{
    items: BacktestResult[]
    total: number
    page: number
    page_size: number
    has_next: boolean
    has_prev: boolean
  }>('/backtests', { params })
  return response.data
}

/**
 * 删除回测 / Delete backtest
 */
export async function deleteBacktest(backtestId: string, hardDelete = false): Promise<void> {
  await apiClient.delete(`/backtests/${backtestId}`, {
    params: { hard_delete: hardDelete },
  })
}

/**
 * 复现回测 / Reproduce backtest
 */
export async function reproduceBacktest(backtestId: string): Promise<BacktestResult> {
  const response = await apiClient.post<{
    success: boolean
    code: number
    message: string
    data: { original_backtest_id: string; new_backtest_id: string; status: string }
  }>(`/backtests/${backtestId}/reproduce`)
  
  // 获取新回测详情 / Get new backtest details
  return getBacktest(response.data.data.new_backtest_id)
}

/**
 * 比较回测 / Compare backtests
 */
export async function compareBacktests(backtestIds: string[]): Promise<Record<string, unknown>> {
  const response = await apiClient.post<{
    success: boolean
    code: number
    message: string
    data: Record<string, unknown>
  }>('/backtests/compare', { backtest_ids: backtestIds })
  return response.data.data
}

/**
 * 获取成本模板列表 / Get cost templates
 */
export async function getCostTemplates(): Promise<CostTemplate[]> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: { templates: CostTemplate[] }
  }>('/backtests/cost-templates')
  return response.data.data.templates
}

/**
 * 获取指定市场的成本模板 / Get cost template for market
 */
export async function getCostTemplate(marketType: MarketType): Promise<CostTemplate> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: CostTemplate
  }>(`/backtests/cost-templates/${marketType}`)
  return response.data.data
}

/**
 * 获取系统状态 / Get system status
 */
export async function getBacktestSystemStatus(): Promise<{
  queue_depth: number
  active_tasks: number
  max_concurrent: number
  max_queue_depth: number
  resource_utilization: number
}> {
  const response = await apiClient.get<{
    success: boolean
    code: number
    message: string
    data: {
      queue_depth: number
      active_tasks: number
      max_concurrent: number
      max_queue_depth: number
      resource_utilization: number
    }
  }>('/backtests/status')
  return response.data.data
}
