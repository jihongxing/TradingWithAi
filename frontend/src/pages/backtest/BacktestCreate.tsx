/**
 * Backtest Create Page / 创建回测页面
 * 连接后端API创建回测任务
 * Connect to backend API to create backtest tasks
 */
import { useState, useEffect } from 'react'
import { 
  Card, Form, Input, Select, DatePicker, InputNumber, Button, 
  Row, Col, message, Divider, Space 
} from 'antd'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import dayjs, { Dayjs } from 'dayjs'
import * as backtestsApi from '@/api/backtests'
import * as dataApi from '@/api/data'
import type { MarketType, CostTemplate } from '@/api/backtests'
import { showError } from '@/utils/errorHandler'

const { RangePicker } = DatePicker

// 市场类型选项 / Market type options
const marketTypeOptions = [
  { value: 'a_share', label: 'A股 / A-Share' },
  { value: 'us_stock', label: '美股 / US Stock' },
  { value: 'hk_stock', label: '港股 / HK Stock' },
  { value: 'crypto', label: '加密货币 / Crypto' },
  { value: 'futures', label: '期货 / Futures' },
]

export default function BacktestCreate() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const [form] = Form.useForm()
  
  // 状态 / State
  const [loading, setLoading] = useState(false)
  const [symbolsLoading, setSymbolsLoading] = useState(false)
  const [symbols, setSymbols] = useState<{ value: string; label: string }[]>([])
  const [costTemplates, setCostTemplates] = useState<CostTemplate[]>([])

  const strategyId = searchParams.get('strategy')

  // 加载标的列表 / Load symbol list
  useEffect(() => {
    loadSymbols()
    loadCostTemplates()
  }, [])

  /**
   * 加载标的列表 / Load symbol list
   */
  const loadSymbols = async () => {
    setSymbolsLoading(true)
    try {
      const data = await dataApi.getSymbols()
      setSymbols(data.map(s => ({
        value: s.symbol,
        label: `${s.symbol} - ${s.name}`,
      })))
    } catch (err) {
      // 使用默认标的 / Use default symbols
      setSymbols([
        { value: 'AAPL', label: 'AAPL - Apple' },
        { value: '000001.SZ', label: '000001.SZ - 平安银行' },
        { value: '600000.SH', label: '600000.SH - 浦发银行' },
      ])
    } finally {
      setSymbolsLoading(false)
    }
  }

  /**
   * 加载成本模板 / Load cost templates
   */
  const loadCostTemplates = async () => {
    try {
      const templates = await backtestsApi.getCostTemplates()
      setCostTemplates(templates)
    } catch (err) {
      console.warn('Failed to load cost templates:', err)
    }
  }

  /**
   * 应用成本模板 / Apply cost template
   */
  const handleApplyTemplate = (marketType: MarketType) => {
    const template = costTemplates.find(t => t.market_type === marketType)
    if (template) {
      form.setFieldsValue({
        commission_rate: template.commission.rate,
        commission_min_fee: template.commission.min_fee,
        slippage_rate: template.slippage.rate,
        stamp_duty_rate: template.stamp_duty_rate,
      })
      message.success(`已应用 ${template.name} 模板 / Applied ${template.name} template`)
    }
  }

  /**
   * 提交回测 / Submit backtest
   */
  const handleSubmit = async (values: {
    strategy_id: string
    symbols: string[]
    dateRange: [Dayjs, Dayjs]
    initial_capital: number
    market_type: MarketType
    commission_rate: number
    commission_min_fee: number
    slippage_rate: number
    stamp_duty_rate: number
    benchmark?: string
  }) => {
    setLoading(true)
    try {
      const result = await backtestsApi.createBacktest({
        strategy_id: values.strategy_id,
        symbols: values.symbols,
        start_date: values.dateRange[0].format('YYYY-MM-DDTHH:mm:ss'),
        end_date: values.dateRange[1].format('YYYY-MM-DDTHH:mm:ss'),
        initial_capital: values.initial_capital,
        market_type: values.market_type,
        commission_rate: values.commission_rate,
        commission_min_fee: values.commission_min_fee,
        slippage_rate: values.slippage_rate,
        stamp_duty_rate: values.stamp_duty_rate,
        benchmark: values.benchmark,
      })
      
      message.success('回测任务已提交 / Backtest task submitted')
      navigate(`/backtest/progress/${result.backtest_id}`)
    } catch (err) {
      showError(err)
    } finally {
      setLoading(false)
    }
  }

  // 默认日期范围 / Default date range
  const defaultDateRange: [Dayjs, Dayjs] = [
    dayjs().subtract(1, 'year'),
    dayjs(),
  ]

  return (
    <Card title={t('menu.backtestCreate', '创建回测')}>
      <Form 
        form={form} 
        layout="vertical" 
        onFinish={handleSubmit} 
        initialValues={{ 
          strategy_id: strategyId || '', 
          symbols: [],
          initial_capital: 1000000, 
          market_type: 'a_share',
          commission_rate: 0.0003, 
          commission_min_fee: 5,
          slippage_rate: 0.001,
          stamp_duty_rate: 0.001,
          dateRange: defaultDateRange,
        }}
      >
        {/* 基本信息 / Basic info */}
        <Divider orientation="left">基本信息 / Basic Info</Divider>
        <Row gutter={16}>
          <Col span={12}>
            <Form.Item 
              name="strategy_id" 
              label="策略ID / Strategy ID" 
              rules={[{ required: true, message: '请输入策略ID' }]}
            >
              <Input placeholder="输入策略ID / Enter strategy ID" />
            </Form.Item>
          </Col>
          <Col span={12}>
            <Form.Item 
              name="symbols" 
              label="标的列表 / Symbols" 
              rules={[{ required: true, message: '请选择至少一个标的' }]}
            >
              <Select
                mode="multiple"
                placeholder="选择标的 / Select symbols"
                loading={symbolsLoading}
                options={symbols}
                showSearch
                filterOption={(input, option) =>
                  (option?.label ?? '').toLowerCase().includes(input.toLowerCase())
                }
              />
            </Form.Item>
          </Col>
        </Row>

        <Row gutter={16}>
          <Col span={12}>
            <Form.Item 
              name="dateRange" 
              label="回测时间范围 / Backtest Period" 
              rules={[{ required: true, message: '请选择时间范围' }]}
            >
              <RangePicker style={{ width: '100%' }} />
            </Form.Item>
          </Col>
          <Col span={6}>
            <Form.Item 
              name="initial_capital" 
              label="初始资金 / Initial Capital" 
              rules={[{ required: true }]}
            >
              <InputNumber 
                min={10000} 
                style={{ width: '100%' }} 
                addonAfter="¥" 
                formatter={value => `${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')}
              />
            </Form.Item>
          </Col>
          <Col span={6}>
            <Form.Item 
              name="market_type" 
              label="市场类型 / Market Type"
            >
              <Select 
                options={marketTypeOptions} 
                onChange={(value) => handleApplyTemplate(value as MarketType)}
              />
            </Form.Item>
          </Col>
        </Row>

        {/* 成本参数 / Cost parameters */}
        <Divider orientation="left">成本参数 / Cost Parameters</Divider>
        <Row gutter={16}>
          <Col span={6}>
            <Form.Item 
              name="commission_rate" 
              label="佣金费率 / Commission Rate"
              tooltip="交易佣金比例，如0.0003表示万三 / Trading commission rate, e.g. 0.0003 means 0.03%"
            >
              <InputNumber 
                min={0} 
                max={0.01} 
                step={0.0001} 
                style={{ width: '100%' }} 
                placeholder="0.0003"
              />
            </Form.Item>
          </Col>
          <Col span={6}>
            <Form.Item 
              name="commission_min_fee" 
              label="最低佣金 / Min Commission"
              tooltip="单笔交易最低佣金 / Minimum commission per trade"
            >
              <InputNumber min={0} style={{ width: '100%' }} addonAfter="¥" />
            </Form.Item>
          </Col>
          <Col span={6}>
            <Form.Item 
              name="slippage_rate" 
              label="滑点比例 / Slippage Rate"
              tooltip="交易滑点比例，如0.001表示千一 / Trading slippage rate, e.g. 0.001 means 0.1%"
            >
              <InputNumber 
                min={0} 
                max={0.01} 
                step={0.0001} 
                style={{ width: '100%' }} 
                placeholder="0.001"
              />
            </Form.Item>
          </Col>
          <Col span={6}>
            <Form.Item 
              name="stamp_duty_rate" 
              label="印花税率 / Stamp Duty"
              tooltip="卖出时印花税率，如0.001表示千一 / Stamp duty rate on sell, e.g. 0.001 means 0.1%"
            >
              <InputNumber 
                min={0} 
                max={0.01} 
                step={0.0001} 
                style={{ width: '100%' }} 
                placeholder="0.001"
              />
            </Form.Item>
          </Col>
        </Row>

        {/* 可选参数 / Optional parameters */}
        <Divider orientation="left">可选参数 / Optional Parameters</Divider>
        <Row gutter={16}>
          <Col span={12}>
            <Form.Item 
              name="benchmark" 
              label="基准标的 / Benchmark"
              tooltip="用于对比的基准指数 / Benchmark index for comparison"
            >
              <Select
                allowClear
                placeholder="选择基准 / Select benchmark"
                options={[
                  { value: '000300.SH', label: '沪深300 / CSI 300' },
                  { value: '000001.SH', label: '上证指数 / SSE Index' },
                  { value: 'SPY', label: 'S&P 500 ETF' },
                ]}
              />
            </Form.Item>
          </Col>
        </Row>

        {/* 提交按钮 / Submit button */}
        <Form.Item style={{ marginTop: 24 }}>
          <Space>
            <Button type="primary" htmlType="submit" loading={loading} size="large">
              提交回测 / Submit Backtest
            </Button>
            <Button onClick={() => navigate('/backtest/results')} size="large">
              取消 / Cancel
            </Button>
          </Space>
        </Form.Item>
      </Form>
    </Card>
  )
}
