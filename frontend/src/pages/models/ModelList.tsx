/**
 * Model List Page / 模型列表页面
 */
import { useState, useEffect } from 'react'
import { Card, Table, Tag, Button, Space, Select } from 'antd'
import { PlusOutlined, RocketOutlined, EyeOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import type { MLModel } from '@/types/models'
import { ModelStatus } from '@/types/enums'
import * as modelsApi from '@/api/models'
import { showError } from '@/utils/errorHandler'
import { colors } from '@/theme'

const statusColors: Record<ModelStatus, string> = {
  [ModelStatus.TRAINING]: 'processing',
  [ModelStatus.TRAINED]: 'success',
  [ModelStatus.DEPLOYED]: 'blue',
  [ModelStatus.ARCHIVED]: 'default',
  [ModelStatus.FAILED]: 'error',
}

export default function ModelList() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const [models, setModels] = useState<MLModel[]>([])
  const [loading, setLoading] = useState(false)
  const [statusFilter, setStatusFilter] = useState<ModelStatus | undefined>()

  const fetchModels = async () => {
    setLoading(true)
    try {
      const data = await modelsApi.getModels(1, 20, statusFilter)
      setModels(data.items)
    } catch (err) {
      showError(err)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchModels() }, [statusFilter])

  const columns = [
    { title: '模型名称', dataIndex: 'name', key: 'name' },
    { title: '类型', dataIndex: 'type', key: 'type' },
    { title: '版本', dataIndex: 'version', key: 'version', render: (v: string) => <Tag>{v}</Tag> },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (status: ModelStatus) => <Tag color={statusColors[status]}>{status}</Tag>,
    },
    {
      title: '指标',
      dataIndex: 'metrics',
      key: 'metrics',
      render: (metrics: Record<string, number>) => metrics?.accuracy
        ? <span style={{ color: colors.success }}>{(metrics.accuracy * 100).toFixed(1)}%</span>
        : '-',
    },
    {
      title: '操作',
      key: 'actions',
      render: (_: unknown, record: MLModel) => (
        <Space>
          <Button size="small" icon={<EyeOutlined />} onClick={() => navigate(`/models/${record.id}`)}>详情</Button>
          {record.status === ModelStatus.TRAINED && (
            <Button size="small" type="primary" icon={<RocketOutlined />}>部署</Button>
          )}
        </Space>
      ),
    },
  ]

  return (
    <Card
      title={t('menu.modelList', '模型列表')}
      extra={
        <Space>
          <Select
            placeholder="状态筛选"
            allowClear
            style={{ width: 120 }}
            value={statusFilter}
            onChange={setStatusFilter}
            options={Object.values(ModelStatus).map(s => ({ value: s, label: s }))}
          />
          <Button type="primary" icon={<PlusOutlined />} onClick={() => navigate('/models/training')}>
            新建模型
          </Button>
        </Space>
      }
    >
      <Table columns={columns} dataSource={models} loading={loading} rowKey="id" />
    </Card>
  )
}
