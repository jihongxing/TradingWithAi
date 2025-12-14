/**
 * Data Tasks Page / 数据采集任务页面
 */
import { useState, useEffect } from 'react'
import { Card, Table, Tag, Button, Space } from 'antd'
import { PlusOutlined, PlayCircleOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import type { DataTask } from '@/types/models'
import * as dataApi from '@/api/data'
import { showError } from '@/utils/errorHandler'

/**
 * Data Tasks Page Component / 数据采集任务页面组件
 */
export default function DataTasks() {
  const { t } = useTranslation()
  const [tasks, setTasks] = useState<DataTask[]>([])
  const [loading, setLoading] = useState(false)

  const fetchTasks = async () => {
    setLoading(true)
    try {
      const data = await dataApi.getDataTasks()
      setTasks(data.items)
    } catch (err) {
      showError(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchTasks() }, [])

  const columns = [
    { title: '任务名称', dataIndex: 'name', key: 'name' },
    { title: 'Cron表达式', dataIndex: 'cron_expression', key: 'cron_expression' },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: string) => {
        const colorMap: Record<string, string> = {
          active: 'success',
          running: 'processing',
          error: 'error',
          inactive: 'default',
        }
        return <Tag color={colorMap[status] || 'default'}>{status}</Tag>
      },
    },
    { title: '上次运行', dataIndex: 'last_run', key: 'last_run' },
    { title: '下次运行', dataIndex: 'next_run', key: 'next_run' },
    {
      title: '操作',
      key: 'actions',
      render: () => (
        <Space>
          <Button size="small" icon={<PlayCircleOutlined />}>立即执行</Button>
        </Space>
      ),
    },
  ]

  return (
    <Card
      title={t('menu.dataTasks', '采集任务')}
      extra={<Button type="primary" icon={<PlusOutlined />}>新增任务</Button>}
    >
      <Table columns={columns} dataSource={tasks} loading={loading} rowKey="id" />
    </Card>
  )
}
