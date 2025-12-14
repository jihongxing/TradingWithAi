/**
 * 策略版本页面 / Strategy Versions Page
 * 管理策略的版本历史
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
  CloudUploadOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// 策略版本接口 / Strategy version interface
interface StrategyVersion {
  id: string;
  version: string;
  strategyId: string;
  strategyName: string;
  stage: 'development' | 'testing' | 'production' | 'archived';
  status: 'active' | 'deprecated';
  gitCommit: string;
  modelVersion: string;
  dataVersion: string;
  createdBy: string;
  createdAt: string;
  description: string;
  changelog: string[];
}

// 模拟数据 / Mock data
const mockVersions: StrategyVersion[] = [
  {
    id: 'sv1',
    version: 'v2.0.0',
    strategyId: 'strat-001',
    strategyName: '动量突破策略',
    stage: 'production',
    status: 'active',
    gitCommit: 'abc123',
    modelVersion: 'v1.2.0',
    dataVersion: 'dvc-v1.0',
    createdBy: 'admin',
    createdAt: '2024-01-15 10:30:00',
    description: '生产版本',
    changelog: ['优化入场条件', '增加止损逻辑'],
  },
  {
    id: 'sv2',
    version: 'v1.0.0',
    strategyId: 'strat-001',
    strategyName: '动量突破策略',
    stage: 'archived',
    status: 'deprecated',
    gitCommit: 'def456',
    modelVersion: 'v1.0.0',
    dataVersion: 'dvc-v0.9',
    createdBy: 'researcher',
    createdAt: '2024-01-01 09:00:00',
    description: '初始版本',
    changelog: ['初始发布'],
  },
];

const StrategyVersions: React.FC = () => {
  const { t } = useTranslation();
  const [selectedVersion, setSelectedVersion] = useState<StrategyVersion | null>(null);
  const [detailVisible, setDetailVisible] = useState(false);
  const [compareVersions, setCompareVersions] = useState<string[]>([]);
  const [compareVisible, setCompareVisible] = useState(false);

  const stageColors: Record<string, string> = {
    development: 'blue',
    testing: 'orange',
    production: 'green',
    archived: 'default',
  };

  const columns: ColumnsType<StrategyVersion> = [
    {
      title: t('strategies.version', '版本'),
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
      title: t('strategies.stage', '阶段'),
      dataIndex: 'stage',
      key: 'stage',
      render: (stage: string) => <Tag color={stageColors[stage]}>{stage.toUpperCase()}</Tag>,
    },
    {
      title: t('models.version', '模型版本'),
      dataIndex: 'modelVersion',
      key: 'modelVersion',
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
          <Button type="link" size="small" onClick={() => { setSelectedVersion(record); setDetailVisible(true); }}>
            详情
          </Button>
          {record.stage !== 'production' && (
            <Tooltip title="升级">
              <Button type="link" size="small" icon={<CloudUploadOutlined />} onClick={() => message.info('升级功能开发中')} />
            </Tooltip>
          )}
          {record.stage === 'production' && (
            <Tooltip title="回滚">
              <Button type="link" size="small" icon={<RollbackOutlined />} onClick={() => message.info('回滚功能开发中')} />
            </Tooltip>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Card
        title={<Space><HistoryOutlined /><span>{t('strategies.versions', '策略版本')}</span></Space>}
        extra={
          <Space>
            <Select mode="multiple" placeholder="选择版本对比" style={{ width: 300 }} value={compareVersions} onChange={setCompareVersions} maxTagCount={2}>
              {mockVersions.map(v => <Select.Option key={v.id} value={v.id}>{v.version}</Select.Option>)}
            </Select>
            <Button icon={<DiffOutlined />} onClick={() => setCompareVisible(true)} disabled={compareVersions.length !== 2}>对比</Button>
          </Space>
        }
      >
        <Table columns={columns} dataSource={mockVersions} rowKey="id" pagination={{ pageSize: 10 }} />
      </Card>

      <Modal title={`版本详情 - ${selectedVersion?.version}`} open={detailVisible} onCancel={() => setDetailVisible(false)} footer={null} width={700}>
        {selectedVersion && (
          <Descriptions column={2} bordered size="small">
            <Descriptions.Item label="版本号">{selectedVersion.version}</Descriptions.Item>
            <Descriptions.Item label="阶段"><Tag color={stageColors[selectedVersion.stage]}>{selectedVersion.stage}</Tag></Descriptions.Item>
            <Descriptions.Item label="Git提交"><code>{selectedVersion.gitCommit}</code></Descriptions.Item>
            <Descriptions.Item label="模型版本">{selectedVersion.modelVersion}</Descriptions.Item>
            <Descriptions.Item label="数据版本">{selectedVersion.dataVersion}</Descriptions.Item>
            <Descriptions.Item label="创建人">{selectedVersion.createdBy}</Descriptions.Item>
            <Descriptions.Item label="创建时间">{selectedVersion.createdAt}</Descriptions.Item>
            <Descriptions.Item label="描述" span={2}>{selectedVersion.description}</Descriptions.Item>
            <Descriptions.Item label="变更日志" span={2}>
              <Timeline items={selectedVersion.changelog.map(item => ({ children: item, dot: <CheckCircleOutlined style={{ color: '#52c41a' }} /> }))} />
            </Descriptions.Item>
          </Descriptions>
        )}
      </Modal>

      <Modal title="版本对比" open={compareVisible} onCancel={() => setCompareVisible(false)} footer={null} width={900}>
        <Row gutter={24}>
          {compareVersions.map(vId => {
            const v = mockVersions.find(mv => mv.id === vId);
            return v ? (
              <Col span={12} key={v.id}>
                <Card title={v.version} size="small">
                  <Descriptions column={1} size="small">
                    <Descriptions.Item label="阶段"><Tag color={stageColors[v.stage]}>{v.stage}</Tag></Descriptions.Item>
                    <Descriptions.Item label="模型版本">{v.modelVersion}</Descriptions.Item>
                    <Descriptions.Item label="Git提交"><code>{v.gitCommit}</code></Descriptions.Item>
                  </Descriptions>
                </Card>
              </Col>
            ) : null;
          })}
        </Row>
      </Modal>
    </div>
  );
};

export default StrategyVersions;
