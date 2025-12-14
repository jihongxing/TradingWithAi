/**
 * Authentication Store / 认证状态管理
 * Manages user authentication state / 管理用户认证状态
 */
import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { User } from '@/types/models'
import { UserRole } from '@/types/enums'
import * as authApi from '@/api/auth'
import { tokenManager } from '@/api/client'

// Permission definitions / 权限定义
export const PERMISSIONS = {
  // Data permissions / 数据权限
  DATA_VIEW: 'data:view',
  DATA_MANAGE: 'data:manage',

  // Model permissions / 模型权限
  MODEL_VIEW: 'model:view',
  MODEL_TRAIN: 'model:train',
  MODEL_DEPLOY: 'model:deploy',

  // Strategy permissions / 策略权限
  STRATEGY_VIEW: 'strategy:view',
  STRATEGY_CREATE: 'strategy:create',
  STRATEGY_EDIT: 'strategy:edit',
  STRATEGY_DELETE: 'strategy:delete',

  // Trading permissions / 交易权限
  TRADING_VIEW: 'trading:view',
  TRADING_EXECUTE: 'trading:execute',
  TRADING_MANUAL: 'trading:manual',

  // Risk permissions / 风控权限
  RISK_VIEW: 'risk:view',
  RISK_MANAGE: 'risk:manage',

  // System permissions / 系统权限
  SYSTEM_ADMIN: 'system:admin',
  USER_MANAGE: 'user:manage',
  AUDIT_VIEW: 'audit:view',
} as const

// Role-based permissions / 基于角色的权限
const ROLE_PERMISSIONS: Record<UserRole, string[]> = {
  [UserRole.ADMIN]: Object.values(PERMISSIONS),
  [UserRole.TRADER]: [
    PERMISSIONS.DATA_VIEW,
    PERMISSIONS.MODEL_VIEW,
    PERMISSIONS.STRATEGY_VIEW,
    PERMISSIONS.STRATEGY_CREATE,
    PERMISSIONS.STRATEGY_EDIT,
    PERMISSIONS.TRADING_VIEW,
    PERMISSIONS.TRADING_EXECUTE,
    PERMISSIONS.TRADING_MANUAL,
    PERMISSIONS.RISK_VIEW,
  ],
  [UserRole.ANALYST]: [
    PERMISSIONS.DATA_VIEW,
    PERMISSIONS.DATA_MANAGE,
    PERMISSIONS.MODEL_VIEW,
    PERMISSIONS.MODEL_TRAIN,
    PERMISSIONS.STRATEGY_VIEW,
    PERMISSIONS.STRATEGY_CREATE,
    PERMISSIONS.STRATEGY_EDIT,
    PERMISSIONS.RISK_VIEW,
  ],
  [UserRole.RESEARCHER]: [
    PERMISSIONS.DATA_VIEW,
    PERMISSIONS.DATA_MANAGE,
    PERMISSIONS.MODEL_VIEW,
    PERMISSIONS.MODEL_TRAIN,
    PERMISSIONS.MODEL_DEPLOY,
    PERMISSIONS.STRATEGY_VIEW,
    PERMISSIONS.STRATEGY_CREATE,
    PERMISSIONS.STRATEGY_EDIT,
    PERMISSIONS.RISK_VIEW,
  ],
  [UserRole.VIEWER]: [
    PERMISSIONS.DATA_VIEW,
    PERMISSIONS.MODEL_VIEW,
    PERMISSIONS.STRATEGY_VIEW,
    PERMISSIONS.TRADING_VIEW,
    PERMISSIONS.RISK_VIEW,
  ],
}

interface AuthState {
  // State / 状态
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  isLocked: boolean
  lastActivity: number

  // Actions / 操作
  login: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
  refreshToken: () => Promise<void>
  fetchCurrentUser: () => Promise<void>
  hasPermission: (permission: string) => boolean
  hasAnyPermission: (permissions: string[]) => boolean
  hasAllPermissions: (permissions: string[]) => boolean
  lock: () => void
  unlock: (password: string) => Promise<boolean>
  updateLastActivity: () => void
  checkSessionTimeout: () => boolean
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      // Initial state / 初始状态
      user: null,
      isAuthenticated: false,
      isLoading: false,
      isLocked: false,
      lastActivity: Date.now(),

      /**
       * Login / 登录
       * Calls real backend API for authentication
       * 调用真实后端API进行认证
       */
      login: async (username: string, password: string) => {
        set({ isLoading: true })
        try {
          // Call real backend API / 调用真实后端API
          const { user } = await authApi.login({ username, password })
          set({
            user,
            isAuthenticated: true,
            isLocked: false,
            lastActivity: Date.now(),
          })
        } finally {
          set({ isLoading: false })
        }
      },

      /**
       * Logout / 登出
       */
      logout: async () => {
        try {
          await authApi.logout()
        } finally {
          set({
            user: null,
            isAuthenticated: false,
            isLocked: false,
          })
        }
      },

      /**
       * Refresh token / 刷新令牌
       */
      refreshToken: async () => {
        if (tokenManager.isTokenExpiringSoon()) {
          await authApi.refreshToken()
        }
      },

      /**
       * Fetch current user / 获取当前用户
       */
      fetchCurrentUser: async () => {
        set({ isLoading: true })
        try {
          const user = await authApi.getCurrentUser()
          set({ user, isAuthenticated: true })
        } catch {
          set({ user: null, isAuthenticated: false })
        } finally {
          set({ isLoading: false })
        }
      },

      /**
       * Check if user has permission / 检查用户是否有权限
       */
      hasPermission: (permission: string): boolean => {
        const { user } = get()
        if (!user) return false

        // Check user-specific permissions / 检查用户特定权限
        if (user.permissions?.includes(permission)) return true

        // Check role-based permissions / 检查基于角色的权限
        const rolePermissions = ROLE_PERMISSIONS[user.role] || []
        return rolePermissions.includes(permission)
      },

      /**
       * Check if user has any of the permissions / 检查用户是否有任一权限
       */
      hasAnyPermission: (permissions: string[]): boolean => {
        const { hasPermission } = get()
        return permissions.some((p) => hasPermission(p))
      },

      /**
       * Check if user has all permissions / 检查用户是否有所有权限
       */
      hasAllPermissions: (permissions: string[]): boolean => {
        const { hasPermission } = get()
        return permissions.every((p) => hasPermission(p))
      },

      /**
       * Lock screen / 锁定屏幕
       */
      lock: () => {
        set({ isLocked: true })
      },

      /**
       * Unlock screen / 解锁屏幕
       */
      unlock: async (password: string): Promise<boolean> => {
        const valid = await authApi.verifyPassword(password)
        if (valid) {
          set({ isLocked: false, lastActivity: Date.now() })
        }
        return valid
      },

      /**
       * Update last activity / 更新最后活动时间
       */
      updateLastActivity: () => {
        set({ lastActivity: Date.now() })
      },

      /**
       * Check session timeout / 检查会话超时
       */
      checkSessionTimeout: (): boolean => {
        const { lastActivity, isAuthenticated, isLocked } = get()
        if (!isAuthenticated || isLocked) return false

        const timeout =
          parseInt(import.meta.env.VITE_SESSION_TIMEOUT || '15', 10) * 60 * 1000
        const isTimedOut = Date.now() - lastActivity > timeout

        if (isTimedOut) {
          set({ isLocked: true })
        }

        return isTimedOut
      },
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        user: state.user,
        isAuthenticated: state.isAuthenticated,
        lastActivity: state.lastActivity,
      }),
    }
  )
)

export default useAuthStore
