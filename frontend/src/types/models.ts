/**
 * Data Model Definitions / 数据模型定义
 * Aligned with backend Pydantic schemas / 与后端Pydantic Schema对齐
 */
import {
  UserRole,
  OrderType,
  OrderSide,
  OrderStatus,
  StrategyStatus,
  BacktestStatus,
  ModelStatus,
  RiskLevel,
  RiskRuleType,
  RiskAction,
  MarketType,
  DataSourceType,
  AlertSeverity,
} from './enums'

// Base model with common fields / 基础模型包含通用字段
export interface BaseModel {
  id: string
  created_at: string
  updated_at: string
}

// User model / 用户模型
export interface User extends BaseModel {
  username: string
  email: string
  role: UserRole
  is_active: boolean
  last_login?: string
  permissions: string[]
}

// Auth tokens / 认证令牌
export interface AuthTokens {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

// Login response / 登录响应
export interface LoginResponse {
  user: User
  tokens: AuthTokens
}

// OHLCV Bar / K线数据
export interface OHLCVBar {
  symbol: string
  timestamp: string
  open: number
  high: number
  low: number
  close: number
  volume: number
  amount?: number
}

// Order model / 订单模型
export interface Order extends BaseModel {
  account_id: string
  strategy_id?: string
  symbol: string
  side: OrderSide
  type: OrderType
  quantity: number
  price?: number
  stop_price?: number
  filled_quantity: number
  filled_price?: number
  status: OrderStatus
  submitted_at?: string
  filled_at?: string
  cancelled_at?: string
  reject_reason?: string
}

// Position model / 持仓模型
export interface Position extends BaseModel {
  account_id: string
  symbol: string
  quantity: number
  avg_cost: number
  market_value: number
  unrealized_pnl: number
  unrealized_pnl_pct: number
  realized_pnl: number
}

// Signal model / 信号模型
export interface Signal extends BaseModel {
  strategy_id: string
  symbol: string
  side: OrderSide
  strength: number
  price: number
  target_quantity?: number
  reason?: string
  executed: boolean
  executed_at?: string
}

// Strategy model / 策略模型
export interface Strategy extends BaseModel {
  name: string
  description?: string
  status: StrategyStatus
  code?: string
  parameters: Record<string, unknown>
  risk_config: Record<string, unknown>
  symbols: string[]
  model_id?: string
  version: string
  created_by: string
}

// Backtest model / 回测模型
export interface Backtest extends BaseModel {
  strategy_id: string
  name: string
  status: BacktestStatus
  start_date: string
  end_date: string
  initial_capital: number
  commission_rate: number
  slippage: number
  strategy_version: string
  data_version: string
  model_version?: string
  progress?: number
  result?: BacktestResult
}

// Backtest result / 回测结果
export interface BacktestResult {
  total_return: number
  annual_return: number
  sharpe_ratio: number
  max_drawdown: number
  win_rate: number
  profit_factor: number
  total_trades: number
  avg_trade_return: number
  equity_curve: Array<{ date: string; value: number }>
  drawdown_curve: Array<{ date: string; value: number }>
  monthly_returns: Array<{ month: string; return: number }>
}

// Model (ML) / 模型
export interface MLModel extends BaseModel {
  name: string
  description?: string
  type: string
  status: ModelStatus
  version: string
  mlflow_run_id?: string
  metrics?: Record<string, number>
  parameters?: Record<string, unknown>
  feature_importance?: Array<{ feature: string; importance: number }>
  created_by: string
}

// Risk rule / 风控规则
export interface RiskRule extends BaseModel {
  name: string
  description?: string
  type: RiskRuleType
  enabled: boolean
  priority: number
  conditions: Record<string, unknown>
  action: RiskAction
  threshold_warning?: number
  threshold_critical?: number
}

// Risk event / 风控事件
export interface RiskEvent extends BaseModel {
  rule_id: string
  rule_name: string
  level: RiskLevel
  message: string
  details: Record<string, unknown>
  acknowledged: boolean
  acknowledged_by?: string
  acknowledged_at?: string
}

// Data source / 数据源
export interface DataSource extends BaseModel {
  name: string
  type: DataSourceType | string
  config: Record<string, unknown>
  description?: string
  last_sync?: string
  status: string
}

// Data task / 数据任务
export interface DataTask extends BaseModel {
  name: string
  source_id: string
  cron_expression: string
  symbols?: string[]
  config?: Record<string, unknown>
  last_run?: string
  next_run?: string
  last_run_status?: string
  last_run_message?: string
  run_count?: number
  error_count?: number
  status: string
}

// Alert / 告警
export interface Alert extends BaseModel {
  title: string
  message: string
  severity: AlertSeverity
  source: string
  acknowledged: boolean
  acknowledged_by?: string
  acknowledged_at?: string
}

// Account / 账户
export interface Account extends BaseModel {
  name: string
  broker: string
  market_type: MarketType
  balance: number
  available: number
  frozen: number
  total_value: number
  is_connected: boolean
}

// Audit log / 审计日志
export interface AuditLog extends BaseModel {
  user_id: string
  username: string
  action: string
  resource_type: string
  resource_id?: string
  details: Record<string, unknown>
  ip_address: string
  user_agent: string
}

// Feature definition / 特征定义
export interface Feature extends BaseModel {
  name: string
  display_name?: string
  description?: string
  formula?: string
  category: string
  data_type: string
  is_builtin?: boolean
  is_enabled?: boolean
  config?: Record<string, unknown>
}

// Notification / 通知
export interface Notification {
  id: string
  title: string
  message: string
  type: 'info' | 'success' | 'warning' | 'error'
  read: boolean
  created_at: string
  link?: string
}
