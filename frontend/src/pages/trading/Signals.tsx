/**
 * Signals Page / 信号监控页面
 */
import { useEffect } from 'react'
import { Card, Table, Tag, Button, Space, Badge } from 'antd'
import { PlayCircleOutlined, ReloadOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useTradingStore } from '@/stores/tradingStore'
import type { Signal } from '@/types/models'
import { colors } from '@/theme'

export default function Signals() {
  const { t } = useTranslation()
  const { signals, fetchSignals, executeSignal, isLoading } = useTradingStore()

  useEffect(() => { fetchSignals() }, [])

  const handleExecute = async (id: string) => {
    await executeSignal(id)
  }

  const columns = [
    { title: '策略', dataIndex: 'strategy_id', key: 'strategy_id', width: 100, ellipsis: true },
    { title: '标的', dataIndex: 'symbol', key: 'symbol' },
    { title: '方向', dataIndex: 'side', key: 'side', render: (v: string) => <Tag color={v === 'buy' ? 'red' : 'green'}>{v === 'buy' ? '买入' : '卖出'}</Tag> },
    {
      title: '强度',
      dataIndex: 'strength',
      key: 'strength',
      render: (v: number) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{ width: 60, height: 6, background: colors.bgTertiary, borderRadius: 3 }}>
            <div style={{ width: `${v * 100}%`, height: '100%', background: v > 0.7 ? colors.success : colors.warning, borderRadius: 3 }} />
          </div>
          <span>{(v * 100).toFixed(0)}%</span>
        </div>
      ),
    },
    { title: '价格', dataIndex: 'price', key: 'price', render: (v: number) => v.toFixed(2) },
    { title: '原因', dataIndex: 'reason', key: 'reason', ellipsis: true },
    {
      title: '状态',
      dataIndex: 'executed',
      key: 'executed',
      render: (executed: boolean) => executed ? <Badge status="success" text="已执行" /> : <Badge status="processing" text="待执行" />,
    },
    { title: '时间', dataIndex: 'created_at', key: 'created_at' },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: Signal) => (
        <Space>
          {!record.executed && (
            <Button size="small" type="primary" icon={<PlayCircleOutlined />} onClick={() => handleExecute(record.id)}>执行</Button>
          )}
        </Space>
      ),
    },
  ]

  return (
    <Card
      title={t('menu.signals', '信号监控')}
      extra={<Button icon={<ReloadOutlined />} onClick={() => fetchSignals()}>刷新</Button>}
    >
      <Table columns={columns} dataSource={signals} loading={isLoading} rowKey="id" />
    </Card>
  )
}
