/**
 * 数据质量检查页面 / Data Quality Check Page
 * 检查和验证数据质量
 */
import React, { useState } from 'react';
import {
  Card,
  Table,
  Select,
  Button,
  Space,
  Tag,
  Row,
  Col,
  Statistic,
  Progress,
  Alert,
  Timeline,
} from 'antd';
import {
  CheckCircleOutlined,
  WarningOutlined,
  CloseCircleOutlined,
  SyncOutlined,
  DatabaseOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// 质量检查结果接口 / Quality check result interface
interface QualityCheckResult {
  id: string;
  checkName: string;
  category: string;
  status: 'passed' | 'warning' | 'failed';
  score: number;
  details: string;
  affectedRecords: number;
  lastRun: string;
}

// 模拟数据 / Mock data
const mockResults: QualityCheckResult[] = [
  { id: 'qc-001', checkName: '缺失值检查', category: '完整性', status: 'passed', score: 99.5, details: '0.5%的记录存在缺失值', affectedRecords: 125, lastRun: '2024-01-18 10:00:00' },
  { id: 'qc-002', checkName: '重复数据检查', category: '唯一性', status: 'passed', score: 100, details: '无重复数据', affectedRecords: 0, lastRun: '2024-01-18 10:00:00' },
  { id: 'qc-003', checkName: '数据范围检查', category: '有效性', status: 'warning', score: 95.2, details: '部分价格数据超出合理范围', affectedRecords: 1200, lastRun: '2024-01-18 10:00:00' },
  { id: 'qc-004', checkName: '时间连续性检查', category: '一致性', status: 'passed', score: 98.8, details: '少量交易日数据缺失', affectedRecords: 45, lastRun: '2024-01-18 10:00:00' },
  { id: 'qc-005', checkName: '数据类型检查', category: '有效性', status: 'passed', score: 100, details: '所有字段类型正确', affectedRecords: 0, lastRun: '2024-01-18 10:00:00' },
  { id: 'qc-006', checkName: '异常值检测', category: '准确性', status: 'failed', score: 85.5, details: '检测到异常价格波动', affectedRecords: 3650, lastRun: '2024-01-18 10:00:00' },
];

const mockHistory = [
  { time: '2024-01-18 10:00:00', message: '数据质量检查完成', status: 'success' },
  { time: '2024-01-17 10:00:00', message: '数据质量检查完成', status: 'success' },
  { time: '2024-01-16 10:00:00', message: '检测到数据异常', status: 'warning' },
  { time: '2024-01-15 10:00:00', message: '数据质量检查完成', status: 'success' },
];

const DataQualityCheck: React.FC = () => {
  const { t } = useTranslation();
  const [running, setRunning] = useState(false);

  const statusConfig: Record<string, { color: string; icon: React.ReactNode; text: string }> = {
    passed: { color: 'green', icon: <CheckCircleOutlined />, text: '通过' },
    warning: { color: 'orange', icon: <WarningOutlined />, text: '警告' },
    failed: { color: 'red', icon: <CloseCircleOutlined />, text: '失败' },
  };

  const handleRunCheck = async () => {
    setRunning(true);
    await new Promise(resolve => setTimeout(resolve, 3000));
    setRunning(false);
  };

  // 统计数据 / Statistics
  const stats = {
    totalChecks: mockResults.length,
    passed: mockResults.filter(r => r.status === 'passed').length,
    warnings: mockResults.filter(r => r.status === 'warning').length,
    failed: mockResults.filter(r => r.status === 'failed').length,
    overallScore: mockResults.reduce((sum, r) => sum + r.score, 0) / mockResults.length,
  };

  const columns: ColumnsType<QualityCheckResult> = [
    { title: t('research.checkName', '检查项'), dataIndex: 'checkName', key: 'checkName' },
    { title: t('research.category', '类别'), dataIndex: 'category', key: 'category', render: (c: string) => <Tag>{c}</Tag> },
    {
      title: t('common.status', '状态'), dataIndex: 'status', key: 'status',
      render: (status: string) => <Tag color={statusConfig[status].color} icon={statusConfig[status].icon}>{statusConfig[status].text}</Tag>,
    },
    {
      title: t('research.score', '得分'), dataIndex: 'score', key: 'score',
      render: (score: number) => (
        <Space>
          <Progress percent={score} size="small" style={{ width: 80 }} status={score < 90 ? 'exception' : 'success'} showInfo={false} />
          <span style={{ color: score < 90 ? '#cf1322' : '#3f8600' }}>{score.toFixed(1)}%</span>
        </Space>
      ),
    },
    { title: t('research.affectedRecords', '影响记录'), dataIndex: 'affectedRecords', key: 'affectedRecords', render: (n: number) => n.toLocaleString() },
    { title: t('research.details', '详情'), dataIndex: 'details', key: 'details' },
    { title: t('research.lastRun', '最后运行'), dataIndex: 'lastRun', key: 'lastRun' },
  ];

  return (
    <div style={{ padding: 24 }}>
      {stats.failed > 0 && (
        <Alert message="数据质量问题" description={`检测到 ${stats.failed} 项检查未通过，请及时处理。`} type="error" showIcon style={{ marginBottom: 16 }} />
      )}

      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={5}><Card><Statistic title="总体得分" value={stats.overallScore} precision={1} suffix="%" valueStyle={{ color: stats.overallScore >= 95 ? '#3f8600' : stats.overallScore >= 90 ? '#faad14' : '#cf1322' }} /></Card></Col>
        <Col span={5}><Card><Statistic title="检查项" value={stats.totalChecks} /></Card></Col>
        <Col span={5}><Card><Statistic title="通过" value={stats.passed} valueStyle={{ color: '#3f8600' }} prefix={<CheckCircleOutlined />} /></Card></Col>
        <Col span={5}><Card><Statistic title="警告" value={stats.warnings} valueStyle={{ color: '#faad14' }} prefix={<WarningOutlined />} /></Card></Col>
        <Col span={4}><Card><Statistic title="失败" value={stats.failed} valueStyle={{ color: '#cf1322' }} prefix={<CloseCircleOutlined />} /></Card></Col>
      </Row>

      <Row gutter={16}>
        <Col span={18}>
          <Card
            title={<Space><DatabaseOutlined /><span>{t('research.qualityCheck', '数据质量检查')}</span></Space>}
            extra={<Button type="primary" icon={<SyncOutlined spin={running} />} onClick={handleRunCheck} loading={running}>{running ? '检查中...' : '运行检查'}</Button>}
          >
            <Table columns={columns} dataSource={mockResults} rowKey="id" pagination={false} size="small" />
          </Card>
        </Col>
        <Col span={6}>
          <Card title="检查历史" size="small">
            <Timeline
              items={mockHistory.map(h => ({
                color: h.status === 'success' ? 'green' : h.status === 'warning' ? 'orange' : 'red',
                children: (
                  <div>
                    <div style={{ fontSize: 12, color: '#999' }}>{h.time}</div>
                    <div>{h.message}</div>
                  </div>
                ),
              }))}
            />
          </Card>
        </Col>
      </Row>
    </div>
  );
};

export default DataQualityCheck;
