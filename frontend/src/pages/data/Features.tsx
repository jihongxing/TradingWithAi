/**
 * Features Page / 特征工程页面
 */
import { useState, useEffect } from 'react'
import { Card, Table, Tag, Input } from 'antd'
import { useTranslation } from 'react-i18next'
import type { Feature } from '@/types/models'
import * as dataApi from '@/api/data'
import { showError } from '@/utils/errorHandler'

export default function Features() {
  const { t } = useTranslation()
  const [features, setFeatures] = useState<Feature[]>([])
  const [loading, setLoading] = useState(false)
  const [search, setSearch] = useState('')

  const fetchFeatures = async () => {
    setLoading(true)
    try {
      const data = await dataApi.getFeatures()
      setFeatures(data)
    } catch (err) {
      showError(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchFeatures() }, [])

  const filteredFeatures = features.filter(f =>
    f.name.toLowerCase().includes(search.toLowerCase()) ||
    f.description?.toLowerCase().includes(search.toLowerCase())
  )

  const columns = [
    { title: '特征名称', dataIndex: 'name', key: 'name' },
    { title: '描述', dataIndex: 'description', key: 'description' },
    { title: '分类', dataIndex: 'category', key: 'category', render: (v: string) => <Tag>{v}</Tag> },
    { title: '数据类型', dataIndex: 'data_type', key: 'data_type' },
    {
      title: '计算公式',
      dataIndex: 'formula',
      key: 'formula',
      render: (v: string) => <code style={{ fontSize: 12 }}>{v}</code>,
    },
  ]

  return (
    <Card
      title={t('menu.features', '特征工程')}
      extra={<Input.Search placeholder="搜索特征" value={search} onChange={e => setSearch(e.target.value)} style={{ width: 240 }} />}
    >
      <Table columns={columns} dataSource={filteredFeatures} loading={loading} rowKey="id" />
    </Card>
  )
}
