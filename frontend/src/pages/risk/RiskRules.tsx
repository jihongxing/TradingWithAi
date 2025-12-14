/**
 * Risk Rules Page / 风控规则页面
 */
import { useEffect, useState } from 'react'
import { Card, Table, Tag, Button, Space, Switch, Modal, Form, Input, Select, InputNumber, message } from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useRiskStore } from '@/stores/riskStore'
import { RiskRuleType, RiskAction } from '@/types/enums'
import type { RiskRule } from '@/types/models'
import { showDeleteConfirm } from '@/components/common/ConfirmModal'

export default function RiskRules() {
  const { t } = useTranslation()
  const { rules, fetchRules, createRule, updateRule, deleteRule, isLoading } = useRiskStore()
  const [modalOpen, setModalOpen] = useState(false)
  const [editingRule, setEditingRule] = useState<RiskRule | null>(null)
  const [form] = Form.useForm()

  useEffect(() => { fetchRules() }, [])

  const handleSubmit = async (values: { name: string; type: RiskRuleType; action: RiskAction; priority: number }) => {
    try {
      if (editingRule) {
        await updateRule(editingRule.id, values)
        message.success('规则已更新')
      } else {
        await createRule({ ...values, conditions: {} })
        message.success('规则已创建')
      }
      setModalOpen(false)
      form.resetFields()
      setEditingRule(null)
    } catch {}
  }

  const handleToggle = async (id: string, enabled: boolean) => {
    await updateRule(id, { enabled })
  }

  const handleDelete = (rule: RiskRule) => {
    showDeleteConfirm(rule.name, () => deleteRule(rule.id))
  }

  const columns = [
    { title: '规则名称', dataIndex: 'name', key: 'name' },
    { title: '类型', dataIndex: 'type', key: 'type', render: (v: string) => <Tag>{v}</Tag> },
    { title: '动作', dataIndex: 'action', key: 'action', render: (v: string) => <Tag color={v === 'halt' ? 'error' : v === 'block' ? 'warning' : 'default'}>{v}</Tag> },
    { title: '优先级', dataIndex: 'priority', key: 'priority' },
    { title: '状态', dataIndex: 'enabled', key: 'enabled', render: (enabled: boolean, record: RiskRule) => <Switch checked={enabled} onChange={(v) => handleToggle(record.id, v)} /> },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: RiskRule) => (
        <Space>
          <Button size="small" icon={<EditOutlined />} onClick={() => { setEditingRule(record); form.setFieldsValue(record); setModalOpen(true) }}>编辑</Button>
          <Button size="small" danger icon={<DeleteOutlined />} onClick={() => handleDelete(record)}>删除</Button>
        </Space>
      ),
    },
  ]

  return (
    <Card title={t('menu.riskRules', '风控规则')} extra={<Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>新增规则</Button>}>
      <Table columns={columns} dataSource={rules} loading={isLoading} rowKey="id" />
      <Modal title={editingRule ? '编辑规则' : '新增规则'} open={modalOpen} onCancel={() => { setModalOpen(false); setEditingRule(null); form.resetFields() }} onOk={() => form.submit()}>
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item name="name" label="规则名称" rules={[{ required: true }]}><Input /></Form.Item>
          <Form.Item name="type" label="规则类型" rules={[{ required: true }]}><Select options={Object.values(RiskRuleType).map(t => ({ value: t, label: t }))} /></Form.Item>
          <Form.Item name="action" label="触发动作" rules={[{ required: true }]}><Select options={Object.values(RiskAction).map(a => ({ value: a, label: a }))} /></Form.Item>
          <Form.Item name="priority" label="优先级" rules={[{ required: true }]}><InputNumber min={1} max={100} style={{ width: '100%' }} /></Form.Item>
        </Form>
      </Modal>
    </Card>
  )
}
