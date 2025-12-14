/**
 * Strategy List Page / 策略列表页面
 */
import { useState, useEffect } from 'react'
import { Card, Table, Tag, Button, Space, Select } from 'antd'
import { PlusOutlined, PlayCircleOutlined, EditOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import type { Strategy } from '@/types/models'
import { StrategyStatus } from '@/types/enums'
import * as strategiesApi from '@/api/strategies'
import { showError } from '@/utils/errorHandler'

const statusColors: Record<StrategyStatus, string> = {
  [StrategyStatus.DRAFT]: 'default',
  [StrategyStatus.SIMULATION]: 'processing',
  [StrategyStatus.SHADOW]: 'warning',
  [StrategyStatus.LIVE]: 'success',
  [StrategyStatus.PAUSED]: 'orange',
  [StrategyStatus.STOPPED]: 'error',
}

export default function StrategyList() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const [strategies, setStrategies] = useState<Strategy[]>([])
  const [loading, setLoading] = useState(false)
  const [statusFilter, setStatusFilter] = useState<StrategyStatus | undefined>()

  const fetchStrategies = async () => {
    setLoading(true)
    try {
      const data = await strategiesApi.getStrategies(1, 20, statusFilter)
      setStrategies(data.items)
    } catch (err) {
      showError(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchStrategies() }, [statusFilter])

  const columns = [
    { title: '策略名称', dataIndex: 'name', key: 'name' },
    { title: '描述', dataIndex: 'description', key: 'description', ellipsis: true },
    { title: '版本', dataIndex: 'version', key: 'version', render: (v: string) => <Tag>{v}</Tag> },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: StrategyStatus) => <Tag color={statusColors[status]}>{status}</Tag>,
    },
    { title: '标的数', dataIndex: 'symbols', key: 'symbols', render: (s: string[]) => s?.length || 0 },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: Strategy) => (
        <Space>
          <Button size="small" icon={<EditOutlined />} onClick={() => navigate(`/strategies/${record.id}/config`)}>配置</Button>
          <Button size="small" icon={<PlayCircleOutlined />} onClick={() => navigate(`/backtest/create?strategy=${record.id}`)}>回测</Button>
        </Space>
      ),
    },
  ]

  return (
    <Card
      title={t('menu.strategyList', '策略列表')}
      extra={
        <Space>
          <Select placeholder="状态" allowClear style={{ width: 120 }} value={statusFilter} onChange={setStatusFilter}
            options={Object.values(StrategyStatus).map(s => ({ value: s, label: s }))} />
          <Button type="primary" icon={<PlusOutlined />} onClick={() => navigate('/strategies/create')}>新建策略</Button>
        </Space>
      }
    >
      <Table columns={columns} dataSource={strategies} loading={loading} rowKey="id" />
    </Card>
  )
}
