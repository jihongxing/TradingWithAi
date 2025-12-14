/**
 * Data Quality Page / 数据质量页面
 */
import { Card, Row, Col, Statistic, Progress, Table } from 'antd'
import { CheckCircleOutlined, WarningOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { colors } from '@/theme'

export default function DataQuality() {
  const { t } = useTranslation()

  const qualityMetrics = [
    { symbol: 'AAPL', completeness: 99.8, freshness: '1分钟前', anomalies: 0 },
    { symbol: '000001.SZ', completeness: 98.5, freshness: '5分钟前', anomalies: 2 },
    { symbol: '600000.SH', completeness: 100, freshness: '1分钟前', anomalies: 0 },
  ]

  const columns = [
    { title: '标的', dataIndex: 'symbol', key: 'symbol' },
    {
      title: '完整性',
      dataIndex: 'completeness',
      key: 'completeness',
      render: (v: number) => <Progress percent={v} size="small" status={v >= 99 ? 'success' : 'normal'} />,
    },
    { title: '新鲜度', dataIndex: 'freshness', key: 'freshness' },
    {
      title: '异常值',
      dataIndex: 'anomalies',
      key: 'anomalies',
      render: (v: number) => v === 0
        ? <span style={{ color: colors.success }}><CheckCircleOutlined /> 无</span>
        : <span style={{ color: colors.warning }}><WarningOutlined /> {v}个</span>,
    },
  ]

  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col span={6}>
          <Card><Statistic title="数据完整性" value={99.2} suffix="%" valueStyle={{ color: colors.success }} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="数据新鲜度" value="实时" valueStyle={{ color: colors.success }} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="异常数据" value={2} suffix="条" valueStyle={{ color: colors.warning }} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="数据源状态" value="正常" valueStyle={{ color: colors.success }} /></Card>
        </Col>
      </Row>
      <Card title={t('menu.dataQuality', '数据质量')} style={{ marginTop: 16 }}>
        <Table columns={columns} dataSource={qualityMetrics} rowKey="symbol" pagination={false} />
      </Card>
    </div>
  )
}
