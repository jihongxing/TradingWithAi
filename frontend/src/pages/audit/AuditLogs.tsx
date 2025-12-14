/**
 * Audit Logs Page / 审计日志页面
 * Provides audit log query and export with real backend API
 * 提供审计日志查询和导出，对接真实后端API
 */
import { useState, useEffect } from 'react'
import {
  Card,
  Table,
  Tag,
  Input,
  Select,
  DatePicker,
  Space,
  Button,
  message,
  Dropdown,
} from 'antd'
import type { MenuProps } from 'antd'
import {
  SearchOutlined,
  DownloadOutlined,
  ReloadOutlined,
  FilterOutlined,
} from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import dayjs from 'dayjs'
import type { Dayjs } from 'dayjs'
import { useSystemStore } from '@/stores/systemStore'
import type { AuditLog } from '@/api/system'

const { RangePicker } = DatePicker

// Action options / 操作类型选项
const ACTION_OPTIONS = [
  { value: 'LOGIN', label: '登录' },
  { value: 'LOGOUT', label: '登出' },
  { value: 'CREATE', label: '创建' },
  { value: 'UPDATE', label: '更新' },
  { value: 'DELETE', label: '删除' },
  { value: 'READ', label: '读取' },
]

// Resource options / 资源类型选项
const RESOURCE_OPTIONS = [
  { value: 'user', label: '用户' },
  { value: 'strategy', label: '策略' },
  { value: 'order', label: '订单' },
  { value: 'model', label: '模型' },
  { value: 'backtest', label: '回测' },
  { value: 'auth', label: '认证' },
]

// Action colors / 操作颜色
const ACTION_COLORS: Record<string, string> = {
  LOGIN: 'blue',
  LOGOUT: 'default',
  CREATE: 'success',
  UPDATE: 'warning',
  DELETE: 'error',
  READ: 'cyan',
}

// Status colors / 状态码颜色
const getStatusColor = (status: number): string => {
  if (status >= 200 && status < 300) return 'success'
  if (status >= 400 && status < 500) return 'warning'
  if (status >= 500) return 'error'
  return 'default'
}

