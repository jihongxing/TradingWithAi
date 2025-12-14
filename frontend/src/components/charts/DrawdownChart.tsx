/**
 * Drawdown Chart Component / 回撤图组件
 */
import { useEffect, useRef, memo } from 'react'
import * as echarts from 'echarts'
import { colors } from '@/theme'

interface DrawdownChartProps {
  data: Array<{ date: string; value: number }>
  height?: number
}

/**
 * Drawdown Chart Component / 回撤图组件
 */
function DrawdownChart({ data, height = 200 }: DrawdownChartProps) {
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

    chartRef.current.setOption({
      backgroundColor: 'transparent',
      tooltip: {
        trigger: 'axis',
        formatter: (params: unknown) => {
          const p = (params as Array<{ axisValue: string; value: number[] }>)[0]
          return `${p?.axisValue}<br/>回撤: ${p?.value[1]?.toFixed(2)}%`
        },
      },
      grid: { left: 60, right: 20, top: 20, bottom: 30 },
      xAxis: { type: 'time', axisLine: { lineStyle: { color: colors.border } } },
      yAxis: {
        type: 'value',
        max: 0,
        axisLine: { lineStyle: { color: colors.border } },
        splitLine: { lineStyle: { color: colors.border } },
        axisLabel: { formatter: '{value}%' },
      },
      series: [
        {
          type: 'line',
          data: data.map((d) => [d.date, d.value]),
          areaStyle: { color: 'rgba(255, 77, 79, 0.3)' },
          lineStyle: { color: colors.error, width: 1 },
          smooth: true,
        },
      ],
    })
  }, [data])

  return <div ref={containerRef} style={{ width: '100%', height }} />
}

export default memo(DrawdownChart)
