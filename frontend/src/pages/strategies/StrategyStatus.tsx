/**
 * 策略状态管理页面 / Strategy Status Management Page
 * 管理策略的运行状态
 */
import React, { useState } from 'react';
import {
  Card,
  Table,
  Button,
  Space,
  Tag,
  Switch,
  Modal,
  Descriptions,
  Progress,
  Row,
  Col,
  Statistic,
  message,
  Badge,
  Alert,
} from 'antd';
import {
  PlayCircleOutlined,
  PauseCircleOutlined,
  StopOutlined,
  ReloadOutlined,
  SettingOutlined,
  WarningOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// 策略状态接口 / Strategy status interface
interface StrategyStatus {
  id: string;
  name: string;
  version: string;
  status: 'running' | 'paused' | 'stopped' | 'error';
  enabled: boolean;
  lastSignal: string;
  signalCount: number;
  orderCount: number;
  pnl: number;
  cpu: number;
  memory: number;
  uptime: string;
  lastError?: string;
}

// 模拟数据 / Mock data
const mockStatuses: StrategyStatus[] = [
  {
    id: 'strat-001',
    name: '动量突破策略',
    version: 'v2.0.0',
    status: 'running',
    enabled: true,
    lastSignal: '2024-01-18 10:30:00',
    signalCount: 156,
    orderCount: 89,
    pnl: 12500.50,
    cpu: 15,
    memory: 256,
    uptime: '3d 5h 20m',
  },
  {
    id: 'strat-002',
    name: '均值回归策略',
    version: 'v1.5.0',
    status: 'paused',
    enabled: true,
    lastSignal: '2024-01-18 09:15:00',
    signalCount: 78,
    orderCount: 45,
    pnl: -2300.00,
    cpu: 0,
    memory: 128,
    uptime: '1d 2h 10m',
  },
  {
    id: 'strat-003',
    name: '趋势跟踪策略',
    version: 'v1.0.0',
    status: 'error',
    enabled: false,
    lastSignal: '2024-01-17 16:00:00',
    signalCount: 23,
    orderCount: 12,
    pnl: 500.00,
    cpu: 0,
    memory: 0,
    uptime: '0',
    lastError: '数据源连接超时',
  },
];

const StrategyStatusPage: React.FC = () => {
  const { t } = useTranslation();
  const [statuses, setStatuses] = useState<StrategyStatus[]>(mockStatuses);
  const [selectedStrategy, setSelectedStrategy] = useState<StrategyStatus | null>(null);
  const [detailVisible, setDetailVisible] = useState(false);

  const statusColors: Record<string, string> = {
    running: 'green',
    paused: 'orange',
    stopped: 'default',
    error: 'red',
  };

  const statusIcons: Record<string, React.ReactNode> = {
    running: <PlayCircleOutlined />,
    paused: <PauseCircleOutlined />,
    stopped: <StopOutlined />,
    error: <WarningOutlined />,
  };

  const handleToggle = (id: string, enabled: boolean) => {
    setStatuses(prev => prev.map(s => s.id === id ? { ...s, enabled } : s));
    message.success(enabled ? '策略已启用' : '策略已禁用');
  };

  const handleAction = (id: string, action: 'start' | 'pause' | 'stop' | 'restart') => {
    const actionMap = { start: 'running', pause: 'paused', stop: 'stopped', restart: 'running' };
    setStatuses(prev => prev.map(s => s.id === id ? { ...s, status: actionMap[action] as StrategyStatus['status'] } : s));
    message.success(`策略${action === 'start' ? '启动' : action === 'pause' ? '暂停' : action === 'stop' ? '停止' : '重启'}成功`);
  };

  const columns: ColumnsType<StrategyStatus> = [
    {
      title: t('strategies.name', '策略名称'),
      dataIndex: 'name',
      key: 'name',
      render: (name: string, record) => (
        <Space>
          <Badge status={record.status === 'running' ? 'processing' : record.status === 'error' ? 'error' : 'default'} />
          <span>{name}</span>
        </Space>
      ),
    },
    {
      title: t('strategies.version', '版本'),
      dataIndex: 'version',
      key: 'version',
      render: (v: string) => <Tag>{v}</Tag>,
    },
    {
      title: t('strategies.status', '状态'),
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => (
        <Tag color={statusColors[status]} icon={statusIcons[status]}>
          {status.toUpperCase()}
        </Tag>
      ),
    },
    {
      title: t('strategies.enabled', '启用'),
      dataIndex: 'enabled',
      key: 'enabled',
      render: (enabled: boolean, record) => (
        <Switch checked={enabled} onChange={(checked) => handleToggle(record.id, checked)} />
      ),
    },
    {
      title: t('strategies.pnl', '盈亏'),
      dataIndex: 'pnl',
      key: 'pnl',
      render: (pnl: number) => (
        <span style={{ color: pnl >= 0 ? '#3f8600' : '#cf1322' }}>
          {pnl >= 0 ? '+' : ''}{pnl.toFixed(2)}
        </span>
      ),
    },
    {
      title: t('strategies.signals', '信号数'),
      dataIndex: 'signalCount',
      key: 'signalCount',
    },
    {
      title: t('strategies.uptime', '运行时间'),
      dataIndex: 'uptime',
      key: 'uptime',
    },
    {
      title: t('common.actions', '操作'),
      key: 'actions',
      render: (_, record) => (
        <Space>
          {record.status !== 'running' && (
            <Button type="link" size="small" icon={<PlayCircleOutlined />} onClick={() => handleAction(record.id, 'start')}>启动</Button>
          )}
          {record.status === 'running' && (
            <Button type="link" size="small" icon={<PauseCircleOutlined />} onClick={() => handleAction(record.id, 'pause')}>暂停</Button>
          )}
          <Button type="link" size="small" icon={<ReloadOutlined />} onClick={() => handleAction(record.id, 'restart')}>重启</Button>
          <Button type="link" size="small" icon={<SettingOutlined />} onClick={() => { setSelectedStrategy(record); setDetailVisible(true); }}>详情</Button>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={6}><Card><Statistic title="运行中" value={statuses.filter(s => s.status === 'running').length} valueStyle={{ color: '#3f8600' }} /></Card></Col>
        <Col span={6}><Card><Statistic title="已暂停" value={statuses.filter(s => s.status === 'paused').length} valueStyle={{ color: '#faad14' }} /></Card></Col>
        <Col span={6}><Card><Statistic title="异常" value={statuses.filter(s => s.status === 'error').length} valueStyle={{ color: '#cf1322' }} /></Card></Col>
        <Col span={6}><Card><Statistic title="总盈亏" value={statuses.reduce((sum, s) => sum + s.pnl, 0)} precision={2} prefix="¥" valueStyle={{ color: statuses.reduce((sum, s) => sum + s.pnl, 0) >= 0 ? '#3f8600' : '#cf1322' }} /></Card></Col>
      </Row>

      <Card title={<Space><SettingOutlined /><span>{t('strategies.statusManagement', '策略状态管理')}</span></Space>}>
        <Table columns={columns} dataSource={statuses} rowKey="id" pagination={false} />
      </Card>

      <Modal title={`策略详情 - ${selectedStrategy?.name}`} open={detailVisible} onCancel={() => setDetailVisible(false)} footer={null} width={700}>
        {selectedStrategy && (
          <>
            {selectedStrategy.lastError && (
              <Alert message="错误信息" description={selectedStrategy.lastError} type="error" showIcon style={{ marginBottom: 16 }} />
            )}
            <Descriptions column={2} bordered size="small">
              <Descriptions.Item label="策略名称">{selectedStrategy.name}</Descriptions.Item>
              <Descriptions.Item label="版本">{selectedStrategy.version}</Descriptions.Item>
              <Descriptions.Item label="状态"><Tag color={statusColors[selectedStrategy.status]}>{selectedStrategy.status}</Tag></Descriptions.Item>
              <Descriptions.Item label="启用"><Switch checked={selectedStrategy.enabled} disabled /></Descriptions.Item>
              <Descriptions.Item label="最后信号">{selectedStrategy.lastSignal}</Descriptions.Item>
              <Descriptions.Item label="运行时间">{selectedStrategy.uptime}</Descriptions.Item>
              <Descriptions.Item label="信号数">{selectedStrategy.signalCount}</Descriptions.Item>
              <Descriptions.Item label="订单数">{selectedStrategy.orderCount}</Descriptions.Item>
              <Descriptions.Item label="盈亏" span={2}>
                <span style={{ color: selectedStrategy.pnl >= 0 ? '#3f8600' : '#cf1322', fontSize: 18 }}>
                  {selectedStrategy.pnl >= 0 ? '+' : ''}¥{selectedStrategy.pnl.toFixed(2)}
                </span>
              </Descriptions.Item>
            </Descriptions>
            <Row gutter={16} style={{ marginTop: 16 }}>
              <Col span={12}>
                <Card size="small" title="CPU使用率">
                  <Progress percent={selectedStrategy.cpu} status={selectedStrategy.cpu > 80 ? 'exception' : 'normal'} />
                </Card>
              </Col>
              <Col span={12}>
                <Card size="small" title="内存使用">
                  <Statistic value={selectedStrategy.memory} suffix="MB" />
                </Card>
              </Col>
            </Row>
          </>
        )}
      </Modal>
    </div>
  );
};

export default StrategyStatusPage;
