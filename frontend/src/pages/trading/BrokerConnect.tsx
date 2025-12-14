/**
 * 券商连接页面 / Broker Connection Page
 * 管理券商账户连接
 */
import React, { useState } from 'react';
import {
  Card,
  Table,
  Button,
  Space,
  Tag,
  Modal,
  Form,
  Input,
  Select,
  Switch,
  Row,
  Col,
  Statistic,
  Alert,
  Badge,
  message,
  Descriptions,
  Tooltip,
} from 'antd';
import {
  ApiOutlined,
  PlusOutlined,
  SyncOutlined,
  DisconnectOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  SettingOutlined,
  DeleteOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// 券商连接接口 / Broker connection interface
interface BrokerConnection {
  id: string;
  name: string;
  broker: string;
  accountId: string;
  status: 'connected' | 'disconnected' | 'error';
  enabled: boolean;
  balance: number;
  buyingPower: number;
  lastSync: string;
  errorMessage?: string;
}

// 模拟数据 / Mock data
const mockConnections: BrokerConnection[] = [
  {
    id: 'conn-001', name: '主交易账户', broker: 'Interactive Brokers',
    accountId: 'U1234567', status: 'connected', enabled: true,
    balance: 100000, buyingPower: 200000, lastSync: '2024-01-18 10:30:00',
  },
  {
    id: 'conn-002', name: '测试账户', broker: 'Alpaca',
    accountId: 'PAPER123', status: 'connected', enabled: true,
    balance: 50000, buyingPower: 50000, lastSync: '2024-01-18 10:28:00',
  },
  {
    id: 'conn-003', name: '备用账户', broker: 'TD Ameritrade',
    accountId: 'TD789456', status: 'error', enabled: false,
    balance: 0, buyingPower: 0, lastSync: '2024-01-17 16:00:00',
    errorMessage: 'API密钥已过期',
  },
];

const brokerOptions = [
  { value: 'ib', label: 'Interactive Brokers' },
  { value: 'alpaca', label: 'Alpaca' },
  { value: 'td', label: 'TD Ameritrade' },
  { value: 'futu', label: '富途证券' },
  { value: 'tiger', label: '老虎证券' },
];

const BrokerConnect: React.FC = () => {
  const { t } = useTranslation();
  const [connections, setConnections] = useState<BrokerConnection[]>(mockConnections);
  const [addVisible, setAddVisible] = useState(false);
  const [detailVisible, setDetailVisible] = useState(false);
  const [selectedConn, setSelectedConn] = useState<BrokerConnection | null>(null);
  const [form] = Form.useForm();

  const statusConfig: Record<string, { color: string; icon: React.ReactNode; text: string }> = {
    connected: { color: 'success', icon: <CheckCircleOutlined />, text: '已连接' },
    disconnected: { color: 'default', icon: <DisconnectOutlined />, text: '未连接' },
    error: { color: 'error', icon: <CloseCircleOutlined />, text: '错误' },
  };

  const handleConnect = (id: string) => {
    setConnections(prev => prev.map(c => c.id === id ? { ...c, status: 'connected', errorMessage: undefined } : c));
    message.success('连接成功');
  };

  const handleDisconnect = (id: string) => {
    setConnections(prev => prev.map(c => c.id === id ? { ...c, status: 'disconnected' } : c));
    message.success('已断开连接');
  };

  const handleSync = (id: string) => {
    message.loading('同步中...');
    setTimeout(() => {
      setConnections(prev => prev.map(c => c.id === id ? { ...c, lastSync: new Date().toLocaleString() } : c));
      message.success('同步完成');
    }, 1500);
  };

  const handleAdd = (values: { name: string; broker: string; apiKey: string; apiSecret: string }) => {
    const newConn: BrokerConnection = {
      id: `conn-${Date.now()}`,
      name: values.name,
      broker: brokerOptions.find(b => b.value === values.broker)?.label || values.broker,
      accountId: 'NEW' + Math.random().toString(36).substr(2, 6).toUpperCase(),
      status: 'disconnected',
      enabled: true,
      balance: 0,
      buyingPower: 0,
      lastSync: '-',
    };
    setConnections(prev => [...prev, newConn]);
    setAddVisible(false);
    form.resetFields();
    message.success('账户添加成功');
  };

  const columns: ColumnsType<BrokerConnection> = [
    {
      title: t('trading.accountName', '账户名称'), dataIndex: 'name', key: 'name',
      render: (name: string, record) => (
        <Space>
          <Badge status={record.status === 'connected' ? 'success' : record.status === 'error' ? 'error' : 'default'} />
          <span>{name}</span>
        </Space>
      ),
    },
    { title: t('trading.broker', '券商'), dataIndex: 'broker', key: 'broker' },
    { title: t('trading.accountId', '账户ID'), dataIndex: 'accountId', key: 'accountId', render: (id: string) => <code>{id}</code> },
    {
      title: t('common.status', '状态'), dataIndex: 'status', key: 'status',
      render: (status: string) => <Tag color={statusConfig[status].color} icon={statusConfig[status].icon}>{statusConfig[status].text}</Tag>,
    },
    {
      title: t('trading.balance', '余额'), dataIndex: 'balance', key: 'balance',
      render: (v: number) => `$${v.toLocaleString()}`,
    },
    { title: t('common.lastSync', '最后同步'), dataIndex: 'lastSync', key: 'lastSync' },
    {
      title: t('common.actions', '操作'), key: 'actions',
      render: (_, record) => (
        <Space>
          {record.status !== 'connected' ? (
            <Tooltip title="连接"><Button type="link" size="small" icon={<ApiOutlined />} onClick={() => handleConnect(record.id)}>连接</Button></Tooltip>
          ) : (
            <Tooltip title="断开"><Button type="link" size="small" icon={<DisconnectOutlined />} onClick={() => handleDisconnect(record.id)}>断开</Button></Tooltip>
          )}
          <Tooltip title="同步"><Button type="link" size="small" icon={<SyncOutlined />} onClick={() => handleSync(record.id)} disabled={record.status !== 'connected'} /></Tooltip>
          <Tooltip title="详情"><Button type="link" size="small" icon={<SettingOutlined />} onClick={() => { setSelectedConn(record); setDetailVisible(true); }} /></Tooltip>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={6}><Card><Statistic title="已连接" value={connections.filter(c => c.status === 'connected').length} valueStyle={{ color: '#3f8600' }} /></Card></Col>
        <Col span={6}><Card><Statistic title="总余额" value={connections.reduce((sum, c) => sum + c.balance, 0)} prefix="$" precision={0} /></Card></Col>
        <Col span={6}><Card><Statistic title="总购买力" value={connections.reduce((sum, c) => sum + c.buyingPower, 0)} prefix="$" precision={0} /></Card></Col>
        <Col span={6}><Card><Statistic title="异常账户" value={connections.filter(c => c.status === 'error').length} valueStyle={{ color: '#cf1322' }} /></Card></Col>
      </Row>

      <Card
        title={<Space><ApiOutlined /><span>{t('trading.brokerConnect', '券商连接')}</span></Space>}
        extra={<Button type="primary" icon={<PlusOutlined />} onClick={() => setAddVisible(true)}>添加账户</Button>}
      >
        <Table columns={columns} dataSource={connections} rowKey="id" pagination={false} />
      </Card>

      <Modal title="添加券商账户" open={addVisible} onCancel={() => setAddVisible(false)} onOk={() => form.submit()} okText="添加">
        <Form form={form} layout="vertical" onFinish={handleAdd}>
          <Form.Item name="name" label="账户名称" rules={[{ required: true }]}><Input placeholder="输入账户名称" /></Form.Item>
          <Form.Item name="broker" label="券商" rules={[{ required: true }]}>
            <Select placeholder="选择券商">{brokerOptions.map(b => <Select.Option key={b.value} value={b.value}>{b.label}</Select.Option>)}</Select>
          </Form.Item>
          <Form.Item name="apiKey" label="API Key" rules={[{ required: true }]}><Input.Password placeholder="输入API Key" /></Form.Item>
          <Form.Item name="apiSecret" label="API Secret" rules={[{ required: true }]}><Input.Password placeholder="输入API Secret" /></Form.Item>
        </Form>
      </Modal>

      <Modal title="账户详情" open={detailVisible} onCancel={() => setDetailVisible(false)} footer={null} width={600}>
        {selectedConn && (
          <>
            {selectedConn.errorMessage && <Alert message="错误信息" description={selectedConn.errorMessage} type="error" showIcon style={{ marginBottom: 16 }} />}
            <Descriptions bordered size="small" column={2}>
              <Descriptions.Item label="账户名称">{selectedConn.name}</Descriptions.Item>
              <Descriptions.Item label="券商">{selectedConn.broker}</Descriptions.Item>
              <Descriptions.Item label="账户ID"><code>{selectedConn.accountId}</code></Descriptions.Item>
              <Descriptions.Item label="状态"><Tag color={statusConfig[selectedConn.status].color}>{statusConfig[selectedConn.status].text}</Tag></Descriptions.Item>
              <Descriptions.Item label="余额">${selectedConn.balance.toLocaleString()}</Descriptions.Item>
              <Descriptions.Item label="购买力">${selectedConn.buyingPower.toLocaleString()}</Descriptions.Item>
              <Descriptions.Item label="最后同步" span={2}>{selectedConn.lastSync}</Descriptions.Item>
            </Descriptions>
          </>
        )}
      </Modal>
    </div>
  );
};

export default BrokerConnect;
