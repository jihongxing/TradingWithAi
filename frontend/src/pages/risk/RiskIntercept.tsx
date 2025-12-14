/**
 * 拦截记录页面 / Risk Intercept Records Page
 * 显示风控拦截的订单记录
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
  Button,
  Modal,
  Descriptions,
  Timeline,
  Alert,
} from 'antd';
import {
  StopOutlined,
  SearchOutlined,
  ExportOutlined,
  EyeOutlined,
  WarningOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

const { RangePicker } = DatePicker;

// 拦截记录接口 / Intercept record interface
interface InterceptRecord {
  id: string;
  orderId: string;
  symbol: string;
  side: 'buy' | 'sell';
  quantity: number;
  price: number;
  ruleId: string;
  ruleName: string;
  reason: string;
  riskLevel: 'low' | 'medium' | 'high' | 'critical';
  action: 'blocked' | 'modified' | 'delayed';
  strategyId: string;
  strategyName: string;
  createdAt: string;
  details: { metric: string; threshold: number; actual: number }[];
}

// 模拟数据 / Mock data
const mockRecords: InterceptRecord[] = [
  {
    id: 'int-001', orderId: 'ord-123', symbol: 'AAPL', side: 'buy',
    quantity: 1000, price: 185.50, ruleId: 'rule-001', ruleName: '单笔金额限制',
    reason: '订单金额超过单笔限额', riskLevel: 'high', action: 'blocked',
    strategyId: 'strat-001', strategyName: '动量突破策略',
    createdAt: '2024-01-18 10:30:00',
    details: [{ metric: '订单金额', threshold: 100000, actual: 185500 }],
  },
  {
    id: 'int-002', orderId: 'ord-124', symbol: 'GOOGL', side: 'buy',
    quantity: 500, price: 141.20, ruleId: 'rule-002', ruleName: '持仓集中度',
    reason: '单一标的持仓比例超限', riskLevel: 'medium', action: 'modified',
    strategyId: 'strat-002', strategyName: '均值回归策略',
    createdAt: '2024-01-18 09:15:00',
    details: [{ metric: '持仓比例', threshold: 20, actual: 25.5 }],
  },
  {
    id: 'int-003', orderId: 'ord-125', symbol: 'MSFT', side: 'sell',
    quantity: 200, price: 402.50, ruleId: 'rule-003', ruleName: '频率限制',
    reason: '交易频率超过限制', riskLevel: 'low', action: 'delayed',
    strategyId: 'strat-001', strategyName: '动量突破策略',
    createdAt: '2024-01-18 08:45:00',
    details: [{ metric: '每分钟订单数', threshold: 10, actual: 15 }],
  },
];

const RiskIntercept: React.FC = () => {
  const { t } = useTranslation();
  const [selectedRecord, setSelectedRecord] = useState<InterceptRecord | null>(null);
  const [detailVisible, setDetailVisible] = useState(false);
  const [filters, setFilters] = useState({ riskLevel: '', action: '' });

  const riskLevelColors: Record<string, string> = {
    low: 'blue', medium: 'orange', high: 'red', critical: 'magenta',
  };

  const actionColors: Record<string, string> = {
    blocked: 'red', modified: 'orange', delayed: 'blue',
  };

  const actionTexts: Record<string, string> = {
    blocked: '已拦截', modified: '已修改', delayed: '已延迟',
  };

  // 统计数据 / Statistics
  const stats = {
    total: mockRecords.length,
    blocked: mockRecords.filter(r => r.action === 'blocked').length,
    high: mockRecords.filter(r => r.riskLevel === 'high' || r.riskLevel === 'critical').length,
    totalValue: mockRecords.filter(r => r.action === 'blocked').reduce((sum, r) => sum + r.quantity * r.price, 0),
  };

  const columns: ColumnsType<InterceptRecord> = [
    { title: t('common.time', '时间'), dataIndex: 'createdAt', key: 'createdAt', width: 160 },
    { title: t('common.symbol', '标的'), dataIndex: 'symbol', key: 'symbol', render: (s: string) => <Tag>{s}</Tag> },
    { title: t('trading.side', '方向'), dataIndex: 'side', key: 'side', render: (s: string) => <Tag color={s === 'buy' ? 'green' : 'red'}>{s === 'buy' ? '买入' : '卖出'}</Tag> },
    { title: t('risk.ruleName', '触发规则'), dataIndex: 'ruleName', key: 'ruleName' },
    { title: t('risk.riskLevel', '风险等级'), dataIndex: 'riskLevel', key: 'riskLevel', render: (level: string) => <Tag color={riskLevelColors[level]}>{level.toUpperCase()}</Tag> },
    { title: t('risk.action', '处理方式'), dataIndex: 'action', key: 'action', render: (action: string) => <Tag color={actionColors[action]}>{actionTexts[action]}</Tag> },
    { title: t('strategies.name', '策略'), dataIndex: 'strategyName', key: 'strategyName' },
    {
      title: t('common.actions', '操作'), key: 'actions',
      render: (_, record) => (
        <Button type="link" size="small" icon={<EyeOutlined />} onClick={() => { setSelectedRecord(record); setDetailVisible(true); }}>详情</Button>
      ),
    },
  ];

  const filteredRecords = mockRecords.filter(r => {
    if (filters.riskLevel && r.riskLevel !== filters.riskLevel) return false;
    if (filters.action && r.action !== filters.action) return false;
    return true;
  });

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={6}><Card><Statistic title="拦截总数" value={stats.total} prefix={<StopOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="已拦截订单" value={stats.blocked} valueStyle={{ color: '#cf1322' }} /></Card></Col>
        <Col span={6}><Card><Statistic title="高风险事件" value={stats.high} valueStyle={{ color: '#faad14' }} prefix={<WarningOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="拦截金额" value={stats.totalValue} prefix="$" precision={0} /></Card></Col>
      </Row>

      <Card
        title={<Space><StopOutlined /><span>{t('risk.interceptRecords', '拦截记录')}</span></Space>}
        extra={
          <Space>
            <Select placeholder="风险等级" value={filters.riskLevel || undefined} onChange={v => setFilters(f => ({ ...f, riskLevel: v || '' }))} style={{ width: 120 }} allowClear>
              <Select.Option value="low">低</Select.Option>
              <Select.Option value="medium">中</Select.Option>
              <Select.Option value="high">高</Select.Option>
              <Select.Option value="critical">严重</Select.Option>
            </Select>
            <Select placeholder="处理方式" value={filters.action || undefined} onChange={v => setFilters(f => ({ ...f, action: v || '' }))} style={{ width: 120 }} allowClear>
              <Select.Option value="blocked">已拦截</Select.Option>
              <Select.Option value="modified">已修改</Select.Option>
              <Select.Option value="delayed">已延迟</Select.Option>
            </Select>
            <RangePicker />
            <Button icon={<ExportOutlined />}>导出</Button>
          </Space>
        }
      >
        <Table columns={columns} dataSource={filteredRecords} rowKey="id" pagination={{ pageSize: 10, showTotal: total => `共 ${total} 条` }} size="small" />
      </Card>

      <Modal title="拦截详情" open={detailVisible} onCancel={() => setDetailVisible(false)} footer={null} width={700}>
        {selectedRecord && (
          <>
            <Alert message={selectedRecord.reason} type={selectedRecord.riskLevel === 'high' || selectedRecord.riskLevel === 'critical' ? 'error' : 'warning'} showIcon style={{ marginBottom: 16 }} />
            <Descriptions bordered size="small" column={2}>
              <Descriptions.Item label="订单ID"><code>{selectedRecord.orderId}</code></Descriptions.Item>
              <Descriptions.Item label="标的"><Tag>{selectedRecord.symbol}</Tag></Descriptions.Item>
              <Descriptions.Item label="方向"><Tag color={selectedRecord.side === 'buy' ? 'green' : 'red'}>{selectedRecord.side === 'buy' ? '买入' : '卖出'}</Tag></Descriptions.Item>
              <Descriptions.Item label="数量">{selectedRecord.quantity}</Descriptions.Item>
              <Descriptions.Item label="价格">${selectedRecord.price.toFixed(2)}</Descriptions.Item>
              <Descriptions.Item label="金额">${(selectedRecord.quantity * selectedRecord.price).toFixed(2)}</Descriptions.Item>
              <Descriptions.Item label="触发规则">{selectedRecord.ruleName}</Descriptions.Item>
              <Descriptions.Item label="风险等级"><Tag color={riskLevelColors[selectedRecord.riskLevel]}>{selectedRecord.riskLevel.toUpperCase()}</Tag></Descriptions.Item>
              <Descriptions.Item label="处理方式"><Tag color={actionColors[selectedRecord.action]}>{actionTexts[selectedRecord.action]}</Tag></Descriptions.Item>
              <Descriptions.Item label="策略">{selectedRecord.strategyName}</Descriptions.Item>
              <Descriptions.Item label="时间" span={2}>{selectedRecord.createdAt}</Descriptions.Item>
            </Descriptions>
            <Card size="small" title="触发详情" style={{ marginTop: 16 }}>
              <Timeline items={selectedRecord.details.map(d => ({
                color: d.actual > d.threshold ? 'red' : 'green',
                children: <span>{d.metric}: 阈值 {d.threshold}, 实际 {d.actual}</span>,
              }))} />
            </Card>
          </>
        )}
      </Modal>
    </div>
  );
};

export default RiskIntercept;
