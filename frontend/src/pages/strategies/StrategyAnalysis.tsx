/**
 * 策略分析页面 / Strategy Analysis Page
 * 分析策略的历史表现和风险指标
 */
import React, { useState } from 'react';
import {
  Card,
  Row,
  Col,
  Select,
  DatePicker,
  Statistic,
  Table,
  Tabs,
  Space,
  Tag,
  Progress,
} from 'antd';
import {
  LineChartOutlined,
  BarChartOutlined,
  PieChartOutlined,
  FundOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

const { RangePicker } = DatePicker;

// 策略分析数据接口 / Strategy analysis data interface
interface StrategyMetrics {
  totalReturn: number;
  annualizedReturn: number;
  sharpeRatio: number;
  maxDrawdown: number;
  winRate: number;
  profitFactor: number;
  avgHoldingDays: number;
  totalTrades: number;
}

// 交易记录接口 / Trade record interface
interface TradeRecord {
  id: string;
  symbol: string;
  side: 'buy' | 'sell';
  entryPrice: number;
  exitPrice: number;
  quantity: number;
  pnl: number;
  holdingDays: number;
  entryTime: string;
  exitTime: string;
}

// 模拟数据 / Mock data
const mockMetrics: StrategyMetrics = {
  totalReturn: 0.2534,
  annualizedReturn: 0.3215,
  sharpeRatio: 1.85,
  maxDrawdown: 0.1234,
  winRate: 0.62,
  profitFactor: 1.95,
  avgHoldingDays: 5.2,
  totalTrades: 156,
};

const mockTrades: TradeRecord[] = [
  { id: 't1', symbol: 'AAPL', side: 'buy', entryPrice: 150.00, exitPrice: 165.00, quantity: 100, pnl: 1500, holdingDays: 7, entryTime: '2024-01-10', exitTime: '2024-01-17' },
  { id: 't2', symbol: 'GOOGL', side: 'buy', entryPrice: 140.00, exitPrice: 135.00, quantity: 50, pnl: -250, holdingDays: 3, entryTime: '2024-01-12', exitTime: '2024-01-15' },
  { id: 't3', symbol: 'MSFT', side: 'buy', entryPrice: 380.00, exitPrice: 395.00, quantity: 30, pnl: 450, holdingDays: 5, entryTime: '2024-01-08', exitTime: '2024-01-13' },
];

const mockStrategies = [
  { id: 'strat-001', name: '动量突破策略' },
  { id: 'strat-002', name: '均值回归策略' },
  { id: 'strat-003', name: '趋势跟踪策略' },
];

const StrategyAnalysis: React.FC = () => {
  const { t } = useTranslation();
  const [selectedStrategy, setSelectedStrategy] = useState<string>('strat-001');

  const tradeColumns: ColumnsType<TradeRecord> = [
    { title: t('common.symbol', '标的'), dataIndex: 'symbol', key: 'symbol', render: (s: string) => <Tag>{s}</Tag> },
    { title: t('trading.side', '方向'), dataIndex: 'side', key: 'side', render: (s: string) => <Tag color={s === 'buy' ? 'green' : 'red'}>{s.toUpperCase()}</Tag> },
    { title: t('trading.entryPrice', '入场价'), dataIndex: 'entryPrice', key: 'entryPrice', render: (v: number) => `$${v.toFixed(2)}` },
    { title: t('trading.exitPrice', '出场价'), dataIndex: 'exitPrice', key: 'exitPrice', render: (v: number) => `$${v.toFixed(2)}` },
    { title: t('trading.quantity', '数量'), dataIndex: 'quantity', key: 'quantity' },
    { title: t('trading.pnl', '盈亏'), dataIndex: 'pnl', key: 'pnl', render: (v: number) => <span style={{ color: v >= 0 ? '#3f8600' : '#cf1322' }}>{v >= 0 ? '+' : ''}{v.toFixed(2)}</span> },
    { title: t('trading.holdingDays', '持仓天数'), dataIndex: 'holdingDays', key: 'holdingDays' },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Card
        title={<Space><LineChartOutlined /><span>{t('strategies.analysis', '策略分析')}</span></Space>}
        extra={
          <Space>
            <Select value={selectedStrategy} onChange={setSelectedStrategy} style={{ width: 200 }}>
              {mockStrategies.map(s => <Select.Option key={s.id} value={s.id}>{s.name}</Select.Option>)}
            </Select>
            <RangePicker />
          </Space>
        }
      >
        <Row gutter={[16, 16]}>
          <Col span={6}><Statistic title="总收益率" value={mockMetrics.totalReturn * 100} precision={2} suffix="%" valueStyle={{ color: '#3f8600' }} prefix={<FundOutlined />} /></Col>
          <Col span={6}><Statistic title="年化收益" value={mockMetrics.annualizedReturn * 100} precision={2} suffix="%" valueStyle={{ color: '#3f8600' }} /></Col>
          <Col span={6}><Statistic title="夏普比率" value={mockMetrics.sharpeRatio} precision={2} /></Col>
          <Col span={6}><Statistic title="最大回撤" value={mockMetrics.maxDrawdown * 100} precision={2} suffix="%" valueStyle={{ color: '#cf1322' }} /></Col>
          <Col span={6}><Statistic title="胜率" value={mockMetrics.winRate * 100} precision={1} suffix="%" /></Col>
          <Col span={6}><Statistic title="盈亏比" value={mockMetrics.profitFactor} precision={2} /></Col>
          <Col span={6}><Statistic title="平均持仓" value={mockMetrics.avgHoldingDays} precision={1} suffix="天" /></Col>
          <Col span={6}><Statistic title="总交易数" value={mockMetrics.totalTrades} /></Col>
        </Row>
      </Card>

      <Card title={<Space><BarChartOutlined /><span>{t('strategies.tradeHistory', '交易历史')}</span></Space>} style={{ marginTop: 16 }}>
        <Tabs items={[
          { key: 'all', label: '全部交易', children: <Table columns={tradeColumns} dataSource={mockTrades} rowKey="id" pagination={{ pageSize: 10 }} size="small" /> },
          { key: 'winning', label: '盈利交易', children: <Table columns={tradeColumns} dataSource={mockTrades.filter(t => t.pnl > 0)} rowKey="id" pagination={{ pageSize: 10 }} size="small" /> },
          { key: 'losing', label: '亏损交易', children: <Table columns={tradeColumns} dataSource={mockTrades.filter(t => t.pnl < 0)} rowKey="id" pagination={{ pageSize: 10 }} size="small" /> },
        ]} />
      </Card>

      <Row gutter={16} style={{ marginTop: 16 }}>
        <Col span={12}>
          <Card title={<Space><PieChartOutlined /><span>收益分布</span></Space>} size="small">
            <div style={{ height: 200, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#999' }}>
              收益分布图表区域
            </div>
          </Card>
        </Col>
        <Col span={12}>
          <Card title={<Space><BarChartOutlined /><span>月度收益</span></Space>} size="small">
            <div style={{ height: 200, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#999' }}>
              月度收益图表区域
            </div>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default StrategyAnalysis;
