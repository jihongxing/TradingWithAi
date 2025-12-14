/**
 * Cron Editor Component / Cron表达式编辑器组件
 */
import { useState, useEffect } from 'react'
import { Input, Select, Space, Typography } from 'antd'

const { Text } = Typography

interface CronEditorProps {
  value?: string
  onChange?: (value: string) => void
}

const presets = [
  { label: '每分钟', value: '* * * * *' },
  { label: '每小时', value: '0 * * * *' },
  { label: '每天0点', value: '0 0 * * *' },
  { label: '每天9点', value: '0 9 * * *' },
  { label: '每周一9点', value: '0 9 * * 1' },
  { label: '每月1日0点', value: '0 0 1 * *' },
]

/**
 * Cron Editor Component / Cron表达式编辑器组件
 */
export default function CronEditor({ value, onChange }: CronEditorProps) {
  const [cronValue, setCronValue] = useState(value || '0 9 * * *')
  const [description, setDescription] = useState('')

  useEffect(() => {
    // Parse cron expression / 解析Cron表达式
    const parts = cronValue.split(' ')
    if (parts.length === 5) {
      const [minute, hour, day, month, weekday] = parts
      let desc = ''
      if (minute === '*' && hour === '*') desc = '每分钟'
      else if (minute === '0' && hour === '*') desc = '每小时整点'
      else if (minute === '0' && hour !== '*' && day === '*' && weekday === '*') desc = `每天 ${hour}:00`
      else if (minute === '0' && hour !== '*' && weekday !== '*') desc = `每周${['日', '一', '二', '三', '四', '五', '六'][parseInt(weekday) || 0]} ${hour}:00`
      else if (minute === '0' && hour !== '*' && day !== '*') desc = `每月${day}日 ${hour}:00`
      else desc = '自定义'
      setDescription(desc)
    }
  }, [cronValue])

  const handleChange = (newValue: string) => {
    setCronValue(newValue)
    onChange?.(newValue)
  }

  return (
    <Space direction="vertical" style={{ width: '100%' }}>
      <Space>
        <Select
          placeholder="选择预设"
          style={{ width: 150 }}
          options={presets}
          onChange={handleChange}
        />
        <Input
          value={cronValue}
          onChange={(e) => handleChange(e.target.value)}
          placeholder="* * * * *"
          style={{ width: 200, fontFamily: 'monospace' }}
        />
      </Space>
      <Text type="secondary" style={{ fontSize: 12 }}>
        {description} (分 时 日 月 周)
      </Text>
    </Space>
  )
}
