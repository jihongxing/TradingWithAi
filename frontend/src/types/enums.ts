/**
 * 枚举类型定义 / Enum Type Definitions
 * 定义系统中使用的各种枚举类型
 */

/**
 * 用户角色枚举 / User Role Enum
 */
export enum UserRole {
  ADMIN = 'admin',
  TRADER = 'trader',
  RESEARCHER = 'researcher',
  ANALYST = 'analyst',
  VIEWER = 'viewer',
}

/**
 * 订单状态枚举 / Order Status Enum
 */
export enum OrderStatus {
  PENDING = 'pending',
  SUBMITTED = 'submitted',
  PARTIAL = 'partial',
  FILLED = 'filled',
  CANCELLED = 'cancelled',
  REJECTED = 'rejected',
}

/**
 * 订单方向枚举 / Order Side Enum
 */
export enum OrderSide {
  BUY = 'buy',
  SELL = 'sell',
}

/**
 * 订单类型枚举 / Order Type Enum
 */
export enum OrderType {
  MARKET = 'market',
  LIMIT = 'limit',
  STOP = 'stop',
  STOP_LIMIT = 'stop_limit',
}

/**
 * 策略状态枚举 / Strategy Status Enum
 */
export enum StrategyStatus {
  DRAFT = 'draft',
  ACTIVE = 'active',
  PAUSED = 'paused',
  STOPPED = 'stopped',
  ARCHIVED = 'archived',
}

/**
 * 回测状态枚举 / Backtest Status Enum
 */
export enum BacktestStatus {
  PENDING = 'pending',
  RUNNING = 'running',
  COMPLETED = 'completed',
  FAILED = 'failed',
  CANCELLED = 'cancelled',
}

/**
 * 模型状态枚举 / Model Status Enum
 */
export enum ModelStatus {
  TRAINING = 'training',
  READY = 'ready',
  DEPLOYED = 'deployed',
  DEPRECATED = 'deprecated',
}

/**
 * 模型阶段枚举 / Model Stage Enum
 */
export enum ModelStage {
  DEVELOPMENT = 'development',
  STAGING = 'staging',
  PRODUCTION = 'production',
  ARCHIVED = 'archived',
}

/**
 * 风险等级枚举 / Risk Level Enum
 */
export enum RiskLevel {
  LOW = 'low',
  MEDIUM = 'medium',
  HIGH = 'high',
  CRITICAL = 'critical',
}

/**
 * 告警级别枚举 / Alert Severity Enum
 */
export enum AlertSeverity {
  INFO = 'info',
  WARNING = 'warning',
  ERROR = 'error',
  CRITICAL = 'critical',
}

/**
 * 数据源类型枚举 / Data Source Type Enum
 */
export enum DataSourceType {
  STOCK = 'stock',
  FUTURES = 'futures',
  CRYPTO = 'crypto',
  FOREX = 'forex',
}

/**
 * 时间周期枚举 / Time Period Enum
 */
export enum TimePeriod {
  M1 = '1m',
  M5 = '5m',
  M15 = '15m',
  M30 = '30m',
  H1 = '1h',
  H4 = '4h',
  D1 = '1d',
  W1 = '1w',
  MN1 = '1M',
}

/**
 * 市场状态枚举 / Market Status Enum
 */
export enum MarketStatus {
  OPEN = 'open',
  CLOSED = 'closed',
  PRE_MARKET = 'pre-market',
  AFTER_HOURS = 'after-hours',
}

/**
 * 信号类型枚举 / Signal Type Enum
 */
export enum SignalType {
  BUY = 'buy',
  SELL = 'sell',
  HOLD = 'hold',
}

/**
 * 任务状态枚举 / Task Status Enum
 */
export enum TaskStatus {
  PENDING = 'pending',
  RUNNING = 'running',
  SUCCESS = 'success',
  FAILED = 'failed',
  CANCELLED = 'cancelled',
}

/**
 * 日志级别枚举 / Log Level Enum
 */
export enum LogLevel {
  DEBUG = 'debug',
  INFO = 'info',
  WARNING = 'warning',
  ERROR = 'error',
}

export default {
  UserRole,
  OrderStatus,
  OrderSide,
  OrderType,
  StrategyStatus,
  BacktestStatus,
  ModelStatus,
  ModelStage,
  RiskLevel,
  AlertSeverity,
  DataSourceType,
  TimePeriod,
  MarketStatus,
  SignalType,
  TaskStatus,
  LogLevel,
};


/**
 * WebSocket频道枚举 / WebSocket Channel Enum
 */
export enum WsChannel {
  MARKET_DATA = 'market_data',
  ORDER_UPDATE = 'order_update',
  POSITION_UPDATE = 'position_update',
  SIGNAL = 'signal',
  ALERT = 'alert',
  SYSTEM = 'system',
  // Additional channels for AppLayout / AppLayout使用的额外频道
  ORDERS = 'orders',
  SIGNALS = 'signals',
  RISK = 'risk',
  ALERTS = 'alerts',
}

/**
 * 风控规则类型枚举 / Risk Rule Type Enum
 */
export enum RiskRuleType {
  POSITION_LIMIT = 'position_limit',
  ORDER_LIMIT = 'order_limit',
  LOSS_LIMIT = 'loss_limit',
  CONCENTRATION = 'concentration',
  FREQUENCY = 'frequency',
  VOLATILITY = 'volatility',
}

/**
 * 风控动作枚举 / Risk Action Enum
 */
export enum RiskAction {
  BLOCK = 'block',
  WARN = 'warn',
  REDUCE = 'reduce',
  DELAY = 'delay',
  NOTIFY = 'notify',
}
