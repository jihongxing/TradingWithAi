/**
 * Dashboard Page / 仪表盘页面
 */
import { Row, Col, Card, Statistic, Typography } from 'antd'
import {
  ArrowUpOutlined,
  ArrowDownOutlined,
  DollarOutlined,
  LineChartOutlined,
  SwapOutlined,
  SafetyOutlined,
} from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { colors } from '@/theme'

const { Title } = Typography

/**
 * Dashboard Page Component / 仪表盘页面组件
 */
export default function Dashboard() {
  const { t } = useTranslation()

  return (
    <div>
      <Title level={4} style={{ marginBottom: 24 }}>
        {t('menu.dashboard', '仪表盘')}
      </Title>

      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="今日盈亏"
              value={12580.5}
              precision={2}
              valueStyle={{ color: colors.up }}
              prefix={<ArrowUpOutlined />}
              suffix="¥"
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="总资产"
              value={1258000}
              precision={2}
              prefix={<DollarOutlined />}
              suffix="¥"
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="活跃策略"
              value={5}
              prefix={<LineChartOutlined />}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="今日交易"
              value={23}
              prefix={<SwapOutlined />}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} lg={16}>
          <Card title="资金曲线" style={{ height: 400 }}>
            <div style={{ height: 320, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              图表区域
            </div>
          </Card>
        </Col>
        <Col xs={24} lg={8}>
          <Card title="风控状态" style={{ height: 400 }}>
            <Statistic
              title="当前回撤"
              value={-2.5}
              precision={2}
              valueStyle={{ color: colors.down }}
              prefix={<ArrowDownOutlined />}
              suffix="%"
            />
            <Statistic
              title="风控状态"
              value="正常"
              prefix={<SafetyOutlined />}
              valueStyle={{ color: colors.success }}
              style={{ marginTop: 24 }}
            />
          </Card>
        </Col>
      </Row>
    </div>
  )
}
