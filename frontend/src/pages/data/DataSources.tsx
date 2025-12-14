/**
 * Data Sources Page / 数据源管理页面
 */
import { useState, useEffect } from 'react'
import { Card, Button, Table, Tag, Space, Modal, Form, Input, Select, message } from 'antd'
import { PlusOutlined, SyncOutlined, CheckCircleOutlined, CloseCircleOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import type { DataSource } from '@/types/models'
import * as dataApi from '@/api/data'
import { showError } from '@/utils/errorHandler'

/**
 * Data Sources Page Component / 数据源管理页面组件
 */
export default function DataSources() {
  const { t } = useTranslation()
  const [sources, setSources] = useState<DataSource[]>([])
  const [loading, setLoading] = useState(false)
  const [modalOpen, setModalOpen] = useState(false)
  const [form] = Form.useForm()

  const fetchSources = async () => {
    setLoading(true)
    try {
      const data = await dataApi.getDataSources()
      setSources(data)
    } catch (err) {
      showError(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchSources() }, [])

  const handleTest = async (id: string) => {
    try {
      const result = await dataApi.testDataSourceConnection(id)
      if (result.success) {
        message.success('连接成功')
      } else {
        message.error(result.message)
      }
    } catch (err) {
      showError(err)
    }
  }

  const handleCreate = async (values: { name: string; type: string }) => {
    try {
      await dataApi.createDataSource({ ...values, config: {} })
      message.success('创建成功')
      setModalOpen(false)
      form.resetFields()
      fetchSources()
    } catch (err) {
      showError(err)
    }
  }

  const columns = [
    { title: '名称', dataIndex: 'name', key: 'name' },
    { title: '类型', dataIndex: 'type', key: 'type' },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => status === 'active'
        ? <Tag icon={<CheckCircleOutlined />} color="success">活跃</Tag>
        : <Tag icon={<CloseCircleOutlined />} color="default">{status}</Tag>,
    },
    { title: '最后同步', dataIndex: 'last_sync', key: 'last_sync' },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: DataSource) => (
        <Space>
          <Button size="small" icon={<SyncOutlined />} onClick={() => handleTest(record.id)}>
            测试连接
          </Button>
        </Space>
      ),
    },
  ]

  return (
    <Card
      title={t('menu.dataSources', '数据源管理')}
      extra={<Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>新增</Button>}
    >
      <Table columns={columns} dataSource={sources} loading={loading} rowKey="id" />
      <Modal title="新增数据源" open={modalOpen} onCancel={() => setModalOpen(false)} onOk={() => form.submit()}>
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item name="name" label="名称" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="type" label="类型" rules={[{ required: true }]}>
            <Select options={[
              { value: 'qlib', label: 'Qlib' },
              { value: 'tushare', label: 'Tushare' },
              { value: 'akshare', label: 'AKShare' },
            ]} />
          </Form.Item>
        </Form>
      </Modal>
    </Card>
  )
}
