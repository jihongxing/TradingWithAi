/**
 * 链路追踪页面 / Trace Log Page
 * 查看请求链路追踪信息
 */
import React, { useState } from 'react';
import {
  Card,
  Table,
  Tag,
  Space,
  Input,
  Button,
  Modal,
  Timeline,
  Descriptions,
  Row,
  Col,
  Statistic,
} from 'antd';
import {
  SearchOutlined,
  NodeIndexOutlined,
  ClockCircleOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
} from '@ant-design/icons';
import type { ColumnsType } from 'antd/es/table';
import { useTranslation } from 'react-i18next';

// 追踪记录接口 / Trace record interface
interface TraceRecord {
  traceId: string;
  requestId: string;
  service: string;
  operation: string;
  status: 'success' | 'error';
  duration: number;
  timestamp: string;
  spans: TraceSpan[];
}

// 追踪跨度接口 / Trace span interface
interface TraceSpan {
  spanId: string;
  service: string;
  operation: string;
  duration: number;
  status: 'success' | 'error';
  tags: Record<string, string>;
}

// 模拟数据 / Mock data
const mockTraces: TraceRecord[] = [
  {
    traceId: 'trace-001', requestId: 'req-abc123', service: 'API Gateway', operation: 'POST /api/v1/orders',
    status: 'success', duration: 245, timestamp: '2024-01-18 10:30:00',
    spans: [
      { spanId: 'span-1', service: 'API Gateway', operation: '请求验证', duration: 15, status: 'success', tags: { 'http.method': 'POST' } },
      { spanId: 'span-2', service: 'Auth Service', operation: 'JWT验证', duration: 25, status: 'success', tags: { 'user.id': 'user-001' } },
      { spanId: 'span-3', service: 'Risk Service', operation: '风控检查', duration: 85, status: 'success', tags: { 'risk.level': 'low' } },
      { spanId: 'span-4', service: 'Trading Service', operation: '订单创建', duration: 120, status: 'success', tags: { 'order.id': 'ord-123' } },
    ],
  },
  {
    traceId: 'trace-002', requestId: 'req-def456', service: 'API Gateway', operation: 'GET /api/v1/data/ohlcv',
    status: 'success', duration: 125, timestamp: '2024-01-18 10:29:30',
    spans: [
      { spanId: 'span-1', service: 'API Gateway', operation: '请求验证', duration: 10, status: 'success', tags: {} },
      { spanId: 'span-2', service: 'Data Service', operation: '数据查询', duration: 95, status: 'success', tags: { 'symbol': 'AAPL' } },
      { spanId: 'span-3', service: 'Redis', operation: '缓存写入', duration: 20, status: 'success', tags: {} },
    ],
  },
  {
    traceId: 'trace-003', requestId: 'req-ghi789', service: 'API Gateway', operation: 'POST /api/v1/models/predict',
    status: 'error', duration: 1520, timestamp: '2024-01-18 10:28:00',
    spans: [
      { spanId: 'span-1', service: 'API Gateway', operation: '请求验证', duration: 12, status: 'success', tags: {} },
      { spanId: 'span-2', service: 'Model Service', operation: '模型加载', duration: 500, status: 'success', tags: { 'model.id': 'model-001' } },
      { spanId: 'span-3', service: 'Model Service', operation: '预测执行', duration: 1000, status: 'error', tags: { 'error': 'Timeout' } },
    ],
  },
];

