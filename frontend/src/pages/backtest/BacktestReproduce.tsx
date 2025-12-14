/**
 * 回测复现页面 / Backtest Reproduce Page
 * 复现历史回测结果
 */
import React, { useState } from 'react';
import {
  Card,
  Form,
  Select,
  Button,
  Space,
  Alert,
  Descriptions,
  Tag,
  Row,
  Col,
  Statistic,
  Steps,
  Result,
  Spin,
  message,
} from 'antd';
import {
  ReloadOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  ExperimentOutlined,
  HistoryOutlined,
} from '@ant-design/icons';
import { useTranslation } from 'react-i18next';

// 回测记录接口 / Backtest record interface
interface BacktestRecord {
  id: string;
  strategyName: string;
  strategyVersion: string;
  modelVersion: string;
  dataVersion: string;
  startDate: string;
  endDate: string;
  totalReturn: number;
  sharpeRatio: number;
  maxDrawdown: number;
  createdAt: string;
}

// 模拟数据 / Mock data
const mockRecords: BacktestRecord[] = [
  {
    id: 'bt-001', strategyName: '动量突破策略', strategyVersion: 'v2.0.0',
    modelVersion: 'v1.2.0', dataVersion: 'dvc-v1.0',
    startDate: '2023-01-01', endDate: '2023-12-31',
    totalReturn: 0.2534, sharpeRatio: 1.85, maxDrawdown: 0.1234,
    createdAt: '2024-01-15 10:30:00',
  },
  {
    id: 'bt-002', strategyName: '均值回归策略', strategyVersion: 'v1.5.0',
    modelVersion: 'v1.0.0', dataVersion: 'dvc-v0.9',
    startDate: '2023-06-01', endDate: '2023-12-31',
    totalReturn: 0.1256, sharpeRatio: 1.25, maxDrawdown: 0.0856,
    createdAt: '2024-01-10 14:20:00',
  },
];

const BacktestReproduce: React.FC = () => {
  const { t } = useTranslation();
  const [form] = Form.useForm();
  const [selectedRecord, setSelectedRecord] = useState<BacktestRecord | null>(null);
  const [reproducing, setReproducing] = useState(false);
  const [currentStep, setCurrentStep] = useState(0);
  const [result, setResult] = useState<{ success: boolean; deviation: number } | null>(null);

  const handleSelectRecord = (recordId: string) => {
    const record = mockRecords.find(r => r.id === recordId);
    setSelectedRecord(record || null);
    setResult(null);
    setCurrentStep(0);
  };

  const handleReproduce = async () => {
    if (!selectedRecord) return;
    setReproducing(true);
    setResult(null);

    // 模拟复现步骤 / Simulate reproduce steps
    for (let i = 0; i <= 3; i++) {
      setCurrentStep(i);
      await new Promise(resolve => setTimeout(resolve, 1500));
    }

    // 模拟结果 / Simulate result
    const deviation = Math.random() * 0.001; // 0-0.1% deviation
    setResult({ success: deviation < 0.0005, deviation });
    setReproducing(false);
    message.success('复现完成');
  };

  const steps = [
    { title: '加载版本', description: '加载策略、模型、数据版本' },
    { title: '初始化环境', description: '配置回测参数' },
    { title: '执行回测', description: '运行回测引擎' },
    { title: '对比结果', description: '验证复现保真度' },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Card
        title={<Space><ReloadOutlined /><span>{t('backtest.reproduce', '回测复现')}</span></Space>}
      >
        <Alert
          message="回测复现说明"
          description="选择历史回测记录，系统将使用相同的策略版本、模型版本和数据版本重新执行回测，验证结果的可复现性。"
          type="info"
          showIcon
          style={{ marginBottom: 24 }}
        />

        <Form form={form} layout="inline" style={{ marginBottom: 24 }}>
          <Form.Item label="选择回测记录" name="recordId" rules={[{ required: true }]}>
            <Select style={{ width: 300 }} placeholder="选择要复现的回测" onChange={handleSelectRecord}>
              {mockRecords.map(r => (
                <Select.Option key={r.id} value={r.id}>
                  {r.strategyName} - {r.createdAt}
                </Select.Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item>
            <Button type="primary" icon={<ExperimentOutlined />} onClick={handleReproduce} loading={reproducing} disabled={!selectedRecord}>
              开始复现
            </Button>
          </Form.Item>
        </Form>

        {selectedRecord && (
          <Card size="small" title="原始回测信息" style={{ marginBottom: 24 }}>
            <Descriptions column={3} size="small">
              <Descriptions.Item label="策略名称">{selectedRecord.strategyName}</Descriptions.Item>
              <Descriptions.Item label="策略版本"><Tag color="blue">{selectedRecord.strategyVersion}</Tag></Descriptions.Item>
              <Descriptions.Item label="模型版本"><Tag color="green">{selectedRecord.modelVersion}</Tag></Descriptions.Item>
              <Descriptions.Item label="数据版本"><Tag color="orange">{selectedRecord.dataVersion}</Tag></Descriptions.Item>
              <Descriptions.Item label="回测区间">{selectedRecord.startDate} ~ {selectedRecord.endDate}</Descriptions.Item>
              <Descriptions.Item label="创建时间">{selectedRecord.createdAt}</Descriptions.Item>
            </Descriptions>
            <Row gutter={16} style={{ marginTop: 16 }}>
              <Col span={8}><Statistic title="总收益率" value={selectedRecord.totalReturn * 100} precision={2} suffix="%" valueStyle={{ color: '#3f8600' }} /></Col>
              <Col span={8}><Statistic title="夏普比率" value={selectedRecord.sharpeRatio} precision={2} /></Col>
              <Col span={8}><Statistic title="最大回撤" value={selectedRecord.maxDrawdown * 100} precision={2} suffix="%" valueStyle={{ color: '#cf1322' }} /></Col>
            </Row>
          </Card>
        )}

        {(reproducing || result) && (
          <Card size="small" title="复现进度">
            <Steps current={currentStep} items={steps.map((s, i) => ({
              title: s.title,
              description: s.description,
              status: i < currentStep ? 'finish' : i === currentStep ? (reproducing ? 'process' : 'finish') : 'wait',
            }))} />

            {result && (
              <div style={{ marginTop: 24 }}>
                <Result
                  status={result.success ? 'success' : 'warning'}
                  icon={result.success ? <CheckCircleOutlined /> : <CloseCircleOutlined />}
                  title={result.success ? '复现成功' : '复现存在偏差'}
                  subTitle={`结果偏差: ${(result.deviation * 100).toFixed(4)}%`}
                  extra={[
                    <Button key="detail" type="primary">查看详细对比</Button>,
                    <Button key="export">导出报告</Button>,
                  ]}
                />
              </div>
            )}
          </Card>
        )}
      </Card>
    </div>
  );
};

export default BacktestReproduce;
