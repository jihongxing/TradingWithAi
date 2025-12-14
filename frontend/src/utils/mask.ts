/**
 * Data Masking Utility / 数据脱敏工具
 * Masks sensitive data like API keys, phone numbers, emails / 脱敏敏感数据如API密钥、手机号、邮箱
 */

/**
 * Mask API key / 脱敏API密钥
 * Shows first 4 and last 4 characters / 显示前4位和后4位
 */
export function maskApiKey(key: string): string {
  if (!key || key.length < 12) return '****'
  return `${key.slice(0, 4)}${'*'.repeat(Math.min(key.length - 8, 16))}${key.slice(-4)}`
}

/**
 * Mask phone number / 脱敏手机号
 * Shows first 3 and last 4 digits / 显示前3位和后4位
 */
export function maskPhone(phone: string): string {
  if (!phone || phone.length < 7) return '****'
  const cleaned = phone.replace(/\D/g, '')
  if (cleaned.length === 11) {
    return `${cleaned.slice(0, 3)}****${cleaned.slice(-4)}`
  }
  return `${cleaned.slice(0, 3)}****${cleaned.slice(-4)}`
}

/**
 * Mask email / 脱敏邮箱
 * Shows first 2 characters of local part / 显示本地部分前2个字符
 */
export function maskEmail(email: string): string {
  if (!email || !email.includes('@')) return '****'
  const [local, domain] = email.split('@')
  if (!local || local.length < 2) return `****@${domain}`
  return `${local.slice(0, 2)}****@${domain}`
}

/**
 * Mask ID card / 脱敏身份证号
 * Shows first 6 and last 4 digits / 显示前6位和后4位
 */
export function maskIdCard(idCard: string): string {
  if (!idCard || idCard.length < 15) return '****'
  return `${idCard.slice(0, 6)}********${idCard.slice(-4)}`
}

/**
 * Mask bank card / 脱敏银行卡号
 * Shows last 4 digits / 显示后4位
 */
export function maskBankCard(card: string): string {
  if (!card || card.length < 4) return '****'
  return `****${card.slice(-4)}`
}

export default { maskApiKey, maskPhone, maskEmail, maskIdCard, maskBankCard }
