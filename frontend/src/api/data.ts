/**
 * Data API / 数据API
 */
import apiClient from './client'
import type { ApiResponse, PaginatedResponse } from './client'
import type { DataSource, DataTask, Feature, OHLCVBar } from '@/types/models'

export interface DataSourceCreateRequest {
  name: string
  type: string
  config: Record<string, unknown>
}

export interface DataTaskCreateRequest {
  name: string
  source_id: string
  cron_expression: string
  symbols?: string[]
}

export interface OHLCVRequest {
  symbol: string
  start_date: string
  end_date: string
  interval?: string
}

/**
 * Get data sources / 获取数据源列表
 */
export async function getDataSources(): Promise<DataSource[]> {
  const response = await apiClient.get<ApiResponse<DataSource[]>>('/data/sources')
  return response.data.data
}

/**
 * Create data source / 创建数据源
 */
export async function createDataSource(
  data: DataSourceCreateRequest
): Promise<DataSource> {
  const response = await apiClient.post<ApiResponse<DataSource>>(
    '/data/sources',
    data
  )
  return response.data.data
}

/**
 * Test data source connection / 测试数据源连接
 */
export async function testDataSourceConnection(
  id: string
): Promise<{ success: boolean; message: string }> {
  const response = await apiClient.post<
    ApiResponse<{ success: boolean; message: string }>
  >(`/data/sources/${id}/test`)
  return response.data.data
}

/**
 * Get data tasks / 获取数据任务列表
 */
export async function getDataTasks(
  page = 1,
  pageSize = 20
): Promise<PaginatedResponse<DataTask>> {
  const response = await apiClient.get<ApiResponse<PaginatedResponse<DataTask>>>(
    '/data/tasks',
    { params: { page, page_size: pageSize } }
  )
  return response.data.data
}

/**
 * Create data task / 创建数据任务
 */
export async function createDataTask(
  data: DataTaskCreateRequest
): Promise<DataTask> {
  const response = await apiClient.post<ApiResponse<DataTask>>('/data/tasks', data)
  return response.data.data
}

/**
 * Get OHLCV data / 获取K线数据
 */
export async function getOHLCV(params: OHLCVRequest): Promise<OHLCVBar[]> {
  const response = await apiClient.get<ApiResponse<OHLCVBar[]>>(
    `/data/symbols/${params.symbol}/ohlcv`,
    {
      params: {
        start_date: params.start_date,
        end_date: params.end_date,
        interval: params.interval || '1d',
      },
    }
  )
  return response.data.data
}

/**
 * Symbol info interface / 标的信息接口
 */
export interface SymbolInfo {
  symbol: string
  name: string
  market: string
  asset_type?: string
}

/**
 * Get symbols / 获取标的列表
 * 后端返回分页响应 / Backend returns paginated response
 */
export async function getSymbols(
  market?: string,
  page = 1,
  pageSize = 100
): Promise<SymbolInfo[]> {
  const response = await apiClient.get<
    ApiResponse<PaginatedResponse<SymbolInfo>>
  >('/data/symbols', { params: { market, page, page_size: pageSize } })
  return response.data.data.items
}

/**
 * Get data versions / 获取数据版本列表
 */
export async function getDataVersions(): Promise<
  Array<{ version: string; created_at: string; description: string }>
> {
  const response = await apiClient.get<
    ApiResponse<Array<{ version: string; created_at: string; description: string }>>
  >('/data/versions')
  return response.data.data
}

/**
 * Get features / 获取特征列表
 */
export async function getFeatures(): Promise<Feature[]> {
  const response = await apiClient.get<ApiResponse<Feature[]>>('/data/features')
  return response.data.data
}


/**
 * Data fetch request / 数据获取请求
 */
export interface DataFetchRequest {
  symbol: string
  start_date: string
  end_date: string
  interval?: string
}

/**
 * Sync request / 同步请求
 */
export interface DataSyncRequest {
  symbols: string[]
  start_date?: string
  end_date?: string
}

/**
 * Sync result / 同步结果
 */
export interface DataSyncResult {
  source_id: string
  adapter_type: string
  symbols_requested: string[]
  symbols_success: string[]
  symbols_failed: Array<{ symbol: string; error: string }>
  total_records: number
  start_date: string
  end_date: string
}

/**
 * Get data source details / 获取数据源详情
 */
export async function getDataSource(id: string): Promise<DataSource> {
  const response = await apiClient.get<ApiResponse<DataSource>>(`/data/sources/${id}`)
  return response.data.data
}

/**
 * Fetch data from source / 通过数据源获取数据
 */
export async function fetchDataFromSource(
  sourceId: string,
  request: DataFetchRequest
): Promise<OHLCVBar[]> {
  const response = await apiClient.post<ApiResponse<OHLCVBar[]>>(
    `/data/sources/${sourceId}/fetch`,
    request
  )
  return response.data.data
}

/**
 * Sync data source / 同步数据源
 */
export async function syncDataSource(
  sourceId: string,
  request: DataSyncRequest
): Promise<DataSyncResult> {
  const response = await apiClient.post<ApiResponse<DataSyncResult>>(
    `/data/sources/${sourceId}/sync`,
    request
  )
  return response.data.data
}

/**
 * Get available adapters / 获取可用适配器列表
 */
export async function getAdapters(): Promise<Record<string, string>> {
  const response = await apiClient.get<ApiResponse<{ adapters: Record<string, string> }>>(
    '/data/adapters'
  )
  return response.data.data.adapters
}
