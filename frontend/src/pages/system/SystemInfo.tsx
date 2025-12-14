/**
 * 系统信息页面 / System Information Page
 * 显示系统版本和环境信息
 */
import React from 'react';
import {
  Card,
  Row,
  Col,
  Descriptions,
  Tag,
  Space,
  Statistic,
  Table,
  Progress,
} from 'antd';
import {
  InfoCircleOutlined,
  CloudServerOutlined,
  DatabaseOutlined,
  CodeOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// 依赖信息接口 / Dependency info interface
interface DependencyInfo {
  name: string;
  version: string;
  latest: string;
  status: 'up-to-date' | 'outdated' | 'critical';
}

// 模拟数据 / Mock data
const systemInfo = {
  version: '1.0.0',
  buildNumber: '2024.01.18.001',
  environment: 'production',
  nodeVersion: 'v20.10.0',
  pythonVersion: '3.11.5',
  os: 'Linux Ubuntu 22.04',
  uptime: '15天 8小时 32分钟',
  startTime: '2024-01-03 10:00:00',
  timezone: 'Asia/Shanghai (UTC+8)',
  cpuCores: 8,
  totalMemory: '32 GB',
  diskSpace: '500 GB',
};

const mockDependencies: DependencyInfo[] = [
  { name: 'React', version: '18.2.0', latest: '18.2.0', status: 'up-to-date' },
  { name: 'Ant Design', version: '5.12.0', latest: '5.13.0', status: 'outdated' },
  { name: 'TypeScript', version: '5.3.0', latest: '5.3.3', status: 'outdated' },
  { name: 'Vite', version: '5.0.0', latest: '5.0.10', status: 'outdated' },
  { name: 'FastAPI', version: '0.109.0', latest: '0.109.0', status: 'up-to-date' },
  { name: 'PostgreSQL', version: '15.4', latest: '16.1', status: 'outdated' },
  { name: 'Redis', version: '7.2.0', latest: '7.2.4', status: 'outdated' },
];

const SystemInfo: React.FC = () => {
  const { t } = useTranslation();

  const statusColors: Record<string, string> = {
    'up-to-date': 'green',
    'outdated': 'orange',
    'critical': 'red',
  };

  const columns: ColumnsType<DependencyInfo> = [
    { title: t('system.dependency', '依赖'), dataIndex: 'name', key: 'name' },
    { title: t('system.currentVersion', '当前版本'), dataIndex: 'version', key: 'version', render: (v: string) => <Tag>{v}</Tag> },
    { title: t('system.latestVersion', '最新版本'), dataIndex: 'latest', key: 'latest', render: (v: string) => <Tag color="blue">{v}</Tag> },
    {
      title: t('common.status', '状态'), dataIndex: 'status', key: 'status',
      render: (status: string) => <Tag color={statusColors[status]}>{status === 'up-to-date' ? '最新' : status === 'outdated' ? '可更新' : '需更新'}</Tag>,
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[16, 16]}>
        <Col span={24}>
          <Card title={<Space><InfoCircleOutlined /><span>{t('system.info', '系统信息')}</span></Space>}>
            <Descriptions bordered column={3}>
              <Descriptions.Item label="系统版本"><Tag color="blue">{systemInfo.version}</Tag></Descriptions.Item>
              <Descriptions.Item label="构建号">{systemInfo.buildNumber}</Descriptions.Item>
              <Descriptions.Item label="环境"><Tag color={systemInfo.environment === 'production' ? 'green' : 'orange'}>{systemInfo.environment.toUpperCase()}</Tag></Descriptions.Item>
              <Descriptions.Item label="Node.js">{systemInfo.nodeVersion}</Descriptions.Item>
              <Descriptions.Item label="Python">{systemInfo.pythonVersion}</Descriptions.Item>
              <Descriptions.Item label="操作系统">{systemInfo.os}</Descriptions.Item>
              <Descriptions.Item label="时区">{systemInfo.timezone}</Descriptions.Item>
              <Descriptions.Item label="启动时间">{systemInfo.startTime}</Descriptions.Item>
              <Descriptions.Item label="运行时间"><Tag icon={<ClockCircleOutlined />} color="green">{systemInfo.uptime}</Tag></Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>

        <Col span={8}>
          <Card>
            <Statistic title="CPU核心数" value={systemInfo.cpuCores} prefix={<CloudServerOutlined />} suffix="核" />
          </Card>
        </Col>
        <Col span={8}>
          <Card>
            <Statistic title="总内存" value={systemInfo.totalMemory} prefix={<DatabaseOutlined />} />
          </Card>
        </Col>
        <Col span={8}>
          <Card>
            <Statistic title="磁盘空间" value={systemInfo.diskSpace} prefix={<DatabaseOutlined />} />
          </Card>
        </Col>

        <Col span={24}>
          <Card title={<Space><CodeOutlined /><span>{t('system.dependencies', '依赖版本')}</span></Space>}>
            <Table columns={columns} dataSource={mockDependencies} rowKey="name" pagination={false} size="small" />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default SystemInfo;
