/**
 * Alerts Page / 告警管理页面
 */
import { Card, Table, Tag, Button, Space, Select } from 'antd'
import { CheckOutlined, ReloadOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { AlertSeverity } from '@/types/enums'

const severityColors: Record<AlertSeverity, string> = {
  [AlertSeverity.INFO]: 'blue',
  [AlertSeverity.WARNING]: 'warning',
  [AlertSeverity.ERROR]: 'error',
  [AlertSeverity.CRITICAL]: 'magenta',
}

export default function Alerts() {
  const { t } = useTranslation()

  const alerts = [
    { id: '1', title: 'API延迟升高', message: 'API平均延迟超过100ms', severity: AlertSeverity.WARNING, source: 'API Server', acknowledged: false, created_at: '2024-01-15 10:30:00' },
    { id: '2', title: '磁盘空间不足', message: '磁盘使用率超过80%', severity: AlertSeverity.ERROR, source: 'System', acknowledged: false, created_at: '2024-01-15 10:25:00' },
    { id: '3', title: '数据同步完成', message: '日线数据同步完成', severity: AlertSeverity.INFO, source: 'Data Service', acknowledged: true, created_at: '2024-01-15 10:00:00' },
  ]

  const columns = [
    { title: '标题', dataIndex: 'title', key: 'title' },
    { title: '消息', dataIndex: 'message', key: 'message', ellipsis: true },
    { title: '级别', dataIndex: 'severity', key: 'severity', render: (v: AlertSeverity) => <Tag color={severityColors[v]}>{v}</Tag> },
    { title: '来源', dataIndex: 'source', key: 'source' },
    { title: '状态', dataIndex: 'acknowledged', key: 'acknowledged', render: (v: boolean) => v ? <Tag color="success">已确认</Tag> : <Tag color="warning">待处理</Tag> },
    { title: '时间', dataIndex: 'created_at', key: 'created_at' },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: { acknowledged: boolean }) => (
        <Space>
          {!record.acknowledged && <Button size="small" icon={<CheckOutlined />}>确认</Button>}
        </Space>
      ),
    },
  ]

  return (
    <Card
      title={t('menu.alerts', '告警管理')}
      extra={
        <Space>
          <Select placeholder="级别" allowClear style={{ width: 120 }} options={Object.values(AlertSeverity).map(s => ({ value: s, label: s }))} />
          <Button icon={<ReloadOutlined />}>刷新</Button>
        </Space>
      }
    >
      <Table columns={columns} dataSource={alerts} rowKey="id" />
    </Card>
  )
}
