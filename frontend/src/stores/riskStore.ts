/**
 * Risk Store / 风控状态管理
 * Manages risk control state / 管理风控状态
 * 连接后端风控服务API / Connect to backend risk service API
 */
import { create } from 'zustand'
import type { RiskRule, RiskEvent } from '@/types/models'
import * as riskApi from '@/api/risk'
import type { RiskRuleData, RiskRuleCreateRequest, RiskRuleUpdateRequest } from '@/api/risk'
import { RiskLevel } from '@/types/enums'

/**
 * 风控指标接口 / Risk Metrics Interface
 */
interface RiskMetrics {
  total_position_value: number
  max_position_pct: number
  current_drawdown: number
  daily_trades: number
  daily_pnl: number
  var_95: number
  concentration_top5: number
}

/**
 * 熔断状态接口 / Circuit Breaker Status Interface
 */
interface CircuitBreakerStatus {
  is_active: boolean
  triggered_at?: string
  reason?: string
  auto_resume_at?: string
}

interface RiskState {
  // State / 状态
  rules: RiskRule[]
  events: RiskEvent[]
  metrics: RiskMetrics | null
  circuitBreaker: CircuitBreakerStatus | null
  isLoading: boolean
  error: string | null

  // Actions / 操作
  fetchRules: () => Promise<void>
  fetchEvents: (page?: number, level?: RiskLevel) => Promise<void>
  fetchMetrics: () => Promise<void>
  fetchCircuitBreakerStatus: () => Promise<void>
  createRule: (data: RiskRuleCreateRequest) => Promise<RiskRule>
  updateRule: (id: string, data: RiskRuleUpdateRequest) => Promise<void>
  deleteRule: (id: string) => Promise<void>
  updateRulePriority: (ruleIds: string[]) => Promise<void>
  acknowledgeEvent: (id: string) => Promise<void>
  triggerCircuitBreaker: (reason: string) => Promise<void>
  resetCircuitBreaker: () => Promise<void>

  // Real-time updates / 实时更新
  addEvent: (event: RiskEvent) => void
  updateCircuitBreakerStatus: (status: CircuitBreakerStatus) => void
  updateMetrics: (metrics: RiskMetrics) => void
}

/**
 * 转换后端规则数据为前端格式 / Convert backend rule data to frontend format
 */
function convertRuleData(data: RiskRuleData): RiskRule {
  return {
    id: data.rule_id,
    name: data.name,
    type: data.rule_type as RiskRule['type'],
    action: 'alert' as RiskRule['action'], // 后端暂无action字段 / Backend doesn't have action field yet
    priority: data.priority,
    conditions: data.parameters,
    enabled: data.status === 'active',
    threshold_warning: data.parameters.threshold_warning as number | undefined,
    threshold_critical: data.parameters.threshold_critical as number | undefined,
    created_at: data.created_at,
    updated_at: data.updated_at,
  }
}

