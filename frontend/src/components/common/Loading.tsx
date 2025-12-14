/**
 * Loading Component / 加载组件
 * Displays loading spinner or skeleton / 显示加载动画或骨架屏
 */
import { Spin, Skeleton, Space } from 'antd'
import { LoadingOutlined } from '@ant-design/icons'

interface LoadingProps {
  /** Loading type / 加载类型 */
  type?: 'spin' | 'skeleton' | 'card' | 'table'
  /** Loading tip / 加载提示 */
  tip?: string
  /** Full screen / 全屏 */
  fullScreen?: boolean
  /** Number of skeleton rows / 骨架屏行数 */
  rows?: number
}

/**
 * Loading Component / 加载组件
 */
export default function Loading({
  type = 'spin',
  tip = '加载中...',
  fullScreen = false,
  rows = 4,
}: LoadingProps) {
  const antIcon = <LoadingOutlined style={{ fontSize: 32 }} spin />

  // Spin loading / 旋转加载
  if (type === 'spin') {
    if (fullScreen) {
      return (
        <div
          style={{
            position: 'fixed',
            top: 0,
            left: 0,
            right: 0,
            bottom: 0,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            background: 'rgba(0, 0, 0, 0.5)',
            zIndex: 9999,
          }}
        >
          <Spin indicator={antIcon} tip={tip} size="large" />
        </div>
      )
    }

    return (
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          padding: 48,
        }}
      >
        <Spin indicator={antIcon} tip={tip} size="large" />
      </div>
    )
  }

  // Skeleton loading / 骨架屏加载
  if (type === 'skeleton') {
    return <Skeleton active paragraph={{ rows }} />
  }

  // Card skeleton / 卡片骨架屏
  if (type === 'card') {
    return (
      <Space direction="vertical" style={{ width: '100%' }} size="middle">
        {Array.from({ length: rows }).map((_, index) => (
          <Skeleton.Button
            key={index}
            active
            block
            style={{ height: 100, borderRadius: 8 }}
          />
        ))}
      </Space>
    )
  }

  // Table skeleton / 表格骨架屏
  if (type === 'table') {
    return (
      <Space direction="vertical" style={{ width: '100%' }} size="small">
        <Skeleton.Input active block style={{ height: 40 }} />
        {Array.from({ length: rows }).map((_, index) => (
          <Skeleton.Input key={index} active block style={{ height: 48 }} />
        ))}
      </Space>
    )
  }

  return null
}

/**
 * Page Loading Component / 页面加载组件
 */
export function PageLoading() {
  return (
    <div style={{ padding: 24 }}>
      <Skeleton active paragraph={{ rows: 1 }} />
      <div style={{ marginTop: 24 }}>
        <Skeleton active paragraph={{ rows: 6 }} />
      </div>
    </div>
  )
}

/**
 * Inline Loading Component / 内联加载组件
 */
export function InlineLoading({ tip = '加载中...' }: { tip?: string }) {
  return (
    <Space>
      <LoadingOutlined />
      <span>{tip}</span>
    </Space>
  )
}
