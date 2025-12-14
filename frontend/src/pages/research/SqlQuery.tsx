/**
 * SQL Query Page / SQL查询页面
 */
import { useState } from 'react'
import { Card, Button, Table, Space, message } from 'antd'
import { PlayCircleOutlined, DownloadOutlined, ClearOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import Editor from '@monaco-editor/react'

const defaultSql = `-- 查询最近的K线数据
SELECT symbol, timestamp, open, high, low, close, volume
FROM market_data
WHERE symbol = 'AAPL'
ORDER BY timestamp DESC
LIMIT 100;`

export default function SqlQuery() {
  const { t } = useTranslation()
  const [sql, setSql] = useState(defaultSql)
  const [results, setResults] = useState<Record<string, unknown>[]>([])
  const [columns, setColumns] = useState<{ title: string; dataIndex: string; key: string }[]>([])
  const [loading, setLoading] = useState(false)

  const handleExecute = () => {
    setLoading(true)
    // Mock execution / 模拟执行
    setTimeout(() => {
      const mockResults = Array.from({ length: 10 }, (_, i) => ({
        symbol: 'AAPL',
        timestamp: `2024-01-${15 - i}`,
        open: (150 + Math.random() * 10).toFixed(2),
        high: (155 + Math.random() * 5).toFixed(2),
        low: (145 + Math.random() * 5).toFixed(2),
        close: (150 + Math.random() * 10).toFixed(2),
        volume: Math.floor(Math.random() * 10000000),
      }))
      setResults(mockResults)
      setColumns([
        { title: 'Symbol', dataIndex: 'symbol', key: 'symbol' },
        { title: 'Timestamp', dataIndex: 'timestamp', key: 'timestamp' },
        { title: 'Open', dataIndex: 'open', key: 'open' },
        { title: 'High', dataIndex: 'high', key: 'high' },
        { title: 'Low', dataIndex: 'low', key: 'low' },
        { title: 'Close', dataIndex: 'close', key: 'close' },
        { title: 'Volume', dataIndex: 'volume', key: 'volume' },
      ])
      setLoading(false)
      message.success(`查询完成，返回 ${mockResults.length} 条记录`)
    }, 500)
  }

  return (
    <div>
      <Card
        title={t('menu.sqlQuery', 'SQL查询')}
        extra={
          <Space>
            <Button icon={<ClearOutlined />} onClick={() => setSql('')}>清空</Button>
            <Button type="primary" icon={<PlayCircleOutlined />} onClick={handleExecute} loading={loading}>执行</Button>
          </Space>
        }
      >
        <div style={{ border: '1px solid #303030', borderRadius: 4, marginBottom: 16 }}>
          <Editor
            height="200px"
            language="sql"
            theme="vs-dark"
            value={sql}
            onChange={(v) => setSql(v || '')}
            options={{ minimap: { enabled: false }, fontSize: 14 }}
          />
        </div>
      </Card>

      {results.length > 0 && (
        <Card
          title={`查询结果 (${results.length} 条)`}
          style={{ marginTop: 16 }}
          extra={<Button icon={<DownloadOutlined />}>导出CSV</Button>}
        >
          <Table columns={columns} dataSource={results} rowKey={(_, i) => String(i)} size="small" scroll={{ x: 'max-content' }} />
        </Card>
      )}
    </div>
  )
}
