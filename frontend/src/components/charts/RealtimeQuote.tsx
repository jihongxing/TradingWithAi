/**
 * Realtime Quote Component / 实时行情组件
 */
import { memo } from 'react'
import { Card, Statistic, Row, Col } from 'antd'
import { ArrowUpOutlined, ArrowDownOutlined } from '@ant-design/icons'
import { colors } from '@/theme'

interface RealtimeQuoteProps {
  symbol: string
  name?: string
  price: number
  change: number
  changePct: number
  volume?: number
  high?: number
  low?: number
}

/**
 * Realtime Quote Component / 实时行情组件
 */
function RealtimeQuote({
  symbol,
  name,
  price,
  change,
  changePct,
  volume,
  high,
  low,
}: RealtimeQuoteProps) {
  const isUp = change >= 0
  const color = isUp ? colors.up : colors.down
  const Icon = isUp ? ArrowUpOutlined : ArrowDownOutlined

  return (
    <Card size="small">
      <Row gutter={16} align="middle">
        <Col span={6}>
          <div style={{ fontWeight: 'bold', fontSize: 16 }}>{symbol}</div>
          {name && <div style={{ color: colors.textSecondary, fontSize: 12 }}>{name}</div>}
        </Col>
        <Col span={6}>
          <Statistic
            value={price}
            precision={2}
            valueStyle={{ color, fontSize: 20 }}
          />
        </Col>
        <Col span={6}>
          <Statistic
            value={change}
            precision={2}
            valueStyle={{ color, fontSize: 14 }}
            prefix={<Icon />}
          />
          <div style={{ color, fontSize: 12 }}>
            {isUp ? '+' : ''}{changePct.toFixed(2)}%
          </div>
        </Col>
        <Col span={6}>
          {volume !== undefined && (
            <div style={{ fontSize: 12, color: colors.textSecondary }}>
              成交量: {(volume / 10000).toFixed(0)}万
            </div>
          )}
          {high !== undefined && low !== undefined && (
            <div style={{ fontSize: 12, color: colors.textSecondary }}>
              {low.toFixed(2)} - {high.toFixed(2)}
            </div>
          )}
        </Col>
      </Row>
    </Card>
  )
}

export default memo(RealtimeQuote)
