/**
 * Data Versions Page / 数据版本页面
 */
import { useState, useEffect } from 'react'
import { Card, Table, Tag, Button, Space } from 'antd'
import { RollbackOutlined, DiffOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import * as dataApi from '@/api/data'
import { showError } from '@/utils/errorHandler'

interface DataVersion {
  version: string
  created_at: string
  description: string
}

export default function DataVersions() {
  const { t } = useTranslation()
  const [versions, setVersions] = useState<DataVersion[]>([])
  const [loading, setLoading] = useState(false)

  const fetchVersions = async () => {
    setLoading(true)
    try {
      const data = await dataApi.getDataVersions()
      setVersions(data)
    } catch (err) {
      showError(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchVersions() }, [])

  const columns = [
    { title: '版本', dataIndex: 'version', key: 'version', render: (v: string) => <Tag>{v}</Tag> },
    { title: '描述', dataIndex: 'description', key: 'description' },
    { title: '创建时间', dataIndex: 'created_at', key: 'created_at' },
    {
      title: '操作',
      key: 'actions',
      render: () => (
        <Space>
          <Button size="small" icon={<DiffOutlined />}>对比</Button>
          <Button size="small" icon={<RollbackOutlined />}>回滚</Button>
        </Space>
      ),
    },
  ]

  return (
    <Card title={t('menu.dataVersions', '数据版本')}>
      <Table columns={columns} dataSource={versions} loading={loading} rowKey="version" />
    </Card>
  )
}
