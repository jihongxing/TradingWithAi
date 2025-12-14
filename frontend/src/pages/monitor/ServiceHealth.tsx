/**
 * 服务健康页面 / Service Health Page
 * 监控各服务的健康状态
 */
import React, { useState, useEffect } from 'react';
import {
  Card,
  Row,
  Col,
  Table,
  Tag,
  Space,
  Badge,
  Progress,
  Statistic,
  Timeline,
  Button,
  Tooltip,
  Alert,
} from 'antd';
import {
  CheckCircleOutlined,
  CloseCircleOutlined,
  WarningOutlined,
  SyncOutlined,
  ApiOutlined,
  DatabaseOutlined,
  CloudServerOutlined,
  ReloadOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// 服务健康接口 / Service health interface
interface ServiceHealth {
  id: string;
  name: string;
  type: 'api' | 'worker' | 'database' | 'cache' | 'queue';
  status: 'healthy' | 'degraded' | 'unhealthy';
  latency: number;
  uptime: number;
  lastCheck: string;
  dependencies: string[];
  metrics: { requests: number; errors: number; p99: number };
}

// 模拟数据 / Mock data
const mockServices: ServiceHealth[] = [
  { id: 'svc-001', name: 'API Gateway', type: 'api', status: 'healthy', latency: 25, uptime: 99.99, lastCheck: '10秒前', dependencies: ['Auth Service', 'Redis'], metrics: { requests: 15000, errors: 5, p99: 120 } },
  { id: 'svc-002', name: 'Data Service', type: 'worker', status: 'healthy', latency: 45, uptime: 99.95, lastCheck: '10秒前', dependencies: ['PostgreSQL', 'Redis'], metrics: { requests: 8000, errors: 12, p99: 250 } },
  { id: 'svc-003', name: 'Model Service', type: 'worker', status: 'degraded', latency: 180, uptime: 98.50, lastCheck: '10秒前', dependencies: ['MLflow', 'Redis'], metrics: { requests: 2000, errors: 45, p99: 800 } },
  { id: 'svc-004', name: 'PostgreSQL', type: 'database', status: 'healthy', latency: 5, uptime: 99.99, lastCheck: '10秒前', dependencies: [], metrics: { requests: 50000, errors: 0, p99: 15 } },
  { id: 'svc-005', name: 'Redis', type: 'cache', status: 'healthy', latency: 2, uptime: 99.99, lastCheck: '10秒前', dependencies: [], metrics: { requests: 100000, errors: 0, p99: 5 } },
  { id: 'svc-006', name: 'RabbitMQ', type: 'queue', status: 'unhealthy', latency: 0, uptime: 95.00, lastCheck: '10秒前', dependencies: [], metrics: { requests: 0, errors: 100, p99: 0 } },
];

const mockIncidents: { time: string; service: string; message: string; level: 'info' | 'warning' | 'error' }[] = [
  { time: '10:30:00', service: 'RabbitMQ', message: '服务连接失败', level: 'error' },
  { time: '10:25:00', service: 'Model Service', message: '响应延迟升高', level: 'warning' },
  { time: '10:00:00', service: 'API Gateway', message: '服务重启完成', level: 'info' },
  { time: '09:45:00', service: 'Data Service', message: '数据同步完成', level: 'info' },
];

const ServiceHealth: React.FC = () => {
  const { t } = useTranslation();
  const [refreshing, setRefreshing] = useState(false);

  const statusConfig: Record<string, { color: string; icon: React.ReactNode; text: string }> = {
    healthy: { color: 'success', icon: <CheckCircleOutlined />, text: '健康' },
    degraded: { color: 'warning', icon: <WarningOutlined />, text: '降级' },
    unhealthy: { color: 'error', icon: <CloseCircleOutlined />, text: '异常' },
  };

  const typeIcons: Record<string, React.ReactNode> = {
    api: <ApiOutlined />, worker: <CloudServerOutlined />,
    database: <DatabaseOutlined />, cache: <DatabaseOutlined />, queue: <SyncOutlined />,
  };

  const columns: ColumnsType<ServiceHealth> = [
    {
      title: t('monitor.service', '服务'), dataIndex: 'name', key: 'name',
      render: (name: string, record) => (
        <Space>
          {typeIcons[record.type]}
          <span>{name}</span>
        </Space>
      ),
    },
    {
      title: t('common.status', '状态'), dataIndex: 'status', key: 'status',
      render: (status: string) => (
        <Tag color={statusConfig[status].color} icon={statusConfig[status].icon}>
          {statusConfig[status].text}
        </Tag>
      ),
    },
    {
      title: t('monitor.latency', '延迟'), dataIndex: 'latency', key: 'latency',
      render: (latency: number) => (
        <span style={{ color: latency > 100 ? '#cf1322' : latency > 50 ? '#faad14' : '#3f8600' }}>
          {latency}ms
        </span>
      ),
    },
    {
      title: t('monitor.uptime', '可用性'), dataIndex: 'uptime', key: 'uptime',
      render: (uptime: number) => (
        <Space>
          <Progress percent={uptime} size="small" style={{ width: 80 }} status={uptime < 99 ? 'exception' : 'success'} showInfo={false} />
          <span>{uptime.toFixed(2)}%</span>
        </Space>
      ),
    },
    {
      title: t('monitor.requests', '请求数'), key: 'requests',
      render: (_, record) => (
        <Space direction="vertical" size={0}>
          <span>{record.metrics.requests.toLocaleString()}</span>
          <span style={{ color: '#cf1322', fontSize: 12 }}>错误: {record.metrics.errors}</span>
        </Space>
      ),
    },
    { title: 'P99', key: 'p99', render: (_, record) => `${record.metrics.p99}ms` },
    { title: t('monitor.lastCheck', '最后检查'), dataIndex: 'lastCheck', key: 'lastCheck' },
  ];

  const healthyCount = mockServices.filter(s => s.status === 'healthy').length;
  const degradedCount = mockServices.filter(s => s.status === 'degraded').length;
  const unhealthyCount = mockServices.filter(s => s.status === 'unhealthy').length;

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={6}><Card><Statistic title="健康服务" value={healthyCount} valueStyle={{ color: '#3f8600' }} prefix={<CheckCircleOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="降级服务" value={degradedCount} valueStyle={{ color: '#faad14' }} prefix={<WarningOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="异常服务" value={unhealthyCount} valueStyle={{ color: '#cf1322' }} prefix={<CloseCircleOutlined />} /></Card></Col>
        <Col span={6}><Card><Statistic title="总体可用性" value={mockServices.reduce((sum, s) => sum + s.uptime, 0) / mockServices.length} precision={2} suffix="%" /></Card></Col>
      </Row>

      {unhealthyCount > 0 && (
        <Alert message="服务异常" description={`${unhealthyCount}个服务处于异常状态，请立即检查`} type="error" showIcon style={{ marginBottom: 16 }} />
      )}

      <Row gutter={16}>
        <Col span={16}>
          <Card
            title={<Space><CloudServerOutlined /><span>{t('monitor.serviceHealth', '服务健康')}</span></Space>}
            extra={<Button icon={<ReloadOutlined spin={refreshing} />} onClick={() => { setRefreshing(true); setTimeout(() => setRefreshing(false), 1000); }}>刷新</Button>}
          >
            <Table columns={columns} dataSource={mockServices} rowKey="id" pagination={false} size="small" />
          </Card>
        </Col>
        <Col span={8}>
          <Card title={<Space><WarningOutlined /><span>最近事件</span></Space>} size="small">
            <Timeline
              items={mockIncidents.map(inc => ({
                color: inc.level === 'error' ? 'red' : inc.level === 'warning' ? 'orange' : 'green',
                children: (
                  <div>
                    <Tag>{inc.time}</Tag>
                    <Tag color={inc.level === 'error' ? 'red' : inc.level === 'warning' ? 'orange' : 'blue'}>{inc.service}</Tag>
                    <div style={{ marginTop: 4 }}>{inc.message}</div>
                  </div>
                ),
              }))}
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default ServiceHealth;