export const useRiskStore = create<RiskState>((set, get) => ({
  // Initial state / 初始状态
  rules: [],
  events: [],
  metrics: null,
  circuitBreaker: null,
  isLoading: false,
  error: null,

  /**
   * Fetch risk rules / 获取风控规则
   */
  fetchRules: async () => {
    set({ isLoading: true, error: null })
    try {
      const response = await riskApi.getRiskRules()
      const rules = response.items.map(convertRuleData)
      set({ rules })
    } catch (err) {
      set({ error: (err as Error).message })
      set({ rules: [] })
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Fetch risk events / 获取风控事件
   * 注意：后端暂无此API / Note: Backend doesn't have this API yet
   */
  fetchEvents: async (page = 1, level?: RiskLevel) => {
    set({ isLoading: true, error: null })
    try {
      const response = await riskApi.getRiskEvents(page, 20, level)
      set({ events: response.items })
    } catch (err) {
      set({ error: (err as Error).message })
      set({ events: [] })
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Fetch risk metrics / 获取风控指标
   */
  fetchMetrics: async () => {
    set({ isLoading: true, error: null })
    try {
      const metrics = await riskApi.getRiskMetrics()
      set({ metrics })
    } catch (err) {
      set({ error: (err as Error).message })
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Fetch circuit breaker status / 获取熔断状态
   */
  fetchCircuitBreakerStatus: async () => {
    try {
      const circuitBreaker = await riskApi.getCircuitBreakerStatus()
      set({ circuitBreaker })
    } catch (err) {
      set({ error: (err as Error).message })
    }
  },

  /**
   * Create risk rule / 创建风控规则
   */
  createRule: async (data: RiskRuleCreateRequest) => {
    set({ isLoading: true, error: null })
    try {
      const ruleData = await riskApi.createRiskRule(data)
      const rule = convertRuleData(ruleData)
      set((state) => ({ rules: [...state.rules, rule] }))
      return rule
    } catch (err) {
      set({ error: (err as Error).message })
      throw err
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Update risk rule / 更新风控规则
   */
  updateRule: async (id: string, data: RiskRuleUpdateRequest) => {
    set({ isLoading: true, error: null })
    try {
      const ruleData = await riskApi.updateRiskRule(id, data)
      const rule = convertRuleData(ruleData)
      set((state) => ({
        rules: state.rules.map((r) => (r.id === id ? rule : r)),
      }))
    } catch (err) {
      set({ error: (err as Error).message })
      throw err
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Delete risk rule / 删除风控规则
   */
  deleteRule: async (id: string) => {
    set({ isLoading: true, error: null })
    try {
      await riskApi.deleteRiskRule(id)
      set((state) => ({
        rules: state.rules.filter((r) => r.id !== id),
      }))
    } catch (err) {
      set({ error: (err as Error).message })
      throw err
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Update rule priority / 更新规则优先级
   * @deprecated 使用 updateRule 代替
   */
  updateRulePriority: async (ruleIds: string[]) => {
    set({ isLoading: true, error: null })
    try {
      // 逐个更新优先级 / Update priority one by one
      for (let i = 0; i < ruleIds.length; i++) {
        await riskApi.updateRiskRule(ruleIds[i], { priority: i + 1 })
      }
      // 重新获取规则列表 / Refetch rules
      await get().fetchRules()
    } catch (err) {
      set({ error: (err as Error).message })
      throw err
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Acknowledge risk event / 确认风控事件
   * 注意：后端暂无此API / Note: Backend doesn't have this API yet
   */
  acknowledgeEvent: async (id: string) => {
    set({ isLoading: true, error: null })
    try {
      await riskApi.acknowledgeRiskEvent(id)
      set((state) => ({
        events: state.events.map((e) => 
          e.id === id ? { ...e, acknowledged: true } : e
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
   * Trigger circuit breaker / 触发熔断
   */
  triggerCircuitBreaker: async (reason: string) => {
    set({ isLoading: true, error: null })
    try {
      const status = await riskApi.triggerCircuitBreaker(reason)
      set({ circuitBreaker: status })
    } catch (err) {
      set({ error: (err as Error).message })
      throw err
    } finally {
      set({ isLoading: false })
    }
  },

  /**
   * Reset circuit breaker / 重置熔断
   */
  resetCircuitBreaker: async () => {
    set({ isLoading: true, error: null })
    try {
      await riskApi.resetCircuitBreaker()
      set({ circuitBreaker: { is_active: false } })
    } catch (err) {
      set({ error: (err as Error).message })
      throw err
    } finally {
      set({ isLoading: false })
    }
  },

  // Real-time update methods / 实时更新方法

  /**
   * Add event (from WebSocket) / 添加事件（来自WebSocket）
   */
  addEvent: (event: RiskEvent) => {
    set((state) => ({ events: [event, ...state.events] }))
  },

  /**
   * Update circuit breaker status (from WebSocket) / 更新熔断状态（来自WebSocket）
   */
  updateCircuitBreakerStatus: (status: CircuitBreakerStatus) => {
    set({ circuitBreaker: status })
  },

  /**
   * Update metrics (from WebSocket) / 更新指标（来自WebSocket）
   */
  updateMetrics: (metrics: RiskMetrics) => {
    set({ metrics })
  },
}))

export default useRiskStore
