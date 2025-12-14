/**
 * Backtest Result Page / 回测结果页面
 * 显示回测详细结果，连接后端API
 * Display detailed backtest results, connected to backend API
 */
import { useState, useEffect } from 'react'
import { Card, Row, Col, Statistic, Descriptions, Tag, Spin, Empty, Button, Space, message } from 'antd'
import { ArrowUpOutlined, ArrowDownOutlined, ReloadOutlined, CopyOutlined, HistoryOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useParams, useNavigate } from 'react-router-dom'
import { colors } from '@/theme'
import EquityCurve from '@/components/charts/EquityCurve'
import DrawdownChart from '@/components/charts/DrawdownChart'
import * as backtestsApi from '@/api/backtests'
import type { BacktestResult as BacktestResultType, BacktestMetrics } from '@/api/backtests'
import { showError } from '@/utils/errorHandler'
import dayjs from 'dayjs'

export default function BacktestResult() {
  const { t } = useTranslation()
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  
  // 状态 / State
  const [backtest, setBacktest] = useState<BacktestResultType | null>(null)
  const [loading, setLoading] = useState(true)

  /**
   * 加载回测结果 / Load backtest result
   */
  const loadBacktest = async () => {
    if (!id) return
    
    setLoading(true)
    try {
      const result = await backtestsApi.getBacktest(id)
      setBacktest(result)
    } catch (err) {
      showError(err)
    } finally {
      setLoading(false)
    }
  }

  // 初始加载 / Initial load
  useEffect(() => {
    loadBacktest()
  }, [id])

  /**
   * 复现回测 / Reproduce backtest
   */
  const handleReproduce = async () => {
    if (!id) return
    
    try {
      const newBacktest = await backtestsApi.reproduceBacktest(id)
      message.success('回测复现任务已提交 / Backtest reproduction submitted')
      navigate(`/backtest/progress/${newBacktest.backtest_id}`)
    } catch (err) {
      showError(err)
    }
  }

  // 加载中 / Loading
  if (loading) {
    return (
      <div style={{ padding: 24, textAlign: 'center' }}>
        <Spin size="large" />
        <p style={{ marginTop: 16 }}>加载回测结果... / Loading backtest result...</p>
      </div>
    )
  }

  // 未找到 / Not found
  if (!backtest) {
    return (
      <div style={{ padding: 24 }}>
        <Empty description="未找到回测结果 / Backtest result not found" />
        <div style={{ textAlign: 'center', marginTop: 16 }}>
          <Button onClick={() => navigate('/backtest/results')}>返回列表 / Back to list</Button>
        </div>
      </div>
    )
  }

  // 回测未完成 / Backtest not completed
  if (backtest.status !== 'completed') {
    return (
      <div style={{ padding: 24 }}>
        <Empty 
          description={
            backtest.status === 'running' 
              ? '回测正在运行中... / Backtest is running...' 
              : backtest.status === 'failed'
              ? `回测失败: ${backtest.error_message || '未知错误'}`
              : '回测未完成 / Backtest not completed'
          } 
        />
        <div style={{ textAlign: 'center', marginTop: 16 }}>
          <Space>
            {backtest.status === 'running' && (
              <Button type="primary" onClick={() => navigate(`/backtest/progress/${id}`)}>
                查看进度 / View Progress
              </Button>
            )}
            <Button onClick={() => navigate('/backtest/results')}>返回列表 / Back to list</Button>
          </Space>
        </div>
      </div>
    )
  }

  const metrics: BacktestMetrics = backtest.metrics || {
    total_return: 0,
    annual_return: 0,
    sharpe_ratio: 0,
    sortino_ratio: 0,
    calmar_ratio: 0,
    max_drawdown: 0,
    volatility: 0,
    win_rate: 0,
    profit_factor: 0,
    total_trades: 0,
    gross_return: 0,
    net_return: 0,
    total_commission: 0,
    total_slippage: 0,
    total_stamp_duty: 0,
  }

  // 生成模拟资金曲线数据 / Generate mock equity curve data
  // TODO: 后端应提供真实的资金曲线数据 / Backend should provide real equity curve data
  const equityData = Array.from({ length: 100 }, (_, i) => ({
    date: dayjs(backtest.start_date).add(i, 'day').format('YYYY-MM-DD'),
    value: 100 + (metrics.total_return / 100) * (i / 100) * 100 + (Math.random() - 0.5) * 5,
    benchmark: 100 + i * 0.1,
  }))

  // 生成模拟回撤数据 / Generate mock drawdown data
  const drawdownData = Array.from({ length: 100 }, (_, i) => ({
    date: dayjs(backtest.start_date).add(i, 'day').format('YYYY-MM-DD'),
    value: -Math.abs(metrics.max_drawdown) * Math.random(),
  }))

  return (
    <div>
      {/* 操作按钮 / Action buttons */}
      <Card style={{ marginBottom: 16 }}>
        <Space>
          <Button icon={<ReloadOutlined />} onClick={loadBacktest}>
            刷新 / Refresh
          </Button>
          <Button icon={<HistoryOutlined />} onClick={handleReproduce}>
            复现回测 / Reproduce
          </Button>
          <Button icon={<CopyOutlined />} onClick={() => navigate(`/backtest/compare?ids=${id}`)}>
            对比分析 / Compare
          </Button>
        </Space>
      </Card>

      {/* 核心指标 / Core metrics */}
      <Row gutter={[16, 16]}>
        <Col span={4}>
          <Card>
            <Statistic 
              title="总收益 / Total Return" 
              value={metrics.total_return * 100} 
              precision={2} 
              suffix="%" 
              valueStyle={{ color: metrics.total_return >= 0 ? colors.up : colors.down }} 
              prefix={metrics.total_return >= 0 ? <ArrowUpOutlined /> : <ArrowDownOutlined />} 
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card>
            <Statistic 
              title="年化收益 / Annual Return" 
              value={metrics.annual_return * 100} 
              precision={2} 
              suffix="%" 
              valueStyle={{ color: metrics.annual_return >= 0 ? colors.up : colors.down }} 
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card>
            <Statistic 
              title="夏普比率 / Sharpe Ratio" 
              value={metrics.sharpe_ratio} 
              precision={2} 
              valueStyle={{ color: metrics.sharpe_ratio >= 1 ? colors.success : colors.warning }} 
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card>
            <Statistic 
              title="最大回撤 / Max Drawdown" 
              value={metrics.max_drawdown * 100} 
              precision={2} 
              suffix="%" 
              valueStyle={{ color: colors.down }} 
              prefix={<ArrowDownOutlined />} 
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card>
            <Statistic 
              title="胜率 / Win Rate" 
              value={metrics.win_rate * 100} 
              precision={1} 
              suffix="%" 
            />
          </Card>
        </Col>
        <Col span={4}>
          <Card>
            <Statistic 
              title="盈亏比 / Profit Factor" 
              value={metrics.profit_factor} 
              precision={2} 
            />
          </Card>
        </Col>
      </Row>

      {/* 资金曲线和回撤 / Equity curve and drawdown */}
      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col span={16}>
          <Card title="资金曲线 / Equity Curve">
            <EquityCurve data={equityData} height={300} />
          </Card>
        </Col>
        <Col span={8}>
          <Card title="回撤曲线 / Drawdown">
            <DrawdownChart data={drawdownData} height={300} />
          </Card>
        </Col>
      </Row>

      {/* 详细指标 / Detailed metrics */}
      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col span={12}>
          <Card title="风险指标 / Risk Metrics">
            <Descriptions column={2} size="small">
              <Descriptions.Item label="波动率 / Volatility">
                {(metrics.volatility * 100).toFixed(2)}%
              </Descriptions.Item>
              <Descriptions.Item label="索提诺比率 / Sortino">
                {metrics.sortino_ratio.toFixed(2)}
              </Descriptions.Item>
              <Descriptions.Item label="卡玛比率 / Calmar">
                {metrics.calmar_ratio.toFixed(2)}
              </Descriptions.Item>
              <Descriptions.Item label="总交易次数 / Total Trades">
                {metrics.total_trades}
              </Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>
        <Col span={12}>
          <Card title="成本分析 / Cost Analysis">
            <Descriptions column={2} size="small">
              <Descriptions.Item label="毛收益 / Gross Return">
                {(metrics.gross_return * 100).toFixed(2)}%
              </Descriptions.Item>
              <Descriptions.Item label="净收益 / Net Return">
                {(metrics.net_return * 100).toFixed(2)}%
              </Descriptions.Item>
              <Descriptions.Item label="总佣金 / Commission">
                ¥{metrics.total_commission.toFixed(2)}
              </Descriptions.Item>
              <Descriptions.Item label="总滑点 / Slippage">
                ¥{metrics.total_slippage.toFixed(2)}
              </Descriptions.Item>
              <Descriptions.Item label="印花税 / Stamp Duty">
                ¥{metrics.total_stamp_duty.toFixed(2)}
              </Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>
      </Row>

      {/* 版本信息 / Version info */}
      <Card title="版本信息 / Version Binding" style={{ marginTop: 16 }}>
        <Descriptions>
          <Descriptions.Item label="策略版本 / Strategy Version">
            <Tag>{backtest.version_binding.strategy_version || '-'}</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="数据版本 / Data Version">
            <Tag>{backtest.version_binding.data_version || '-'}</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="模型版本 / Model Version">
            <Tag>{backtest.version_binding.model_version || '-'}</Tag>
          </Descriptions.Item>
          <Descriptions.Item label="回测区间 / Period">
            {dayjs(backtest.start_date).format('YYYY-MM-DD')} ~ {dayjs(backtest.end_date).format('YYYY-MM-DD')}
          </Descriptions.Item>
          <Descriptions.Item label="初始资金 / Initial Capital">
            ¥{backtest.initial_capital.toLocaleString()}
          </Descriptions.Item>
          <Descriptions.Item label="执行时间 / Execution Time">
            {backtest.execution_time_ms ? `${(backtest.execution_time_ms / 1000).toFixed(2)}s` : '-'}
          </Descriptions.Item>
        </Descriptions>
      </Card>
    </div>
  )
}
