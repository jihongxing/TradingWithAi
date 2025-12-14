/**
 * Risk Events Page / 风控事件页面
 */
import { useEffect } from 'react'
import { Card, Table, Tag, Button, Space, Select } from 'antd'
import { CheckOutlined, ReloadOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useRiskStore } from '@/stores/riskStore'
import { RiskLevel } from '@/types/enums'
import type { RiskEvent } from '@/types/models'
import { colors } from '@/theme'

const levelColors: Record<RiskLevel, string> = {
  [RiskLevel.LOW]: 'default',
  [RiskLevel.MEDIUM]: 'warning',
  [RiskLevel.HIGH]: 'orange',
  [RiskLevel.CRITICAL]: 'error',
}

export default function RiskEvents() {
  const { t } = useTranslation()
  const { events, fetchEvents, acknowledgeEvent, isLoading } = useRiskStore()

  useEffect(() => { fetchEvents() }, [])

  const handleAcknowledge = async (id: string) => {
    await acknowledgeEvent(id)
  }

  const columns = [
    { title: '规则', dataIndex: 'rule_name', key: 'rule_name' },
    { title: '级别', dataIndex: 'level', key: 'level', render: (level: RiskLevel) => <Tag color={levelColors[level]}>{level}</Tag> },
    { title: '消息', dataIndex: 'message', key: 'message', ellipsis: true },
    { title: '时间', dataIndex: 'created_at', key: 'created_at' },
    {
      title: '状态',
      dataIndex: 'acknowledged',
      key: 'acknowledged',
      render: (ack: boolean) => ack ? <Tag color="success">已确认</Tag> : <Tag color="warning">待处理</Tag>,
    },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: RiskEvent) => (
        <Space>
          {!record.acknowledged && (
            <Button size="small" icon={<CheckOutlined />} onClick={() => handleAcknowledge(record.id)}>确认</Button>
          )}
        </Space>
      ),
    },
  ]

  return (
    <Card
      title={t('menu.riskEvents', '风控事件')}
      extra={
        <Space>
          <Select placeholder="级别" allowClear style={{ width: 120 }} options={Object.values(RiskLevel).map(l => ({ value: l, label: l }))} />
          <Button icon={<ReloadOutlined />} onClick={() => fetchEvents()}>刷新</Button>
        </Space>
      }
    >
      <Table columns={columns} dataSource={events} loading={isLoading} rowKey="id" />
    </Card>
  )
}
