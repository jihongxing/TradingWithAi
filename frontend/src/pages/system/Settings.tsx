/**
 * Settings Page / 系统配置页面
 */
import { Card, Form, Input, InputNumber, Switch, Button, Tabs, message } from 'antd'
import { useTranslation } from 'react-i18next'

export default function Settings() {
  const { t } = useTranslation()
  const [form] = Form.useForm()

  const handleSave = () => {
    message.success('配置已保存')
  }

  return (
    <Card title={t('menu.settings', '系统配置')}>
      <Tabs items={[
        {
          key: 'basic',
          label: '基础配置',
          children: (
            <Form form={form} layout="vertical" style={{ maxWidth: 600 }}>
              <Form.Item name="app_name" label="应用名称" initialValue="AI量化投资决策平台">
                <Input />
              </Form.Item>
              <Form.Item name="session_timeout" label="会话超时(分钟)" initialValue={15}>
                <InputNumber min={5} max={60} style={{ width: '100%' }} />
              </Form.Item>
              <Form.Item name="enable_audit" label="启用审计日志" valuePropName="checked" initialValue={true}>
                <Switch />
              </Form.Item>
              <Form.Item><Button type="primary" onClick={handleSave}>保存</Button></Form.Item>
            </Form>
          ),
        },
        {
          key: 'trading',
          label: '交易配置',
          children: (
            <Form layout="vertical" style={{ maxWidth: 600 }}>
              <Form.Item name="default_commission" label="默认手续费率" initialValue={0.0003}>
                <InputNumber min={0} max={0.01} step={0.0001} style={{ width: '100%' }} />
              </Form.Item>
              <Form.Item name="default_slippage" label="默认滑点" initialValue={0.001}>
                <InputNumber min={0} max={0.01} step={0.0001} style={{ width: '100%' }} />
              </Form.Item>
              <Form.Item name="enable_paper_trading" label="启用模拟交易" valuePropName="checked" initialValue={true}>
                <Switch />
              </Form.Item>
              <Form.Item><Button type="primary" onClick={handleSave}>保存</Button></Form.Item>
            </Form>
          ),
        },
        {
          key: 'risk',
          label: '风控配置',
          children: (
            <Form layout="vertical" style={{ maxWidth: 600 }}>
              <Form.Item name="max_position_pct" label="最大仓位比例" initialValue={0.9}>
                <InputNumber min={0.1} max={1} step={0.1} style={{ width: '100%' }} addonAfter="%" />
              </Form.Item>
              <Form.Item name="max_drawdown" label="最大回撤阈值" initialValue={0.1}>
                <InputNumber min={0.01} max={0.5} step={0.01} style={{ width: '100%' }} addonAfter="%" />
              </Form.Item>
              <Form.Item name="enable_circuit_breaker" label="启用熔断机制" valuePropName="checked" initialValue={true}>
                <Switch />
              </Form.Item>
              <Form.Item><Button type="primary" onClick={handleSave}>保存</Button></Form.Item>
            </Form>
          ),
        },
      ]} />
    </Card>
  )
}
