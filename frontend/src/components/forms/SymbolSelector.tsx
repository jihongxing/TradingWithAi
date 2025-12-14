/**
 * Symbol Selector Component / 标的选择器组件
 */
import { useState, useEffect } from 'react'
import { Select, Space, Tag } from 'antd'
import type { SelectProps } from 'antd'
import { MarketType } from '@/types/enums'
import * as dataApi from '@/api/data'

interface SymbolSelectorProps {
  value?: string[]
  onChange?: (value: string[]) => void
  mode?: 'multiple' | 'tags'
  placeholder?: string
  marketType?: MarketType
}

/**
 * Symbol Selector Component / 标的选择器组件
 */
export default function SymbolSelector({
  value,
  onChange,
  mode = 'multiple',
  placeholder = '选择标的',
  marketType,
}: SymbolSelectorProps) {
  const [options, setOptions] = useState<SelectProps['options']>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    const fetchSymbols = async () => {
      setLoading(true)
      try {
        const symbols = await dataApi.getSymbols(marketType)
        setOptions(
          symbols.map((s) => ({
            value: s.symbol,
            label: `${s.symbol} - ${s.name}`,
            market: s.market,
          }))
        )
      } catch {
        // Use mock data / 使用模拟数据
        setOptions([
          { value: 'AAPL', label: 'AAPL - Apple', market: 'us_stock' },
          { value: 'GOOGL', label: 'GOOGL - Google', market: 'us_stock' },
          { value: '000001.SZ', label: '000001.SZ - 平安银行', market: 'a_share' },
          { value: '600000.SH', label: '600000.SH - 浦发银行', market: 'a_share' },
        ])
      } finally {
        setLoading(false)
      }
    }
    fetchSymbols()
  }, [marketType])

  return (
    <Select
      mode={mode}
      value={value}
      onChange={onChange}
      placeholder={placeholder}
      loading={loading}
      options={options}
      showSearch
      filterOption={(input, option) =>
        (option?.label as string)?.toLowerCase().includes(input.toLowerCase())
      }
      style={{ width: '100%' }}
      tagRender={(props) => (
        <Tag closable={props.closable} onClose={props.onClose} style={{ marginRight: 3 }}>
          {props.value}
        </Tag>
      )}
    />
  )
}
