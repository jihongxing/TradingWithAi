/**
 * Data Table Component / 数据表格组件
 * With sorting, filtering, and export / 支持排序、筛选和导出
 */
import { useState } from 'react'
import { Table, Button, Space, Input, Dropdown } from 'antd'
import type { TableProps, ColumnsType } from 'antd/es/table'
import { SearchOutlined, DownloadOutlined, ReloadOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'

interface DataTableProps<T> extends Omit<TableProps<T>, 'columns'> {
  columns: ColumnsType<T>
  onRefresh?: () => void
  onExport?: (format: 'csv' | 'excel') => void
  searchPlaceholder?: string
  onSearch?: (value: string) => void
}

/**
 * Data Table Component / 数据表格组件
 */
export default function DataTable<T extends object>({
  columns,
  onRefresh,
  onExport,
  searchPlaceholder,
  onSearch,
  ...tableProps
}: DataTableProps<T>) {
  const { t } = useTranslation()
  const [searchValue, setSearchValue] = useState('')

  const handleSearch = (value: string) => {
    setSearchValue(value)
    onSearch?.(value)
  }

  const exportItems = [
    { key: 'csv', label: 'CSV', onClick: () => onExport?.('csv') },
    { key: 'excel', label: 'Excel', onClick: () => onExport?.('excel') },
  ]

  return (
    <div>
      <Space style={{ marginBottom: 16, justifyContent: 'space-between', width: '100%' }}>
        <Space>
          {onSearch && (
            <Input.Search
              placeholder={searchPlaceholder || t('common.search', '搜索')}
              value={searchValue}
              onChange={(e) => setSearchValue(e.target.value)}
              onSearch={handleSearch}
              style={{ width: 240 }}
              prefix={<SearchOutlined />}
            />
          )}
        </Space>
        <Space>
          {onRefresh && (
            <Button icon={<ReloadOutlined />} onClick={onRefresh}>
              {t('common.refresh', '刷新')}
            </Button>
          )}
          {onExport && (
            <Dropdown menu={{ items: exportItems }}>
              <Button icon={<DownloadOutlined />}>
                {t('common.export', '导出')}
              </Button>
            </Dropdown>
          )}
        </Space>
      </Space>
      <Table<T>
        columns={columns}
        size="middle"
        scroll={{ x: 'max-content' }}
        {...tableProps}
      />
    </div>
  )
}
