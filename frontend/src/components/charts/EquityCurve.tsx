/**
 * Equity Curve Chart Component / 资金曲线图组件
 */
import { useEffect, useRef, memo } from 'react'
import * as echarts from 'echarts'
import { colors } from '@/theme'

interface EquityCurveProps {
  data: Array<{ date: string; value: number; benchmark?: number }>
  height?: number
  showBenchmark?: boolean
}

/**
 * Equity Curve Chart Component / 资金曲线图组件
 */
function EquityCurve({ data, height = 300, showBenchmark = true }: EquityCurveProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<echarts.ECharts | null>(null)

  useEffect(() => {
    if (!containerRef.current) return

    chartRef.current = echarts.init(containerRef.current, 'dark')

    const handleResize = () => chartRef.current?.resize()
    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
      chartRef.current?.dispose()
    }
  }, [])

  useEffect(() => {
    if (!chartRef.current || data.length === 0) return

    const series: echarts.SeriesOption[] = [
      {
        name: '策略收益',
        type: 'line',
        data: data.map((d) => [d.date, d.value]),
        smooth: true,
        lineStyle: { color: colors.primary, width: 2 },
        areaStyle: { color: 'rgba(24, 144, 255, 0.1)' },
      },
    ]

    if (showBenchmark && data[0]?.benchmark !== undefined) {
      series.push({
        name: '基准指数',
        type: 'line',
        data: data.map((d) => [d.date, d.benchmark]),
        smooth: true,
        lineStyle: { color: colors.textTertiary, width: 1 },
      })
    }

    chartRef.current.setOption({
      backgroundColor: 'transparent',
      tooltip: { trigger: 'axis' },
      legend: { top: 0, textStyle: { color: colors.textSecondary } },
      grid: { left: 60, right: 20, top: 40, bottom: 30 },
      xAxis: { type: 'time', axisLine: { lineStyle: { color: colors.border } } },
      yAxis: {
        type: 'value',
        axisLine: { lineStyle: { color: colors.border } },
        splitLine: { lineStyle: { color: colors.border } },
        axisLabel: { formatter: '{value}%' },
      },
      series,
    })
  }, [data, showBenchmark])

  return <div ref={containerRef} style={{ width: '100%', height }} />
}

export default memo(EquityCurve)
