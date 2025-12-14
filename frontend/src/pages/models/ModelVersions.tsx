/**
 * 模型版本页面 / Model Versions Page
 * 管理模型的版本历史和版本对比
 */
import React, { useState } from 'react';
import {
  Card,
  Table,
  Button,
  Space,
  Tag,
  Modal,
  Descriptions,
  Timeline,
  Tabs,
  Row,
  Col,
  Statistic,
  Select,
  message,
  Tooltip,
  Badge,
} from 'antd';
import {
  HistoryOutlined,
  RollbackOutlined,
  DiffOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
  ExperimentOutlined,
  CloudUploadOutlined,
  DeleteOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// 模型版本接口 / Model version interface
interface ModelVersion {
  id: string;
  version: string;
  modelId: string;
  modelName: string;
  stage: 'development' | 'staging' | 'production' | 'archived';
  status: 'active' | 'deprecated' | 'deleted';
  metrics: {
    accuracy: number;
    precision: number;
    recall: number;
    f1Score: number;
    sharpeRatio?: number;
    maxDrawdown?: number;
  };
  parameters: Record<string, unknown>;
  artifacts: string[];
  gitCommit: string;
  dataVersion: string;
  createdBy: string;
  createdAt: string;
  description: string;
}

// 模拟数据 / Mock data
const mockVersions: ModelVersion[] = [
  {
    id: 'v1',
    version: 'v1.2.0',
    modelId: 'model-001',
    modelName: 'LSTM-Alpha',
    stage: 'production',
    status: 'active',
    metrics: { accuracy: 0.85, precision: 0.82, recall: 0.88, f1Score: 0.85, sharpeRatio: 1.8, maxDrawdown: 0.12 },
    parameters: { layers: 3, units: 128, dropout: 0.2 },
    artifacts: ['model.pkl', 'scaler.pkl', 'config.json'],
    gitCommit: 'abc123',
    dataVersion: 'dvc-v1.0',
    createdBy: 'admin',
    createdAt: '2024-01-15 10:30:00',
    description: '生产版本，优化了特征工程',
  },
  {
    id: 'v2',
    version: 'v1.1.0',
    modelId: 'model-001',
    modelName: 'LSTM-Alpha',
    stage: 'archived',
    status: 'deprecated',
    metrics: { accuracy: 0.82, precision: 0.80, recall: 0.84, f1Score: 0.82, sharpeRatio: 1.5, maxDrawdown: 0.15 },
    parameters: { layers: 2, units: 64, dropout: 0.3 },
    artifacts: ['model.pkl', 'scaler.pkl'],
    gitCommit: 'def456',
    dataVersion: 'dvc-v0.9',
    createdBy: 'researcher',
    createdAt: '2024-01-10 14:20:00',
    description: '初始版本',
  },
  {
    id: 'v3',
    version: 'v1.3.0-beta',
    modelId: 'model-001',
    modelName: 'LSTM-Alpha',
    stage: 'staging',
    status: 'active',
    metrics: { accuracy: 0.87, precision: 0.85, recall: 0.89, f1Score: 0.87, sharpeRatio: 2.0, maxDrawdown: 0.10 },
    parameters: { layers: 4, units: 256, dropout: 0.15 },
    artifacts: ['model.pkl', 'scaler.pkl', 'config.json', 'features.json'],
    gitCommit: 'ghi789',
    dataVersion: 'dvc-v1.1',
    createdBy: 'admin',
    createdAt: '2024-01-18 09:15:00',
    description: '测试版本，增加了注意力机制',
  },
];

const ModelVersions: React.FC = () => {
  const { t } = useTranslation();
  const [selectedVersion, setSelectedVersion] = useState<ModelVersion | null>(null);
  const [detailVisible, setDetailVisible] = useState(false);
  const [compareVisible, setCompareVisible] = useState(false);
  const [compareVersions, setCompareVersions] = useState<string[]>([]);

  // 阶段标签颜色 / Stage tag colors
  const stageColors: Record<string, string> = {
    development: 'blue',
    staging: 'orange',
    production: 'green',
    archived: 'default',
  };

  // 表格列定义 / Table columns
  const columns: ColumnsType<ModelVersion> = [
    {
      title: t('models.version', '版本'),
      dataIndex: 'version',
      key: 'version',
      render: (version: string, record) => (
        <Space>
          <Tag icon={<HistoryOutlined />}>{version}</Tag>
          {record.stage === 'production' && <Badge status="success" />}
        </Space>
      ),
    },
    {
      title: t('models.stage', '阶段'),
      dataIndex: 'stage',
      key: 'stage',
      render: (stage: string) => (
        <Tag color={stageColors[stage]}>{stage.toUpperCase()}</Tag>
      ),
    },
    {
      title: t('models.metrics', '指标'),
      key: 'metrics',
      render: (_, record) => (
        <Space direction="vertical" size={0}>
          <span>准确率: {(record.metrics.accuracy * 100).toFixed(1)}%</span>
          <span>夏普比: {record.metrics.sharpeRatio?.toFixed(2) || '-'}</span>
        </Space>
      ),
    },
    {
      title: t('common.gitCommit', 'Git提交'),
      dataIndex: 'gitCommit',
      key: 'gitCommit',
      render: (commit: string) => <code>{commit}</code>,
    },
    {
      title: t('common.createdAt', '创建时间'),
      dataIndex: 'createdAt',
      key: 'createdAt',
    },
    {
      title: t('common.actions', '操作'),
      key: 'actions',
      render: (_, record) => (
        <Space>
          <Tooltip title={t('common.detail', '详情')}>
            <Button
              type="link"
              size="small"
              onClick={() => {
                setSelectedVersion(record);
                setDetailVisible(true);
              }}
            >
              详情
            </Button>
          </Tooltip>
          {record.stage !== 'production' && (
            <Tooltip title={t('models.promote', '升级')}>
              <Button
                type="link"
                size="small"
                icon={<CloudUploadOutlined />}
                onClick={() => message.info('升级版本功能开发中')}
              />
            </Tooltip>
          )}
          {record.stage === 'production' && (
            <Tooltip title={t('models.rollback', '回滚')}>
              <Button
                type="link"
                size="small"
                icon={<RollbackOutlined />}
                onClick={() => message.info('回滚功能开发中')}
              />
            </Tooltip>
          )}
        </Space>
      ),
    },
  ];

  // 版本对比 / Version comparison
  const handleCompare = () => {
    if (compareVersions.length !== 2) {
      message.warning('请选择两个版本进行对比');
      return;
    }
    setCompareVisible(true);
  };

  const getCompareData = () => {
    return compareVersions.map(v => mockVersions.find(mv => mv.id === v)!).filter(Boolean);
  };

  return (
    <div style={{ padding: 24 }}>
      <Card
        title={
          <Space>
            <HistoryOutlined />
            <span>{t('models.versions', '模型版本')}</span>
          </Space>
        }
        extra={
          <Space>
            <Select
              mode="multiple"
              placeholder="选择版本对比"
              style={{ width: 300 }}
              value={compareVersions}
              onChange={setCompareVersions}
              maxTagCount={2}
            >
              {mockVersions.map(v => (
                <Select.Option key={v.id} value={v.id}>
                  {v.version} ({v.stage})
                </Select.Option>
              ))}
            </Select>
            <Button
              icon={<DiffOutlined />}
              onClick={handleCompare}
              disabled={compareVersions.length !== 2}
            >
              对比
            </Button>
          </Space>
        }
      >
        <Table
          columns={columns}
          dataSource={mockVersions}
          rowKey="id"
          pagination={{ pageSize: 10 }}
        />
      </Card>

      {/* 版本详情弹窗 / Version detail modal */}
      <Modal
        title={`版本详情 - ${selectedVersion?.version}`}
        open={detailVisible}
        onCancel={() => setDetailVisible(false)}
        footer={null}
        width={800}
      >
        {selectedVersion && (
          <Tabs
            items={[
              {
                key: 'info',
                label: '基本信息',
                children: (
                  <Descriptions column={2} bordered size="small">
                    <Descriptions.Item label="版本号">{selectedVersion.version}</Descriptions.Item>
                    <Descriptions.Item label="阶段">
                      <Tag color={stageColors[selectedVersion.stage]}>
                        {selectedVersion.stage.toUpperCase()}
                      </Tag>
                    </Descriptions.Item>
                    <Descriptions.Item label="Git提交">
                      <code>{selectedVersion.gitCommit}</code>
                    </Descriptions.Item>
                    <Descriptions.Item label="数据版本">
                      {selectedVersion.dataVersion}
                    </Descriptions.Item>
                    <Descriptions.Item label="创建人">{selectedVersion.createdBy}</Descriptions.Item>
                    <Descriptions.Item label="创建时间">{selectedVersion.createdAt}</Descriptions.Item>
                    <Descriptions.Item label="描述" span={2}>
                      {selectedVersion.description}
                    </Descriptions.Item>
                  </Descriptions>
                ),
              },
              {
                key: 'metrics',
                label: '性能指标',
                children: (
                  <Row gutter={[16, 16]}>
                    <Col span={6}>
                      <Statistic
                        title="准确率"
                        value={selectedVersion.metrics.accuracy * 100}
                        precision={2}
                        suffix="%"
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="精确率"
                        value={selectedVersion.metrics.precision * 100}
                        precision={2}
                        suffix="%"
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="召回率"
                        value={selectedVersion.metrics.recall * 100}
                        precision={2}
                        suffix="%"
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="F1分数"
                        value={selectedVersion.metrics.f1Score * 100}
                        precision={2}
                        suffix="%"
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="夏普比率"
                        value={selectedVersion.metrics.sharpeRatio || 0}
                        precision={2}
                      />
                    </Col>
                    <Col span={6}>
                      <Statistic
                        title="最大回撤"
                        value={(selectedVersion.metrics.maxDrawdown || 0) * 100}
                        precision={2}
                        suffix="%"
                        valueStyle={{ color: '#cf1322' }}
                      />
                    </Col>
                  </Row>
                ),
              },
              {
                key: 'artifacts',
                label: '产物文件',
                children: (
                  <Timeline
                    items={selectedVersion.artifacts.map(artifact => ({
                      children: artifact,
                      dot: <CheckCircleOutlined style={{ color: '#52c41a' }} />,
                    }))}
                  />
                ),
              },
            ]}
          />
        )}
      </Modal>

      {/* 版本对比弹窗 / Version comparison modal */}
      <Modal
        title="版本对比"
        open={compareVisible}
        onCancel={() => setCompareVisible(false)}
        footer={null}
        width={1000}
      >
        {compareVersions.length === 2 && (
          <Row gutter={24}>
            {getCompareData().map((v, idx) => (
              <Col span={12} key={v.id}>
                <Card title={v.version} size="small">
                  <Descriptions column={1} size="small">
                    <Descriptions.Item label="阶段">
                      <Tag color={stageColors[v.stage]}>{v.stage}</Tag>
                    </Descriptions.Item>
                    <Descriptions.Item label="准确率">
                      {(v.metrics.accuracy * 100).toFixed(2)}%
                    </Descriptions.Item>
                    <Descriptions.Item label="夏普比率">
                      {v.metrics.sharpeRatio?.toFixed(2)}
                    </Descriptions.Item>
                    <Descriptions.Item label="最大回撤">
                      {((v.metrics.maxDrawdown || 0) * 100).toFixed(2)}%
                    </Descriptions.Item>
                    <Descriptions.Item label="Git提交">
                      <code>{v.gitCommit}</code>
                    </Descriptions.Item>
                  </Descriptions>
                </Card>
              </Col>
            ))}
          </Row>
        )}
      </Modal>
    </div>
  );
};

export default ModelVersions;
