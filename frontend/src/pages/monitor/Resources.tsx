/**
 * 资源监控页面 / Resource Monitoring Page
 * 监控系统资源使用情况
 */
import React, { useState, useEffect } from 'react';
import {
  Card,
  Row,
  Col,
  Progress,
  Statistic,
  Table,
  Tag,
  Space,
  Select,
  Alert,
} from 'antd';
import {
  CloudServerOutlined,
  DatabaseOutlined,
  HddOutlined,
  WifiOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// 资源使用接口 / Resource usage interface
interface ResourceUsage {
  cpu: number;
  memory: number;
  disk: number;
  network: { in: number; out: number };
}

// 服务状态接口 / Service status interface
interface ServiceStatus {
  id: string;
  name: string;
  type: 'api' | 'worker' | 'database' | 'cache';
  status: 'healthy' | 'warning' | 'critical';
  cpu: number;
  memory: number;
  uptime: string;
  instances: number;
}

// 模拟数据 / Mock data
const mockUsage: ResourceUsage = {
  cpu: 45,
  memory: 68,
  disk: 52,
  network: { in: 125.5, out: 89.2 },
};

const mockServices: ServiceStatus[] = [
  { id: 'svc-001', name: 'API Gateway', type: 'api', status: 'healthy', cpu: 35, memory: 512, uptime: '15d 8h', instances: 3 },
  { id: 'svc-002', name: 'Data Service', type: 'worker', status: 'healthy', cpu: 55, memory: 1024, uptime: '15d 8h', instances: 2 },
  { id: 'svc-003', name: 'Model Service', type: 'worker', status: 'warning', cpu: 78, memory: 2048, uptime: '3d 2h', instances: 2 },
  { id: 'svc-004', name: 'PostgreSQL', type: 'database', status: 'healthy', cpu: 25, memory: 4096, uptime: '30d 0h', instances: 1 },
  { id: 'svc-005', name: 'Redis', type: 'cache', status: 'healthy', cpu: 15, memory: 512, uptime: '30d 0h', instances: 1 },
  { id: 'svc-006', name: 'Backtest Worker', type: 'worker', status: 'critical', cpu: 95, memory: 3072, uptime: '0d 2h', instances: 4 },
];

const Resources: React.FC = () => {
  const { t } = useTranslation();
  const [usage, setUsage] = useState<ResourceUsage>(mockUsage);
  const [refreshing, setRefreshing] = useState(false);

  // 模拟实时更新 / Simulate real-time update
  useEffect(() => {
    const timer = setInterval(() => {
      setUsage(prev => ({
        cpu: Math.max(10, Math.min(90, prev.cpu + (Math.random() - 0.5) * 10)),
        memory: Math.max(30, Math.min(95, prev.memory + (Math.random() - 0.5) * 5)),
        disk: prev.disk,
        network: {
          in: Math.max(50, prev.network.in + (Math.random() - 0.5) * 20),
          out: Math.max(30, prev.network.out + (Math.random() - 0.5) * 15),
        },
      }));
    }, 3000);
    return () => clearInterval(timer);
  }, []);

  const statusColors: Record<string, string> = {
    healthy: 'green', warning: 'orange', critical: 'red',
  };

  const typeIcons: Record<string, React.ReactNode> = {
    api: <ApiOutlined />, worker: <CloudServerOutlined />,
    database: <DatabaseOutlined />, cache: <HddOutlined />,
  };

  const columns: ColumnsType<ServiceStatus> = [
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
        <Badge status={status === 'healthy' ? 'success' : status === 'warning' ? 'warning' : 'error'} text={status.toUpperCase()} />
      ),
    },
    {
      title: 'CPU', dataIndex: 'cpu', key: 'cpu',
      render: (cpu: number) => <Progress percent={cpu} size="small" status={cpu > 80 ? 'exception' : 'normal'} style={{ width: 100 }} />,
    },
    {
      title: t('monitor.memory', '内存'), dataIndex: 'memory', key: 'memory',
      render: (mem: number) => `${mem} MB`,
    },
    { title: t('monitor.uptime', '运行时间'), dataIndex: 'uptime', key: 'uptime' },
    { title: t('monitor.instances', '实例数'), dataIndex: 'instances', key: 'instances' },
  ];

  const getProgressStatus = (value: number): 'success' | 'normal' | 'exception' => {
    if (value > 80) return 'exception';
    if (value > 60) return 'normal';
    return 'success';
  };

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[16, 16]}>
        <Col span={6}>
          <Card>
            <Statistic title="CPU使用率" value={usage.cpu} suffix="%" prefix={<ThunderboltOutlined />} />
            <Progress percent={usage.cpu} status={getProgressStatus(usage.cpu)} showInfo={false} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="内存使用率" value={usage.memory} suffix="%" prefix={<CloudServerOutlined />} />
            <Progress percent={usage.memory} status={getProgressStatus(usage.memory)} showInfo={false} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="磁盘使用率" value={usage.disk} suffix="%" prefix={<HddOutlined />} />
            <Progress percent={usage.disk} status={getProgressStatus(usage.disk)} showInfo={false} />
          </Card>
        </Col>
        <Col span={6}>
          <Card>
            <Statistic title="网络流量" value={usage.network.in + usage.network.out} suffix="MB/s" prefix={<WifiOutlined />} />
            <Space style={{ marginTop: 8 }}>
              <Tag color="green">↓ {usage.network.in.toFixed(1)}</Tag>
              <Tag color="blue">↑ {usage.network.out.toFixed(1)}</Tag>
            </Space>
          </Card>
        </Col>
      </Row>

      <Card
        title={<Space><CloudServerOutlined /><span>{t('monitor.services', '服务状态')}</span></Space>}
        style={{ marginTop: 16 }}
        extra={
          <Button icon={<SyncOutlined spin={refreshing} />} onClick={() => { setRefreshing(true); setTimeout(() => setRefreshing(false), 1000); }}>
            刷新
          </Button>
        }
      >
        {mockServices.some(s => s.status === 'critical') && (
          <Alert message="存在异常服务" description="Backtest Worker 服务CPU使用率过高，请检查" type="error" showIcon style={{ marginBottom: 16 }} />
        )}
        <Table columns={columns} dataSource={mockServices} rowKey="id" pagination={false} size="small" />
      </Card>
    </div>
  );
};

export default Resources;
