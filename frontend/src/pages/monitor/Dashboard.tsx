/**
 * Monitor Dashboard Page / 监控大屏页面
 * Provides system health and metrics monitoring with real backend API
 * 提供系统健康状态和指标监控，对接真实后端API
 */
import { useEffect, useState, useCallback } from 'react'
import { Card, Row, Col, Statistic, Badge, Progress, Alert, Spin, Tag, Tooltip } from 'antd'
import {
  ReloadOutlined,
  CheckCircleOutlined,
  WarningOutlined,
  CloseCircleOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons'
import { colors } from '@/theme'
import { useSystemStore } from '@/stores/systemStore'
import type { DependencyStatus } from '@/api/system'

// Status icon mapping / 状态图标映射
const STATUS_ICONS = {
  healthy: <CheckCircleOutlined style={{ color: colors.success }} />,
  degraded: <WarningOutlined style={{ color: colors.warning }} />,
  unhealthy: <CloseCircleOutlined style={{ color: colors.error }} />,
}

// Status color mapping / 状态颜色映射
const STATUS_COLORS = {
  healthy: 'success',
  degraded: 'warning',
  unhealthy: 'error',
} as const

// Format uptime / 格式化运行时间
const formatUptime = (seconds: number): string => {
  const days = Math.floor(seconds / 86400)
  const hours = Math.floor((seconds % 86400) / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  if (days > 0) return `${days}天 ${hours}小时`
  if (hours > 0) return `${hours}小时 ${minutes}分钟`
  return `${minutes}分钟`
}

// Get latency color / 获取延迟颜色
const getLatencyColor = (latency: number): string => {
  if (latency < 50) return colors.success
  if (latency < 200) return colors.warning
  return colors.error
}

export default function MonitorDashboard() {
  const [, setRefreshKey] = useState(0)
  const { monitorState, fetchHealthStatus, fetchSystemMetrics } = useSystemStore()

  const fetchData = useCallback(async () => {
    try {
      await Promise.all([fetchHealthStatus(), fetchSystemMetrics()])
    } catch (err) {
      console.error('Failed to fetch monitoring data:', err)
    }
  }, [fetchHealthStatus, fetchSystemMetrics])

  useEffect(() => {
    fetchData()
    const interval = setInterval(() => {
      setRefreshKey((k) => k + 1)
      fetchData()
    }, 10000)
    return () => clearInterval(interval)
  }, [fetchData])

  const { health, metrics, loading, error } = monitorState

  if (error) {
    return (
      <Alert
        message="监控数据加载失败"
        description={error}
        type="error"
        showIcon
        action={<a onClick={fetchData}>重试</a>}
      />
    )
  }

  return (
    <Spin spinning={loading && !health}>
      {health && (
        <Alert
          message={
            <span>
              系统状态：
              <Tag color={STATUS_COLORS[health.status]} icon={STATUS_ICONS[health.status]} style={{ marginLeft: 8 }}>
                {health.status === 'healthy' ? '健康' : health.status === 'degraded' ? '降级' : '异常'}
              </Tag>
              <span style={{ marginLeft: 16 }}>版本: {health.version}</span>
              <span style={{ marginLeft: 16 }}>
                <ClockCircleOutlined /> 运行时间: {formatUptime(health.uptime_seconds)}
              </span>
            </span>
          }
          type={health.status === 'healthy' ? 'success' : health.status === 'degraded' ? 'warning' : 'error'}
          showIcon
          style={{ marginBottom: 16 }}
        />
      )}

      <Row gutter={[16, 16]}>
        <Col span={6}>
          <Card><Statistic title="API QPS" value={metrics?.api_qps || 0} precision={0} valueStyle={{ color: colors.primary }} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="平均延迟" value={metrics?.avg_latency_ms || 0} precision={1} suffix="ms" valueStyle={{ color: getLatencyColor(metrics?.avg_latency_ms || 0) }} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="错误率" value={(metrics?.error_rate || 0) * 100} precision={3} suffix="%" valueStyle={{ color: (metrics?.error_rate || 0) < 0.01 ? colors.success : colors.warning }} /></Card>
        </Col>
        <Col span={6}>
          <Card><Statistic title="活跃连接" value={metrics?.active_connections || 0} /></Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col span={12}>
          <Card title="服务状态" extra={<Tooltip title="刷新"><ReloadOutlined onClick={fetchData} style={{ cursor: 'pointer' }} spin={loading} /></Tooltip>}>
            {health?.dependencies?.map((dep: DependencyStatus) => (
              <div key={dep.name} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '12px 0', borderBottom: '1px solid #303030' }}>
                <span style={{ fontWeight: 500 }}>{dep.name}</span>
                <span>
                  <Badge status={dep.status === 'healthy' ? 'success' : dep.status === 'degraded' ? 'warning' : 'error'} text={
                    <span>
                      {STATUS_ICONS[dep.status]}
                      <span style={{ marginLeft: 8, color: getLatencyColor(dep.latency_ms) }}>{dep.latency_ms.toFixed(1)}ms</span>
                      {dep.consecutive_failures > 0 && <Tag color="error" style={{ marginLeft: 8 }}>失败 {dep.consecutive_failures} 次</Tag>}
                    </span>
                  } />
                </span>
              </div>
            )) || <div style={{ textAlign: 'center', padding: 20, color: '#888' }}>暂无服务状态数据</div>}
          </Card>
        </Col>
        <Col span={12}>
          <Card title="资源使用">
            <div style={{ marginBottom: 24 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}><span>CPU</span><span>{(metrics?.cpu_percent || 0).toFixed(1)}%</span></div>
              <Progress percent={metrics?.cpu_percent || 0} showInfo={false} strokeColor={(metrics?.cpu_percent || 0) > 80 ? colors.error : (metrics?.cpu_percent || 0) > 60 ? colors.warning : colors.primary} />
            </div>
            <div style={{ marginBottom: 24 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}><span>内存</span><span>{(metrics?.memory_percent || 0).toFixed(1)}%</span></div>
              <Progress percent={metrics?.memory_percent || 0} showInfo={false} strokeColor={(metrics?.memory_percent || 0) > 80 ? colors.error : (metrics?.memory_percent || 0) > 60 ? colors.warning : colors.warning} />
            </div>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 8 }}><span>磁盘</span><span>{(metrics?.disk_percent || 0).toFixed(1)}%</span></div>
              <Progress percent={metrics?.disk_percent || 0} showInfo={false} strokeColor={(metrics?.disk_percent || 0) > 80 ? colors.error : (metrics?.disk_percent || 0) > 60 ? colors.warning : colors.success} />
            </div>
          </Card>
        </Col>
      </Row>
    </Spin>
  )
}
