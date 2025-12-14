/**
 * Model Deployment Page / 模型部署页面
 */
import { Card, Table, Tag, Button, Space, Badge } from 'antd'
import { RocketOutlined, StopOutlined, ReloadOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { colors } from '@/theme'

export default function ModelDeployment() {
  const { t } = useTranslation()

  const deployments = [
    { id: '1', model_name: 'LSTM-v1.2', status: 'running', endpoint: '/api/v1/models/lstm-v1/predict', qps: 120, latency: 45 },
    { id: '2', model_name: 'Transformer-v2.0', status: 'running', endpoint: '/api/v1/models/transformer-v2/predict', qps: 85, latency: 78 },
    { id: '3', model_name: 'LightGBM-v1.0', status: 'stopped', endpoint: '-', qps: 0, latency: 0 },
  ]

  const columns = [
    { title: '模型', dataIndex: 'model_name', key: 'model_name' },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => status === 'running'
        ? <Badge status="success" text="运行中" />
        : <Badge status="default" text="已停止" />,
    },
    { title: '端点', dataIndex: 'endpoint', key: 'endpoint', render: (v: string) => <code>{v}</code> },
    { title: 'QPS', dataIndex: 'qps', key: 'qps', render: (v: number) => <span style={{ color: colors.primary }}>{v}</span> },
    { title: '延迟(ms)', dataIndex: 'latency', key: 'latency' },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: { status: string }) => (
        <Space>
          {record.status === 'running' ? (
            <Button size="small" danger icon={<StopOutlined />}>停止</Button>
          ) : (
            <Button size="small" type="primary" icon={<RocketOutlined />}>启动</Button>
          )}
          <Button size="small" icon={<ReloadOutlined />}>重启</Button>
        </Space>
      ),
    },
  ]

  return (
    <Card title={t('menu.modelDeployment', '模型部署')}>
      <Table columns={columns} dataSource={deployments} rowKey="id" />
    </Card>
  )
}