const TraceLog: React.FC = () => {
  const { t } = useTranslation();
  const [searchTraceId, setSearchTraceId] = useState('');
  const [selectedTrace, setSelectedTrace] = useState<TraceRecord | null>(null);
  const [detailVisible, setDetailVisible] = useState(false);

  const columns: ColumnsType<TraceRecord> = [
    { title: 'Trace ID', dataIndex: 'traceId', key: 'traceId', render: (id: string) => <code>{id}</code> },
    { title: t('audit.service', '服务'), dataIndex: 'service', key: 'service' },
    { title: t('audit.operation', '操作'), dataIndex: 'operation', key: 'operation', render: (op: string) => <Tag>{op}</Tag> },
    {
      title: t('common.status', '状态'), dataIndex: 'status', key: 'status',
      render: (status: string) => (
        <Tag color={status === 'success' ? 'green' : 'red'} icon={status === 'success' ? <CheckCircleOutlined /> : <CloseCircleOutlined />}>
          {status === 'success' ? '成功' : '失败'}
        </Tag>
      ),
    },
    {
      title: t('audit.duration', '耗时'), dataIndex: 'duration', key: 'duration',
      render: (d: number) => <span style={{ color: d > 500 ? '#cf1322' : d > 200 ? '#faad14' : '#3f8600' }}>{d}ms</span>,
    },
    { title: t('common.time', '时间'), dataIndex: 'timestamp', key: 'timestamp' },
    {
      title: t('common.actions', '操作'), key: 'actions',
      render: (_, record) => (
        <Button type="link" size="small" icon={<NodeIndexOutlined />} onClick={() => { setSelectedTrace(record); setDetailVisible(true); }}>
          查看链路
        </Button>
      ),
    },
  ];

  const filteredTraces = searchTraceId
    ? mockTraces.filter(t => t.traceId.includes(searchTraceId) || t.requestId.includes(searchTraceId))
    : mockTraces;

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={[16, 16]} style={{ marginBottom: 16 }}>
        <Col span={6}><Card><Statistic title="总请求数" value={mockTraces.length} /></Card></Col>
        <Col span={6}><Card><Statistic title="成功率" value={(mockTraces.filter(t => t.status === 'success').length / mockTraces.length * 100).toFixed(1)} suffix="%" valueStyle={{ color: '#3f8600' }} /></Card></Col>
        <Col span={6}><Card><Statistic title="平均耗时" value={Math.round(mockTraces.reduce((sum, t) => sum + t.duration, 0) / mockTraces.length)} suffix="ms" /></Card></Col>
        <Col span={6}><Card><Statistic title="错误数" value={mockTraces.filter(t => t.status === 'error').length} valueStyle={{ color: '#cf1322' }} /></Card></Col>
      </Row>

      <Card
        title={<Space><NodeIndexOutlined /><span>{t('audit.traceLog', '链路追踪')}</span></Space>}
        extra={
          <Input placeholder="搜索 Trace ID / Request ID" prefix={<SearchOutlined />} value={searchTraceId} onChange={e => setSearchTraceId(e.target.value)} style={{ width: 300 }} allowClear />
        }
      >
        <Table columns={columns} dataSource={filteredTraces} rowKey="traceId" pagination={{ pageSize: 10 }} size="small" />
      </Card>

      <Modal title={`链路详情 - ${selectedTrace?.traceId}`} open={detailVisible} onCancel={() => setDetailVisible(false)} footer={null} width={800}>
        {selectedTrace && (
          <>
            <Descriptions bordered size="small" column={2} style={{ marginBottom: 16 }}>
              <Descriptions.Item label="Trace ID"><code>{selectedTrace.traceId}</code></Descriptions.Item>
              <Descriptions.Item label="Request ID"><code>{selectedTrace.requestId}</code></Descriptions.Item>
              <Descriptions.Item label="总耗时">{selectedTrace.duration}ms</Descriptions.Item>
              <Descriptions.Item label="状态"><Tag color={selectedTrace.status === 'success' ? 'green' : 'red'}>{selectedTrace.status}</Tag></Descriptions.Item>
            </Descriptions>
            <Card size="small" title="调用链路">
              <Timeline
                items={selectedTrace.spans.map((span, idx) => ({
                  color: span.status === 'success' ? 'green' : 'red',
                  dot: span.status === 'success' ? <CheckCircleOutlined /> : <CloseCircleOutlined />,
                  children: (
                    <div>
                      <Space>
                        <Tag color="blue">{span.service}</Tag>
                        <span style={{ fontWeight: 'bold' }}>{span.operation}</span>
                        <Tag icon={<ClockCircleOutlined />}>{span.duration}ms</Tag>
                      </Space>
                      {Object.keys(span.tags).length > 0 && (
                        <div style={{ marginTop: 4 }}>
                          {Object.entries(span.tags).map(([k, v]) => <Tag key={k}>{k}: {v}</Tag>)}
                        </div>
                      )}
                    </div>
                  ),
                }))}
              />
            </Card>
          </>
        )}
      </Modal>
    </div>
  );
};

export default TraceLog;
