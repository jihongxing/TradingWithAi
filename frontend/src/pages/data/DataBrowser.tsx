/**
 * Data Browser Page / 数据浏览页面
 * 
 * 选择数据源、输入标的代码，获取并展示K线数据
 * Select data source, input symbol code, fetch and display OHLCV data
 */
import { useState, useEffect } from 'react'
import {
  Card,
  Form,
  Select,
  Input,
  Button,
  DatePicker,
  Table,
  Space,
  Spin,
  message,
  Row,
  Col,
  Statistic,
  Tabs,
  Tag,
} from 'antd'
import {
  SearchOutlined,
  DownloadOutlined,
  LineChartOutlined,
  TableOutlined,
} from '@ant-design/icons'
// import { useTranslation } from 'react-i18next'
import dayjs from 'dayjs'
import type { Dayjs } from 'dayjs'
import type { DataSource, OHLCVBar } from '@/types/models'
import * as dataApi from '@/api/data'
import { showError } from '@/utils/errorHandler'

const { RangePicker } = DatePicker

/**
 * Data Browser Page Component / 数据浏览页面组件
 */
export default function DataBrowser() {
  // const { t } = useTranslation()
  const [form] = Form.useForm()
  const [sources, setSources] = useState<DataSource[]>([])
  const [loading, setLoading] = useState(false)
  const [fetching, setFetching] = useState(false)
  const [data, setData] = useState<OHLCVBar[]>([])
  const [activeTab, setActiveTab] = useState('table')

  // 加载数据源列表 / Load data sources
  useEffect(() => {
    const loadSources = async () => {
      setLoading(true)
      try {
        const result = await dataApi.getDataSources()
        setSources(result)
      } catch (err) {
        showError(err)
      } finally {
        setLoading(false)
      }
    }
    loadSources()
  }, [])

  // 获取数据 / Fetch data
  const handleFetch = async (values: {
    source_id: string
    symbol: string
    date_range: [Dayjs, Dayjs]
    interval: string
  }) => {
    setFetching(true)
    try {
      const result = await dataApi.fetchDataFromSource(values.source_id, {
        symbol: values.symbol.toUpperCase(),
        start_date: values.date_range[0].toISOString(),
        end_date: values.date_range[1].toISOString(),
        interval: values.interval,
      })
      setData(result)
      message.success(`获取成功，共 ${result.length} 条数据`)
    } catch (err) {
      showError(err)
      setData([])
    } finally {
      setFetching(false)
    }
  }

  // 导出CSV / Export CSV
  const handleExport = () => {
    if (data.length === 0) {
      message.warning('没有数据可导出')
      return
    }
    const headers = ['日期', '开盘', '最高', '最低', '收盘', '成交量']
    const rows = data.map((d) => [
      dayjs(d.timestamp).format('YYYY-MM-DD'),
      d.open,
      d.high,
      d.low,
      d.close,
      d.volume,
    ])
    const csv = [headers.join(','), ...rows.map((r) => r.join(','))].join('\n')
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `${form.getFieldValue('symbol')}_ohlcv.csv`
    link.click()
    URL.revokeObjectURL(url)
  }

  // 计算统计数据 / Calculate statistics
  const stats = data.length > 0 ? {
    count: data.length,
    avgClose: (data.reduce((sum, d) => sum + d.close, 0) / data.length).toFixed(2),
    maxHigh: Math.max(...data.map((d) => d.high)).toFixed(2),
    minLow: Math.min(...data.map((d) => d.low)).toFixed(2),
    totalVolume: data.reduce((sum, d) => sum + d.volume, 0).toLocaleString(),
    priceChange: data.length > 1
      ? (((data[data.length - 1].close - data[0].close) / data[0].close) * 100).toFixed(2)
      : '0',
  } : null

  // 表格列定义 / Table columns
  const columns = [
    {
      title: '日期',
      dataIndex: 'timestamp',
      key: 'timestamp',
      render: (v: string) => dayjs(v).format('YYYY-MM-DD'),
      sorter: (a: OHLCVBar, b: OHLCVBar) =>
        dayjs(a.timestamp).unix() - dayjs(b.timestamp).unix(),
    },
    {
      title: '开盘',
      dataIndex: 'open',
      key: 'open',
      render: (v: number) => v.toFixed(2),
      align: 'right' as const,
    },
    {
      title: '最高',
      dataIndex: 'high',
      key: 'high',
      render: (v: number) => v.toFixed(2),
      align: 'right' as const,
    },
    {
      title: '最低',
      dataIndex: 'low',
      key: 'low',
      render: (v: number) => v.toFixed(2),
      align: 'right' as const,
    },
    {
      title: '收盘',
      dataIndex: 'close',
      key: 'close',
      render: (v: number) => v.toFixed(2),
      align: 'right' as const,
    },
    {
      title: '成交量',
      dataIndex: 'volume',
      key: 'volume',
      render: (v: number) => v.toLocaleString(),
      align: 'right' as const,
    },
    {
      title: '涨跌',
      key: 'change',
      render: (_: unknown, record: OHLCVBar) => {
        const change = record.close - record.open
        const pct = ((change / record.open) * 100).toFixed(2)
        return (
          <Tag color={change >= 0 ? 'red' : 'green'}>
            {change >= 0 ? '+' : ''}{pct}%
          </Tag>
        )
      },
      align: 'right' as const,
    },
  ]

  return (
    <div style={{ padding: 24 }}>
      <Card title="数据浏览 / Data Browser" style={{ marginBottom: 16 }}>
        <Spin spinning={loading}>
          <Form
            form={form}
            layout="inline"
            onFinish={handleFetch}
            initialValues={{
              interval: '1d',
              date_range: [dayjs().subtract(30, 'day'), dayjs()],
            }}
            style={{ marginBottom: 16, flexWrap: 'wrap', gap: 8 }}
          >
            <Form.Item
              name="source_id"
              label="数据源"
              rules={[{ required: true, message: '请选择数据源' }]}
            >
              <Select
                style={{ width: 160 }}
                placeholder="选择数据源"
                options={sources.map((s) => ({
                  value: s.id,
                  label: `${s.name} (${s.type})`,
                }))}
              />
            </Form.Item>
            <Form.Item
              name="symbol"
              label="标的代码"
              rules={[{ required: true, message: '请输入标的代码' }]}
            >
              <Input
                style={{ width: 140 }}
                placeholder="如: 000001, AAPL"
              />
            </Form.Item>
            <Form.Item
              name="date_range"
              label="日期范围"
              rules={[{ required: true, message: '请选择日期范围' }]}
            >
              <RangePicker />
            </Form.Item>
            <Form.Item name="interval" label="周期">
              <Select
                style={{ width: 100 }}
                options={[
                  { value: '1d', label: '日线' },
                  { value: '1w', label: '周线' },
                  { value: '1m', label: '月线' },
                ]}
              />
            </Form.Item>
            <Form.Item>
              <Space>
                <Button
                  type="primary"
                  htmlType="submit"
                  icon={<SearchOutlined />}
                  loading={fetching}
                >
                  查询
                </Button>
                <Button
                  icon={<DownloadOutlined />}
                  onClick={handleExport}
                  disabled={data.length === 0}
                >
                  导出CSV
                </Button>
              </Space>
            </Form.Item>
          </Form>
        </Spin>
      </Card>

      {/* 统计信息 / Statistics */}
      {stats && (
        <Card style={{ marginBottom: 16 }}>
          <Row gutter={16}>
            <Col span={4}>
              <Statistic title="数据条数" value={stats.count} />
            </Col>
            <Col span={4}>
              <Statistic title="平均收盘价" value={stats.avgClose} prefix="¥" />
            </Col>
            <Col span={4}>
              <Statistic title="最高价" value={stats.maxHigh} prefix="¥" />
            </Col>
            <Col span={4}>
              <Statistic title="最低价" value={stats.minLow} prefix="¥" />
            </Col>
            <Col span={4}>
              <Statistic title="总成交量" value={stats.totalVolume} />
            </Col>
            <Col span={4}>
              <Statistic
                title="区间涨跌"
                value={stats.priceChange}
                suffix="%"
                valueStyle={{
                  color: parseFloat(stats.priceChange) >= 0 ? '#cf1322' : '#3f8600',
                }}
              />
            </Col>
          </Row>
        </Card>
      )}

      {/* 数据展示 / Data Display */}
      <Card>
        <Tabs
          activeKey={activeTab}
          onChange={setActiveTab}
          items={[
            {
              key: 'table',
              label: (
                <span>
                  <TableOutlined /> 表格视图
                </span>
              ),
              children: (
                <Table
                  columns={columns}
                  dataSource={data}
                  rowKey={(r) => r.timestamp}
                  loading={fetching}
                  pagination={{
                    pageSize: 20,
                    showSizeChanger: true,
                    showTotal: (total) => `共 ${total} 条`,
                  }}
                  scroll={{ x: 800 }}
                  size="small"
                />
              ),
            },
            {
              key: 'chart',
              label: (
                <span>
                  <LineChartOutlined /> 图表视图
                </span>
              ),
              children: (
                <div style={{ height: 400, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  {data.length > 0 ? (
                    <div style={{ textAlign: 'center', color: '#999' }}>
                      <LineChartOutlined style={{ fontSize: 48, marginBottom: 16 }} />
                      <p>图表功能开发中...</p>
                      <p>Chart feature coming soon...</p>
                    </div>
                  ) : (
                    <div style={{ textAlign: 'center', color: '#999' }}>
                      请先查询数据
                    </div>
                  )}
                </div>
              ),
            },
          ]}
        />
      </Card>
    </div>
  )
}
