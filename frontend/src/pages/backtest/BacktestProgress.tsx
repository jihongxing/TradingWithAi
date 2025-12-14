/**
 * 回测进度页面 / Backtest Progress Page
 * 显示回测任务的实时进度，连接后端API
 * Display real-time backtest progress, connected to backend API
 */
import React, { useState, useEffect, useCallback } from 'react'
import {
  Card,
  Progress,
  Row,
  Col,
  Statistic,
  Timeline,
  Tag,
  Button,
  Space,
  Descriptions,
  Spin,
  Empty,
  message,
} from 'antd'
import {
  LoadingOutlined,
  CheckCircleOutlined,
  CloseCircleOutlined,
  ClockCircleOutlined,
  StopOutlined,
  ReloadOutlined,
  EyeOutlined,
} from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useParams, useNavigate } from 'react-router-dom'
import * as backtestsApi from '@/api/backtests'
import type { BacktestProgress, BacktestResult, BacktestStatus } from '@/api/backtests'
import { showError } from '@/utils/errorHandler'
import dayjs from 'dayjs'

// 状态配置 / Status configuration
const statusConfig: Record<BacktestStatus, { color: string; icon: React.ReactNode; text: string }> = {
  pending: { color: 'default', icon: <ClockCircleOutlined />, text: '等待中' },
  running: { color: 'processing', icon: <LoadingOutlined />, text: '运行中' },
  completed: { color: 'success', icon: <CheckCircleOutlined />, text: '已完成' },
  failed: { color: 'error', icon: <CloseCircleOutlined />, text: '失败' },
  cancelled: { color: 'warning', icon: <StopOutlined />, text: '已取消' },
}

// 日志条目接口 / Log entry interface
interface LogEntry {
  time: string
  message: string
  level: 'info' | 'warning' | 'error'
}

