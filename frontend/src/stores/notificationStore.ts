/**
 * Notification Store / 通知状态管理
 * Manages notification state / 管理通知状态
 */
import { create } from 'zustand'
import type { Notification } from '@/types/models'

interface NotificationState {
  // State / 状态
  notifications: Notification[]
  unreadCount: number

  // Actions / 操作
  addNotification: (notification: Omit<Notification, 'id' | 'read' | 'created_at'>) => void
  markAsRead: (id: string) => void
  markAllAsRead: () => void
  removeNotification: (id: string) => void
  clearAll: () => void
}

export const useNotificationStore = create<NotificationState>((set) => ({
  // Initial state / 初始状态
  notifications: [],
  unreadCount: 0,

  /**
   * Add notification / 添加通知
   */
  addNotification: (notification) => {
    const newNotification: Notification = {
      ...notification,
      id: crypto.randomUUID(),
      read: false,
      created_at: new Date().toISOString(),
    }
    set((state) => ({
      notifications: [newNotification, ...state.notifications].slice(0, 100), // Keep max 100 / 最多保留100条
      unreadCount: state.unreadCount + 1,
    }))
  },

  /**
   * Mark notification as read / 标记通知为已读
   */
  markAsRead: (id: string) => {
    set((state) => {
      const notification = state.notifications.find((n) => n.id === id)
      if (!notification || notification.read) return state

      return {
        notifications: state.notifications.map((n) =>
          n.id === id ? { ...n, read: true } : n
        ),
        unreadCount: Math.max(0, state.unreadCount - 1),
      }
    })
  },

  /**
   * Mark all notifications as read / 标记所有通知为已读
   */
  markAllAsRead: () => {
    set((state) => ({
      notifications: state.notifications.map((n) => ({ ...n, read: true })),
      unreadCount: 0,
    }))
  },

  /**
   * Remove notification / 移除通知
   */
  removeNotification: (id: string) => {
    set((state) => {
      const notification = state.notifications.find((n) => n.id === id)
      return {
        notifications: state.notifications.filter((n) => n.id !== id),
        unreadCount: notification && !notification.read
          ? Math.max(0, state.unreadCount - 1)
          : state.unreadCount,
      }
    })
  },

  /**
   * Clear all notifications / 清空所有通知
   */
  clearAll: () => {
    set({ notifications: [], unreadCount: 0 })
  },
}))

export default useNotificationStore
