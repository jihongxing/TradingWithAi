/**
 * Ant Design Theme Configuration / Ant Design主题配置
 * Financial-style dark theme / 金融风格深色主题
 */
import type { ThemeConfig } from 'antd'

// Color palette for financial applications / 金融应用配色方案
export const colors = {
  // Primary colors / 主色调
  primary: '#1890ff',
  primaryHover: '#40a9ff',
  primaryActive: '#096dd9',

  // Status colors / 状态颜色
  success: '#52c41a', // Profit / 盈利
  warning: '#faad14', // Warning / 警告
  error: '#ff4d4f', // Loss / 亏损
  info: '#1890ff', // Info / 信息

  // Financial specific / 金融专用
  up: '#f5222d', // Price up (Chinese market) / 涨 (中国市场红涨)
  down: '#52c41a', // Price down / 跌
  flat: '#8c8c8c', // No change / 平

  // Background colors / 背景色
  bgPrimary: '#141414',
  bgSecondary: '#1f1f1f',
  bgTertiary: '#262626',
  bgElevated: '#2a2a2a',

  // Text colors / 文字颜色
  textPrimary: 'rgba(255, 255, 255, 0.85)',
  textSecondary: 'rgba(255, 255, 255, 0.65)',
  textTertiary: 'rgba(255, 255, 255, 0.45)',
  textDisabled: 'rgba(255, 255, 255, 0.25)',

  // Border colors / 边框颜色
  border: '#303030',
  borderSecondary: '#424242',
}

// Ant Design dark theme configuration / Ant Design深色主题配置
export const darkTheme: ThemeConfig = {
  token: {
    colorPrimary: colors.primary,
    colorSuccess: colors.success,
    colorWarning: colors.warning,
    colorError: colors.error,
    colorInfo: colors.info,
    colorBgContainer: colors.bgSecondary,
    colorBgElevated: colors.bgElevated,
    colorBgLayout: colors.bgPrimary,
    colorBorder: colors.border,
    colorBorderSecondary: colors.borderSecondary,
    colorText: colors.textPrimary,
    colorTextSecondary: colors.textSecondary,
    colorTextTertiary: colors.textTertiary,
    colorTextDisabled: colors.textDisabled,
    borderRadius: 4,
    fontFamily:
      "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', sans-serif, 'Apple Color Emoji', 'Segoe UI Emoji', 'Segoe UI Symbol', 'Noto Color Emoji'",
  },
  components: {
    Layout: {
      headerBg: colors.bgSecondary,
      siderBg: colors.bgSecondary,
      bodyBg: colors.bgPrimary,
    },
    Menu: {
      darkItemBg: colors.bgSecondary,
      darkSubMenuItemBg: colors.bgTertiary,
    },
    Table: {
      headerBg: colors.bgTertiary,
      rowHoverBg: colors.bgTertiary,
    },
    Card: {
      colorBgContainer: colors.bgSecondary,
    },
  },
}

export default darkTheme
