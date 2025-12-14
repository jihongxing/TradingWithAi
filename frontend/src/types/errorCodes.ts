/**
 * Error Code Definitions / 错误码定义
 */

// Error codes / 错误码
export const ErrorCodes = {
  // Authentication errors / 认证错误 (1xxx)
  AUTH_INVALID_CREDENTIALS: 'AUTH_001',
  AUTH_TOKEN_EXPIRED: 'AUTH_002',
  AUTH_TOKEN_INVALID: 'AUTH_003',
  AUTH_REFRESH_FAILED: 'AUTH_004',
  AUTH_PERMISSION_DENIED: 'AUTH_005',
  AUTH_SESSION_EXPIRED: 'AUTH_006',

  // Validation errors / 验证错误 (2xxx)
  VALIDATION_REQUIRED: 'VAL_001',
  VALIDATION_INVALID_FORMAT: 'VAL_002',
  VALIDATION_OUT_OF_RANGE: 'VAL_003',
  VALIDATION_DUPLICATE: 'VAL_004',

  // Resource errors / 资源错误 (3xxx)
  RESOURCE_NOT_FOUND: 'RES_001',
  RESOURCE_ALREADY_EXISTS: 'RES_002',
  RESOURCE_CONFLICT: 'RES_003',
  RESOURCE_LOCKED: 'RES_004',

  // Business errors / 业务错误 (4xxx)
  BUSINESS_INSUFFICIENT_BALANCE: 'BIZ_001',
  BUSINESS_MARKET_CLOSED: 'BIZ_002',
  BUSINESS_RISK_BLOCKED: 'BIZ_003',
  BUSINESS_STRATEGY_INVALID: 'BIZ_004',
  BUSINESS_ORDER_REJECTED: 'BIZ_005',

  // System errors / 系统错误 (5xxx)
  SYSTEM_INTERNAL_ERROR: 'SYS_001',
  SYSTEM_SERVICE_UNAVAILABLE: 'SYS_002',
  SYSTEM_TIMEOUT: 'SYS_003',
  SYSTEM_RATE_LIMITED: 'SYS_004',
} as const

// Error messages mapping / 错误消息映射
export const ErrorMessages: Record<string, { zh: string; en: string }> = {
  [ErrorCodes.AUTH_INVALID_CREDENTIALS]: {
    zh: '用户名或密码错误',
    en: 'Invalid username or password',
  },
  [ErrorCodes.AUTH_TOKEN_EXPIRED]: {
    zh: '登录已过期，请重新登录',
    en: 'Session expired, please login again',
  },
  [ErrorCodes.AUTH_TOKEN_INVALID]: {
    zh: '无效的认证令牌',
    en: 'Invalid authentication token',
  },
  [ErrorCodes.AUTH_REFRESH_FAILED]: {
    zh: '令牌刷新失败',
    en: 'Token refresh failed',
  },
  [ErrorCodes.AUTH_PERMISSION_DENIED]: {
    zh: '权限不足',
    en: 'Permission denied',
  },
  [ErrorCodes.AUTH_SESSION_EXPIRED]: {
    zh: '会话已过期',
    en: 'Session expired',
  },
  [ErrorCodes.VALIDATION_REQUIRED]: {
    zh: '必填字段不能为空',
    en: 'Required field cannot be empty',
  },
  [ErrorCodes.VALIDATION_INVALID_FORMAT]: {
    zh: '格式不正确',
    en: 'Invalid format',
  },
  [ErrorCodes.VALIDATION_OUT_OF_RANGE]: {
    zh: '数值超出范围',
    en: 'Value out of range',
  },
  [ErrorCodes.VALIDATION_DUPLICATE]: {
    zh: '数据已存在',
    en: 'Data already exists',
  },
  [ErrorCodes.RESOURCE_NOT_FOUND]: {
    zh: '资源不存在',
    en: 'Resource not found',
  },
  [ErrorCodes.RESOURCE_ALREADY_EXISTS]: {
    zh: '资源已存在',
    en: 'Resource already exists',
  },
  [ErrorCodes.RESOURCE_CONFLICT]: {
    zh: '资源冲突',
    en: 'Resource conflict',
  },
  [ErrorCodes.RESOURCE_LOCKED]: {
    zh: '资源已锁定',
    en: 'Resource locked',
  },
  [ErrorCodes.BUSINESS_INSUFFICIENT_BALANCE]: {
    zh: '余额不足',
    en: 'Insufficient balance',
  },
  [ErrorCodes.BUSINESS_MARKET_CLOSED]: {
    zh: '市场已休市',
    en: 'Market is closed',
  },
  [ErrorCodes.BUSINESS_RISK_BLOCKED]: {
    zh: '风控拦截',
    en: 'Blocked by risk control',
  },
  [ErrorCodes.BUSINESS_STRATEGY_INVALID]: {
    zh: '策略配置无效',
    en: 'Invalid strategy configuration',
  },
  [ErrorCodes.BUSINESS_ORDER_REJECTED]: {
    zh: '订单被拒绝',
    en: 'Order rejected',
  },
  [ErrorCodes.SYSTEM_INTERNAL_ERROR]: {
    zh: '系统内部错误',
    en: 'Internal system error',
  },
  [ErrorCodes.SYSTEM_SERVICE_UNAVAILABLE]: {
    zh: '服务暂不可用',
    en: 'Service unavailable',
  },
  [ErrorCodes.SYSTEM_TIMEOUT]: {
    zh: '请求超时',
    en: 'Request timeout',
  },
  [ErrorCodes.SYSTEM_RATE_LIMITED]: {
    zh: '请求过于频繁',
    en: 'Rate limited',
  },
}

/**
 * Get error message by code / 根据错误码获取错误消息
 */
export function getErrorMessage(
  code: string,
  lang: 'zh' | 'en' = 'zh'
): string {
  const message = ErrorMessages[code]
  if (message) {
    return message[lang]
  }
  return lang === 'zh' ? '未知错误' : 'Unknown error'
}