export default function AuditLogs() {
  const { t } = useTranslation()

  // Filter state / 过滤条件状态
  const [filters, setFilters] = useState<{
    userId?: string
    action?: string
    resource?: string
    dateRange?: [Dayjs, Dayjs] | null
  }>({})

  // Store state and actions / 状态和操作
  const { auditState, fetchAuditLogs, exportAuditLogs } = useSystemStore()

  // Load audit logs on mount / 组件挂载时加载审计日志
  useEffect(() => {
    fetchAuditLogs().catch((err) => {
      message.error(`加载审计日志失败: ${err.message}`)
    })
  }, [fetchAuditLogs])

  /**
   * Handle search / 处理搜索
   */
  const handleSearch = () => {
    fetchAuditLogs({
      userId: filters.userId,
      action: filters.action,
      resource: filters.resource,
      startTime: filters.dateRange?.[0]?.toISOString(),
      endTime: filters.dateRange?.[1]?.toISOString(),
    }).catch((err) => {
      message.error(`搜索失败: ${err.message}`)
    })
  }

  /**
   * Handle export / 处理导出
   */
  const handleExport = async (format: 'csv' | 'json') => {
    try {
      await exportAuditLogs({
        format,
        userId: filters.userId,
        action: filters.action,
        resource: filters.resource,
        startTime: filters.dateRange?.[0]?.toISOString(),
        endTime: filters.dateRange?.[1]?.toISOString(),
      })
      message.success(`导出${format.toUpperCase()}成功`)
    } catch (err) {
      message.error(`导出失败: ${err instanceof Error ? err.message : '未知错误'}`)
    }
  }

  /**
   * Handle table pagination / 处理表格分页
   */
  const handleTableChange = (pagination: { current?: number; pageSize?: number }) => {
    fetchAuditLogs({
      page: pagination.current,
      pageSize: pagination.pageSize,
      userId: filters.userId,
      action: filters.action,
      resource: filters.resource,
      startTime: filters.dateRange?.[0]?.toISOString(),
      endTime: filters.dateRange?.[1]?.toISOString(),
    })
  }

  /**
   * Handle reset filters / 处理重置过滤条件
   */
  const handleReset = () => {
    setFilters({})
    fetchAuditLogs()
  }

  // Export menu items / 导出菜单项
  const exportMenuItems: MenuProps['items'] = [
    {
      key: 'csv',
      label: '导出 CSV',
      onClick: () => handleExport('csv'),
    },
    {
      key: 'json',
      label: '导出 JSON',
      onClick: () => handleExport('json'),
    },
  ]

  // Table columns / 表格列定义
  const columns = [
    {
      title: '用户',
      dataIndex: 'username',
      key: 'username',
      width: 100,
    },
    {
      title: '操作',
      dataIndex: 'action',
      key: 'action',
      width: 80,
      render: (action: string) => (
        <Tag color={ACTION_COLORS[action] || 'default'}>
          {ACTION_OPTIONS.find((a) => a.value === action)?.label || action}
        </Tag>
      ),
    },
    {
      title: '资源类型',
      dataIndex: 'resource',
      key: 'resource',
      width: 100,
      render: (resource: string) =>
        RESOURCE_OPTIONS.find((r) => r.value === resource)?.label || resource,
    },
    {
      title: '资源ID',
      dataIndex: 'resource_id',
      key: 'resource_id',
      width: 120,
      ellipsis: true,
      render: (v: string | null) => v || '-',
    },
    {
      title: '请求方法',
      dataIndex: 'request_method',
      key: 'request_method',
      width: 80,
      render: (method: string) => (
        <Tag color={method === 'GET' ? 'blue' : method === 'POST' ? 'green' : 'orange'}>
          {method}
        </Tag>
      ),
    },
    {
      title: '请求路径',
      dataIndex: 'request_path',
      key: 'request_path',
      width: 200,
      ellipsis: true,
    },
    {
      title: '状态码',
      dataIndex: 'response_status',
      key: 'response_status',
      width: 80,
      render: (status: number) => (
        <Tag color={getStatusColor(status)}>{status}</Tag>
      ),
    },
    {
      title: 'IP地址',
      dataIndex: 'ip_address',
      key: 'ip_address',
      width: 120,
    },
    {
      title: '耗时(ms)',
      dataIndex: 'duration_ms',
      key: 'duration_ms',
      width: 80,
      render: (v: number) => v?.toFixed(1) || '-',
    },
    {
      title: '时间',
      dataIndex: 'timestamp',
      key: 'timestamp',
      width: 180,
      render: (v: string) => dayjs(v).format('YYYY-MM-DD HH:mm:ss'),
    },
  ]

  return (
    <Card
      title={t('menu.audit', '审计日志')}
      extra={
        <Space>
          <Input
            placeholder="搜索用户ID"
            prefix={<SearchOutlined />}
            style={{ width: 150 }}
            value={filters.userId}
            onChange={(e) => setFilters({ ...filters, userId: e.target.value })}
            allowClear
          />
          <Select
            placeholder="操作类型"
            allowClear
            style={{ width: 120 }}
            options={ACTION_OPTIONS}
            value={filters.action}
            onChange={(v) => setFilters({ ...filters, action: v })}
          />
          <Select
            placeholder="资源类型"
            allowClear
            style={{ width: 120 }}
            options={RESOURCE_OPTIONS}
            value={filters.resource}
            onChange={(v) => setFilters({ ...filters, resource: v })}
          />
          <RangePicker
            showTime
            value={filters.dateRange}
            onChange={(dates) =>
              setFilters({ ...filters, dateRange: dates as [Dayjs, Dayjs] | null })
            }
          />
          <Button icon={<FilterOutlined />} onClick={handleSearch}>
            搜索
          </Button>
          <Button onClick={handleReset}>重置</Button>
          <Button
            icon={<ReloadOutlined />}
            onClick={() => fetchAuditLogs()}
            loading={auditState.loading}
          >
            刷新
          </Button>
          <Dropdown menu={{ items: exportMenuItems }}>
            <Button icon={<DownloadOutlined />}>导出</Button>
          </Dropdown>
        </Space>
      }
    >
      <Table
        columns={columns}
        dataSource={auditState.logs}
        rowKey="id"
        loading={auditState.loading}
        pagination={{
          current: auditState.page,
          pageSize: auditState.pageSize,
          total: auditState.total,
          showSizeChanger: true,
          showQuickJumper: true,
          showTotal: (total) => `共 ${total} 条`,
        }}
        onChange={handleTableChange}
        scroll={{ x: 1400 }}
        size="small"
      />
    </Card>
  )
}
