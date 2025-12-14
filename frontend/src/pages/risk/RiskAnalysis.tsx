/**
 * 风险分析页面 / Risk Analysis Page
 * 分析投资组合的风险指标
 */
import React, { useState } from 'react';
import {
  Card,
  Row,
  Col,
  Statistic,
  Select,
  DatePicker,
  Table,
  Tabs,
  Space,
  Tag,
  Progress,
  Alert,
} from 'antd';
import {
  WarningOutlined,
  LineChartOutlined,
  PieChartOutlined,
  BarChartOutlined,
  FundOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

const { RangePicker } = DatePicker;

// 风险指标接口 / Risk metrics interface
interface RiskMetrics {
  var95: number;
  var99: number;
  cvar: number;
  beta: number;
  sharpeRatio: number;
  sortinoRatio: number;
  maxDrawdown: number;
  volatility: number;
  correlation: number;
}

// 持仓风险接口 / Position risk interface
interface PositionRisk {
  symbol: string;
  weight: number;
  var95: number;
  beta: number;
  contribution: number;
}

// 模拟数据 / Mock data
const mockMetrics: RiskMetrics = {
  var95: 25000,
  var99: 35000,
  cvar: 42000,
  beta: 1.15,
  sharpeRatio: 1.85,
  sortinoRatio: 2.12,
  maxDrawdown: 0.1234,
  volatility: 0.18,
  correlation: 0.72,
};

const mockPositionRisks: PositionRisk[] = [
  { symbol: 'AAPL', weight: 25.5, var95: 8500, beta: 1.2, contribution: 28.5 },
  { symbol: 'GOOGL', weight: 20.0, var95: 6200, beta: 1.1, contribution: 22.0 },
  { symbol: 'MSFT', weight: 18.5, var95: 5800, beta: 0.95, contribution: 18.5 },
  { symbol: 'AMZN', weight: 15.0, var95: 5500, beta: 1.3, contribution: 20.0 },
  { symbol: 'NVDA', weight: 12.0, var95: 4800, beta: 1.5, contribution: 11.0 },
];

const RiskAnalysis: React.FC = () => {
  const { t } = useTranslation();
  const [timeRange, setTimeRange] = useState<string>('1m');

  const positionColumns: ColumnsType<PositionRisk> = [
    { title: t('common.symbol', '标的'), dataIndex: 'symbol', key: 'symbol', render: (s: string) => <Tag>{s}</Tag> },
    { title: t('risk.weight', '权重'), dataIndex: 'weight', key: 'weight', render: (v: number) => `${v.toFixed(1)}%` },
    { title: 'VaR(95%)', dataIndex: 'var95', key: 'var95', render: (v: number) => `$${v.toLocaleString()}` },
    { title: 'Beta', dataIndex: 'beta', key: 'beta', render: (v: number) => v.toFixed(2) },
    {
      title: t('risk.contribution', '风险贡献'), dataIndex: 'contribution', key: 'contribution',
      render: (v: number) => (
        <Space>
          <Progress percent={v} size="small" style={{ width: 100 }} />
          <span>{v.toFixed(1)}%</span>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Card
        title={<Space><WarningOutlined /><span>{t('risk.analysis', '风险分析')}</span></Space>}
        extra={
          <Select value={timeRange} onChange={setTimeRange} style={{ width: 120 }}>
            <Select.Option value="1w">近1周</Select.Option>
            <Select.Option value="1m">近1月</Select.Option>
            <Select.Option value="3m">近3月</Select.Option>
            <Select.Option value="1y">近1年</Select.Option>
          </Select>
        }
      >
        <Row gutter={[16, 16]}>
          <Col span={6}><Statistic title="VaR(95%)" value={mockMetrics.var95} prefix="$" valueStyle={{ color: '#cf1322' }} /></Col>
          <Col span={6}><Statistic title="VaR(99%)" value={mockMetrics.var99} prefix="$" valueStyle={{ color: '#cf1322' }} /></Col>
          <Col span={6}><Statistic title="CVaR" value={mockMetrics.cvar} prefix="$" valueStyle={{ color: '#cf1322' }} /></Col>
          <Col span={6}><Statistic title="Beta" value={mockMetrics.beta} precision={2} /></Col>
          <Col span={6}><Statistic title="夏普比率" value={mockMetrics.sharpeRatio} precision={2} prefix={<FundOutlined />} /></Col>
          <Col span={6}><Statistic title="索提诺比率" value={mockMetrics.sortinoRatio} precision={2} /></Col>
          <Col span={6}><Statistic title="最大回撤" value={mockMetrics.maxDrawdown * 100} precision={2} suffix="%" valueStyle={{ color: '#cf1322' }} /></Col>
          <Col span={6}><Statistic title="波动率" value={mockMetrics.volatility * 100} precision={2} suffix="%" /></Col>
        </Row>
      </Card>

      <Row gutter={16} style={{ marginTop: 16 }}>
        <Col span={16}>
          <Card title={<Space><PieChartOutlined /><span>持仓风险分解</span></Space>} size="small">
            <Table columns={positionColumns} dataSource={mockPositionRisks} rowKey="symbol" pagination={false} size="small" />
          </Card>
        </Col>
        <Col span={8}>
          <Card title={<Space><BarChartOutlined /><span>风险指标趋势</span></Space>} size="small">
            <div style={{ height: 300, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#999' }}>
              风险趋势图表区域
            </div>
          </Card>
        </Col>
      </Row>

      <Row gutter={16} style={{ marginTop: 16 }}>
        <Col span={12}>
          <Card title={<Space><LineChartOutlined /><span>VaR历史</span></Space>} size="small">
            <div style={{ height: 200, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#999' }}>
              VaR历史图表区域
            </div>
          </Card>
        </Col>
        <Col span={12}>
          <Card title={<Space><PieChartOutlined /><span>相关性矩阵</span></Space>} size="small">
            <div style={{ height: 200, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#999' }}>
              相关性热力图区域
            </div>
          </Card>
        </Col>
      </Row>

      <Alert
        message="风险提示"
        description={`当前投资组合VaR(95%)为$${mockMetrics.var95.toLocaleString()}，表示在95%置信水平下，单日最大损失不超过此金额。建议关注高Beta标的的风险敞口。`}
        type="warning"
        showIcon
        style={{ marginTop: 16 }}
      />
    </div>
  );
};

export default RiskAnalysis;
