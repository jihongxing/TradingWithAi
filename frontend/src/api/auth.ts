/**
 * Authentication API / 认证API
 */
import apiClient, { tokenManager } from './client'
import type { ApiResponse } from './client'
import type { User, LoginResponse, AuthTokens } from '@/types/models'
import { UserRole } from '@/types/enums'

export interface LoginRequest {
  username: string
  password: string
}

export interface RefreshTokenRequest {
  refresh_token: string
}

/**
 * JWT Token Payload interface / JWT令牌载荷接口
 */
interface JwtPayload {
  sub: string       // user_id
  username: string
  role: string
  exp: number
  iat: number
  jti: string
}

/**
 * Parse JWT token without verification / 解析JWT令牌（不验证签名）
 * Note: Signature verification is done by backend
 * 注意：签名验证由后端完成
 */
function parseJwt(token: string): JwtPayload | null {
  try {
    const base64Url = token.split('.')[1]
    const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/')
    const jsonPayload = decodeURIComponent(
      atob(base64)
        .split('')
        .map((c) => '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2))
        .join('')
    )
    return JSON.parse(jsonPayload)
  } catch {
    return null
  }
}

/**
 * Map backend role string to UserRole enum / 将后端角色字符串映射到UserRole枚举
 */
function mapRole(role: string): UserRole {
  const roleMap: Record<string, UserRole> = {
    admin: UserRole.ADMIN,
    trader: UserRole.TRADER,
    researcher: UserRole.RESEARCHER,
    analyst: UserRole.ANALYST,
    viewer: UserRole.VIEWER,
  }
  return roleMap[role.toLowerCase()] || UserRole.VIEWER
}

/**
 * Login / 登录
 * Backend returns tokens only, user info is extracted from JWT
 * 后端只返回令牌，用户信息从JWT中提取
 */
export async function login(data: LoginRequest): Promise<LoginResponse> {
  // Step 1: Get tokens / 第一步：获取令牌
  const tokenResponse = await apiClient.post<ApiResponse<AuthTokens>>(
    '/auth/login',
    data
  )
  const tokens = tokenResponse.data.data
  tokenManager.setTokens(tokens.access_token, tokens.refresh_token, tokens.expires_in)
  
  // Step 2: Extract user info from JWT / 第二步：从JWT中提取用户信息
  const payload = parseJwt(tokens.access_token)
  if (!payload) {
    throw new Error('Invalid token received / 收到无效令牌')
  }
  
  const user: User = {
    id: payload.sub,
    username: payload.username,
    email: `${payload.username}@example.com`, // Backend doesn't return email in token / 后端令牌中不包含邮箱
    role: mapRole(payload.role),
    is_active: true,
    permissions: [],
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  }
  
  return { user, tokens }
}

/**
 * Logout / 登出
 * Sends refresh_token to backend to invalidate session
 * 发送refresh_token到后端使会话失效
 */
export async function logout(): Promise<void> {
  try {
    const refresh_token = tokenManager.getRefreshToken()
    if (refresh_token) {
      await apiClient.post('/auth/logout', { refresh_token })
    }
  } finally {
    tokenManager.clearTokens()
  }
}

/**
 * Refresh token / 刷新令牌
 */
export async function refreshToken(): Promise<AuthTokens> {
  const refresh_token = tokenManager.getRefreshToken()
  if (!refresh_token) {
    throw new Error('No refresh token available')
  }
  const response = await apiClient.post<ApiResponse<AuthTokens>>(
    '/auth/refresh',
    { refresh_token }
  )
  const tokens = response.data.data
  tokenManager.setTokens(tokens.access_token, tokens.refresh_token, tokens.expires_in)
  return tokens
}

/**
 * Get current user from stored token / 从存储的令牌获取当前用户
 * Since backend doesn't have /auth/me endpoint, parse user info from JWT
 * 由于后端没有 /auth/me 端点，从JWT中解析用户信息
 */
export async function getCurrentUser(): Promise<User> {
  const token = tokenManager.getAccessToken()
  if (!token) {
    throw new Error('No access token available / 没有可用的访问令牌')
  }
  
  const payload = parseJwt(token)
  if (!payload) {
    throw new Error('Invalid token / 无效令牌')
  }
  
  return {
    id: payload.sub,
    username: payload.username,
    email: `${payload.username}@example.com`,
    role: mapRole(payload.role),
    is_active: true,
    permissions: [],
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
  }
}

/**
 * Verify password (for screen lock) / 验证密码（用于屏幕锁定）
 */
export async function verifyPassword(password: string): Promise<boolean> {
  const response = await apiClient.post<ApiResponse<{ valid: boolean }>>(
    '/auth/verify-password',
    { password }
  )
  return response.data.data.valid
}
