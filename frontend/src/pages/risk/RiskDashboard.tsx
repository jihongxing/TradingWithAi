/**
 * Risk Dashboard Page / 风控面板页面
 */
import { useEffect } from 'react'
import { Card, Row, Col, Statistic, Progress, Alert, Badge } from 'antd'
import { WarningOutlined, CheckCircleOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useRiskStore } from '@/stores/riskStore'
import { colors } from '@/theme'

export default function RiskDashboard() {
  const { t } = useTranslation()
  const { metrics, circuitBreaker, fetchMetrics, fetchCircuitBreakerStatus } = useRiskStore()

  useEffect(() => {
    fetchMetrics()
    fetchCircuitBreakerStatus()
  }, [])

  const getStatusColor = (value: number, warning: number, critical: number) => {
    if (value >= critical) return colors.error
    if (value >= warning) return colors.warning
    return colors.success
  }

  return (
    <div>
      {circuitBreaker?.is_active && (
        <Alert
          message="熔断触发"
          description={`原因: ${circuitBreaker.reason || '未知'}`}
          type="error"
          showIcon
          icon={<WarningOutlined />}
          style={{ marginBottom: 16 }}
        />
      )}

      <Row gutter={[16, 16]}>
        <Col span={6}>
          <Card>
            <Statistic title="总仓位" value={metrics?.total_position_value || 0} precision={0} suffix="¥" />
            <Progress percent={metrics?.max_position_pct ? metrics.max_position_pct * 100 : 0} strokeColor={getStatusColor(metrics?.max_position_pct || 0, 0.7, 0.9)} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="当前回撤" value={metrics?.current_drawdown ? metrics.current_drawdown * 100 : 0} precision={2} suffix="%" valueStyle={{ color: getStatusColor(Math.abs(metrics?.current_drawdown || 0), 0.05, 0.1) }} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="今日交易次数" value={metrics?.daily_trades || 0} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="今日盈亏" value={metrics?.daily_pnl || 0} precision={2} suffix="¥" valueStyle={{ color: (metrics?.daily_pnl || 0) >= 0 ? colors.up : colors.down }} />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col span={8}>
          <Card title="VaR (95%)">
            <Statistic value={metrics?.var_95 || 0} precision={2} suffix="¥" />
          </Card>
        </Col>
        <Col span={8}>
          <Card title="集中度 (Top5)">
            <Progress type="circle" percent={metrics?.concentration_top5 ? metrics.concentration_top5 * 100 : 0} strokeColor={getStatusColor(metrics?.concentration_top5 || 0, 0.5, 0.7)} />
          </Card>
        </Col>
        <Col span={8}>
          <Card title="系统状态">
            {circuitBreaker?.is_active ? (
              <Badge status="error" text="熔断中" />
            ) : (
              <Badge status="success" text={<span><CheckCircleOutlined /> 正常运行</span>} />
            )}
          </Card>
        </Col>
      </Row>
    </div>
  )
}
