/**
 * Backtest Compare Page / 回测对比页面
 */
import { Card, Table, Select, Space } from 'antd'
import { useTranslation } from 'react-i18next'
import { colors } from '@/theme'

export default function BacktestCompare() {
  const { t } = useTranslation()

  const backtests = [
    { id: '1', name: '动量策略v1', total_return: 25.6, sharpe: 1.85, max_dd: -8.5, win_rate: 58.3 },
    { id: '2', name: '动量策略v2', total_return: 32.1, sharpe: 2.12, max_dd: -6.2, win_rate: 62.1 },
    { id: '3', name: '均值回归v1', total_return: 18.3, sharpe: 1.45, max_dd: -12.3, win_rate: 55.0 },
  ]

  const columns = [
    { title: '回测名称', dataIndex: 'name', key: 'name' },
    {
      title: '总收益',
      dataIndex: 'total_return',
      key: 'total_return',
      render: (v: number) => <span style={{ color: v > 0 ? colors.up : colors.down }}>{v.toFixed(2)}%</span>,
      sorter: (a: { total_return: number }, b: { total_return: number }) => a.total_return - b.total_return,
    },
    {
      title: '夏普比率',
      dataIndex: 'sharpe',
      key: 'sharpe',
      render: (v: number) => <span style={{ color: v > 1.5 ? colors.success : colors.textPrimary }}>{v.toFixed(2)}</span>,
      sorter: (a: { sharpe: number }, b: { sharpe: number }) => a.sharpe - b.sharpe,
    },
    {
      title: '最大回撤',
      dataIndex: 'max_dd',
      key: 'max_dd',
      render: (v: number) => <span style={{ color: colors.down }}>{v.toFixed(2)}%</span>,
      sorter: (a: { max_dd: number }, b: { max_dd: number }) => a.max_dd - b.max_dd,
    },
    {
      title: '胜率',
      dataIndex: 'win_rate',
      key: 'win_rate',
      render: (v: number) => `${v.toFixed(1)}%`,
      sorter: (a: { win_rate: number }, b: { win_rate: number }) => a.win_rate - b.win_rate,
    },
  ]

  return (
    <Card
      title={t('menu.backtestCompare', '回测对比')}
      extra={
        <Space>
          <Select mode="multiple" placeholder="选择回测" style={{ width: 300 }}
            options={backtests.map(b => ({ value: b.id, label: b.name }))} />
        </Space>
      }
    >
      <Table columns={columns} dataSource={backtests} rowKey="id" pagination={false} />
    </Card>
  )
}
