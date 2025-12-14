/**
 * 特征数据页面 / Feature Data Page
 * 查看和管理特征数据
 */
import React, { useState } from 'react';
import {
  Card,
  Table,
  Select,
  DatePicker,
  Button,
  Space,
  Tag,
  Row,
  Col,
  Statistic,
  Input,
} from 'antd';
import {
  DatabaseOutlined,
  SearchOutlined,
  DownloadOutlined,
  LineChartOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

const { RangePicker } = DatePicker;

// 特征数据接口 / Feature data interface
interface FeatureRecord {
  id: string;
  symbol: string;
  date: string;
  features: Record<string, number>;
}

// 特征定义 / Feature definitions
const featureDefinitions = [
  { key: 'momentum_5d', name: '5日动量', category: '动量' },
  { key: 'momentum_20d', name: '20日动量', category: '动量' },
  { key: 'volatility_20d', name: '20日波动率', category: '波动' },
  { key: 'volume_ratio', name: '成交量比率', category: '成交量' },
  { key: 'rsi_14', name: 'RSI(14)', category: '技术指标' },
  { key: 'macd', name: 'MACD', category: '技术指标' },
  { key: 'bb_position', name: '布林带位置', category: '技术指标' },
];

// 模拟数据 / Mock data
const mockData: FeatureRecord[] = [
  { id: 'f1', symbol: 'AAPL', date: '2024-01-18', features: { momentum_5d: 0.025, momentum_20d: 0.085, volatility_20d: 0.18, volume_ratio: 1.25, rsi_14: 62.5, macd: 0.85, bb_position: 0.72 } },
  { id: 'f2', symbol: 'AAPL', date: '2024-01-17', features: { momentum_5d: 0.018, momentum_20d: 0.078, volatility_20d: 0.17, volume_ratio: 1.15, rsi_14: 58.2, macd: 0.65, bb_position: 0.65 } },
  { id: 'f3', symbol: 'GOOGL', date: '2024-01-18', features: { momentum_5d: -0.012, momentum_20d: 0.045, volatility_20d: 0.22, volume_ratio: 0.95, rsi_14: 48.5, macd: -0.25, bb_position: 0.45 } },
  { id: 'f4', symbol: 'MSFT', date: '2024-01-18', features: { momentum_5d: 0.032, momentum_20d: 0.092, volatility_20d: 0.15, volume_ratio: 1.35, rsi_14: 68.2, macd: 1.15, bb_position: 0.82 } },
];

const mockSymbols = ['AAPL', 'GOOGL', 'MSFT', 'AMZN', 'NVDA', 'META', 'TSLA'];

const FeatureData: React.FC = () => {
  const { t } = useTranslation();
  const [selectedSymbol, setSelectedSymbol] = useState<string>('');
  const [selectedFeatures, setSelectedFeatures] = useState<string[]>(['momentum_5d', 'rsi_14', 'volume_ratio']);

  // 动态生成列 / Dynamically generate columns
  const baseColumns: ColumnsType<FeatureRecord> = [
    { title: t('common.symbol', '标的'), dataIndex: 'symbol', key: 'symbol', fixed: 'left', width: 100, render: (s: string) => <Tag>{s}</Tag> },
    { title: t('common.date', '日期'), dataIndex: 'date', key: 'date', fixed: 'left', width: 120 },
  ];

  const featureColumns: ColumnsType<FeatureRecord> = selectedFeatures.map(fKey => {
    const def = featureDefinitions.find(f => f.key === fKey);
    return {
      title: def?.name || fKey,
      key: fKey,
      width: 120,
      render: (_, record) => {
        const value = record.features[fKey];
        const color = value > 0 ? '#3f8600' : value < 0 ? '#cf1322' : undefined;
        return <span style={{ color }}>{value?.toFixed(4) || '-'}</span>;
      },
    };
  });

  const columns = [...baseColumns, ...featureColumns];

  const filteredData = selectedSymbol ? mockData.filter(d => d.symbol === selectedSymbol) : mockData;

  // 统计数据 / Statistics
  const stats = {
    totalRecords: mockData.length,
    symbols: new Set(mockData.map(d => d.symbol)).size,
    features: featureDefinitions.length,
    latestDate: '2024-01-18',
  };

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={6}><Card><Statistic title="数据记录" value={stats.totalRecords} prefix={<DatabaseOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="标的数量" value={stats.symbols} /></Card></Col>
        <Col span={6}><Card><Statistic title="特征数量" value={stats.features} /></Card></Col>
        <Col span={6}><Card><Statistic title="最新日期" value={stats.latestDate} /></Card></Col>
      </Row>

      <Card
        title={<Space><DatabaseOutlined /><span>{t('research.featureData', '特征数据')}</span></Space>}
        extra={
          <Space>
            <Select placeholder="选择标的" value={selectedSymbol || undefined} onChange={setSelectedSymbol} style={{ width: 150 }} allowClear showSearch>
              {mockSymbols.map(s => <Select.Option key={s} value={s}>{s}</Select.Option>)}
            </Select>
            <Select mode="multiple" placeholder="选择特征" value={selectedFeatures} onChange={setSelectedFeatures} style={{ width: 300 }} maxTagCount={2}>
              {featureDefinitions.map(f => <Select.Option key={f.key} value={f.key}>{f.name}</Select.Option>)}
            </Select>
            <RangePicker />
            <Button icon={<DownloadOutlined />}>导出</Button>
          </Space>
        }
      >
        <Table columns={columns} dataSource={filteredData} rowKey="id" scroll={{ x: 'max-content' }} pagination={{ pageSize: 10, showTotal: total => `共 ${total} 条` }} size="small" />
      </Card>

      <Row gutter={16} style={{ marginTop: 16 }}>
        <Col span={12}>
          <Card title={<Space><LineChartOutlined /><span>特征分布</span></Space>} size="small">
            <div style={{ height: 200, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#999' }}>
              特征分布图表区域
            </div>
          </Card>
        </Col>
        <Col span={12}>
          <Card title={<Space><LineChartOutlined /><span>特征相关性</span></Space>} size="small">
            <div style={{ height: 200, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#999' }}>
              特征相关性热力图区域
            </div>
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default FeatureData;
