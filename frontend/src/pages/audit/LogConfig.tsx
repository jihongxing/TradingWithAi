/**
 * 日志配置页面 / Log Configuration Page
 * 配置审计日志的记录规则
 */
import React, { useState } from 'react';
import {
  Card,
  Form,
  Switch,
  Select,
  InputNumber,
  Button,
  Space,
  Table,
  Tag,
  message,
  Divider,
  Alert,
  Descriptions,
} from 'antd';
import {
  SettingOutlined,
  SaveOutlined,
  PlusOutlined,
  DeleteOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// 日志规则接口 / Log rule interface
interface LogRule {
  id: string;
  name: string;
  pattern: string;
  level: 'debug' | 'info' | 'warning' | 'error';
  enabled: boolean;
  retention: number;
}

// 模拟数据 / Mock data
const mockRules: LogRule[] = [
  { id: 'rule-001', name: 'API请求日志', pattern: '/api/**', level: 'info', enabled: true, retention: 30 },
  { id: 'rule-002', name: '认证日志', pattern: '/auth/**', level: 'info', enabled: true, retention: 90 },
  { id: 'rule-003', name: '交易日志', pattern: '/api/v1/orders/**', level: 'info', enabled: true, retention: 365 },
  { id: 'rule-004', name: '错误日志', pattern: '**', level: 'error', enabled: true, retention: 180 },
  { id: 'rule-005', name: '调试日志', pattern: '**', level: 'debug', enabled: false, retention: 7 },
];

const mockConfig = {
  enabled: true,
  defaultLevel: 'info',
  maxLogSize: 100,
  compressionEnabled: true,
  asyncLogging: true,
  sensitiveFields: ['password', 'token', 'api_key', 'secret'],
};

const LogConfig: React.FC = () => {
  const { t } = useTranslation();
  const [form] = Form.useForm();
  const [rules, setRules] = useState<LogRule[]>(mockRules);

  const handleSave = (values: typeof mockConfig) => {
    message.success('配置保存成功');
  };

  const handleToggleRule = (id: string, enabled: boolean) => {
    setRules(prev => prev.map(r => r.id === id ? { ...r, enabled } : r));
    message.success(enabled ? '规则已启用' : '规则已禁用');
  };

  const handleDeleteRule = (id: string) => {
    setRules(prev => prev.filter(r => r.id !== id));
    message.success('规则已删除');
  };

  const levelColors: Record<string, string> = {
    debug: 'default', info: 'blue', warning: 'orange', error: 'red',
  };

  const columns: ColumnsType<LogRule> = [
    { title: t('audit.ruleName', '规则名称'), dataIndex: 'name', key: 'name' },
    { title: t('audit.pattern', '匹配模式'), dataIndex: 'pattern', key: 'pattern', render: (p: string) => <code>{p}</code> },
    { title: t('audit.level', '日志级别'), dataIndex: 'level', key: 'level', render: (level: string) => <Tag color={levelColors[level]}>{level.toUpperCase()}</Tag> },
    { title: t('audit.retention', '保留天数'), dataIndex: 'retention', key: 'retention', render: (d: number) => `${d}天` },
    {
      title: t('audit.enabled', '启用'), dataIndex: 'enabled', key: 'enabled',
      render: (enabled: boolean, record) => <Switch checked={enabled} onChange={(checked) => handleToggleRule(record.id, checked)} />,
    },
    {
      title: t('common.actions', '操作'), key: 'actions',
      render: (_, record) => (
        <Button type="link" size="small" danger icon={<DeleteOutlined />} onClick={() => handleDeleteRule(record.id)}>删除</Button>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Card title={<Space><SettingOutlined /><span>{t('audit.config', '日志配置')}</span></Space>}>
        <Form form={form} layout="vertical" onFinish={handleSave} initialValues={mockConfig}>
          <Alert message="配置说明" description="修改日志配置后需要重启服务才能生效。请谨慎修改生产环境配置。" type="warning" showIcon style={{ marginBottom: 24 }} />

          <Descriptions title="基础配置" bordered column={2} size="small" style={{ marginBottom: 24 }}>
            <Descriptions.Item label="日志记录">
              <Form.Item name="enabled" valuePropName="checked" noStyle><Switch /></Form.Item>
            </Descriptions.Item>
            <Descriptions.Item label="默认级别">
              <Form.Item name="defaultLevel" noStyle>
                <Select style={{ width: 120 }}>
                  <Select.Option value="debug">DEBUG</Select.Option>
                  <Select.Option value="info">INFO</Select.Option>
                  <Select.Option value="warning">WARNING</Select.Option>
                  <Select.Option value="error">ERROR</Select.Option>
                </Select>
              </Form.Item>
            </Descriptions.Item>
            <Descriptions.Item label="单文件大小限制">
              <Form.Item name="maxLogSize" noStyle><InputNumber min={10} max={1000} addonAfter="MB" /></Form.Item>
            </Descriptions.Item>
            <Descriptions.Item label="压缩归档">
              <Form.Item name="compressionEnabled" valuePropName="checked" noStyle><Switch /></Form.Item>
            </Descriptions.Item>
            <Descriptions.Item label="异步写入">
              <Form.Item name="asyncLogging" valuePropName="checked" noStyle><Switch /></Form.Item>
            </Descriptions.Item>
            <Descriptions.Item label="敏感字段">
              <Form.Item name="sensitiveFields" noStyle>
                <Select mode="tags" style={{ width: 300 }} placeholder="添加敏感字段" />
              </Form.Item>
            </Descriptions.Item>
          </Descriptions>

          <Form.Item>
            <Button type="primary" htmlType="submit" icon={<SaveOutlined />}>保存配置</Button>
          </Form.Item>
        </Form>
      </Card>

      <Card
        title={<Space><SettingOutlined /><span>{t('audit.rules', '日志规则')}</span></Space>}
        extra={<Button type="primary" icon={<PlusOutlined />} onClick={() => message.info('添加规则功能开发中')}>添加规则</Button>}
        style={{ marginTop: 16 }}
      >
        <Table columns={columns} dataSource={rules} rowKey="id" pagination={false} size="small" />
      </Card>
    </div>
  );
};

export default LogConfig;
