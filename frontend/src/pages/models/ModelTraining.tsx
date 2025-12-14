/**
 * Model Training Page / 模型训练页面
 */
import { useState } from 'react'
import { Card, Form, Input, Select, DatePicker, Button, Progress, Row, Col, message } from 'antd'
import { useTranslation } from 'react-i18next'
import * as modelsApi from '@/api/models'
import { showError } from '@/utils/errorHandler'

const { RangePicker } = DatePicker

export default function ModelTraining() {
  const { t } = useTranslation()
  const [form] = Form.useForm()
  const [training, setTraining] = useState(false)
  const [progress, setProgress] = useState(0)

  const handleSubmit = async (values: { name: string; type: string; dateRange: [Date, Date] }) => {
    setTraining(true)
    setProgress(0)
    try {
      const model = await modelsApi.createModel({ name: values.name, type: values.type })
      await modelsApi.trainModel({
        model_id: model.id,
        dataset_config: {
          start_date: values.dateRange[0].toISOString(),
          end_date: values.dateRange[1].toISOString(),
        },
      })
      // Simulate progress / 模拟进度
      const interval = setInterval(() => {
        setProgress(p => {
          if (p >= 100) {
            clearInterval(interval)
            setTraining(false)
            message.success('训练完成')
            return 100
          }
          return p + 10
        })
      }, 500)
    } catch (err) {
      showError(err)
      setTraining(false)
    }
  }

  return (
    <Row gutter={16}>
      <Col span={12}>
        <Card title={t('menu.modelTraining', '模型训练')}>
          <Form form={form} layout="vertical" onFinish={handleSubmit}>
            <Form.Item name="name" label="模型名称" rules={[{ required: true }]}>
              <Input placeholder="输入模型名称" />
            </Form.Item>
            <Form.Item name="type" label="模型类型" rules={[{ required: true }]}>
              <Select options={[
                { value: 'lstm', label: 'LSTM' },
                { value: 'transformer', label: 'Transformer' },
                { value: 'lightgbm', label: 'LightGBM' },
              ]} />
            </Form.Item>
            <Form.Item name="dateRange" label="训练数据范围" rules={[{ required: true }]}>
              <RangePicker style={{ width: '100%' }} />
            </Form.Item>
            <Form.Item>
              <Button type="primary" htmlType="submit" loading={training} block>
                开始训练
              </Button>
            </Form.Item>
          </Form>
        </Card>
      </Col>
      <Col span={12}>
        <Card title="训练进度">
          <Progress percent={progress} status={training ? 'active' : progress === 100 ? 'success' : 'normal'} />
          {training && <p style={{ marginTop: 16 }}>正在训练模型...</p>}
        </Card>
      </Col>
    </Row>
  )
}
