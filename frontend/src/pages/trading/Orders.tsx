/**
 * Orders Page / 订单管理页面
 */
import { useEffect, useState } from 'react'
import { Card, Table, Tag, Button, Space, Select, DatePicker } from 'antd'
import { CloseCircleOutlined, ReloadOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useTradingStore } from '@/stores/tradingStore'
import { OrderStatus } from '@/types/enums'
import type { Order } from '@/types/models'
import { colors } from '@/theme'

const { RangePicker } = DatePicker

const statusColors: Record<OrderStatus, string> = {
  [OrderStatus.PENDING]: 'default',
  [OrderStatus.SUBMITTED]: 'processing',
  [OrderStatus.PARTIAL]: 'warning',
  [OrderStatus.FILLED]: 'success',
  [OrderStatus.CANCELLED]: 'default',
  [OrderStatus.REJECTED]: 'error',
}

export default function Orders() {
  const { t } = useTranslation()
  const { orders, fetchOrders, cancelOrder, isLoading } = useTradingStore()
  const [statusFilter, setStatusFilter] = useState<OrderStatus | undefined>()

  useEffect(() => { fetchOrders({ status: statusFilter }) }, [statusFilter])

  const handleCancel = async (id: string) => {
    await cancelOrder(id)
  }

  const columns = [
    { title: '订单ID', dataIndex: 'id', key: 'id', width: 100, ellipsis: true },
    { title: '标的', dataIndex: 'symbol', key: 'symbol' },
    { title: '方向', dataIndex: 'side', key: 'side', render: (v: string) => <Tag color={v === 'buy' ? 'red' : 'green'}>{v === 'buy' ? '买入' : '卖出'}</Tag> },
    { title: '类型', dataIndex: 'type', key: 'type' },
    { title: '数量', dataIndex: 'quantity', key: 'quantity' },
    { title: '价格', dataIndex: 'price', key: 'price', render: (v: number) => v?.toFixed(2) || '-' },
    { title: '成交量', dataIndex: 'filled_quantity', key: 'filled_quantity' },
    { title: '状态', dataIndex: 'status', key: 'status', render: (status: OrderStatus) => <Tag color={statusColors[status]}>{status}</Tag> },
    { title: '时间', dataIndex: 'created_at', key: 'created_at' },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: Order) => (
        <Space>
          {(record.status === OrderStatus.PENDING || record.status === OrderStatus.SUBMITTED) && (
            <Button size="small" danger icon={<CloseCircleOutlined />} onClick={() => handleCancel(record.id)}>撤单</Button>
          )}
        </Space>
      ),
    },
  ]

  return (
    <Card
      title={t('menu.orders', '订单管理')}
      extra={
        <Space>
          <Select placeholder="状态" allowClear style={{ width: 120 }} value={statusFilter} onChange={setStatusFilter}
            options={Object.values(OrderStatus).map(s => ({ value: s, label: s }))} />
          <RangePicker />
          <Button icon={<ReloadOutlined />} onClick={() => fetchOrders({ status: statusFilter })}>刷新</Button>
        </Space>
      }
    >
      <Table columns={columns} dataSource={orders} loading={isLoading} rowKey="id" />
    </Card>
  )
}
