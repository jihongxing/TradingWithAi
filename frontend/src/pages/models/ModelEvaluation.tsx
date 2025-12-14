/**
 * Model Evaluation Page / 模型评估页面
 */
import { Card, Row, Col, Statistic, Table, Tag } from 'antd'
import { useTranslation } from 'react-i18next'
import { colors } from '@/theme'

export default function ModelEvaluation() {
  const { t } = useTranslation()

  const metrics = {
    accuracy: 0.856,
    precision: 0.823,
    recall: 0.891,
    f1_score: 0.856,
    auc: 0.912,
  }

  const featureImportance = [
    { feature: 'close_ma_5', importance: 0.156 },
    { feature: 'volume_ratio', importance: 0.134 },
    { feature: 'rsi_14', importance: 0.098 },
    { feature: 'macd_signal', importance: 0.087 },
    { feature: 'bollinger_width', importance: 0.076 },
  ]

  const columns = [
    { title: '特征', dataIndex: 'feature', key: 'feature' },
    {
      title: '重要性',
      dataIndex: 'importance',
      key: 'importance',
      render: (v: number) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <div style={{ width: 100, height: 8, background: colors.bgTertiary, borderRadius: 4 }}>
            <div style={{ width: `${v * 100}%`, height: '100%', background: colors.primary, borderRadius: 4 }} />
          </div>
          <span>{(v * 100).toFixed(1)}%</span>
        </div>
      ),
    },
  ]

  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col span={4}><Card><Statistic title="准确率" value={metrics.accuracy * 100} precision={1} suffix="%" valueStyle={{ color: colors.success }} /></Card></Col>
        <Col span={4}><Card><Statistic title="精确率" value={metrics.precision * 100} precision={1} suffix="%" /></Card></Col>
        <Col span={4}><Card><Statistic title="召回率" value={metrics.recall * 100} precision={1} suffix="%" /></Card></Col>
        <Col span={4}><Card><Statistic title="F1分数" value={metrics.f1_score * 100} precision={1} suffix="%" /></Card></Col>
        <Col span={4}><Card><Statistic title="AUC" value={metrics.auc * 100} precision={1} suffix="%" valueStyle={{ color: colors.success }} /></Card></Col>
      </Row>
      <Card title={t('menu.modelEvaluation', '特征重要性')} style={{ marginTop: 16 }}>
        <Table columns={columns} dataSource={featureImportance} rowKey="feature" pagination={false} />
      </Card>
    </div>
  )
}
