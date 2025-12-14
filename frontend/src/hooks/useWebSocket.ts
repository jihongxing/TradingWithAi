/**
 * WebSocket Hook / WebSocket钩子
 * Manages WebSocket connection with auto-reconnect / 管理WebSocket连接并支持自动重连
 */
import { useEffect, useRef, useCallback, useState } from 'react'
import { WsChannel } from '@/types/enums'
import { tokenManager } from '@/api/client'

// WebSocket message interface / WebSocket消息接口
export interface WsMessage<T = unknown> {
  channel: WsChannel
  event: string
  data: T
  timestamp: string
}

// WebSocket options / WebSocket选项
interface UseWebSocketOptions {
  url?: string
  channels?: WsChannel[]
  onMessage?: (message: WsMessage) => void
  onConnect?: () => void
  onDisconnect?: () => void
  onError?: (error: Event) => void
  maxRetries?: number
  retryDelay?: number
  autoConnect?: boolean
}

// WebSocket state / WebSocket状态
interface WebSocketState {
  isConnected: boolean
  isConnecting: boolean
  retryCount: number
  lastError: string | null
}

// Check if in development mode / 检查是否为开发模式
const isDev = import.meta.env.DEV

/**
 * useWebSocket Hook / useWebSocket钩子
 * @param options - WebSocket options / WebSocket选项
 */
export function useWebSocket(options: UseWebSocketOptions = {}) {
  const {
    url = import.meta.env.VITE_WS_URL || 'ws://localhost:8000/ws',
    channels = [],
    onMessage,
    onConnect,
    onDisconnect,
    onError,
    maxRetries = isDev ? 3 : 10,
    retryDelay = isDev ? 5000 : 1000,
    // Use the passed autoConnect value, default to false / 使用传入的autoConnect值，默认为false
    autoConnect = false,
  } = options

  const wsRef = useRef<WebSocket | null>(null)
  const retryCountRef = useRef(0)
  const retryTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const subscribedChannelsRef = useRef<Set<WsChannel>>(new Set(channels))
  const isManualDisconnectRef = useRef(false)

  const [state, setState] = useState<WebSocketState>({
    isConnected: false,
    isConnecting: false,
    retryCount: 0,
    lastError: null,
  })

  // Store callbacks in refs to avoid effect re-runs / 将回调存储在ref中以避免effect重新运行
  const onMessageRef = useRef(onMessage)
  const onConnectRef = useRef(onConnect)
  const onDisconnectRef = useRef(onDisconnect)
  const onErrorRef = useRef(onError)

  // Update refs when callbacks change / 当回调变化时更新ref
  useEffect(() => {
    onMessageRef.current = onMessage
    onConnectRef.current = onConnect
    onDisconnectRef.current = onDisconnect
    onErrorRef.current = onError
  }, [onMessage, onConnect, onDisconnect, onError])

  /**
   * Calculate retry delay with exponential backoff / 计算指数退避重试延迟
   */
  const getRetryDelay = useCallback(
    (attempt: number): number => {
      return Math.min(retryDelay * Math.pow(2, attempt), 30000)
    },
    [retryDelay]
  )

  /**
   * Connect to WebSocket / 连接WebSocket
   */
  const connect = useCallback(() => {
    // Don't connect if already connected or connecting / 如果已连接或正在连接则不连接
    if (wsRef.current?.readyState === WebSocket.OPEN || 
        wsRef.current?.readyState === WebSocket.CONNECTING) {
      return
    }

    // Check if token exists before connecting / 连接前检查token是否存在
    const token = tokenManager.getAccessToken()
    if (!token) {
      if (isDev) {
        console.debug('[WebSocket] No auth token, skipping connection')
      }
      return
    }

    isManualDisconnectRef.current = false
    setState((prev) => ({ ...prev, isConnecting: true, lastError: null }))

    const wsUrl = `${url}?token=${token}`

    try {
      const ws = new WebSocket(wsUrl)

      ws.onopen = () => {
        retryCountRef.current = 0
        setState({
          isConnected: true,
          isConnecting: false,
          retryCount: 0,
          lastError: null,
        })

        // Subscribe to channels / 订阅频道
        subscribedChannelsRef.current.forEach((channel) => {
          ws.send(JSON.stringify({ action: 'subscribe', channel }))
        })

        onConnectRef.current?.()
      }

      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data) as WsMessage
          onMessageRef.current?.(message)
        } catch (err) {
          console.error('[WebSocket] Failed to parse message:', err)
        }
      }

      ws.onerror = (event) => {
        // Only log first error in dev mode / 开发模式下只记录第一次错误
        if (retryCountRef.current === 0) {
          console.warn('[WebSocket] Connection failed. Backend server may not be running at:', url)
        }
        setState((prev) => ({
          ...prev,
          lastError: 'WebSocket connection error',
        }))
        onErrorRef.current?.(event)
      }

      ws.onclose = () => {
        wsRef.current = null
        setState((prev) => ({
          ...prev,
          isConnected: false,
          isConnecting: false,
        }))
        onDisconnectRef.current?.()

        // Don't auto-reconnect if manually disconnected / 如果是手动断开则不自动重连
        if (isManualDisconnectRef.current) {
          return
        }

        // Auto reconnect with exponential backoff / 指数退避自动重连
        if (retryCountRef.current < maxRetries) {
          const delay = getRetryDelay(retryCountRef.current)
          retryCountRef.current += 1
          setState((prev) => ({ ...prev, retryCount: retryCountRef.current }))

          retryTimeoutRef.current = setTimeout(() => {
            connect()
          }, delay)
        }
      }

      wsRef.current = ws
    } catch (err) {
      setState((prev) => ({
        ...prev,
        isConnecting: false,
        lastError: (err as Error).message,
      }))
    }
  }, [url, maxRetries, getRetryDelay])

  /**
   * Disconnect from WebSocket / 断开WebSocket连接
   */
  const disconnect = useCallback(() => {
    isManualDisconnectRef.current = true

    if (retryTimeoutRef.current) {
      clearTimeout(retryTimeoutRef.current)
      retryTimeoutRef.current = null
    }

    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }

    retryCountRef.current = 0
    setState({
      isConnected: false,
      isConnecting: false,
      retryCount: 0,
      lastError: null,
    })
  }, [])

  /**
   * Subscribe to channel / 订阅频道
   */
  const subscribe = useCallback((channel: WsChannel) => {
    subscribedChannelsRef.current.add(channel)
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ action: 'subscribe', channel }))
    }
  }, [])

  /**
   * Unsubscribe from channel / 取消订阅频道
   */
  const unsubscribe = useCallback((channel: WsChannel) => {
    subscribedChannelsRef.current.delete(channel)
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ action: 'unsubscribe', channel }))
    }
  }, [])

  /**
   * Send message / 发送消息
   */
  const send = useCallback((data: unknown) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(data))
    }
  }, [])

  // Handle autoConnect changes / 处理autoConnect变化
  useEffect(() => {
    if (autoConnect) {
      connect()
    } else {
      disconnect()
    }

    return () => {
      disconnect()
    }
    // Only depend on autoConnect, not on connect/disconnect functions
    // 只依赖autoConnect，不依赖connect/disconnect函数
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoConnect])

  return {
    ...state,
    connect,
    disconnect,
    subscribe,
    unsubscribe,
    send,
  }
}

export default useWebSocket
