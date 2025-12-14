/**
 * 日志导出页面 / Log Export Page
 * 导出审计日志数据
 */
import React, { useState } from 'react';
import {
  Card,
  Form,
  Select,
  DatePicker,
  Checkbox,
  Button,
  Space,
  Progress,
  Alert,
  Table,
  Tag,
  message,
  Divider,
} from 'antd';
import {
  ExportOutlined,
  DownloadOutlined,
  FileExcelOutlined,
  FileTextOutlined,
  HistoryOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

const { RangePicker } = DatePicker;

// 导出历史接口 / Export history interface
interface ExportHistory {
  id: string;
  filename: string;
  format: string;
  dateRange: string;
  size: string;
  status: 'completed' | 'processing' | 'failed';
  createdAt: string;
}

// 模拟数据 / Mock data
const mockHistory: ExportHistory[] = [
  { id: 'exp-001', filename: 'audit_logs_2024-01-15_2024-01-18.csv', format: 'CSV', dateRange: '2024-01-15 ~ 2024-01-18', size: '2.5 MB', status: 'completed', createdAt: '2024-01-18 10:30:00' },
  { id: 'exp-002', filename: 'audit_logs_2024-01-01_2024-01-14.xlsx', format: 'Excel', dateRange: '2024-01-01 ~ 2024-01-14', size: '8.2 MB', status: 'completed', createdAt: '2024-01-15 09:00:00' },
  { id: 'exp-003', filename: 'audit_logs_2023-12.json', format: 'JSON', dateRange: '2023-12-01 ~ 2023-12-31', size: '15.6 MB', status: 'completed', createdAt: '2024-01-02 14:20:00' },
];

const logTypes = [
  { value: 'all', label: '全部日志' },
  { value: 'api', label: 'API请求日志' },
  { value: 'auth', label: '认证日志' },
  { value: 'trade', label: '交易日志' },
  { value: 'system', label: '系统日志' },
  { value: 'error', label: '错误日志' },
];

const LogExport: React.FC = () => {
  const { t } = useTranslation();
  const [form] = Form.useForm();
  const [exporting, setExporting] = useState(false);
  const [progress, setProgress] = useState(0);

  const handleExport = async (values: { format: string; dateRange: [string, string]; logTypes: string[]; includeDetails: boolean }) => {
    setExporting(true);
    setProgress(0);

    for (let i = 0; i <= 100; i += 5) {
      await new Promise(resolve => setTimeout(resolve, 200));
      setProgress(i);
    }

    setExporting(false);
    message.success('日志导出成功');
  };

  const columns: ColumnsType<ExportHistory> = [
    { title: t('audit.filename', '文件名'), dataIndex: 'filename', key: 'filename', render: (name: string) => <code>{name}</code> },
    { title: t('audit.format', '格式'), dataIndex: 'format', key: 'format', render: (f: string) => <Tag>{f}</Tag> },
    { title: t('audit.dateRange', '日期范围'), dataIndex: 'dateRange', key: 'dateRange' },
    { title: t('audit.size', '大小'), dataIndex: 'size', key: 'size' },
    {
      title: t('common.status', '状态'), dataIndex: 'status', key: 'status',
      render: (status: string) => <Tag color={status === 'completed' ? 'green' : status === 'processing' ? 'blue' : 'red'}>{status === 'completed' ? '已完成' : status === 'processing' ? '处理中' : '失败'}</Tag>,
    },
    { title: t('common.createdAt', '创建时间'), dataIndex: 'createdAt', key: 'createdAt' },
    {
      title: t('common.actions', '操作'), key: 'actions',
      render: (_, record) => (
        <Button type="link" size="small" icon={<DownloadOutlined />} disabled={record.status !== 'completed'}>下载</Button>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Card title={<Space><ExportOutlined /><span>{t('audit.export', '日志导出')}</span></Space>}>
        <Alert message="导出说明" description="选择日期范围和日志类型，系统将生成对应的日志文件供下载。大量数据导出可能需要较长时间。" type="info" showIcon style={{ marginBottom: 24 }} />

        <Form form={form} layout="vertical" onFinish={handleExport} initialValues={{ format: 'csv', logTypes: ['all'], includeDetails: true }}>
          <Form.Item name="dateRange" label="日期范围" rules={[{ required: true, message: '请选择日期范围' }]}>
            <RangePicker style={{ width: '100%' }} />
          </Form.Item>

          <Form.Item name="logTypes" label="日志类型">
            <Checkbox.Group options={logTypes} />
          </Form.Item>

          <Form.Item name="format" label="导出格式">
            <Select>
              <Select.Option value="csv"><FileTextOutlined /> CSV</Select.Option>
              <Select.Option value="excel"><FileExcelOutlined /> Excel</Select.Option>
              <Select.Option value="json"><FileTextOutlined /> JSON</Select.Option>
            </Select>
          </Form.Item>

          <Form.Item name="includeDetails" valuePropName="checked">
            <Checkbox>包含详细信息（请求体、响应体等）</Checkbox>
          </Form.Item>

          {exporting && (
            <div style={{ marginBottom: 24 }}>
              <Progress percent={progress} status="active" />
            </div>
          )}

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" icon={<DownloadOutlined />} loading={exporting}>
                {exporting ? '导出中...' : '开始导出'}
              </Button>
              <Button onClick={() => form.resetFields()}>重置</Button>
            </Space>
          </Form.Item>
        </Form>
      </Card>

      <Card title={<Space><HistoryOutlined /><span>{t('audit.exportHistory', '导出历史')}</span></Space>} style={{ marginTop: 16 }}>
        <Table columns={columns} dataSource={mockHistory} rowKey="id" pagination={{ pageSize: 5 }} size="small" />
      </Card>
    </div>
  );
};

export default LogExport;