const BacktestProgressPage: React.FC = () => {
  const { t } = useTranslation()
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  
  // 状态 / State
  const [progress, setProgress] = useState<BacktestProgress | null>(null)
  const [backtest, setBacktest] = useState<BacktestResult | null>(null)
  const [loading, setLoading] = useState(true)
  const [logs, setLogs] = useState<LogEntry[]>([])

  /**
   * 加载回测详情 / Load backtest details
   */
  const loadBacktest = useCallback(async () => {
    if (!id) return
    
    try {
      const result = await backtestsApi.getBacktest(id)
      setBacktest(result)
      
      // 添加日志 / Add log
      addLog('info', `回测任务已加载: ${result.strategy_id}`)
    } catch (err) {
      showError(err)
    }
  }, [id])

  /**
   * 加载回测进度 / Load backtest progress
   */
  const loadProgress = useCallback(async () => {
    if (!id) return
    
    try {
      const prog = await backtestsApi.getBacktestProgress(id)
      setProgress(prog)
      
      // 根据状态添加日志 / Add log based on status
      if (prog.message) {
        addLog('info', prog.message)
      }
    } catch (err) {
      // 进度可能不存在，静默处理 / Progress may not exist, handle silently
      console.warn('Failed to load progress:', err)
    }
  }, [id])

  /**
   * 添加日志 / Add log entry
   */
  const addLog = (level: 'info' | 'warning' | 'error', message: string) => {
    setLogs(prev => {
      // 避免重复日志 / Avoid duplicate logs
      const lastLog = prev[prev.length - 1]
      if (lastLog?.message === message) return prev
      
      return [...prev.slice(-19), {
        time: dayjs().format('HH:mm:ss'),
        message,
        level,
      }]
    })
  }

  // 初始加载 / Initial load
  useEffect(() => {
    const init = async () => {
      setLoading(true)
      await loadBacktest()
      await loadProgress()
      setLoading(false)
    }
    init()
  }, [loadBacktest, loadProgress])

  // 轮询进度 / Poll progress
  useEffect(() => {
    if (!backtest || backtest.status === 'completed' || backtest.status === 'failed' || backtest.status === 'cancelled') {
      return
    }

    const timer = setInterval(async () => {
      await loadProgress()
      await loadBacktest()
    }, 2000)

    return () => clearInterval(timer)
  }, [backtest, loadProgress, loadBacktest])

  /**
   * 取消回测 / Cancel backtest
   */
  const handleCancel = async () => {
    if (!id) return
    
    try {
      await backtestsApi.deleteBacktest(id)
      message.success('回测已取消 / Backtest cancelled')
      addLog('warning', '回测任务已取消')
      await loadBacktest()
    } catch (err) {
      showError(err)
    }
  }

  /**
   * 查看结果 / View result
   */
  const handleViewResult = () => {
    navigate(`/backtest/result/${id}`)
  }

  /**
   * 刷新 / Refresh
   */
  const handleRefresh = async () => {
    setLoading(true)
    await loadBacktest()
    await loadProgress()
    setLoading(false)
  }

  // 加载中 / Loading
  if (loading && !backtest) {
    return (
      <div style={{ padding: 24, textAlign: 'center' }}>
        <Spin size="large" />
        <p style={{ marginTop: 16 }}>加载回测信息... / Loading backtest info...</p>
      </div>
    )
  }

  // 未找到 / Not found
  if (!backtest) {
    return (
      <div style={{ padding: 24 }}>
        <Empty description="未找到回测任务 / Backtest not found" />
        <div style={{ textAlign: 'center', marginTop: 16 }}>
          <Button onClick={() => navigate('/backtest/results')}>返回列表 / Back to list</Button>
        </div>
      </div>
    )
  }

  const currentStatus = statusConfig[backtest.status]
  const progressPct = progress?.progress_pct ?? (backtest.status === 'completed' ? 100 : 0)

  return (
    <div style={{ padding: 24 }}>
      <Card
        title={
          <Space>
            {backtest.status === 'running' ? <LoadingOutlined spin /> : currentStatus.icon}
            <span>{t('backtest.progress', '回测进度')}</span>
          </Space>
        }
        extra={
          <Space>
            <Button icon={<ReloadOutlined />} onClick={handleRefresh} loading={loading}>
              刷新
            </Button>
            {backtest.status === 'running' && (
              <Button danger icon={<StopOutlined />} onClick={handleCancel}>
                取消
              </Button>
            )}
            {backtest.status === 'completed' && (
              <Button type="primary" icon={<EyeOutlined />} onClick={handleViewResult}>
                查看结果
              </Button>
            )}
          </Space>
        }
      >
        <Row gutter={[24, 24]}>
          {/* 基本信息 / Basic info */}
          <Col span={24}>
            <Descriptions bordered size="small" column={4}>
              <Descriptions.Item label="回测ID">{backtest.backtest_id.slice(0, 8)}...</Descriptions.Item>
              <Descriptions.Item label="策略ID">{backtest.strategy_id}</Descriptions.Item>
              <Descriptions.Item label="状态">
                <Tag color={currentStatus.color} icon={currentStatus.icon}>
                  {currentStatus.text}
                </Tag>
              </Descriptions.Item>
              <Descriptions.Item label="创建时间">
                {dayjs(backtest.created_at).format('YYYY-MM-DD HH:mm:ss')}
              </Descriptions.Item>
            </Descriptions>
          </Col>

          {/* 进度条 / Progress bar */}
          <Col span={24}>
            <Card size="small" title="回测进度">
              <Progress
                percent={Math.round(progressPct)}
                status={
                  backtest.status === 'running' ? 'active' :
                  backtest.status === 'completed' ? 'success' :
                  backtest.status === 'failed' ? 'exception' : 'normal'
                }
                strokeColor={{ '0%': '#108ee9', '100%': '#87d068' }}
              />
              <Row gutter={16} style={{ marginTop: 16 }}>
                <Col span={6}>
                  <Statistic 
                    title="当前日期" 
                    value={progress?.current_date ? dayjs(progress.current_date).format('YYYY-MM-DD') : '-'} 
                  />
                </Col>
                <Col span={6}>
                  <Statistic 
                    title="已处理K线" 
                    value={progress?.processed_bars ?? 0} 
                    suffix={`/ ${progress?.total_bars ?? '-'}`} 
                  />
                </Col>
                <Col span={6}>
                  <Statistic 
                    title="已用时间" 
                    value={progress?.elapsed_time_ms ? `${(progress.elapsed_time_ms / 1000).toFixed(1)}s` : '-'} 
                  />
                </Col>
                <Col span={6}>
                  <Statistic 
                    title="回测区间" 
                    value={`${dayjs(backtest.start_date).format('YYYY-MM-DD')} ~ ${dayjs(backtest.end_date).format('YYYY-MM-DD')}`} 
                  />
                </Col>
              </Row>
            </Card>
          </Col>

          {/* 版本信息 / Version info */}
          <Col span={24}>
            <Card size="small" title="版本绑定">
              <Descriptions size="small" column={3}>
                <Descriptions.Item label="策略版本">
                  <Tag>{backtest.version_binding.strategy_version || '-'}</Tag>
                </Descriptions.Item>
                <Descriptions.Item label="数据版本">
                  <Tag>{backtest.version_binding.data_version || '-'}</Tag>
                </Descriptions.Item>
                <Descriptions.Item label="模型版本">
                  <Tag>{backtest.version_binding.model_version || '-'}</Tag>
                </Descriptions.Item>
              </Descriptions>
            </Card>
          </Col>

          {/* 运行日志 / Run logs */}
          <Col span={24}>
            <Card size="small" title="运行日志">
              {logs.length > 0 ? (
                <Timeline
                  items={logs.map(log => ({
                    color: log.level === 'error' ? 'red' : log.level === 'warning' ? 'orange' : 'green',
                    children: (
                      <Space>
                        <Tag>{log.time}</Tag>
                        <span>{log.message}</span>
                      </Space>
                    ),
                  }))}
                />
              ) : (
                <Empty description="暂无日志 / No logs yet" />
              )}
            </Card>
          </Col>

          {/* 错误信息 / Error message */}
          {backtest.error_message && (
            <Col span={24}>
              <Card size="small" title="错误信息" style={{ borderColor: '#ff4d4f' }}>
                <pre style={{ color: '#ff4d4f', margin: 0 }}>{backtest.error_message}</pre>
              </Card>
            </Col>
          )}
        </Row>
      </Card>
    </div>
  )
}

export default BacktestProgressPage
