/**
 * System Management Store / 系统管理状态
 * Manages users, audit logs, and monitoring state
 * 管理用户、审计日志和监控状态
 */
import { create } from 'zustand'
import * as systemApi from '@/api/system'
import type {
  SystemUser,
  AuditLog,
  HealthStatus,
  SystemMetrics,
  CreateUserRequest,
  UpdateUserRequest,
} from '@/api/system'

// ============================================================================
// Types / 类型定义
// ============================================================================

interface UserState {
  users: SystemUser[]
  total: number
  page: number
  pageSize: number
  loading: boolean
  error: string | null
}

interface AuditState {
  logs: AuditLog[]
  total: number
  page: number
  pageSize: number
  loading: boolean
  error: string | null
}

interface MonitorState {
  health: HealthStatus | null
  metrics: SystemMetrics | null
  loading: boolean
  error: string | null
}

interface SystemState {
  // User management state / 用户管理状态
  userState: UserState
  // Audit log state / 审计日志状态
  auditState: AuditState
  // Monitoring state / 监控状态
  monitorState: MonitorState

  // User actions / 用户操作
  fetchUsers: (params?: {
    page?: number
    pageSize?: number
    role?: string
    status?: string
  }) => Promise<void>
  createUser: (data: CreateUserRequest) => Promise<SystemUser>
  updateUser: (userId: string, data: UpdateUserRequest) => Promise<SystemUser>
  deleteUser: (userId: string) => Promise<void>
  disableUser: (userId: string) => Promise<void>
  enableUser: (userId: string) => Promise<void>
  assignRole: (userId: string, role: string) => Promise<SystemUser>

  // Audit actions / 审计操作
  fetchAuditLogs: (params?: {
    page?: number
    pageSize?: number
    userId?: string
    action?: string
    resource?: string
    startTime?: string
    endTime?: string
  }) => Promise<void>
  exportAuditLogs: (params: {
    format: 'csv' | 'json'
    userId?: string
    action?: string
    resource?: string
    startTime?: string
    endTime?: string
  }) => Promise<void>

  // Monitor actions / 监控操作
  fetchHealthStatus: () => Promise<void>
  fetchSystemMetrics: () => Promise<void>

  // Reset actions / 重置操作
  resetUserState: () => void
  resetAuditState: () => void
  resetMonitorState: () => void
}

// ============================================================================
// Initial State / 初始状态
// ============================================================================

const initialUserState: UserState = {
  users: [],
  total: 0,
  page: 1,
  pageSize: 20,
  loading: false,
  error: null,
}

const initialAuditState: AuditState = {
  logs: [],
  total: 0,
  page: 1,
  pageSize: 20,
  loading: false,
  error: null,
}

const initialMonitorState: MonitorState = {
  health: null,
  metrics: null,
  loading: false,
  error: null,
}

// ============================================================================
// Store / 状态存储
// ============================================================================

