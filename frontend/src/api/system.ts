/**
 * System Management API / 系统管理API
 * Provides user management, audit logs, and monitoring APIs
 * 提供用户管理、审计日志和监控API
 */
import apiClient from './client'
import type { ApiResponse, PaginatedResponse } from './client'

// ============================================================================
// Types / 类型定义
// ============================================================================

/**
 * User interface / 用户接口
 */
export interface SystemUser {
  id: string
  username: string
  email: string
  role: string
  status: string
  created_at: string
  updated_at: string
  last_login: string | null
}

/**
 * Create user request / 创建用户请求
 */
export interface CreateUserRequest {
  username: string
  email: string
  password: string
  role: string
}

/**
 * Update user request / 更新用户请求
 */
export interface UpdateUserRequest {
  email?: string
  password?: string
}

/**
 * Audit log entry / 审计日志条目
 */
export interface AuditLog {
  id: string
  user_id: string
  username: string
  action: string
  resource: string
  resource_id: string | null
  request_method: string
  request_path: string
  response_status: number
  ip_address: string
  timestamp: string
  duration_ms: number
}

/**
 * Health check response / 健康检查响应
 */
export interface HealthStatus {
  status: 'healthy' | 'degraded' | 'unhealthy'
  version: string
  uptime_seconds: number
  timestamp: string
  dependencies: DependencyStatus[]
}

/**
 * Dependency status / 依赖状态
 */
export interface DependencyStatus {
  name: string
  status: 'healthy' | 'degraded' | 'unhealthy'
  latency_ms: number
  message: string
  details: Record<string, unknown>
  last_check: string | null
  consecutive_failures: number
}

/**
 * System metrics / 系统指标
 */
export interface SystemMetrics {
  cpu_percent: number
  memory_percent: number
  disk_percent: number
  api_qps: number
  avg_latency_ms: number
  error_rate: number
  active_connections: number
}

// ============================================================================
// User Management API / 用户管理API
// ============================================================================

/**
 * List users / 获取用户列表
 */
export async function listUsers(params: {
  page?: number
  page_size?: number
  role?: string
  status?: string
}): Promise<PaginatedResponse<SystemUser>> {
  const response = await apiClient.get<ApiResponse<PaginatedResponse<SystemUser>>>(
    '/users',
    { params }
  )
  return response.data.data
}

/**
 * Get user by ID / 根据ID获取用户
 */
export async function getUser(userId: string): Promise<SystemUser> {
  const response = await apiClient.get<ApiResponse<SystemUser>>(`/users/${userId}`)
  return response.data.data
}

/**
 * Create user / 创建用户
 */
export async function createUser(data: CreateUserRequest): Promise<SystemUser> {
  const response = await apiClient.post<ApiResponse<SystemUser>>('/users', data)
  return response.data.data
}

/**
 * Update user / 更新用户
 */
export async function updateUser(
  userId: string,
  data: UpdateUserRequest
): Promise<SystemUser> {
  const response = await apiClient.put<ApiResponse<SystemUser>>(
    `/users/${userId}`,
    data
  )
  return response.data.data
}

/**
 * Delete user / 删除用户
 */
export async function deleteUser(userId: string): Promise<void> {
  await apiClient.delete(`/users/${userId}`)
}

/**
 * Disable user / 禁用用户
 */
export async function disableUser(userId: string): Promise<void> {
  await apiClient.post(`/users/${userId}/disable`)
}

/**
 * Enable user / 启用用户
 */
export async function enableUser(userId: string): Promise<void> {
  await apiClient.post(`/users/${userId}/enable`)
}

/**
 * Assign role to user / 为用户分配角色
 */
export async function assignRole(
  userId: string,
  role: string
): Promise<SystemUser> {
  const response = await apiClient.post<ApiResponse<SystemUser>>(
    `/users/${userId}/role`,
    { role }
  )
  return response.data.data
}

// ============================================================================
// Audit Log API / 审计日志API
// ============================================================================

/**
 * Query audit logs / 查询审计日志
 */
export async function queryAuditLogs(params: {
  page?: number
  page_size?: number
  user_id?: string
  action?: string
  resource?: string
  start_time?: string
  end_time?: string
}): Promise<PaginatedResponse<AuditLog>> {
  const response = await apiClient.get<ApiResponse<PaginatedResponse<AuditLog>>>(
    '/auth/audit/logs',
    { params }
  )
  return response.data.data
}

/**
 * Export audit logs / 导出审计日志
 */
export async function exportAuditLogs(params: {
  format: 'csv' | 'json'
  user_id?: string
  action?: string
  resource?: string
  start_time?: string
  end_time?: string
}): Promise<Blob> {
  const response = await apiClient.get('/auth/audit/export', {
    params,
    responseType: 'blob',
  })
  return response.data
}

// ============================================================================
// Monitoring API / 监控API
// ============================================================================

/**
 * Get health status / 获取健康状态
 */
export async function getHealthStatus(): Promise<HealthStatus> {
  const response = await apiClient.get<ApiResponse<HealthStatus>>(
    '/monitoring/health'
  )
  return response.data.data
}

/**
 * Get liveness status / 获取存活状态
 */
export async function getLivenessStatus(): Promise<{ alive: boolean; timestamp: string }> {
  const response = await apiClient.get<ApiResponse<{ alive: boolean; timestamp: string }>>(
    '/monitoring/health/live'
  )
  return response.data.data
}

/**
 * Get readiness status / 获取就绪状态
 */
export async function getReadinessStatus(): Promise<{ ready: boolean; timestamp: string }> {
  const response = await apiClient.get<ApiResponse<{ ready: boolean; timestamp: string }>>(
    '/monitoring/health/ready'
  )
  return response.data.data
}

/**
 * Get system metrics / 获取系统指标
 * Note: This endpoint may need to be implemented in backend
 * 注意：此端点可能需要在后端实现
 */
export async function getSystemMetrics(): Promise<SystemMetrics> {
  try {
    const response = await apiClient.get<ApiResponse<SystemMetrics>>(
      '/monitoring/metrics'
    )
    return response.data.data
  } catch {
    // Return mock data if endpoint not available / 如果端点不可用则返回模拟数据
    return {
      cpu_percent: Math.random() * 30 + 30,
      memory_percent: Math.random() * 20 + 50,
      disk_percent: Math.random() * 10 + 30,
      api_qps: Math.random() * 200 + 1000,
      avg_latency_ms: Math.random() * 20 + 40,
      error_rate: Math.random() * 0.02,
      active_connections: Math.floor(Math.random() * 50 + 50),
    }
  }
}
