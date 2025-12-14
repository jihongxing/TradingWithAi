/**
 * Trading Store / 交易状态管理
 * Manages trading state including positions, orders, signals / 管理交易状态包括持仓、订单、信号
 * 连接后端交易网关API / Connect to backend trading gateway API
 */
import { create } from 'zustand'
import type { Order, Position, Signal, Account } from '@/types/models'
import * as tradingApi from '@/api/trading'
import type { OrderData, PositionData, OrderQueryParams, OrderCreateRequest } from '@/api/trading'

interface TradingState {
  // State / 状态
  positions: Position[]
  orders: Order[]
  signals: Signal[]
  accounts: Account[]
  selectedAccountId: string | null
  isLoading: boolean
  error: string | null

  // Actions / 操作
  fetchPositions: (accountId?: string) => Promise<void>
  fetchOrders: (params?: OrderQueryParams) => Promise<void>
  fetchSignals: (strategyId?: string) => Promise<void>
  fetchAccounts: () => Promise<void>
  setSelectedAccount: (accountId: string) => void
  createOrder: (data: OrderCreateRequest) => Promise<Order>
  cancelOrder: (orderId: string) => Promise<void>
  closePosition: (positionId: string, quantity?: number) => Promise<void>
  executeSignal: (signalId: string) => Promise<void>
  connectBroker: (accountId: string) => Promise<void>
  disconnectBroker: (accountId: string) => Promise<void>

  // Real-time updates / 实时更新
  updateOrder: (order: Order) => void
  addSignal: (signal: Signal) => void
  updatePosition: (position: Position) => void
  updateAccount: (account: Account) => void
}

/**
 * 转换后端订单数据为前端格式 / Convert backend order data to frontend format
 */
function convertOrderData(data: OrderData): Order {
  return {
    id: data.order_id,
    account_id: data.account_id,
    strategy_id: data.strategy_id || undefined,
    symbol: data.symbol,
    side: data.side as Order['side'],
    type: data.order_type as Order['type'],
    quantity: data.quantity,
    price: data.price || undefined,
    filled_quantity: data.filled_quantity,
    filled_price: data.filled_price || undefined,
    status: data.status as Order['status'],
    submitted_at: data.submitted_at || undefined,
    filled_at: data.filled_at || undefined,
    cancelled_at: data.cancelled_at || undefined,
    reject_reason: data.reject_reason || undefined,
    created_at: data.created_at,
    updated_at: data.submitted_at || data.created_at,
  }
}

/**
 * 转换后端持仓数据为前端格式 / Convert backend position data to frontend format
 */
function convertPositionData(data: PositionData): Position {
  return {
    id: data.position_id,
    account_id: data.account_id,
    symbol: data.symbol,
    quantity: data.quantity,
    avg_cost: data.avg_cost,
    market_value: data.market_value,
    unrealized_pnl: data.unrealized_pnl,
    unrealized_pnl_pct: data.avg_cost > 0 ? data.unrealized_pnl / (data.avg_cost * data.quantity) : 0,
    realized_pnl: data.realized_pnl,
    created_at: data.updated_at,
    updated_at: data.updated_at,
  }
}

