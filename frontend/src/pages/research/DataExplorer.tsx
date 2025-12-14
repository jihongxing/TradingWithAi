/**
 * Data Explorer Page / 数据探索页面
 * 连接后端API获取真实数据 / Connect to backend API for real data
 */
import { useState, useEffect } from 'react'
import { Card, Row, Col, Select, DatePicker, Button, Space, message, Spin, Empty } from 'antd'
import { SearchOutlined, ReloadOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import dayjs, { Dayjs } from 'dayjs'
import CandlestickChart from '@/components/charts/CandlestickChart'
import * as dataApi from '@/api/data'
import { showError } from '@/utils/errorHandler'

const { RangePicker } = DatePicker

// 图表数据接口 / Chart data interface
interface ChartData {
  time: string
  open: number
  high: number
  low: number
  close: number
  volume: number
}

// 标的选项接口 / Symbol option interface
interface SymbolOption {
  value: string
  label: string
}

export default function DataExplorer() {
  const { t } = useTranslation()
  
  // 状态 / State
  const [symbol, setSymbol] = useState<string>('')
  const [dateRange, setDateRange] = useState<[Dayjs, Dayjs] | null>(null)
  const [interval, setInterval] = useState<string>('1d')
  const [chartData, setChartData] = useState<ChartData[]>([])
  const [symbols, setSymbols] = useState<SymbolOption[]>([])
  const [loading, setLoading] = useState(false)
  const [symbolsLoading, setSymbolsLoading] = useState(false)

  // 加载标的列表 / Load symbol list
  useEffect(() => {
    loadSymbols()
  }, [])

  /**
   * 加载标的列表 / Load symbol list
   */
  const loadSymbols = async () => {
    setSymbolsLoading(true)
    try {
      const data = await dataApi.getSymbols()
      const options = data.map(s => ({
        value: s.symbol,
        label: `${s.symbol} - ${s.name}`
      }))
      setSymbols(options)
      
      // 默认选择第一个标的 / Default select first symbol
      if (options.length > 0 && !symbol) {
        setSymbol(options[0].value)
      }
    } catch (err) {
      showError(err)
      // 如果API失败，使用默认标的 / Use default symbols if API fails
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
   * 查询K线数据 / Query OHLCV data
   */
  const handleSearch = async () => {
    if (!symbol) {
      message.warning('请选择标的 / Please select a symbol')
      return
    }
    if (!dateRange) {
      message.warning('请选择日期范围 / Please select date range')
      return
    }

    setLoading(true)
    try {
      const data = await dataApi.getOHLCV({
        symbol,
        start_date: dateRange[0].format('YYYY-MM-DD'),
        end_date: dateRange[1].format('YYYY-MM-DD'),
        interval,
      })
      
      // 转换数据格式 / Transform data format
      const transformed: ChartData[] = data.map(bar => ({
        time: dayjs(bar.timestamp).format('YYYY-MM-DD'),
        open: bar.open,
        high: bar.high,
        low: bar.low,
        close: bar.close,
        volume: bar.volume,
      }))
      
      setChartData(transformed)
      
      if (transformed.length === 0) {
        message.info('未找到数据 / No data found')
      } else {
        message.success(`获取到 ${transformed.length} 条数据 / Fetched ${transformed.length} records`)
      }
    } catch (err) {
      showError(err)
      setChartData([])
    } finally {
      setLoading(false)
    }
  }

  // 默认日期范围：最近3个月 / Default date range: last 3 months
  const defaultDateRange: [Dayjs, Dayjs] = [
    dayjs().subtract(3, 'month'),
    dayjs()
  ]

  return (
    <div>
      {/* 查询条件卡片 / Query condition card */}
      <Card style={{ marginBottom: 16 }}>
        <Space wrap>
          <Select
            value={symbol}
            onChange={setSymbol}
            style={{ width: 250 }}
            showSearch
            placeholder="选择标的 / Select symbol"
            loading={symbolsLoading}
            options={symbols}
            filterOption={(input, option) =>
              (option?.label ?? '').toLowerCase().includes(input.toLowerCase())
            }
          />
          <RangePicker
            value={dateRange}
            onChange={(dates) => setDateRange(dates as [Dayjs, Dayjs] | null)}
            defaultValue={defaultDateRange}
            placeholder={['开始日期', '结束日期']}
          />
          <Select 
            value={interval}
            onChange={setInterval}
            style={{ width: 100 }} 
            options={[
              { value: '1m', label: '1分钟' },
              { value: '5m', label: '5分钟' },
              { value: '1h', label: '1小时' },
              { value: '1d', label: '日线' },
            ]} 
          />
          <Button 
            type="primary" 
            icon={<SearchOutlined />} 
            onClick={handleSearch}
            loading={loading}
          >
            查询
          </Button>
          <Button 
            icon={<ReloadOutlined />} 
            onClick={loadSymbols}
            loading={symbolsLoading}
          >
            刷新标的
          </Button>
        </Space>
      </Card>

      {/* K线图卡片 / Candlestick chart card */}
      <Row gutter={16}>
        <Col span={24}>
          <Card title={`${symbol || '请选择标的'} K线图`}>
            <Spin spinning={loading}>
              {chartData.length > 0 ? (
                <CandlestickChart data={chartData} height={500} />
              ) : (
                <Empty 
                  description="请选择标的和日期范围后点击查询 / Select symbol and date range, then click search"
                  style={{ padding: '100px 0' }}
                />
              )}
            </Spin>
          </Card>
        </Col>
      </Row>
    </div>
  )
}
