/**
 * Performance Page / 性能监控页面
 */
import { Card, Row, Col, Statistic, Table } from 'antd'
import { useTranslation } from 'react-i18next'
import { colors } from '@/theme'

export default function Performance() {
  const { t } = useTranslation()

  const endpoints = [
    { endpoint: '/api/v1/data/ohlcv', qps: 450, latency_p50: 23, latency_p99: 89, error_rate: 0.01 },
    { endpoint: '/api/v1/trading/orders', qps: 120, latency_p50: 45, latency_p99: 156, error_rate: 0.02 },
    { endpoint: '/api/v1/models/predict', qps: 85, latency_p50: 78, latency_p99: 234, error_rate: 0.005 },
    { endpoint: '/api/v1/strategies', qps: 35, latency_p50: 34, latency_p99: 112, error_rate: 0.01 },
  ]

  const columns = [
    { title: '端点', dataIndex: 'endpoint', key: 'endpoint', render: (v: string) => <code>{v}</code> },
    { title: 'QPS', dataIndex: 'qps', key: 'qps', render: (v: number) => <span style={{ color: colors.primary }}>{v}</span> },
    { title: 'P50延迟(ms)', dataIndex: 'latency_p50', key: 'latency_p50' },
    { title: 'P99延迟(ms)', dataIndex: 'latency_p99', key: 'latency_p99', render: (v: number) => <span style={{ color: v > 200 ? colors.warning : colors.textPrimary }}>{v}</span> },
    { title: '错误率', dataIndex: 'error_rate', key: 'error_rate', render: (v: number) => `${(v * 100).toFixed(2)}%` },
  ]

  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col span={6}><Card><Statistic title="总QPS" value={690} valueStyle={{ color: colors.primary }} /></Card></Col>
        <Col span={6}><Card><Statistic title="平均延迟" value={45} suffix="ms" /></Card></Col>
        <Col span={6}><Card><Statistic title="P99延迟" value={156} suffix="ms" valueStyle={{ color: colors.warning }} /></Card></Col>
        <Col span={6}><Card><Statistic title="错误率" value={0.012} precision={3} suffix="%" valueStyle={{ color: colors.success }} /></Card></Col>
      </Row>
      <Card title={t('menu.performance', '端点性能')} style={{ marginTop: 16 }}>
        <Table columns={columns} dataSource={endpoints} rowKey="endpoint" pagination={false} />
      </Card>
    </div>
  )
}
