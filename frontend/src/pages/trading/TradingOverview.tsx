/**
 * Trading Overview Page / 交易概览页面
 */
import { useEffect } from 'react'
import { Card, Row, Col, Statistic, Table, Tag } from 'antd'
import { ArrowUpOutlined, ArrowDownOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useTradingStore } from '@/stores/tradingStore'
import { colors } from '@/theme'

export default function TradingOverview() {
  const { t } = useTranslation()
  const { positions, orders, fetchPositions, fetchOrders } = useTradingStore()

  useEffect(() => {
    fetchPositions()
    fetchOrders({ page: 1, page_size: 10 })
  }, [])

  const todayPnl = 12580.5
  const totalValue = 1258000

  const positionColumns = [
    { title: '标的', dataIndex: 'symbol', key: 'symbol' },
    { title: '数量', dataIndex: 'quantity', key: 'quantity' },
    { title: '成本', dataIndex: 'avg_cost', key: 'avg_cost', render: (v: number) => v.toFixed(2) },
    { title: '市值', dataIndex: 'market_value', key: 'market_value', render: (v: number) => v.toFixed(2) },
    {
      title: '盈亏',
      dataIndex: 'unrealized_pnl',
      key: 'unrealized_pnl',
      render: (v: number) => <span style={{ color: v >= 0 ? colors.up : colors.down }}>{v >= 0 ? '+' : ''}{v.toFixed(2)}</span>,
    },
  ]

  const orderColumns = [
    { title: '标的', dataIndex: 'symbol', key: 'symbol' },
    { title: '方向', dataIndex: 'side', key: 'side', render: (v: string) => <Tag color={v === 'buy' ? 'red' : 'green'}>{v === 'buy' ? '买入' : '卖出'}</Tag> },
    { title: '数量', dataIndex: 'quantity', key: 'quantity' },
    { title: '状态', dataIndex: 'status', key: 'status', render: (v: string) => <Tag>{v}</Tag> },
  ]

  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col span={6}>
          <Card><Statistic title="今日盈亏" value={todayPnl} precision={2} valueStyle={{ color: todayPnl >= 0 ? colors.up : colors.down }} prefix={todayPnl >= 0 ? <ArrowUpOutlined /> : <ArrowDownOutlined />} suffix="¥" /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="总资产" value={totalValue} precision={2} suffix="¥" /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="持仓数" value={positions.length} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="今日订单" value={orders.length} /></Card>
        </Col>
      </Row>
      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col span={12}>
          <Card title="持仓汇总">
            <Table columns={positionColumns} dataSource={positions} rowKey="id" pagination={false} size="small" />
          </Card>
        </Col>
        <Col span={12}>
          <Card title="最近订单">
            <Table columns={orderColumns} dataSource={orders.slice(0, 5)} rowKey="id" pagination={false} size="small" />
          </Card>
        </Col>
      </Row>
    </div>
  )
}
