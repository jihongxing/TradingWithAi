/**
 * 审计统计分析页面 / Audit Statistics Page
 * 统计分析审计日志数据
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
  Space,
  Tag,
  Progress,
} from 'antd';
import {
  BarChartOutlined,
  PieChartOutlined,
  LineChartOutlined,
  UserOutlined,
  ApiOutlined,
  WarningOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

const { RangePicker } = DatePicker;

// 统计数据接口 / Statistics data interface
interface AuditStats {
  totalRequests: number;
  uniqueUsers: number;
  errorRate: number;
  avgResponseTime: number;
}

// 用户活动接口 / User activity interface
interface UserActivity {
  userId: string;
  username: string;
  requestCount: number;
  lastActive: string;
  topOperations: string[];
}

// API统计接口 / API statistics interface
interface ApiStats {
  endpoint: string;
  method: string;
  count: number;
  avgTime: number;
  errorRate: number;
}

// 模拟数据 / Mock data
const mockStats: AuditStats = {
  totalRequests: 125680,
  uniqueUsers: 45,
  errorRate: 0.8,
  avgResponseTime: 125,
};

const mockUserActivity: UserActivity[] = [
  { userId: 'user-001', username: 'admin', requestCount: 15680, lastActive: '2024-01-18 10:30:00', topOperations: ['查询数据', '创建订单', '模型预测'] },
  { userId: 'user-002', username: 'trader1', requestCount: 8920, lastActive: '2024-01-18 10:25:00', topOperations: ['创建订单', '查询持仓', '风控检查'] },
  { userId: 'user-003', username: 'researcher', requestCount: 5640, lastActive: '2024-01-18 09:45:00', topOperations: ['数据探索', '模型训练', '回测分析'] },
  { userId: 'user-004', username: 'analyst', requestCount: 3210, lastActive: '2024-01-17 18:00:00', topOperations: ['报表查询', '数据导出', '策略分析'] },
];

const mockApiStats: ApiStats[] = [
  { endpoint: '/api/v1/data/ohlcv', method: 'GET', count: 45000, avgTime: 85, errorRate: 0.2 },
  { endpoint: '/api/v1/orders', method: 'POST', count: 12500, avgTime: 245, errorRate: 1.5 },
  { endpoint: '/api/v1/models/predict', method: 'POST', count: 8900, avgTime: 520, errorRate: 2.1 },
  { endpoint: '/api/v1/strategies', method: 'GET', count: 6500, avgTime: 65, errorRate: 0.1 },
  { endpoint: '/api/v1/backtest', method: 'POST', count: 2800, avgTime: 1250, errorRate: 3.5 },
];

const AuditStats: React.FC = () => {
  const { t } = useTranslation();
  const [timeRange, setTimeRange] = useState<string>('7d');

  const userColumns: ColumnsType<UserActivity> = [
    { title: t('common.user', '用户'), dataIndex: 'username', key: 'username', render: (name: string) => <Space><UserOutlined />{name}</Space> },
    { title: t('audit.requestCount', '请求数'), dataIndex: 'requestCount', key: 'requestCount', render: (c: number) => c.toLocaleString(), sorter: (a, b) => a.requestCount - b.requestCount },
    { title: t('audit.lastActive', '最后活跃'), dataIndex: 'lastActive', key: 'lastActive' },
    { title: t('audit.topOperations', '常用操作'), dataIndex: 'topOperations', key: 'topOperations', render: (ops: string[]) => ops.map(op => <Tag key={op}>{op}</Tag>) },
  ];

  const apiColumns: ColumnsType<ApiStats> = [
    { title: t('audit.endpoint', '接口'), dataIndex: 'endpoint', key: 'endpoint', render: (ep: string, record) => <Space><Tag color={record.method === 'GET' ? 'green' : record.method === 'POST' ? 'blue' : 'orange'}>{record.method}</Tag><code>{ep}</code></Space> },
    { title: t('audit.callCount', '调用次数'), dataIndex: 'count', key: 'count', render: (c: number) => c.toLocaleString(), sorter: (a, b) => a.count - b.count },
    { title: t('audit.avgTime', '平均耗时'), dataIndex: 'avgTime', key: 'avgTime', render: (t: number) => <span style={{ color: t > 500 ? '#cf1322' : t > 200 ? '#faad14' : '#3f8600' }}>{t}ms</span> },
    {
      title: t('audit.errorRate', '错误率'), dataIndex: 'errorRate', key: 'errorRate',
      render: (r: number) => (
        <Space>
          <Progress percent={r} size="small" style={{ width: 80 }} status={r > 3 ? 'exception' : 'normal'} showInfo={false} />
          <span style={{ color: r > 3 ? '#cf1322' : '#3f8600' }}>{r.toFixed(1)}%</span>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Card
        title={<Space><BarChartOutlined /><span>{t('audit.statistics', '审计统计')}</span></Space>}
        extra={
          <Space>
            <Select value={timeRange} onChange={setTimeRange} style={{ width: 120 }}>
              <Select.Option value="1d">今日</Select.Option>
              <Select.Option value="7d">近7天</Select.Option>
              <Select.Option value="30d">近30天</Select.Option>
              <Select.Option value="90d">近90天</Select.Option>
            </Select>
            <RangePicker />
          </Space>
        }
      >
        <Row gutter={[16, 16]}>
          <Col span={6}><Statistic title="总请求数" value={mockStats.totalRequests} prefix={<ApiOutlined />} /></Col>
          <Col span={6}><Statistic title="活跃用户" value={mockStats.uniqueUsers} prefix={<UserOutlined />} /></Col>
          <Col span={6}><Statistic title="错误率" value={mockStats.errorRate} suffix="%" precision={2} valueStyle={{ color: mockStats.errorRate > 1 ? '#cf1322' : '#3f8600' }} prefix={<WarningOutlined />} /></Col>
          <Col span={6}><Statistic title="平均响应时间" value={mockStats.avgResponseTime} suffix="ms" /></Col>
        </Row>
      </Card>

      <Row gutter={16} style={{ marginTop: 16 }}>
        <Col span={12}>
          <Card title={<Space><PieChartOutlined /><span>请求分布</span></Space>} size="small">
            <div style={{ height: 200, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#999' }}>
              请求分布饼图区域
            </div>
          </Card>
        </Col>
        <Col span={12}>
          <Card title={<Space><LineChartOutlined /><span>请求趋势</span></Space>} size="small">
            <div style={{ height: 200, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#999' }}>
              请求趋势折线图区域
            </div>
          </Card>
        </Col>
      </Row>

      <Row gutter={16} style={{ marginTop: 16 }}>
        <Col span={12}>
          <Card title={<Space><UserOutlined /><span>用户活动</span></Space>} size="small">
            <Table columns={userColumns} dataSource={mockUserActivity} rowKey="userId" pagination={false} size="small" />
          </Card>
        </Col>
        <Col span={12}>
          <Card title={<Space><ApiOutlined /><span>API统计</span></Space>} size="small">
            <Table columns={apiColumns} dataSource={mockApiStats} rowKey="endpoint" pagination={false} size="small" />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default AuditStats;
