/**
 * Strategy Create Page / 策略创建页面
 */
import { useState } from 'react'
import { Card, Form, Input, Select, Button, Tabs, message } from 'antd'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import Editor from '@monaco-editor/react'
import * as strategiesApi from '@/api/strategies'
import { showError } from '@/utils/errorHandler'

const defaultCode = `# 策略代码模板
class MyStrategy:
    def __init__(self, params):
        self.params = params
    
    def on_bar(self, bar):
        # 处理K线数据
        pass
    
    def generate_signal(self):
        # 生成交易信号
        return None
`

export default function StrategyCreate() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const [form] = Form.useForm()
  const [code, setCode] = useState(defaultCode)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (values: { name: string; description: string; template?: string }) => {
    setLoading(true)
    try {
      const strategy = await strategiesApi.createStrategy({
        name: values.name,
        description: values.description,
        code,
      })
      message.success('策略创建成功')
      navigate(`/strategies/${strategy.id}/config`)
    } catch (err) {
      showError(err)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Card title={t('menu.strategyCreate', '创建策略')}>
      <Tabs items={[
        {
          key: 'basic',
          label: '基本信息',
          children: (
            <Form form={form} layout="vertical" onFinish={handleSubmit} style={{ maxWidth: 600 }}>
              <Form.Item name="name" label="策略名称" rules={[{ required: true }]}>
                <Input placeholder="输入策略名称" />
              </Form.Item>
              <Form.Item name="description" label="策略描述">
                <Input.TextArea rows={3} placeholder="描述策略逻辑" />
              </Form.Item>
              <Form.Item name="template" label="策略模板">
                <Select placeholder="选择模板" options={[
                  { value: 'momentum', label: '动量策略' },
                  { value: 'mean_reversion', label: '均值回归' },
                  { value: 'ml_signal', label: 'ML信号策略' },
                ]} />
              </Form.Item>
              <Form.Item>
                <Button type="primary" htmlType="submit" loading={loading}>创建策略</Button>
              </Form.Item>
            </Form>
          ),
        },
        {
          key: 'code',
          label: '代码编辑',
          children: (
            <div style={{ border: '1px solid #303030', borderRadius: 4 }}>
              <Editor
                height="400px"
                language="python"
                theme="vs-dark"
                value={code}
                onChange={(v) => setCode(v || '')}
                options={{ minimap: { enabled: false }, fontSize: 14 }}
              />
            </div>
          ),
        },
      ]} />
    </Card>
  )
}
