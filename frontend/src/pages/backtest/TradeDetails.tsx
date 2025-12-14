/**
 * 交易明细页面 / Trade Details Page
 * 显示回测的详细交易记录
 */
import React, { useState } from 'react';
import {
  Card,
  Table,
  Tag,
  Space,
  Row,
  Col,
  Statistic,
  Select,
  DatePicker,
  Input,
  Button,
  Descriptions,
  Modal,
  Timeline,
} from 'antd';
import {
  SwapOutlined,
  SearchOutlined,
  ExportOutlined,
  EyeOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

const { RangePicker } = DatePicker;

// 交易明细接口 / Trade detail interface
interface TradeDetail {
  id: string;
  symbol: string;
  side: 'buy' | 'sell';
  type: 'market' | 'limit' | 'stop';
  entryPrice: number;
  exitPrice: number;
  quantity: number;
  commission: number;
  slippage: number;
  pnl: number;
  pnlPercent: number;
  holdingBars: number;
  entryTime: string;
  exitTime: string;
  entryReason: string;
  exitReason: string;
  signalId: string;
}

// 模拟数据 / Mock data
const mockTrades: TradeDetail[] = [
  {
    id: 'td-001', symbol: 'AAPL', side: 'buy', type: 'market',
    entryPrice: 150.00, exitPrice: 165.00, quantity: 100,
    commission: 10.00, slippage: 0.50, pnl: 1489.50, pnlPercent: 9.93,
    holdingBars: 35, entryTime: '2023-06-01 09:30:00', exitTime: '2023-06-08 15:30:00',
    entryReason: '动量突破信号', exitReason: '止盈触发', signalId: 'sig-001',
  },
  {
    id: 'td-002', symbol: 'GOOGL', side: 'buy', type: 'limit',
    entryPrice: 140.00, exitPrice: 135.00, quantity: 50,
    commission: 5.00, slippage: 0.30, pnl: -255.30, pnlPercent: -3.65,
    holdingBars: 15, entryTime: '2023-06-10 10:00:00', exitTime: '2023-06-13 14:00:00',
    entryReason: '均值回归信号', exitReason: '止损触发', signalId: 'sig-002',
  },
  {
    id: 'td-003', symbol: 'MSFT', side: 'sell', type: 'stop',
    entryPrice: 380.00, exitPrice: 365.00, quantity: 30,
    commission: 6.00, slippage: 0.40, pnl: 443.60, pnlPercent: 3.89,
    holdingBars: 20, entryTime: '2023-06-15 11:00:00', exitTime: '2023-06-19 16:00:00',
    entryReason: '趋势反转信号', exitReason: '目标价达成', signalId: 'sig-003',
  },
];

const TradeDetailsPage: React.FC = () => {
  const { t } = useTranslation();
  const [selectedTrade, setSelectedTrade] = useState<TradeDetail | null>(null);
  const [detailVisible, setDetailVisible] = useState(false);
  const [filters, setFilters] = useState({ symbol: '', side: '' });

  // 统计数据 / Statistics
  const stats = {
    totalTrades: mockTrades.length,
    winningTrades: mockTrades.filter(t => t.pnl > 0).length,
    totalPnl: mockTrades.reduce((sum, t) => sum + t.pnl, 0),
    totalCommission: mockTrades.reduce((sum, t) => sum + t.commission, 0),
  };

  const columns: ColumnsType<TradeDetail> = [
    { title: t('common.symbol', '标的'), dataIndex: 'symbol', key: 'symbol', render: (s: string) => <Tag>{s}</Tag> },
    { title: t('trading.side', '方向'), dataIndex: 'side', key: 'side', render: (s: string) => <Tag color={s === 'buy' ? 'green' : 'red'}>{s === 'buy' ? '买入' : '卖出'}</Tag> },
    { title: t('trading.type', '类型'), dataIndex: 'type', key: 'type', render: (t: string) => <Tag>{t.toUpperCase()}</Tag> },
    { title: t('trading.entryPrice', '入场价'), dataIndex: 'entryPrice', key: 'entryPrice', render: (v: number) => `$${v.toFixed(2)}` },
    { title: t('trading.exitPrice', '出场价'), dataIndex: 'exitPrice', key: 'exitPrice', render: (v: number) => `$${v.toFixed(2)}` },
    { title: t('trading.quantity', '数量'), dataIndex: 'quantity', key: 'quantity' },
    { title: t('trading.pnl', '盈亏'), dataIndex: 'pnl', key: 'pnl', render: (v: number) => <span style={{ color: v >= 0 ? '#3f8600' : '#cf1322' }}>{v >= 0 ? '+' : ''}{v.toFixed(2)}</span>, sorter: (a, b) => a.pnl - b.pnl },
    { title: t('trading.pnlPercent', '收益率'), dataIndex: 'pnlPercent', key: 'pnlPercent', render: (v: number) => <span style={{ color: v >= 0 ? '#3f8600' : '#cf1322' }}>{v >= 0 ? '+' : ''}{v.toFixed(2)}%</span> },
    { title: t('trading.entryTime', '入场时间'), dataIndex: 'entryTime', key: 'entryTime' },
    {
      title: t('common.actions', '操作'), key: 'actions',
      render: (_, record) => (
        <Button type="link" size="small" icon={<EyeOutlined />} onClick={() => { setSelectedTrade(record); setDetailVisible(true); }}>详情</Button>
      ),
    },
  ];

  const filteredTrades = mockTrades.filter(t => {
    if (filters.symbol && !t.symbol.includes(filters.symbol.toUpperCase())) return false;
    if (filters.side && t.side !== filters.side) return false;
    return true;
  });

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={6}><Card><Statistic title="总交易数" value={stats.totalTrades} /></Card></Col>
        <Col span={6}><Card><Statistic title="盈利交易" value={stats.winningTrades} suffix={`/ ${stats.totalTrades}`} valueStyle={{ color: '#3f8600' }} /></Card></Col>
        <Col span={6}><Card><Statistic title="总盈亏" value={stats.totalPnl} precision={2} prefix="$" valueStyle={{ color: stats.totalPnl >= 0 ? '#3f8600' : '#cf1322' }} /></Card></Col>
        <Col span={6}><Card><Statistic title="总手续费" value={stats.totalCommission} precision={2} prefix="$" /></Card></Col>
      </Row>

      <Card
        title={<Space><SwapOutlined /><span>{t('backtest.tradeDetails', '交易明细')}</span></Space>}
        extra={
          <Space>
            <Input placeholder="搜索标的" prefix={<SearchOutlined />} value={filters.symbol} onChange={e => setFilters(f => ({ ...f, symbol: e.target.value }))} style={{ width: 150 }} allowClear />
            <Select placeholder="方向" value={filters.side || undefined} onChange={v => setFilters(f => ({ ...f, side: v || '' }))} style={{ width: 100 }} allowClear>
              <Select.Option value="buy">买入</Select.Option>
              <Select.Option value="sell">卖出</Select.Option>
            </Select>
            <RangePicker />
            <Button icon={<ExportOutlined />}>导出</Button>
          </Space>
        }
      >
        <Table columns={columns} dataSource={filteredTrades} rowKey="id" pagination={{ pageSize: 10, showSizeChanger: true, showTotal: total => `共 ${total} 条` }} size="small" />
      </Card>

      <Modal title="交易详情" open={detailVisible} onCancel={() => setDetailVisible(false)} footer={null} width={700}>
        {selectedTrade && (
          <Descriptions bordered size="small" column={2}>
            <Descriptions.Item label="标的代码"><Tag>{selectedTrade.symbol}</Tag></Descriptions.Item>
            <Descriptions.Item label="交易方向"><Tag color={selectedTrade.side === 'buy' ? 'green' : 'red'}>{selectedTrade.side === 'buy' ? '买入' : '卖出'}</Tag></Descriptions.Item>
            <Descriptions.Item label="订单类型"><Tag>{selectedTrade.type.toUpperCase()}</Tag></Descriptions.Item>
            <Descriptions.Item label="数量">{selectedTrade.quantity}</Descriptions.Item>
            <Descriptions.Item label="入场价格">${selectedTrade.entryPrice.toFixed(2)}</Descriptions.Item>
            <Descriptions.Item label="出场价格">${selectedTrade.exitPrice.toFixed(2)}</Descriptions.Item>
            <Descriptions.Item label="手续费">${selectedTrade.commission.toFixed(2)}</Descriptions.Item>
            <Descriptions.Item label="滑点">${selectedTrade.slippage.toFixed(2)}</Descriptions.Item>
            <Descriptions.Item label="盈亏"><span style={{ color: selectedTrade.pnl >= 0 ? '#3f8600' : '#cf1322', fontWeight: 'bold' }}>{selectedTrade.pnl >= 0 ? '+' : ''}${selectedTrade.pnl.toFixed(2)} ({selectedTrade.pnlPercent.toFixed(2)}%)</span></Descriptions.Item>
            <Descriptions.Item label="持仓K线数">{selectedTrade.holdingBars}</Descriptions.Item>
            <Descriptions.Item label="入场时间">{selectedTrade.entryTime}</Descriptions.Item>
            <Descriptions.Item label="出场时间">{selectedTrade.exitTime}</Descriptions.Item>
            <Descriptions.Item label="入场原因" span={2}>{selectedTrade.entryReason}</Descriptions.Item>
            <Descriptions.Item label="出场原因" span={2}>{selectedTrade.exitReason}</Descriptions.Item>
            <Descriptions.Item label="信号ID" span={2}><code>{selectedTrade.signalId}</code></Descriptions.Item>
          </Descriptions>
        )}
      </Modal>
    </div>
  );
};

export default TradeDetailsPage;
