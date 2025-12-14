/**
 * 模型预测测试页面 / Model Prediction Test Page
 * 用于测试模型预测功能
 */
import React, { useState } from 'react';
import {
  Card,
  Form,
  Select,
  Button,
  Input,
  Row,
  Col,
  Table,
  Spin,
  Alert,
  Space,
  Divider,
  Statistic,
  Tag,
  message,
} from 'antd';
import {
  ExperimentOutlined,
  PlayCircleOutlined,
  HistoryOutlined,
  ThunderboltOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// 预测结果接口 / Prediction result interface
interface PredictionResult {
  id: string;
  symbol: string;
  timestamp: string;
  prediction: number;
  confidence: number;
  signal: 'buy' | 'sell' | 'hold';
  features: Record<string, number>;
}

// 预测历史接口 / Prediction history interface
interface PredictionHistory {
  id: string;
  modelId: string;
  modelVersion: string;
  inputData: string;
  result: PredictionResult[];
  latency: number;
  createdAt: string;
}

// 模拟模型列表 / Mock model list
const mockModels = [
  { id: 'model-001', name: 'LSTM-Alpha', version: 'v1.2.0' },
  { id: 'model-002', name: 'Transformer-Beta', version: 'v2.0.0' },
  { id: 'model-003', name: 'XGBoost-Gamma', version: 'v1.0.0' },
];

// 模拟预测历史 / Mock prediction history
const mockHistory: PredictionHistory[] = [
  {
    id: 'pred-001',
    modelId: 'model-001',
    modelVersion: 'v1.2.0',
    inputData: '{"symbols": ["AAPL", "GOOGL"]}',
    result: [],
    latency: 125,
    createdAt: '2024-01-18 10:30:00',
  },
  {
    id: 'pred-002',
    modelId: 'model-002',
    modelVersion: 'v2.0.0',
    inputData: '{"symbols": ["MSFT"]}',
    result: [],
    latency: 89,
    createdAt: '2024-01-18 09:15:00',
  },
];

const ModelPredict: React.FC = () => {
  const { t } = useTranslation();
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<PredictionResult[]>([]);
  const [latency, setLatency] = useState<number | null>(null);

  // 信号颜色映射 / Signal color mapping
  const signalColors: Record<string, string> = {
    buy: 'green',
    sell: 'red',
    hold: 'default',
  };

  // 结果表格列 / Result table columns
  const resultColumns: ColumnsType<PredictionResult> = [
    {
      title: t('common.symbol', '标的'),
      dataIndex: 'symbol',
      key: 'symbol',
      render: (symbol: string) => <Tag>{symbol}</Tag>,
    },
    {
      title: t('models.prediction', '预测值'),
      dataIndex: 'prediction',
      key: 'prediction',
      render: (val: number) => val.toFixed(4),
    },
    {
      title: t('models.confidence', '置信度'),
      dataIndex: 'confidence',
      key: 'confidence',
      render: (val: number) => `${(val * 100).toFixed(1)}%`,
    },
    {
      title: t('models.signal', '信号'),
      dataIndex: 'signal',
      key: 'signal',
      render: (signal: string) => (
        <Tag color={signalColors[signal]}>{signal.toUpperCase()}</Tag>
      ),
    },
    {
      title: t('common.timestamp', '时间戳'),
      dataIndex: 'timestamp',
      key: 'timestamp',
    },
  ];

  // 历史表格列 / History table columns
  const historyColumns: ColumnsType<PredictionHistory> = [
    {
      title: t('models.model', '模型'),
      dataIndex: 'modelId',
      key: 'modelId',
      render: (id: string) => mockModels.find(m => m.id === id)?.name || id,
    },
    {
      title: t('models.version', '版本'),
      dataIndex: 'modelVersion',
      key: 'modelVersion',
    },
    {
      title: t('models.latency', '延迟'),
      dataIndex: 'latency',
      key: 'latency',
      render: (val: number) => `${val}ms`,
    },
    {
      title: t('common.createdAt', '时间'),
      dataIndex: 'createdAt',
      key: 'createdAt',
    },
  ];

  // 执行预测 / Execute prediction
  const handlePredict = async (values: { modelId: string; symbols: string }) => {
    setLoading(true);
    setResults([]);
    setLatency(null);

    try {
      // 模拟API调用 / Simulate API call
      await new Promise(resolve => setTimeout(resolve, 1000));

      const symbols = values.symbols.split(',').map(s => s.trim());
      const mockResults: PredictionResult[] = symbols.map((symbol, idx) => ({
        id: `result-${idx}`,
        symbol,
        timestamp: new Date().toISOString(),
        prediction: Math.random() * 0.1 - 0.05,
        confidence: 0.6 + Math.random() * 0.35,
        signal: Math.random() > 0.6 ? 'buy' : Math.random() > 0.3 ? 'hold' : 'sell',
        features: {
          momentum: Math.random(),
          volatility: Math.random(),
          volume_ratio: Math.random(),
        },
      }));

      setResults(mockResults);
      setLatency(Math.floor(Math.random() * 200) + 50);
      message.success('预测完成');
    } catch (error) {
      message.error('预测失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[24, 24]}>
        {/* 预测表单 / Prediction form */}
        <Col span={24}>
          <Card
            title={
              <Space>
                <ExperimentOutlined />
                <span>{t('models.predictTest', '模型预测测试')}</span>
              </Space>
            }
          >
            <Form
              form={form}
              layout="inline"
              onFinish={handlePredict}
              style={{ marginBottom: 16 }}
            >
              <Form.Item
                name="modelId"
                label={t('models.selectModel', '选择模型')}
                rules={[{ required: true, message: '请选择模型' }]}
              >
                <Select style={{ width: 200 }} placeholder="选择模型">
                  {mockModels.map(model => (
                    <Select.Option key={model.id} value={model.id}>
                      {model.name} ({model.version})
                    </Select.Option>
                  ))}
                </Select>
              </Form.Item>
              <Form.Item
                name="symbols"
                label={t('common.symbols', '标的代码')}
                rules={[{ required: true, message: '请输入标的代码' }]}
              >
                <Input
                  style={{ width: 300 }}
                  placeholder="输入标的代码，多个用逗号分隔"
                />
              </Form.Item>
              <Form.Item>
                <Button
                  type="primary"
                  htmlType="submit"
                  icon={<PlayCircleOutlined />}
                  loading={loading}
                >
                  {t('models.runPredict', '执行预测')}
                </Button>
              </Form.Item>
            </Form>

            <Alert
              message="提示"
              description="输入标的代码后点击执行预测，系统将调用选定模型进行实时预测。支持批量预测，多个标的用逗号分隔。"
              type="info"
              showIcon
              style={{ marginBottom: 16 }}
            />
          </Card>
        </Col>

        {/* 预测结果 / Prediction results */}
        <Col span={24}>
          <Card
            title={
              <Space>
                <ThunderboltOutlined />
                <span>{t('models.predictResult', '预测结果')}</span>
              </Space>
            }
            extra={
              latency !== null && (
                <Statistic
                  title="响应延迟"
                  value={latency}
                  suffix="ms"
                  valueStyle={{ fontSize: 14 }}
                />
              )
            }
          >
            <Spin spinning={loading}>
              {results.length > 0 ? (
                <>
                  <Row gutter={16} style={{ marginBottom: 16 }}>
                    <Col span={6}>
                      <Statistic
                        title="预测数量"
                        value={results.length}
                        suffix="个"
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="买入信号"
                        value={results.filter(r => r.signal === 'buy').length}
                        valueStyle={{ color: '#3f8600' }}
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="卖出信号"
                        value={results.filter(r => r.signal === 'sell').length}
                        valueStyle={{ color: '#cf1322' }}
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="平均置信度"
                        value={
                          (results.reduce((sum, r) => sum + r.confidence, 0) /
                            results.length) *
                          100
                        }
                        precision={1}
                        suffix="%"
                      />
                    </Col>
                  </Row>
                  <Table
                    columns={resultColumns}
                    dataSource={results}
                    rowKey="id"
                    pagination={false}
                    size="small"
                  />
                </>
              ) : (
                <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>
                  暂无预测结果，请先执行预测
                </div>
              )}
            </Spin>
          </Card>
        </Col>

        {/* 预测历史 / Prediction history */}
        <Col span={24}>
          <Card
            title={
              <Space>
                <HistoryOutlined />
                <span>{t('models.predictHistory', '预测历史')}</span>
              </Space>
            }
          >
            <Table
              columns={historyColumns}
              dataSource={mockHistory}
              rowKey="id"
              pagination={{ pageSize: 5 }}
              size="small"
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default ModelPredict;