export const useTradingStore = create<TradingState>((set, get) => ({
  // Initial state / 初始状态
  positions: [],
  orders: [],
  signals: [],
  accounts: [],
  selectedAccountId: null,
  isLoading: false,
  error: null,

  /**
   * Fetch positions / 获取持仓
   */
  fetchPositions: async (accountId?: string) => {
    set({ isLoading: true, error: null })
    try {
      const response = await tradingApi.getPositions(
        accountId || get().selectedAccountId || undefined
      )
      const positions = response.items.map(convertPositionData)
      set({ positions })
    } catch (err) {
      set({ error: (err as Error).message })
      // 设置空数组避免UI错误 / Set empty array to avoid UI errors
      set({ positions: [] })
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Fetch orders / 获取订单
   */
  fetchOrders: async (params?: OrderQueryParams) => {
    set({ isLoading: true, error: null })
    try {
      const response = await tradingApi.getOrders(params)
      const orders = response.items.map(convertOrderData)
      set({ orders })
    } catch (err) {
      set({ error: (err as Error).message })
      set({ orders: [] })
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Fetch signals / 获取信号
   * 注意：后端暂无信号API / Note: Backend doesn't have signals API yet
   */
  fetchSignals: async (_strategyId?: string) => {
    set({ isLoading: true, error: null })
    try {
      // 后端暂无信号API，返回空数组 / Backend doesn't have signals API, return empty array
      set({ signals: [] })
    } catch (err) {
      set({ error: (err as Error).message })
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Fetch accounts / 获取账户
   * 注意：后端暂无账户列表API / Note: Backend doesn't have accounts list API yet
   */
  fetchAccounts: async () => {
    set({ isLoading: true, error: null })
    try {
      // 后端暂无账户列表API，使用默认账户 / Backend doesn't have accounts API, use default
      const defaultAccount: Account = {
        id: 'default',
        name: '默认账户',
        broker: 'default',
        market_type: 'a_share' as Account['market_type'],
        is_connected: true,
        balance: 0,
        available: 0,
        frozen: 0,
        total_value: 0,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      }
      set({ accounts: [defaultAccount], selectedAccountId: 'default' })
    } catch (err) {
      set({ error: (err as Error).message })
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Set selected account / 设置选中账户
   */
  setSelectedAccount: (accountId: string) => {
    set({ selectedAccountId: accountId })
  },

  /**
   * Create order / 创建订单
   */
  createOrder: async (data: OrderCreateRequest) => {
    set({ isLoading: true, error: null })
    try {
      const orderData = await tradingApi.createOrder(data)
      const order = convertOrderData(orderData)
      set((state) => ({ orders: [order, ...state.orders] }))
      return order
    } catch (err) {
      set({ error: (err as Error).message })
      throw err
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Cancel order / 取消订单
   */
  cancelOrder: async (orderId: string) => {
    set({ isLoading: true, error: null })
    try {
      const orderData = await tradingApi.cancelOrder(orderId)
      const order = convertOrderData(orderData)
      set((state) => ({
        orders: state.orders.map((o) => (o.id === orderId ? order : o)),
      }))
    } catch (err) {
      set({ error: (err as Error).message })
      throw err
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Close position / 平仓
   */
  closePosition: async (symbol: string, quantity?: number) => {
    set({ isLoading: true, error: null })
    try {
      const accountId = get().selectedAccountId || 'default'
      await tradingApi.closePosition(symbol, accountId, quantity)
      // Refresh positions / 刷新持仓
      await get().fetchPositions()
    } catch (err) {
      set({ error: (err as Error).message })
      throw err
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Execute signal / 执行信号
   * 注意：后端暂无信号执行API / Note: Backend doesn't have signal execution API yet
   */
  executeSignal: async (signalId: string) => {
    set({ isLoading: true, error: null })
    try {
      // 后端暂无信号执行API / Backend doesn't have signal execution API
      console.warn('executeSignal: Backend API not implemented')
      set((state) => ({
        signals: state.signals.map((s) =>
          s.id === signalId ? { ...s, executed: true, executed_at: new Date().toISOString() } : s
        ),
      }))
    } catch (err) {
      set({ error: (err as Error).message })
      throw err
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Connect broker / 连接券商
   */
  connectBroker: async (accountId: string) => {
    set({ isLoading: true, error: null })
    try {
      // 使用测试连接API / Use test connection API
      await tradingApi.testBrokerConnection(accountId)
      set((state) => ({
        accounts: state.accounts.map((a) =>
          a.id === accountId ? { ...a, is_connected: true } : a
        ),
      }))
    } catch (err) {
      set({ error: (err as Error).message })
      throw err
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Disconnect broker / 断开券商连接
   */
  disconnectBroker: async (accountId: string) => {
    set({ isLoading: true, error: null })
    try {
      // 后端暂无断开连接API / Backend doesn't have disconnect API
      set((state) => ({
        accounts: state.accounts.map((a) =>
          a.id === accountId ? { ...a, is_connected: false } : a
        ),
      }))
    } catch (err) {
      set({ error: (err as Error).message })
      throw err
    } finally {
      set({ isLoading: false })
    }
  },

  // Real-time update methods / 实时更新方法

  /**
   * Update order (from WebSocket) / 更新订单（来自WebSocket）
   */
  updateOrder: (order: Order) => {
    set((state) => {
      const exists = state.orders.some((o) => o.id === order.id)
      if (exists) {
        return { orders: state.orders.map((o) => (o.id === order.id ? order : o)) }
      }
      return { orders: [order, ...state.orders] }
    })
  },

  /**
   * Add signal (from WebSocket) / 添加信号（来自WebSocket）
   */
  addSignal: (signal: Signal) => {
    set((state) => ({ signals: [signal, ...state.signals] }))
  },

  /**
   * Update position (from WebSocket) / 更新持仓（来自WebSocket）
   */
  updatePosition: (position: Position) => {
    set((state) => {
      const exists = state.positions.some((p) => p.id === position.id)
      if (exists) {
        return {
          positions: state.positions.map((p) => (p.id === position.id ? position : p)),
        }
      }
      return { positions: [...state.positions, position] }
    })
  },

  /**
   * Update account (from WebSocket) / 更新账户（来自WebSocket）
   */
  updateAccount: (account: Account) => {
    set((state) => ({
      accounts: state.accounts.map((a) => (a.id === account.id ? account : a)),
    }))
  },
}))

export default useTradingStore