export const useSystemStore = create<SystemState>((set, get) => ({
  userState: initialUserState,
  auditState: initialAuditState,
  monitorState: initialMonitorState,

  // ========== User Actions / 用户操作 ==========

  /**
   * Fetch users list / 获取用户列表
   */
  fetchUsers: async (params) => {
    set((state) => ({
      userState: { ...state.userState, loading: true, error: null },
    }))

    try {
      const result = await systemApi.listUsers({
        page: params?.page || get().userState.page,
        page_size: params?.pageSize || get().userState.pageSize,
        role: params?.role,
        status: params?.status,
      })

      set((state) => ({
        userState: {
          ...state.userState,
          users: result.items,
          total: result.total,
          page: result.page,
          pageSize: result.page_size,
          loading: false,
        },
      }))
    } catch (error) {
      const message = error instanceof Error ? error.message : '获取用户列表失败'
      set((state) => ({
        userState: { ...state.userState, loading: false, error: message },
      }))
      throw error
    }
  },

  /**
   * Create user / 创建用户
   */
  createUser: async (data) => {
    const user = await systemApi.createUser(data)
    // Refresh user list / 刷新用户列表
    await get().fetchUsers()
    return user
  },

  /**
   * Update user / 更新用户
   */
  updateUser: async (userId, data) => {
    const user = await systemApi.updateUser(userId, data)
    // Refresh user list / 刷新用户列表
    await get().fetchUsers()
    return user
  },

  /**
   * Delete user / 删除用户
   */
  deleteUser: async (userId) => {
    await systemApi.deleteUser(userId)
    // Refresh user list / 刷新用户列表
    await get().fetchUsers()
  },

  /**
   * Disable user / 禁用用户
   */
  disableUser: async (userId) => {
    await systemApi.disableUser(userId)
    // Refresh user list / 刷新用户列表
    await get().fetchUsers()
  },

  /**
   * Enable user / 启用用户
   */
  enableUser: async (userId) => {
    await systemApi.enableUser(userId)
    // Refresh user list / 刷新用户列表
    await get().fetchUsers()
  },

  /**
   * Assign role to user / 为用户分配角色
   */
  assignRole: async (userId, role) => {
    const user = await systemApi.assignRole(userId, role)
    // Refresh user list / 刷新用户列表
    await get().fetchUsers()
    return user
  },

  // ========== Audit Actions / 审计操作 ==========

  /**
   * Fetch audit logs / 获取审计日志
   */
  fetchAuditLogs: async (params) => {
    set((state) => ({
      auditState: { ...state.auditState, loading: true, error: null },
    }))

    try {
      const result = await systemApi.queryAuditLogs({
        page: params?.page || get().auditState.page,
        page_size: params?.pageSize || get().auditState.pageSize,
        user_id: params?.userId,
        action: params?.action,
        resource: params?.resource,
        start_time: params?.startTime,
        end_time: params?.endTime,
      })

      set((state) => ({
        auditState: {
          ...state.auditState,
          logs: result.items,
          total: result.total,
          page: result.page,
          pageSize: result.page_size,
          loading: false,
        },
      }))
    } catch (error) {
      const message = error instanceof Error ? error.message : '获取审计日志失败'
      set((state) => ({
        auditState: { ...state.auditState, loading: false, error: message },
      }))
      throw error
    }
  },

  /**
   * Export audit logs / 导出审计日志
   */
  exportAuditLogs: async (params) => {
    const blob = await systemApi.exportAuditLogs({
      format: params.format,
      user_id: params.userId,
      action: params.action,
      resource: params.resource,
      start_time: params.startTime,
      end_time: params.endTime,
    })

    // Download file / 下载文件
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `audit_logs_${new Date().toISOString().slice(0, 10)}.${params.format}`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
  },

  // ========== Monitor Actions / 监控操作 ==========

  /**
   * Fetch health status / 获取健康状态
   */
  fetchHealthStatus: async () => {
    set((state) => ({
      monitorState: { ...state.monitorState, loading: true, error: null },
    }))

    try {
      const health = await systemApi.getHealthStatus()
      set((state) => ({
        monitorState: { ...state.monitorState, health, loading: false },
      }))
    } catch (error) {
      const message = error instanceof Error ? error.message : '获取健康状态失败'
      set((state) => ({
        monitorState: { ...state.monitorState, loading: false, error: message },
      }))
      throw error
    }
  },

  /**
   * Fetch system metrics / 获取系统指标
   */
  fetchSystemMetrics: async () => {
    try {
      const metrics = await systemApi.getSystemMetrics()
      set((state) => ({
        monitorState: { ...state.monitorState, metrics },
      }))
    } catch (error) {
      console.error('Failed to fetch system metrics:', error)
    }
  },

  // ========== Reset Actions / 重置操作 ==========

  resetUserState: () => set({ userState: initialUserState }),
  resetAuditState: () => set({ auditState: initialAuditState }),
  resetMonitorState: () => set({ monitorState: initialMonitorState }),
}))

export default useSystemStore
