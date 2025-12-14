/**
 * 市场切换页面 / Market Switch Page
 * 支持多市场切换和交易时段显示
 */
import React, { useState, useEffect } from 'react';
import {
  Card,
  Row,
  Col,
  Select,
  Tag,
  Space,
  Statistic,
  Table,
  Badge,
  Alert,
  Divider,
} from 'antd';
import {
  GlobalOutlined,
  ClockCircleOutlined,
  StockOutlined,
  SwapOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// 市场信息接口 / Market info interface
interface MarketInfo {
  id: string;
  name: string;
  code: string;
  timezone: string;
  currency: string;
  status: 'open' | 'closed' | 'pre-market' | 'after-hours';
  tradingHours: { open: string; close: string };
  currentTime: string;
}

// 持仓汇总接口 / Position summary interface
interface PositionSummary {
  market: string;
  totalValue: number;
  pnl: number;
  pnlPercent: number;
  positions: number;
}

// 模拟数据 / Mock data
const mockMarkets: MarketInfo[] = [
  { id: 'us', name: '美国市场', code: 'US', timezone: 'America/New_York', currency: 'USD', status: 'open', tradingHours: { open: '09:30', close: '16:00' }, currentTime: '10:30 AM EST' },
  { id: 'cn', name: '中国A股', code: 'CN', timezone: 'Asia/Shanghai', currency: 'CNY', status: 'closed', tradingHours: { open: '09:30', close: '15:00' }, currentTime: '23:30 CST' },
  { id: 'hk', name: '香港市场', code: 'HK', timezone: 'Asia/Hong_Kong', currency: 'HKD', status: 'closed', tradingHours: { open: '09:30', close: '16:00' }, currentTime: '23:30 HKT' },
  { id: 'jp', name: '日本市场', code: 'JP', timezone: 'Asia/Tokyo', currency: 'JPY', status: 'closed', tradingHours: { open: '09:00', close: '15:00' }, currentTime: '00:30 JST' },
  { id: 'uk', name: '英国市场', code: 'UK', timezone: 'Europe/London', currency: 'GBP', status: 'pre-market', tradingHours: { open: '08:00', close: '16:30' }, currentTime: '15:30 GMT' },
];

const mockPositionSummary: PositionSummary[] = [
  { market: 'US', totalValue: 125000, pnl: 8500, pnlPercent: 7.3, positions: 12 },
  { market: 'CN', totalValue: 85000, pnl: -2300, pnlPercent: -2.6, positions: 8 },
  { market: 'HK', totalValue: 45000, pnl: 1200, pnlPercent: 2.7, positions: 5 },
];

const MarketSwitch: React.FC = () => {
  const { t } = useTranslation();
  const [selectedMarket, setSelectedMarket] = useState<string>('us');
  const [currentTime, setCurrentTime] = useState(new Date());

  // 更新时间 / Update time
  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const statusConfig: Record<string, { color: string; text: string }> = {
    open: { color: 'green', text: '交易中' },
    closed: { color: 'default', text: '已休市' },
    'pre-market': { color: 'orange', text: '盘前' },
    'after-hours': { color: 'blue', text: '盘后' },
  };

  const currentMarket = mockMarkets.find(m => m.id === selectedMarket);

  const positionColumns: ColumnsType<PositionSummary> = [
    { title: t('market.market', '市场'), dataIndex: 'market', key: 'market', render: (m: string) => <Tag>{m}</Tag> },
    { title: t('market.totalValue', '总市值'), dataIndex: 'totalValue', key: 'totalValue', render: (v: number) => `$${v.toLocaleString()}` },
    {
      title: t('market.pnl', '盈亏'), dataIndex: 'pnl', key: 'pnl',
      render: (v: number, record) => (
        <span style={{ color: v >= 0 ? '#3f8600' : '#cf1322' }}>
          {v >= 0 ? '+' : ''}${v.toLocaleString()} ({record.pnlPercent >= 0 ? '+' : ''}{record.pnlPercent.toFixed(1)}%)
        </span>
      ),
    },
    { title: t('market.positions', '持仓数'), dataIndex: 'positions', key: 'positions' },
  ];

  // 计算总资产 / Calculate total assets
  const totalAssets = mockPositionSummary.reduce((sum, p) => sum + p.totalValue, 0);
  const totalPnl = mockPositionSummary.reduce((sum, p) => sum + p.pnl, 0);

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[16, 16]}>
        <Col span={24}>
          <Card
            title={<Space><GlobalOutlined /><span>{t('market.switch', '市场切换')}</span></Space>}
            extra={
              <Select value={selectedMarket} onChange={setSelectedMarket} style={{ width: 200 }}>
                {mockMarkets.map(m => (
                  <Select.Option key={m.id} value={m.id}>
                    <Space>
                      <Badge status={m.status === 'open' ? 'success' : m.status === 'pre-market' ? 'warning' : 'default'} />
                      {m.name} ({m.code})
                    </Space>
                  </Select.Option>
                ))}
              </Select>
            }
          >
            {currentMarket && (
              <Row gutter={16}>
                <Col span={6}><Statistic title="当前市场" value={currentMarket.name} prefix={<GlobalOutlined />} /></Col>
                <Col span={6}><Statistic title="市场状态" value={statusConfig[currentMarket.status].text} valueStyle={{ color: currentMarket.status === 'open' ? '#3f8600' : '#999' }} /></Col>
                <Col span={6}><Statistic title="交易时段" value={`${currentMarket.tradingHours.open} - ${currentMarket.tradingHours.close}`} prefix={<ClockCircleOutlined />} /></Col>
                <Col span={6}><Statistic title="当地时间" value={currentMarket.currentTime} /></Col>
              </Row>
            )}
          </Card>
        </Col>

        <Col span={24}>
          <Alert
            message="交易时段提示"
            description={
              <Space split={<Divider type="vertical" />}>
                {mockMarkets.map(m => (
                  <span key={m.id}>
                    <Badge status={m.status === 'open' ? 'success' : m.status === 'pre-market' ? 'warning' : 'default'} />
                    {m.code}: {statusConfig[m.status].text}
                  </span>
                ))}
              </Space>
            }
            type="info"
            showIcon
          />
        </Col>

        <Col span={16}>
          <Card title={<Space><StockOutlined /><span>{t('market.positionSummary', '多市场持仓汇总')}</span></Space>}>
            <Row gutter={16} style={{ marginBottom: 16 }}>
              <Col span={8}><Statistic title="总资产" value={totalAssets} prefix="$" precision={0} /></Col>
              <Col span={8}><Statistic title="总盈亏" value={totalPnl} prefix={totalPnl >= 0 ? '+$' : '-$'} precision={0} valueStyle={{ color: totalPnl >= 0 ? '#3f8600' : '#cf1322' }} /></Col>
              <Col span={8}><Statistic title="总持仓" value={mockPositionSummary.reduce((sum, p) => sum + p.positions, 0)} suffix="个" /></Col>
            </Row>
            <Table columns={positionColumns} dataSource={mockPositionSummary} rowKey="market" pagination={false} size="small" />
          </Card>
        </Col>

        <Col span={8}>
          <Card title={<Space><SwapOutlined /><span>市场列表</span></Space>} size="small">
            {mockMarkets.map(m => (
              <div key={m.id} style={{ padding: '8px 0', borderBottom: '1px solid #f0f0f0', cursor: 'pointer' }} onClick={() => setSelectedMarket(m.id)}>
                <Space style={{ width: '100%', justifyContent: 'space-between' }}>
                  <Space>
                    <Badge status={m.status === 'open' ? 'success' : m.status === 'pre-market' ? 'warning' : 'default'} />
                    <span style={{ fontWeight: selectedMarket === m.id ? 'bold' : 'normal' }}>{m.name}</span>
                  </Space>
                  <Tag color={statusConfig[m.status].color}>{statusConfig[m.status].text}</Tag>
                </Space>
              </div>
            ))}
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default MarketSwitch;
