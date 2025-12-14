/**
 * Backtest List Page / 回测列表页面
 * 显示所有回测任务列表，连接后端API
 * Display all backtest tasks, connected to backend API
 */
import { useState, useEffect } from 'react'
import { 
  Card, Table, Tag, Button, Space, Input, Select, 
  Popconfirm, message, Tooltip 
} from 'antd'
import { 
  PlusOutlined, ReloadOutlined, DeleteOutlined, EyeOutlined, 
  PlayCircleOutlined, SearchOutlined 
} from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import type { ColumnsType } from 'antd/es/table'
import dayjs from 'dayjs'
import * as backtestsApi from '@/api/backtests'
import type { BacktestResult, BacktestStatus } from '@/api/backtests'
import { showError } from '@/utils/errorHandler'

// 状态标签配置 / Status tag configuration
const statusTagConfig: Record<BacktestStatus, { color: string; text: string }> = {
  pending: { color: 'default', text: '等待中' },
  running: { color: 'processing', text: '运行中' },
  completed: { color: 'success', text: '已完成' },
  failed: { color: 'error', text: '失败' },
  cancelled: { color: 'warning', text: '已取消' },
}

export default function BacktestList() {
  const navigate = useNavigate()
  
  // 状态 / State
  const [backtests, setBacktests] = useState<BacktestResult[]>([])
  const [loading, setLoading] = useState(false)
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  
  // 筛选条件 / Filter conditions
  const [strategyFilter, setStrategyFilter] = useState<string>('')
  const [statusFilter, setStatusFilter] = useState<BacktestStatus | undefined>()

  /**
   * 加载回测列表 / Load backtest list
   */
  const loadBacktests = async () => {
    setLoading(true)
    try {
      const response = await backtestsApi.listBacktests({
        strategy_id: strategyFilter || undefined,
        status: statusFilter,
        page,
        page_size: pageSize,
      })
      setBacktests(response.items)
      setTotal(response.total)
    } catch (err) {
      showError(err)
    } finally {
      setLoading(false)
    }
  }

  // 初始加载和筛选变化时重新加载 / Reload on initial and filter change
  useEffect(() => {
    loadBacktests()
  }, [page, pageSize, strategyFilter, statusFilter])

  /**
   * 删除回测 / Delete backtest
   */
  const handleDelete = async (id: string) => {
    try {
      await backtestsApi.deleteBacktest(id)
      message.success('删除成功 / Deleted successfully')
      loadBacktests()
    } catch (err) {
      showError(err)
    }
  }

  /**
   * 复现回测 / Reproduce backtest
   */
  const handleReproduce = async (id: string) => {
    try {
      const result = await backtestsApi.reproduceBacktest(id)
      message.success('回测复现任务已提交 / Backtest reproduction submitted')
      navigate(`/backtest/progress/${result.backtest_id}`)
    } catch (err) {
      showError(err)
    }
  }

  // 表格列定义 / Table column definitions
  const columns: ColumnsType<BacktestResult> = [
    {
      title: '回测ID / Backtest ID',
      dataIndex: 'backtest_id',
      key: 'backtest_id',
      width: 120,
      render: (id: string) => (
        <Tooltip title={id}>
          <span style={{ fontFamily: 'monospace' }}>{id.slice(0, 8)}...</span>
        </Tooltip>
      ),
    },
    {
      title: '策略ID / Strategy ID',
      dataIndex: 'strategy_id',
      key: 'strategy_id',
      width: 150,
      ellipsis: true,
    },
    {
      title: '标的 / Symbols',
      dataIndex: 'symbols',
      key: 'symbols',
      width: 150,
      render: (symbols: string[]) => (
        <Tooltip title={symbols.join(', ')}>
          <span>{symbols.slice(0, 2).join(', ')}{symbols.length > 2 ? '...' : ''}</span>
        </Tooltip>
      ),
    },
    {
      title: '回测区间 / Period',
      key: 'period',
      width: 200,
      render: (_, record) => (
        <span>
          {dayjs(record.start_date).format('YYYY-MM-DD')} ~ {dayjs(record.end_date).format('YYYY-MM-DD')}
        </span>
      ),
    },
    {
      title: '状态 / Status',
      dataIndex: 'status',
      key: 'status',
      width: 100,
      render: (status: BacktestStatus) => (
        <Tag color={statusTagConfig[status].color}>
          {statusTagConfig[status].text}
        </Tag>
      ),
    },
    {
      title: '总收益 / Return',
      key: 'return',
      width: 100,
      render: (_, record) => {
        if (!record.metrics) return '-'
        const ret = record.metrics.total_return * 100
        return (
          <span style={{ color: ret >= 0 ? '#52c41a' : '#ff4d4f' }}>
            {ret >= 0 ? '+' : ''}{ret.toFixed(2)}%
          </span>
        )
      },
    },
    {
      title: '夏普比率 / Sharpe',
      key: 'sharpe',
      width: 100,
      render: (_, record) => record.metrics?.sharpe_ratio?.toFixed(2) ?? '-',
    },
    {
      title: '创建时间 / Created',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 160,
      render: (time: string) => dayjs(time).format('YYYY-MM-DD HH:mm'),
    },
    {
      title: '操作 / Actions',
      key: 'actions',
      width: 180,
      fixed: 'right',
      render: (_, record) => (
        <Space size="small">
          {record.status === 'running' ? (
            <Button 
              type="link" 
              size="small" 
              icon={<EyeOutlined />}
              onClick={() => navigate(`/backtest/progress/${record.backtest_id}`)}
            >
              进度
            </Button>
          ) : record.status === 'completed' ? (
            <Button 
              type="link" 
              size="small" 
              icon={<EyeOutlined />}
              onClick={() => navigate(`/backtest/result/${record.backtest_id}`)}
            >
              结果
            </Button>
          ) : null}
          
          {record.status === 'completed' && (
            <Button 
              type="link" 
              size="small" 
              icon={<PlayCircleOutlined />}
              onClick={() => handleReproduce(record.backtest_id)}
            >
              复现
            </Button>
          )}
          
          <Popconfirm
            title="确定删除此回测？/ Delete this backtest?"
            onConfirm={() => handleDelete(record.backtest_id)}
            okText="确定"
            cancelText="取消"
          >
            <Button type="link" size="small" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      {/* 筛选条件 / Filter conditions */}
      <Card style={{ marginBottom: 16 }}>
        <Space wrap>
          <Input
            placeholder="策略ID / Strategy ID"
            value={strategyFilter}
            onChange={e => setStrategyFilter(e.target.value)}
            style={{ width: 200 }}
            allowClear
            prefix={<SearchOutlined />}
          />
          <Select
            placeholder="状态 / Status"
            value={statusFilter}
            onChange={setStatusFilter}
            style={{ width: 150 }}
            allowClear
            options={[
              { value: 'pending', label: '等待中' },
              { value: 'running', label: '运行中' },
              { value: 'completed', label: '已完成' },
              { value: 'failed', label: '失败' },
              { value: 'cancelled', label: '已取消' },
            ]}
          />
          <Button icon={<ReloadOutlined />} onClick={loadBacktests} loading={loading}>
            刷新 / Refresh
          </Button>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => navigate('/backtest/create')}>
            创建回测 / Create
          </Button>
        </Space>
      </Card>

      {/* 回测列表表格 / Backtest list table */}
      <Card>
        <Table
          columns={columns}
          dataSource={backtests}
          rowKey="backtest_id"
          loading={loading}
          scroll={{ x: 1400 }}
          pagination={{
            current: page,
            pageSize,
            total,
            showSizeChanger: true,
            showQuickJumper: true,
            showTotal: (total) => `共 ${total} 条 / Total ${total}`,
            onChange: (p, ps) => {
              setPage(p)
              setPageSize(ps)
            },
          }}
        />
      </Card>
    </div>
  )
}
