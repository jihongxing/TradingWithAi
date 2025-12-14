/**
 * Error Handler Utility / 错误处理工具
 * Handles API errors and displays friendly messages / 处理API错误并显示友好消息
 */
import { message } from 'antd'
import { AxiosError } from 'axios'
import { getErrorMessage } from '@/types/errorCodes'

interface ApiError {
  success: false
  code: number
  message: string
  errors?: Array<{ field: string; message: string; code: string }>
}

/**
 * Handle API error / 处理API错误
 */
export function handleApiError(error: unknown, lang: 'zh' | 'en' = 'zh'): string {
  if (error instanceof AxiosError) {
    const data = error.response?.data as ApiError | undefined
    if (data?.errors?.[0]?.code) {
      return getErrorMessage(data.errors[0].code, lang)
    }
    if (data?.message) {
      return data.message
    }
    if (error.response?.status === 401) {
      return lang === 'zh' ? '未授权，请重新登录' : 'Unauthorized, please login again'
    }
    if (error.response?.status === 403) {
      return lang === 'zh' ? '权限不足' : 'Permission denied'
    }
    if (error.response?.status === 404) {
      return lang === 'zh' ? '资源不存在' : 'Resource not found'
    }
    if (error.response?.status === 500) {
      return lang === 'zh' ? '服务器错误' : 'Server error'
    }
    if (error.code === 'ECONNABORTED') {
      return lang === 'zh' ? '请求超时' : 'Request timeout'
    }
    if (!error.response) {
      return lang === 'zh' ? '网络错误' : 'Network error'
    }
  }
  return (error as Error)?.message || (lang === 'zh' ? '未知错误' : 'Unknown error')
}

/**
 * Show error message / 显示错误消息
 */
export function showError(error: unknown, lang: 'zh' | 'en' = 'zh') {
  const msg = handleApiError(error, lang)
  message.error(msg)
}

export default { handleApiError, showError }
