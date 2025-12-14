/**
 * Screen Lock Component / 屏幕锁定组件
 * Displays when session is locked due to inactivity / 会话因不活动而锁定时显示
 */
import { useState } from 'react'
import { Form, Input, Button, Typography, Alert, Space } from 'antd'
import { LockOutlined, UserOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useAuthStore } from '@/stores/authStore'

const { Title, Text } = Typography

/**
 * Screen Lock Component / 屏幕锁定组件
 */
export default function ScreenLock() {
  const { t } = useTranslation()
  const { user, unlock, logout } = useAuthStore()
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(false)

  // Handle unlock / 处理解锁
  const handleUnlock = async () => {
    if (!password) {
      setError(t('screenLock.passwordRequired', '请输入密码'))
      return
    }

    setIsLoading(true)
    setError(null)

    try {
      const success = await unlock(password)
      if (!success) {
        setError(t('screenLock.invalidPassword', '密码错误'))
      }
    } catch {
      setError(t('screenLock.error', '验证失败，请重试'))
    } finally {
      setIsLoading(false)
    }
  }

  // Handle logout / 处理登出
  const handleLogout = async () => {
    await logout()
    window.location.href = '/login'
  }

  return (
    <div
      style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        background: 'rgba(0, 0, 0, 0.95)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        zIndex: 9999,
      }}
    >
      <div
        style={{
          width: 360,
          padding: 32,
          background: '#1f1f1f',
          borderRadius: 8,
          border: '1px solid #303030',
        }}
      >
        <Space direction="vertical" size="large" style={{ width: '100%' }}>
          <div style={{ textAlign: 'center' }}>
            <LockOutlined
              style={{ fontSize: 48, color: '#1890ff', marginBottom: 16 }}
            />
            <Title level={4} style={{ marginBottom: 8 }}>
              {t('screenLock.title', '屏幕已锁定')}
            </Title>
            <Space>
              <UserOutlined />
              <Text>{user?.username}</Text>
            </Space>
          </div>

          <Text type="secondary" style={{ textAlign: 'center', display: 'block' }}>
            {t('screenLock.message', '由于长时间未操作，屏幕已锁定。请输入密码解锁。')}
          </Text>

          {error && <Alert message={error} type="error" showIcon />}

          <Form onFinish={handleUnlock}>
            <Form.Item>
              <Input.Password
                prefix={<LockOutlined />}
                placeholder={t('screenLock.password', '密码')}
                size="large"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </Form.Item>

            <Form.Item style={{ marginBottom: 8 }}>
              <Button
                type="primary"
                htmlType="submit"
                size="large"
                block
                loading={isLoading}
              >
                {t('screenLock.unlock', '解锁')}
              </Button>
            </Form.Item>

            <Form.Item style={{ marginBottom: 0 }}>
              <Button type="link" block onClick={handleLogout}>
                {t('screenLock.switchUser', '切换用户')}
              </Button>
            </Form.Item>
          </Form>
        </Space>
      </div>
    </div>
  )
}
