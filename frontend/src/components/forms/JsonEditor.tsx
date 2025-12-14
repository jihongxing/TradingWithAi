/**
 * JSON Editor Component / JSON编辑器组件
 */
import { useState, useEffect } from 'react'
import Editor from '@monaco-editor/react'
import { Alert } from 'antd'

interface JsonEditorProps {
  value?: Record<string, unknown> | string
  onChange?: (value: Record<string, unknown>) => void
  height?: number
  readOnly?: boolean
}

/**
 * JSON Editor Component / JSON编辑器组件
 */
export default function JsonEditor({
  value,
  onChange,
  height = 300,
  readOnly = false,
}: JsonEditorProps) {
  const [jsonString, setJsonString] = useState('')
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (value) {
      const str = typeof value === 'string' ? value : JSON.stringify(value, null, 2)
      setJsonString(str)
    }
  }, [value])

  const handleChange = (newValue: string | undefined) => {
    if (!newValue) return
    setJsonString(newValue)
    setError(null)

    try {
      const parsed = JSON.parse(newValue)
      onChange?.(parsed)
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <div>
      {error && (
        <Alert
          message="JSON格式错误"
          description={error}
          type="error"
          showIcon
          style={{ marginBottom: 8 }}
        />
      )}
      <div style={{ border: '1px solid #303030', borderRadius: 4 }}>
        <Editor
          height={height}
          language="json"
          theme="vs-dark"
          value={jsonString}
          onChange={handleChange}
          options={{
            minimap: { enabled: false },
            fontSize: 13,
            readOnly,
            formatOnPaste: true,
            formatOnType: true,
          }}
        />
      </div>
    </div>
  )
}
