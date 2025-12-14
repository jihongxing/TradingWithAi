/**
 * Strategies API / 策略API
 */
import apiClient from './client'
import type { ApiResponse, PaginatedResponse } from './client'
import type { Strategy, Backtest, BacktestResult } from '@/types/models'
import { StrategyStatus, BacktestStatus } from '@/types/enums'

export interface StrategyCreateRequest {
  name: string
  description?: string
  code?: string
  parameters?: Record<string, unknown>
  risk_config?: Record<string, unknown>
  symbols?: string[]
  model_id?: string
}

export interface StrategyUpdateRequest extends Partial<StrategyCreateRequest> {
  status?: StrategyStatus
}

export interface BacktestCreateRequest {
  strategy_id: string
  name: string
  start_date: string
  end_date: string
  initial_capital: number
  commission_rate?: number
  slippage?: number
  strategy_version: string
  data_version: string
  model_version?: string
}

/**
 * Get strategies / 获取策略列表
 */
export async function getStrategies(
  page = 1,
  pageSize = 20,
  status?: StrategyStatus
): Promise<PaginatedResponse<Strategy>> {
  const response = await apiClient.get<ApiResponse<PaginatedResponse<Strategy>>>(
    '/strategies',
    { params: { page, page_size: pageSize, status } }
  )
  return response.data.data
}

/**
 * Get strategy by ID / 根据ID获取策略
 */
export async function getStrategy(id: string): Promise<Strategy> {
  const response = await apiClient.get<ApiResponse<Strategy>>(`/strategies/${id}`)
  return response.data.data
}

/**
 * Create strategy / 创建策略
 */
export async function createStrategy(
  data: StrategyCreateRequest
): Promise<Strategy> {
  const response = await apiClient.post<ApiResponse<Strategy>>('/strategies', data)
  return response.data.data
}

/**
 * Update strategy / 更新策略
 */
export async function updateStrategy(
  id: string,
  data: StrategyUpdateRequest
): Promise<Strategy> {
  const response = await apiClient.put<ApiResponse<Strategy>>(
    `/strategies/${id}`,
    data
  )
  return response.data.data
}

/**
 * Delete strategy / 删除策略
 */
export async function deleteStrategy(id: string): Promise<void> {
  await apiClient.delete(`/strategies/${id}`)
}

/**
 * Get strategy versions / 获取策略版本列表
 */
export async function getStrategyVersions(
  id: string
): Promise<Array<{ version: string; created_at: string; message: string }>> {
  const response = await apiClient.get<
    ApiResponse<Array<{ version: string; created_at: string; message: string }>>
  >(`/strategies/${id}/versions`)
  return response.data.data
}

/**
 * Create backtest / 创建回测
 */
export async function createBacktest(
  data: BacktestCreateRequest
): Promise<Backtest> {
  const response = await apiClient.post<ApiResponse<Backtest>>(
    `/strategies/${data.strategy_id}/backtest`,
    data
  )
  return response.data.data
}

/**
 * Get backtest / 获取回测
 */
export async function getBacktest(
  strategyId: string,
  backtestId: string
): Promise<Backtest> {
  const response = await apiClient.get<ApiResponse<Backtest>>(
    `/strategies/${strategyId}/backtest/${backtestId}`
  )
  return response.data.data
}

/**
 * Get backtest list / 获取回测列表
 */
export async function getBacktests(
  strategyId: string,
  status?: BacktestStatus
): Promise<Backtest[]> {
  const response = await apiClient.get<ApiResponse<Backtest[]>>(
    `/strategies/${strategyId}/backtests`,
    { params: { status } }
  )
  return response.data.data
}

/**
 * Get backtest result / 获取回测结果
 */
export async function getBacktestResult(
  strategyId: string,
  backtestId: string
): Promise<BacktestResult> {
  const response = await apiClient.get<ApiResponse<BacktestResult>>(
    `/strategies/${strategyId}/backtest/${backtestId}/result`
  )
  return response.data.data
}

/**
 * Get backtest trades / 获取回测交易记录
 */
export async function getBacktestTrades(
  strategyId: string,
  backtestId: string
): Promise<
  Array<{
    timestamp: string
    symbol: string
    side: string
    quantity: number
    price: number
    pnl: number
  }>
> {
  const response = await apiClient.get<
    ApiResponse<
      Array<{
        timestamp: string
        symbol: string
        side: string
        quantity: number
        price: number
        pnl: number
      }>
    >
  >(`/strategies/${strategyId}/backtest/${backtestId}/trades`)
  return response.data.data
}
