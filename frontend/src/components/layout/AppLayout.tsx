/**
 * App Layout Component / 应用布局组件
 * Main layout with header, sidebar, and content area / 包含顶部导航、侧边栏和内容区的主布局
 */
import { useState, useEffect } from 'react'
import { Outlet } from 'react-router-dom'
import { Layout } from 'antd'
import Header from './Header'
import Sidebar from './Sidebar'
import ScreenLock from '../common/ScreenLock'
import { useAuthStore } from '@/stores/authStore'
import { useWebSocket } from '@/hooks/useWebSocket'
import type { WsMessage } from '@/hooks/useWebSocket'
import { useTradingStore } from '@/stores/tradingStore'
import { useRiskStore } from '@/stores/riskStore'
import { useNotificationStore } from '@/stores/notificationStore'
import { WsChannel } from '@/types/enums'
import type { Order, Signal, RiskEvent } from '@/types/models'

const { Content } = Layout

/**
 * AppLayout Component / 应用布局组件
 */
export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(false)

  const { isAuthenticated, isLocked, checkSessionTimeout, updateLastActivity } =
    useAuthStore()
  const { updateOrder, addSignal } = useTradingStore()
  const { addEvent, updateCircuitBreakerStatus } = useRiskStore()
  const { addNotification } = useNotificationStore()

  // Handle WebSocket messages / 处理WebSocket消息
  const handleWsMessage = (message: WsMessage) => {
    switch (message.channel) {
      case WsChannel.ORDERS:
        updateOrder(message.data as Order)
        break
      case WsChannel.SIGNALS:
        addSignal(message.data as Signal)
        addNotification({
          title: '新交易信号',
          message: `${(message.data as Signal).symbol} ${(message.data as Signal).side}`,
          type: 'info',
        })
        break
      case WsChannel.RISK:
        if (message.event === 'risk_event') {
          addEvent(message.data as RiskEvent)
          addNotification({
            title: '风控告警',
            message: (message.data as RiskEvent).message,
            type: 'warning',
          })
        } else if (message.event === 'circuit_breaker') {
          updateCircuitBreakerStatus(
            message.data as { is_active: boolean; reason?: string }
          )
        }
        break
      case WsChannel.ALERTS:
        addNotification({
          title: (message.data as { title: string }).title,
          message: (message.data as { message: string }).message,
          type: (message.data as { type: 'info' | 'warning' | 'error' }).type || 'info',
        })
        break
    }
  }

  // Initialize WebSocket / 初始化WebSocket
  useWebSocket({
    channels: [
      WsChannel.ORDERS,
      WsChannel.SIGNALS,
      WsChannel.RISK,
      WsChannel.ALERTS,
    ],
    onMessage: handleWsMessage,
    autoConnect: isAuthenticated,
  })

  // Check session timeout / 检查会话超时
  useEffect(() => {
    const interval = setInterval(() => {
      checkSessionTimeout()
    }, 60000) // Check every minute / 每分钟检查一次

    return () => clearInterval(interval)
  }, [checkSessionTimeout])

  // Track user activity / 跟踪用户活动
  useEffect(() => {
    const handleActivity = () => {
      updateLastActivity()
    }

    window.addEventListener('mousemove', handleActivity)
    window.addEventListener('keydown', handleActivity)
    window.addEventListener('click', handleActivity)

    return () => {
      window.removeEventListener('mousemove', handleActivity)
      window.removeEventListener('keydown', handleActivity)
      window.removeEventListener('click', handleActivity)
    }
  }, [updateLastActivity])

  // Note: Auth check is handled by AuthGuard in router.tsx
  // 注意：认证检查由 router.tsx 中的 AuthGuard 处理

  return (
    <>
      <Layout style={{ minHeight: '100vh' }}>
        <Sidebar collapsed={collapsed} />
        <Layout>
          <Header collapsed={collapsed} onCollapse={setCollapsed} />
          <Content
            style={{
              margin: '16px',
              padding: '16px',
              background: '#1f1f1f',
              borderRadius: '8px',
              overflow: 'auto',
            }}
          >
            <Outlet />
          </Content>
        </Layout>
      </Layout>
      {isLocked && <ScreenLock />}
    </>
  )
}
