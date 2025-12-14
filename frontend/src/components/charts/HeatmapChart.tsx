/**
 * Heatmap Chart Component / 热力图组件
 */
import { useEffect, useRef, memo } from 'react'
import * as echarts from 'echarts'
import { colors } from '@/theme'

interface HeatmapChartProps {
  data: Array<{ x: string; y: string; value: number }>
  xLabels: string[]
  yLabels: string[]
  height?: number
}

/**
 * Heatmap Chart Component / 热力图组件
 */
function HeatmapChart({ data, xLabels, yLabels, height = 300 }: HeatmapChartProps) {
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

    const chartData = data.map((d) => [
      xLabels.indexOf(d.x),
      yLabels.indexOf(d.y),
      d.value,
    ])

    chartRef.current.setOption({
      backgroundColor: 'transparent',
      tooltip: { position: 'top' },
      grid: { left: 80, right: 40, top: 20, bottom: 40 },
      xAxis: {
        type: 'category',
        data: xLabels,
        axisLine: { lineStyle: { color: colors.border } },
      },
      yAxis: {
        type: 'category',
        data: yLabels,
        axisLine: { lineStyle: { color: colors.border } },
      },
      visualMap: {
        min: -1,
        max: 1,
        calculable: true,
        orient: 'horizontal',
        left: 'center',
        bottom: 0,
        inRange: { color: [colors.down, '#fff', colors.up] },
        textStyle: { color: colors.textSecondary },
      },
      series: [
        {
          type: 'heatmap',
          data: chartData,
          label: { show: true, formatter: (p: { value: number[] }) => p.value[2]?.toFixed(2) },
        },
      ],
    })
  }, [data, xLabels, yLabels])

  return <div ref={containerRef} style={{ width: '100%', height }} />
}

export default memo(HeatmapChart)
