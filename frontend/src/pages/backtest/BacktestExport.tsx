/**
 * 报告导出页面 / Report Export Page
 * 导出回测报告
 */
import React, { useState } from 'react';
import {
  Card,
  Form,
  Select,
  Checkbox,
  Button,
  Space,
  Row,
  Col,
  Progress,
  Alert,
  Divider,
  message,
} from 'antd';
import {
  ExportOutlined,
  FileExcelOutlined,
  FilePdfOutlined,
  FileTextOutlined,
  DownloadOutlined,
} from '@ant-design/icons';
import { useTranslation } from 'react-i18next';

// 导出选项接口 / Export options interface
interface ExportOptions {
  format: 'pdf' | 'excel' | 'html';
  sections: string[];
  includeCharts: boolean;
  includeTrades: boolean;
  language: 'zh' | 'en';
}

const mockBacktests = [
  { id: 'bt-001', name: '动量突破策略 - 2024-01-15' },
  { id: 'bt-002', name: '均值回归策略 - 2024-01-10' },
];

const sectionOptions = [
  { label: '概览摘要', value: 'summary' },
  { label: '收益分析', value: 'returns' },
  { label: '风险指标', value: 'risk' },
  { label: '交易统计', value: 'trades' },
  { label: '持仓分析', value: 'positions' },
  { label: '月度收益', value: 'monthly' },
];

const BacktestExport: React.FC = () => {
  const { t } = useTranslation();
  const [form] = Form.useForm();
  const [exporting, setExporting] = useState(false);
  const [progress, setProgress] = useState(0);

  const handleExport = async (values: ExportOptions & { backtestId: string }) => {
    setExporting(true);
    setProgress(0);

    // 模拟导出进度 / Simulate export progress
    for (let i = 0; i <= 100; i += 10) {
      setProgress(i);
      await new Promise(resolve => setTimeout(resolve, 300));
    }

    setExporting(false);
    message.success(`报告导出成功 (${values.format.toUpperCase()})`);
  };

  const formatIcons: Record<string, React.ReactNode> = {
    pdf: <FilePdfOutlined style={{ color: '#ff4d4f' }} />,
    excel: <FileExcelOutlined style={{ color: '#52c41a' }} />,
    html: <FileTextOutlined style={{ color: '#1890ff' }} />,
  };

  return (
    <div style={{ padding: 24 }}>
      <Card title={<Space><ExportOutlined /><span>{t('backtest.export', '报告导出')}</span></Space>}>
        <Alert
          message="导出说明"
          description="选择回测记录和导出格式，系统将生成包含所选内容的完整回测报告。"
          type="info"
          showIcon
          style={{ marginBottom: 24 }}
        />

        <Form form={form} layout="vertical" onFinish={handleExport} initialValues={{ format: 'pdf', sections: ['summary', 'returns', 'risk'], includeCharts: true, includeTrades: true, language: 'zh' }}>
          <Row gutter={24}>
            <Col span={12}>
              <Form.Item name="backtestId" label="选择回测" rules={[{ required: true, message: '请选择回测记录' }]}>
                <Select placeholder="选择要导出的回测">
                  {mockBacktests.map(bt => <Select.Option key={bt.id} value={bt.id}>{bt.name}</Select.Option>)}
                </Select>
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="format" label="导出格式" rules={[{ required: true }]}>
                <Select>
                  <Select.Option value="pdf">{formatIcons.pdf} PDF 报告</Select.Option>
                  <Select.Option value="excel">{formatIcons.excel} Excel 表格</Select.Option>
                  <Select.Option value="html">{formatIcons.html} HTML 网页</Select.Option>
                </Select>
              </Form.Item>
            </Col>
          </Row>

          <Form.Item name="sections" label="报告内容">
            <Checkbox.Group options={sectionOptions} />
          </Form.Item>

          <Row gutter={24}>
            <Col span={8}>
              <Form.Item name="includeCharts" valuePropName="checked">
                <Checkbox>包含图表</Checkbox>
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item name="includeTrades" valuePropName="checked">
                <Checkbox>包含交易明细</Checkbox>
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item name="language" label="报告语言">
                <Select style={{ width: 120 }}>
                  <Select.Option value="zh">中文</Select.Option>
                  <Select.Option value="en">English</Select.Option>
                </Select>
              </Form.Item>
            </Col>
          </Row>

          <Divider />

          {exporting && (
            <div style={{ marginBottom: 24 }}>
              <Progress percent={progress} status="active" />
            </div>
          )}

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" icon={<DownloadOutlined />} loading={exporting}>
                {exporting ? '导出中...' : '导出报告'}
              </Button>
              <Button onClick={() => form.resetFields()}>重置</Button>
            </Space>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
};

export default BacktestExport;
