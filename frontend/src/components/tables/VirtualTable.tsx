/**
 * Virtual Table Component / 虚拟滚动表格组件
 * For large datasets / 用于大数据量
 */
import { useRef, useEffect, useState, memo } from 'react'
import { Table } from 'antd'
import type { ColumnsType } from 'antd/es/table'

interface VirtualTableProps<T> {
  columns: ColumnsType<T>
  dataSource: T[]
  rowHeight?: number
  height?: number
  rowKey: keyof T | ((record: T) => string)
}

/**
 * Virtual Table Component / 虚拟滚动表格组件
 */
function VirtualTable<T extends object>({
  columns,
  dataSource,
  rowHeight = 48,
  height = 400,
  rowKey,
}: VirtualTableProps<T>) {
  const containerRef = useRef<HTMLDivElement>(null)
  const [scrollTop, setScrollTop] = useState(0)

  const visibleCount = Math.ceil(height / rowHeight) + 2
  const startIndex = Math.max(0, Math.floor(scrollTop / rowHeight) - 1)
  const endIndex = Math.min(dataSource.length, startIndex + visibleCount)
  const visibleData = dataSource.slice(startIndex, endIndex)
  const offsetY = startIndex * rowHeight

  useEffect(() => {
    const container = containerRef.current?.querySelector('.ant-table-body')
    if (!container) return

    const handleScroll = () => setScrollTop(container.scrollTop)
    container.addEventListener('scroll', handleScroll)
    return () => container.removeEventListener('scroll', handleScroll)
  }, [])

  const getRowKey = (record: T, index: number): string => {
    if (typeof rowKey === 'function') return rowKey(record)
    return String(record[rowKey] ?? index)
  }

  return (
    <div ref={containerRef}>
      <Table<T>
        columns={columns}
        dataSource={visibleData}
        pagination={false}
        scroll={{ y: height }}
        rowKey={(record, index) => getRowKey(record, index ?? 0)}
        components={{
          body: {
            wrapper: ({ children, ...props }: React.HTMLAttributes<HTMLTableSectionElement>) => (
              <tbody {...props} style={{ transform: `translateY(${offsetY}px)` }}>
                {children}
              </tbody>
            ),
          },
        }}
        summary={() => (
          <Table.Summary fixed>
            <Table.Summary.Row>
              <Table.Summary.Cell index={0} colSpan={columns.length}>
                共 {dataSource.length} 条记录
              </Table.Summary.Cell>
            </Table.Summary.Row>
          </Table.Summary>
        )}
      />
    </div>
  )
}

export default memo(VirtualTable) as typeof VirtualTable
