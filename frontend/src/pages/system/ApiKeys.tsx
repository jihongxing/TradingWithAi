/**
 * API密钥管理页面 / API Keys Management Page
 * 管理系统API密钥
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
  message,
  Popconfirm,
  Typography,
  Alert,
  Descriptions,
  DatePicker,
} from 'antd';
import {
  KeyOutlined,
  PlusOutlined,
  CopyOutlined,
  DeleteOutlined,
  EyeOutlined,
  EyeInvisibleOutlined,
  ReloadOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

const { Text } = Typography;

// API密钥接口 / API key interface
interface ApiKey {
  id: string;
  name: string;
  key: string;
  permissions: string[];
  status: 'active' | 'inactive' | 'expired';
  lastUsed: string;
  expiresAt: string;
  createdAt: string;
  createdBy: string;
}

// 模拟数据 / Mock data
const mockKeys: ApiKey[] = [
  { id: 'key-001', name: '生产环境密钥', key: 'sk_live_xxxxxxxxxxxxxxxxxxxx', permissions: ['read', 'write', 'trade'], status: 'active', lastUsed: '2024-01-18 10:30:00', expiresAt: '2025-01-18', createdAt: '2024-01-01', createdBy: 'admin' },
  { id: 'key-002', name: '测试环境密钥', key: 'sk_test_xxxxxxxxxxxxxxxxxxxx', permissions: ['read', 'write'], status: 'active', lastUsed: '2024-01-17 15:20:00', expiresAt: '2024-06-01', createdAt: '2024-01-01', createdBy: 'admin' },
  { id: 'key-003', name: '只读密钥', key: 'sk_read_xxxxxxxxxxxxxxxxxxxx', permissions: ['read'], status: 'inactive', lastUsed: '2024-01-10 09:00:00', expiresAt: '2024-03-01', createdAt: '2023-12-01', createdBy: 'developer' },
  { id: 'key-004', name: '过期密钥', key: 'sk_old_xxxxxxxxxxxxxxxxxxxxx', permissions: ['read'], status: 'expired', lastUsed: '2023-12-31 23:59:59', expiresAt: '2024-01-01', createdAt: '2023-06-01', createdBy: 'admin' },
];

const permissionOptions = [
  { value: 'read', label: '读取' },
  { value: 'write', label: '写入' },
  { value: 'trade', label: '交易' },
  { value: 'admin', label: '管理' },
];

const ApiKeys: React.FC = () => {
  const { t } = useTranslation();
  const [keys, setKeys] = useState<ApiKey[]>(mockKeys);
  const [addVisible, setAddVisible] = useState(false);
  const [newKeyVisible, setNewKeyVisible] = useState(false);
  const [newKey, setNewKey] = useState<string>('');
  const [visibleKeys, setVisibleKeys] = useState<Set<string>>(new Set());
  const [form] = Form.useForm();

  const statusColors: Record<string, string> = {
    active: 'green', inactive: 'default', expired: 'red',
  };

  const toggleKeyVisibility = (id: string) => {
    setVisibleKeys(prev => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const handleCopy = (key: string) => {
    navigator.clipboard.writeText(key);
    message.success('已复制到剪贴板');
  };

  const handleCreate = (values: { name: string; permissions: string[]; expiresAt: string }) => {
    const generatedKey = `sk_${Math.random().toString(36).substr(2, 24)}`;
    const newApiKey: ApiKey = {
      id: `key-${Date.now()}`,
      name: values.name,
      key: generatedKey,
      permissions: values.permissions,
      status: 'active',
      lastUsed: '-',
      expiresAt: values.expiresAt,
      createdAt: new Date().toISOString().split('T')[0],
      createdBy: 'admin',
    };
    setKeys(prev => [...prev, newApiKey]);
    setNewKey(generatedKey);
    setAddVisible(false);
    setNewKeyVisible(true);
    form.resetFields();
  };

  const handleDelete = (id: string) => {
    setKeys(prev => prev.filter(k => k.id !== id));
    message.success('密钥已删除');
  };

  const handleToggleStatus = (id: string) => {
    setKeys(prev => prev.map(k => k.id === id ? { ...k, status: k.status === 'active' ? 'inactive' : 'active' } : k));
  };

  const columns: ColumnsType<ApiKey> = [
    { title: t('system.keyName', '密钥名称'), dataIndex: 'name', key: 'name' },
    {
      title: t('system.apiKey', 'API密钥'), dataIndex: 'key', key: 'key',
      render: (key: string, record) => (
        <Space>
          <Text code>{visibleKeys.has(record.id) ? key : key.replace(/./g, '*').slice(0, 20) + '...'}</Text>
          <Button type="text" size="small" icon={visibleKeys.has(record.id) ? <EyeInvisibleOutlined /> : <EyeOutlined />} onClick={() => toggleKeyVisibility(record.id)} />
          <Button type="text" size="small" icon={<CopyOutlined />} onClick={() => handleCopy(key)} />
        </Space>
      ),
    },
    {
      title: t('system.permissions', '权限'), dataIndex: 'permissions', key: 'permissions',
      render: (perms: string[]) => perms.map(p => <Tag key={p}>{permissionOptions.find(o => o.value === p)?.label || p}</Tag>),
    },
    {
      title: t('common.status', '状态'), dataIndex: 'status', key: 'status',
      render: (status: string, record) => (
        <Space>
          <Tag color={statusColors[status]}>{status.toUpperCase()}</Tag>
          {status !== 'expired' && <Switch size="small" checked={status === 'active'} onChange={() => handleToggleStatus(record.id)} />}
        </Space>
      ),
    },
    { title: t('system.lastUsed', '最后使用'), dataIndex: 'lastUsed', key: 'lastUsed' },
    { title: t('system.expiresAt', '过期时间'), dataIndex: 'expiresAt', key: 'expiresAt' },
    {
      title: t('common.actions', '操作'), key: 'actions',
      render: (_, record) => (
        <Space>
          <Button type="link" size="small" icon={<ReloadOutlined />} onClick={() => message.info('重新生成功能开发中')}>重新生成</Button>
          <Popconfirm title="确定删除此密钥？" onConfirm={() => handleDelete(record.id)} okText="确定" cancelText="取消">
            <Button type="link" size="small" danger icon={<DeleteOutlined />}>删除</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Alert message="安全提示" description="API密钥具有访问系统的权限，请妥善保管，不要泄露给他人。" type="warning" showIcon style={{ marginBottom: 16 }} />

      <Card
        title={<Space><KeyOutlined /><span>{t('system.apiKeys', 'API密钥管理')}</span></Space>}
        extra={<Button type="primary" icon={<PlusOutlined />} onClick={() => setAddVisible(true)}>创建密钥</Button>}
      >
        <Table columns={columns} dataSource={keys} rowKey="id" pagination={{ pageSize: 10 }} />
      </Card>

      <Modal title="创建API密钥" open={addVisible} onCancel={() => setAddVisible(false)} onOk={() => form.submit()} okText="创建">
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item name="name" label="密钥名称" rules={[{ required: true, message: '请输入密钥名称' }]}>
            <Input placeholder="输入密钥名称" />
          </Form.Item>
          <Form.Item name="permissions" label="权限" rules={[{ required: true, message: '请选择权限' }]}>
            <Select mode="multiple" placeholder="选择权限" options={permissionOptions} />
          </Form.Item>
          <Form.Item name="expiresAt" label="过期时间" rules={[{ required: true, message: '请选择过期时间' }]}>
            <DatePicker style={{ width: '100%' }} />
          </Form.Item>
        </Form>
      </Modal>

      <Modal title="密钥已创建" open={newKeyVisible} onCancel={() => setNewKeyVisible(false)} footer={<Button type="primary" onClick={() => setNewKeyVisible(false)}>我已保存</Button>}>
        <Alert message="请立即保存此密钥" description="密钥只会显示一次，关闭后将无法再次查看完整密钥。" type="warning" showIcon style={{ marginBottom: 16 }} />
        <Descriptions column={1}>
          <Descriptions.Item label="API密钥">
            <Space>
              <Text code copyable>{newKey}</Text>
            </Space>
          </Descriptions.Item>
        </Descriptions>
      </Modal>
    </div>
  );
};

export default ApiKeys;
