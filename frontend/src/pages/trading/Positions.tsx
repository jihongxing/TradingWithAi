/**
 * Positions Page / 持仓管理页面
 */
import { useEffect } from 'react'
import { Card, Table, Button, Space, Popconfirm, Row, Col } from 'antd'
import { CloseCircleOutlined, ReloadOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useTradingStore } from '@/stores/tradingStore'
import type { Position } from '@/types/models'
import { colors } from '@/theme'

export default function Positions() {
  const { t } = useTranslation()
  const { positions, fetchPositions, closePosition, isLoading } = useTradingStore()

  useEffect(() => { fetchPositions() }, [])

  const handleClose = async (id: string) => {
    await closePosition(id)
  }

  const columns = [
    { title: '标的', dataIndex: 'symbol', key: 'symbol' },
    { title: '数量', dataIndex: 'quantity', key: 'quantity' },
    { title: '成本价', dataIndex: 'avg_cost', key: 'avg_cost', render: (v: number) => v.toFixed(2) },
    { title: '市值', dataIndex: 'market_value', key: 'market_value', render: (v: number) => v.toFixed(2) },
    {
      title: '浮动盈亏',
      dataIndex: 'unrealized_pnl',
      key: 'unrealized_pnl',
      render: (v: number) => <span style={{ color: v >= 0 ? colors.up : colors.down }}>{v >= 0 ? '+' : ''}{v.toFixed(2)}</span>,
    },
    {
      title: '盈亏比例',
      dataIndex: 'unrealized_pnl_pct',
      key: 'unrealized_pnl_pct',
      render: (v: number) => <span style={{ color: v >= 0 ? colors.up : colors.down }}>{v >= 0 ? '+' : ''}{(v * 100).toFixed(2)}%</span>,
    },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: Position) => (
        <Space>
          <Popconfirm title="确定要平仓吗？" onConfirm={() => handleClose(record.id)}>
            <Button size="small" danger icon={<CloseCircleOutlined />}>平仓</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  const totalValue = positions.reduce((sum, p) => sum + p.market_value, 0)
  const totalPnl = positions.reduce((sum, p) => sum + p.unrealized_pnl, 0)

  return (
    <div>
      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col span={8}><Card><div style={{ fontSize: 14, color: colors.textSecondary }}>总市值</div><div style={{ fontSize: 24 }}>¥{totalValue.toFixed(2)}</div></Card></Col>
        <Col span={8}><Card><div style={{ fontSize: 14, color: colors.textSecondary }}>总盈亏</div><div style={{ fontSize: 24, color: totalPnl >= 0 ? colors.up : colors.down }}>{totalPnl >= 0 ? '+' : ''}¥{totalPnl.toFixed(2)}</div></Card></Col>
        <Col span={8}><Card><div style={{ fontSize: 14, color: colors.textSecondary }}>持仓数</div><div style={{ fontSize: 24 }}>{positions.length}</div></Card></Col>
      </Row>
      <Card
        title={t('menu.positions', '持仓管理')}
        extra={<Button icon={<ReloadOutlined />} onClick={() => fetchPositions()}>刷新</Button>}
      >
        <Table columns={columns} dataSource={positions} loading={isLoading} rowKey="id" />
      </Card>
    </div>
  )
}
