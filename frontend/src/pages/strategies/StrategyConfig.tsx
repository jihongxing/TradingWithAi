/**
 * Strategy Config Page / 策略配置页面
 */
import { Card, Form, Input, InputNumber, Select, Button, Tabs, message } from 'antd'
import { useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'

export default function StrategyConfig() {
  const { t } = useTranslation()
  const { id } = useParams()
  const [form] = Form.useForm()

  const handleSave = () => {
    message.success('配置已保存')
  }

  return (
    <Card title={`策略配置 - ${id}`}>
      <Tabs items={[
        {
          key: 'params',
          label: '交易参数',
          children: (
            <Form form={form} layout="vertical" style={{ maxWidth: 600 }}>
              <Form.Item name="position_size" label="单笔仓位" initialValue={0.1}>
                <InputNumber min={0.01} max={1} step={0.01} style={{ width: '100%' }} addonAfter="%" />
              </Form.Item>
              <Form.Item name="max_positions" label="最大持仓数" initialValue={10}>
                <InputNumber min={1} max={100} style={{ width: '100%' }} />
              </Form.Item>
              <Form.Item name="stop_loss" label="止损比例" initialValue={0.05}>
                <InputNumber min={0.01} max={0.5} step={0.01} style={{ width: '100%' }} addonAfter="%" />
              </Form.Item>
              <Form.Item name="take_profit" label="止盈比例" initialValue={0.1}>
                <InputNumber min={0.01} max={1} step={0.01} style={{ width: '100%' }} addonAfter="%" />
              </Form.Item>
              <Form.Item>
                <Button type="primary" onClick={handleSave}>保存配置</Button>
              </Form.Item>
            </Form>
          ),
        },
        {
          key: 'symbols',
          label: '标的配置',
          children: (
            <Form layout="vertical" style={{ maxWidth: 600 }}>
              <Form.Item name="symbols" label="交易标的">
                <Select mode="multiple" placeholder="选择标的" options={[
                  { value: 'AAPL', label: 'AAPL - Apple' },
                  { value: '000001.SZ', label: '000001.SZ - 平安银行' },
                  { value: '600000.SH', label: '600000.SH - 浦发银行' },
                ]} />
              </Form.Item>
              <Form.Item>
                <Button type="primary" onClick={handleSave}>保存配置</Button>
              </Form.Item>
            </Form>
          ),
        },
        {
          key: 'model',
          label: '模型绑定',
          children: (
            <Form layout="vertical" style={{ maxWidth: 600 }}>
              <Form.Item name="model_id" label="绑定模型">
                <Select placeholder="选择模型" options={[
                  { value: 'lstm-v1', label: 'LSTM-v1.2' },
                  { value: 'transformer-v2', label: 'Transformer-v2.0' },
                ]} />
              </Form.Item>
              <Form.Item>
                <Button type="primary" onClick={handleSave}>保存配置</Button>
              </Form.Item>
            </Form>
          ),
        },
      ]} />
    </Card>
  )
}
