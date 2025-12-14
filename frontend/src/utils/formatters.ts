/**
 * 格式化工具函数 / Formatting Utility Functions
 * 提供日期、数字等格式化功能
 */

/**
 * 格式化数字 / Format number
 * @param value - 数值
 * @param options - 格式化选项
 * @returns 格式化后的字符串
 */
export const formatNumber = (
  value: number,
  options: {
    precision?: number;
    prefix?: string;
    suffix?: string;
    thousandSeparator?: boolean;
  } = {}
): string => {
  const { precision = 2, prefix = '', suffix = '', thousandSeparator = true } = options;
  
  let formatted = value.toFixed(precision);
  
  if (thousandSeparator) {
    const parts = formatted.split('.');
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    formatted = parts.join('.');
  }
  
  return `${prefix}${formatted}${suffix}`;
};

/**
 * 格式化百分比 / Format percentage
 * @param value - 数值 (0-1 或 0-100)
 * @param isDecimal - 是否为小数形式
 * @returns 格式化后的百分比字符串
 */
export const formatPercent = (value: number, isDecimal = true): string => {
  const percent = isDecimal ? value * 100 : value;
  const sign = percent >= 0 ? '+' : '';
  return `${sign}${percent.toFixed(2)}%`;
};

/**
 * 格式化货币 / Format currency
 * @param value - 金额
 * @param currency - 货币符号
 * @param locale - 地区
 * @returns 格式化后的货币字符串
 */
export const formatCurrency = (
  value: number,
  currency: 'USD' | 'CNY' | 'EUR' = 'USD',
  locale: 'en-US' | 'zh-CN' = 'en-US'
): string => {
  return new Intl.NumberFormat(locale, {
    style: 'currency',
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
};


/**
 * 格式化日期 / Format date
 * @param date - 日期对象或字符串
 * @param format - 格式模板
 * @param locale - 地区
 * @returns 格式化后的日期字符串
 */
export const formatDate = (
  date: Date | string,
  format: 'date' | 'datetime' | 'time' | 'relative' = 'datetime',
  locale: 'en-US' | 'zh-CN' = 'zh-CN'
): string => {
  const d = typeof date === 'string' ? new Date(date) : date;
  
  if (format === 'relative') {
    const now = new Date();
    const diff = now.getTime() - d.getTime();
    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);
    
    if (seconds < 60) return locale === 'zh-CN' ? '刚刚' : 'just now';
    if (minutes < 60) return locale === 'zh-CN' ? `${minutes}分钟前` : `${minutes}m ago`;
    if (hours < 24) return locale === 'zh-CN' ? `${hours}小时前` : `${hours}h ago`;
    if (days < 7) return locale === 'zh-CN' ? `${days}天前` : `${days}d ago`;
  }
  
  const options: Intl.DateTimeFormatOptions = {
    date: { year: 'numeric', month: '2-digit', day: '2-digit' },
    datetime: { year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' },
    time: { hour: '2-digit', minute: '2-digit', second: '2-digit' },
    relative: { year: 'numeric', month: '2-digit', day: '2-digit' },
  }[format];
  
  return new Intl.DateTimeFormat(locale, options).format(d);
};

/**
 * 格式化文件大小 / Format file size
 * @param bytes - 字节数
 * @returns 格式化后的文件大小字符串
 */
export const formatFileSize = (bytes: number): string => {
  if (bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return `${parseFloat((bytes / Math.pow(k, i)).toFixed(2))} ${sizes[i]}`;
};

/**
 * 格式化持续时间 / Format duration
 * @param milliseconds - 毫秒数
 * @returns 格式化后的持续时间字符串
 */
export const formatDuration = (milliseconds: number): string => {
  const seconds = Math.floor(milliseconds / 1000);
  const minutes = Math.floor(seconds / 60);
  const hours = Math.floor(minutes / 60);
  const days = Math.floor(hours / 24);
  
  if (days > 0) return `${days}天 ${hours % 24}小时`;
  if (hours > 0) return `${hours}小时 ${minutes % 60}分钟`;
  if (minutes > 0) return `${minutes}分钟 ${seconds % 60}秒`;
  return `${seconds}秒`;
};

/**
 * 格式化大数字 / Format large number
 * @param value - 数值
 * @param locale - 地区
 * @returns 格式化后的字符串 (如 1.2K, 3.5M)
 */
export const formatCompactNumber = (value: number, locale: 'en-US' | 'zh-CN' = 'en-US'): string => {
  if (locale === 'zh-CN') {
    if (value >= 100000000) return `${(value / 100000000).toFixed(2)}亿`;
    if (value >= 10000) return `${(value / 10000).toFixed(2)}万`;
    return value.toFixed(2);
  }
  
  return new Intl.NumberFormat(locale, {
    notation: 'compact',
    maximumFractionDigits: 2,
  }).format(value);
};

export default {
  formatNumber,
  formatPercent,
  formatCurrency,
  formatDate,
  formatFileSize,
  formatDuration,
  formatCompactNumber,
};
