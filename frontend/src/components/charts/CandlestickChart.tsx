/**
 * Candlestick Chart Component / K线图组件
 * Based on TradingView Lightweight Charts / 基于TradingView Lightweight Charts
 */
import { useEffect, useRef, memo } from 'react'
import { createChart, IChartApi, ISeriesApi, CandlestickData } from 'lightweight-charts'
import { colors } from '@/theme'

interface CandlestickChartProps {
  data: Array<{
    time: string
    open: number
    high: number
    low: number
    close: number
    volume?: number
  }>
  height?: number
  showVolume?: boolean
}

/**
 * Candlestick Chart Component / K线图组件
 */
function CandlestickChart({ data, height = 400, showVolume = true }: CandlestickChartProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const chartRef = useRef<IChartApi | null>(null)
  const candleSeriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null)

  useEffect(() => {
    if (!containerRef.current) return

    // Create chart / 创建图表
    const chart = createChart(containerRef.current, {
      width: containerRef.current.clientWidth,
      height,
      layout: {
        background: { color: colors.bgSecondary },
        textColor: colors.textSecondary,
      },
      grid: {
        vertLines: { color: colors.border },
        horzLines: { color: colors.border },
      },
      crosshair: { mode: 1 },
      rightPriceScale: { borderColor: colors.border },
      timeScale: { borderColor: colors.border, timeVisible: true },
    })

    // Add candlestick series / 添加K线系列
    const candleSeries = chart.addCandlestickSeries({
      upColor: colors.up,
      downColor: colors.down,
      borderUpColor: colors.up,
      borderDownColor: colors.down,
      wickUpColor: colors.up,
      wickDownColor: colors.down,
    })

    chartRef.current = chart
    candleSeriesRef.current = candleSeries

    // Handle resize / 处理窗口大小变化
    const handleResize = () => {
      if (containerRef.current) {
        chart.applyOptions({ width: containerRef.current.clientWidth })
      }
    }
    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
      chart.remove()
    }
  }, [height])

  // Update data / 更新数据
  useEffect(() => {
    if (candleSeriesRef.current && data.length > 0) {
      const chartData: CandlestickData[] = data.map((d) => ({
        time: d.time as unknown as CandlestickData['time'],
        open: d.open,
        high: d.high,
        low: d.low,
        close: d.close,
      }))
      candleSeriesRef.current.setData(chartData)
      chartRef.current?.timeScale().fitContent()
    }
  }, [data])

  return <div ref={containerRef} style={{ width: '100%' }} />
}

export default memo(CandlestickChart)
