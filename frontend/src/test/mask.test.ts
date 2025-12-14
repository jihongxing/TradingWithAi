/**
 * Mask Utility Property Tests / 脱敏工具属性测试
 */
import { describe, it, expect } from 'vitest'
import * as fc from 'fast-check'
import { maskApiKey, maskPhone, maskEmail, maskIdCard, maskBankCard } from '../utils/mask'

describe('Mask Utility Property Tests / 脱敏工具属性测试', () => {
  /**
   * Property 10: Sensitive Data Masking
   * Masked data should not reveal original content
   * 脱敏数据不应暴露原始内容
   */
  describe('Property 10: Sensitive Data Masking', () => {
    it('maskApiKey should hide middle characters', () => {
      fc.assert(
        fc.property(
          fc.string({ minLength: 12, maxLength: 64 }),
          (key) => {
            const masked = maskApiKey(key)
            // Should contain asterisks / 应包含星号
            expect(masked).toContain('*')
            // Should not equal original / 不应等于原始值
            expect(masked).not.toBe(key)
            // Should preserve first 4 and last 4 / 应保留前4位和后4位
            if (key.length >= 12) {
              expect(masked.startsWith(key.slice(0, 4))).toBe(true)
              expect(masked.endsWith(key.slice(-4))).toBe(true)
            }
          }
        ),
        { numRuns: 100 }
      )
    })

    it('maskPhone should hide middle digits', () => {
      fc.assert(
        fc.property(
          fc.stringOf(fc.constantFrom('0', '1', '2', '3', '4', '5', '6', '7', '8', '9'), { minLength: 11, maxLength: 11 }),
          (phone) => {
            const masked = maskPhone(phone)
            // Should contain asterisks / 应包含星号
            expect(masked).toContain('****')
            // Should not equal original / 不应等于原始值
            expect(masked).not.toBe(phone)
            // Should preserve first 3 and last 4 / 应保留前3位和后4位
            expect(masked.startsWith(phone.slice(0, 3))).toBe(true)
            expect(masked.endsWith(phone.slice(-4))).toBe(true)
          }
        ),
        { numRuns: 100 }
      )
    })

    it('maskEmail should hide local part', () => {
      fc.assert(
        fc.property(
          fc.emailAddress(),
          (email) => {
            const masked = maskEmail(email)
            // Should contain asterisks / 应包含星号
            expect(masked).toContain('****')
            // Should preserve domain / 应保留域名
            const domain = email.split('@')[1]
            expect(masked).toContain(`@${domain}`)
          }
        ),
        { numRuns: 100 }
      )
    })

    it('maskBankCard should only show last 4 digits', () => {
      fc.assert(
        fc.property(
          fc.stringOf(fc.constantFrom('0', '1', '2', '3', '4', '5', '6', '7', '8', '9'), { minLength: 16, maxLength: 19 }),
          (card) => {
            const masked = maskBankCard(card)
            // Should start with asterisks / 应以星号开头
            expect(masked.startsWith('****')).toBe(true)
            // Should end with last 4 digits / 应以后4位结尾
            expect(masked.endsWith(card.slice(-4))).toBe(true)
          }
        ),
        { numRuns: 100 }
      )
    })
  })
})
