/**
 * Jupyter入口页面 / Jupyter Entry Page
 * 提供Jupyter Notebook的入口和管理
 */
import React, { useState } from 'react';
import {
  Card,
  Row,
  Col,
  Button,
  Space,
  Table,
  Tag,
  Alert,
  Statistic,
  Modal,
  Form,
  Input,
  Select,
  message,
} from 'antd';
import {
  CodeOutlined,
  PlayCircleOutlined,
  StopOutlined,
  PlusOutlined,
  ExportOutlined,
  FolderOpenOutlined,
  CloudServerOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// Notebook接口 / Notebook interface
interface NotebookInfo {
  id: string;
  name: string;
  path: string;
  kernel: string;
  status: 'running' | 'idle' | 'stopped';
  lastModified: string;
  createdBy: string;
}

// 服务器状态接口 / Server status interface
interface ServerStatus {
  url: string;
  status: 'running' | 'stopped';
  uptime: string;
  activeKernels: number;
  memoryUsage: number;
}

// 模拟数据 / Mock data
const mockServer: ServerStatus = {
  url: 'http://localhost:8888',
  status: 'running',
  uptime: '5天 12小时',
  activeKernels: 3,
  memoryUsage: 2.5,
};

const mockNotebooks: NotebookInfo[] = [
  { id: 'nb-001', name: '数据探索分析.ipynb', path: '/notebooks/research/', kernel: 'Python 3.11', status: 'running', lastModified: '2024-01-18 10:30:00', createdBy: 'researcher' },
  { id: 'nb-002', name: '特征工程实验.ipynb', path: '/notebooks/features/', kernel: 'Python 3.11', status: 'idle', lastModified: '2024-01-17 15:20:00', createdBy: 'admin' },
  { id: 'nb-003', name: '模型训练测试.ipynb', path: '/notebooks/models/', kernel: 'Python 3.11', status: 'stopped', lastModified: '2024-01-16 09:00:00', createdBy: 'researcher' },
  { id: 'nb-004', name: '回测结果分析.ipynb', path: '/notebooks/backtest/', kernel: 'Python 3.11', status: 'stopped', lastModified: '2024-01-15 14:00:00', createdBy: 'analyst' },
];

const JupyterEntry: React.FC = () => {
  const { t } = useTranslation();
  const [createVisible, setCreateVisible] = useState(false);
  const [form] = Form.useForm();

  const statusConfig: Record<string, { color: string; text: string }> = {
    running: { color: 'green', text: '运行中' },
    idle: { color: 'orange', text: '空闲' },
    stopped: { color: 'default', text: '已停止' },
  };

  const handleOpenJupyter = () => {
    window.open(mockServer.url, '_blank');
  };

  const handleOpenNotebook = (notebook: NotebookInfo) => {
    window.open(`${mockServer.url}/notebooks${notebook.path}${notebook.name}`, '_blank');
  };

  const handleCreate = (values: { name: string; path: string; kernel: string }) => {
    message.success(`Notebook "${values.name}" 创建成功`);
    setCreateVisible(false);
    form.resetFields();
  };

  const columns: ColumnsType<NotebookInfo> = [
    {
      title: t('research.notebookName', 'Notebook'), dataIndex: 'name', key: 'name',
      render: (name: string, record) => (
        <Button type="link" onClick={() => handleOpenNotebook(record)} style={{ padding: 0 }}>
          <Space><CodeOutlined />{name}</Space>
        </Button>
      ),
    },
    { title: t('research.path', '路径'), dataIndex: 'path', key: 'path', render: (p: string) => <code>{p}</code> },
    { title: t('research.kernel', '内核'), dataIndex: 'kernel', key: 'kernel', render: (k: string) => <Tag>{k}</Tag> },
    {
      title: t('common.status', '状态'), dataIndex: 'status', key: 'status',
      render: (status: string) => <Tag color={statusConfig[status].color}>{statusConfig[status].text}</Tag>,
    },
    { title: t('common.lastModified', '最后修改'), dataIndex: 'lastModified', key: 'lastModified' },
    { title: t('common.createdBy', '创建人'), dataIndex: 'createdBy', key: 'createdBy' },
    {
      title: t('common.actions', '操作'), key: 'actions',
      render: (_, record) => (
        <Space>
          <Button type="link" size="small" icon={<ExportOutlined />} onClick={() => handleOpenNotebook(record)}>打开</Button>
          {record.status === 'running' && <Button type="link" size="small" danger icon={<StopOutlined />}>停止内核</Button>}
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={6}>
          <Card>
            <Statistic
              title="Jupyter服务"
              value={mockServer.status === 'running' ? '运行中' : '已停止'}
              valueStyle={{ color: mockServer.status === 'running' ? '#3f8600' : '#cf1322' }}
              prefix={<CloudServerOutlined />}
            />
          </Card>
        </Col>
        <Col span={6}><Card><Statistic title="运行时间" value={mockServer.uptime} /></Card></Col>
        <Col span={6}><Card><Statistic title="活跃内核" value={mockServer.activeKernels} /></Card></Col>
        <Col span={6}><Card><Statistic title="内存使用" value={mockServer.memoryUsage} suffix="GB" /></Card></Col>
      </Row>

      <Alert
        message="Jupyter Notebook"
        description={
          <Space>
            <span>Jupyter服务地址: <a href={mockServer.url} target="_blank" rel="noopener noreferrer">{mockServer.url}</a></span>
            <Button type="primary" size="small" icon={<ExportOutlined />} onClick={handleOpenJupyter}>打开Jupyter</Button>
          </Space>
        }
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
      />

      <Card
        title={<Space><CodeOutlined /><span>{t('research.notebooks', 'Notebooks')}</span></Space>}
        extra={
          <Space>
            <Button icon={<FolderOpenOutlined />} onClick={handleOpenJupyter}>浏览文件</Button>
            <Button type="primary" icon={<PlusOutlined />} onClick={() => setCreateVisible(true)}>新建Notebook</Button>
          </Space>
        }
      >
        <Table columns={columns} dataSource={mockNotebooks} rowKey="id" pagination={{ pageSize: 10 }} size="small" />
      </Card>

      <Modal title="新建Notebook" open={createVisible} onCancel={() => setCreateVisible(false)} onOk={() => form.submit()} okText="创建">
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item name="name" label="Notebook名称" rules={[{ required: true, message: '请输入名称' }]}>
            <Input placeholder="输入Notebook名称" suffix=".ipynb" />
          </Form.Item>
          <Form.Item name="path" label="保存路径" rules={[{ required: true }]}>
            <Select placeholder="选择保存路径">
              <Select.Option value="/notebooks/research/">研究分析</Select.Option>
              <Select.Option value="/notebooks/features/">特征工程</Select.Option>
              <Select.Option value="/notebooks/models/">模型开发</Select.Option>
              <Select.Option value="/notebooks/backtest/">回测分析</Select.Option>
            </Select>
          </Form.Item>
          <Form.Item name="kernel" label="内核" initialValue="python3">
            <Select>
              <Select.Option value="python3">Python 3.11</Select.Option>
              <Select.Option value="python3-ml">Python 3.11 (ML)</Select.Option>
            </Select>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default JupyterEntry;
