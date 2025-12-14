/**
 * Login Page / 登录页面
 */
import { useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { Form, Input, Button, Card, Typography, Alert, Space } from 'antd'
import { UserOutlined, LockOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useAuthStore } from '@/stores/authStore'

const { Title, Text } = Typography

interface LoginForm {
  username: string
  password: string
}

/**
 * Login Page Component / 登录页面组件
 */
export default function Login() {
  const navigate = useNavigate()
  const location = useLocation()
  const { t } = useTranslation()
  const { login, isLoading } = useAuthStore()
  const [error, setError] = useState<string | null>(null)

  // Check if redirected from session expiry / 检查是否从会话过期重定向
  const isSessionExpired = location.state?.sessionExpired

  // Handle form submit / 处理表单提交
  const handleSubmit = async (values: LoginForm) => {
    setError(null)
    try {
      await login(values.username, values.password)
      const from = (location.state as { from?: string })?.from || '/dashboard'
      navigate(from, { replace: true })
    } catch (err) {
      setError(
        (err as Error).message || t('login.error', '登录失败，请检查用户名和密码')
      )
    }
  }

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: 'linear-gradient(135deg, #141414 0%, #1f1f1f 100%)',
      }}
    >
      <Card
        style={{
          width: 400,
          background: '#1f1f1f',
          border: '1px solid #303030',
        }}
      >
        <Space direction="vertical" size="large" style={{ width: '100%' }}>
          <div style={{ textAlign: 'center' }}>
            <Title level={3} style={{ color: '#1890ff', marginBottom: 8 }}>
              AI量化投资决策平台
            </Title>
            <Text type="secondary">
              {t('login.subtitle', '请登录您的账户')}
            </Text>
          </div>

          {isSessionExpired && (
            <Alert
              message={t('login.sessionExpired', '会话已过期，请重新登录')}
              type="warning"
              showIcon
            />
          )}

          {error && <Alert message={error} type="error" showIcon />}

          <Form<LoginForm>
            name="login"
            onFinish={handleSubmit}
            autoComplete="off"
            layout="vertical"
          >
            <Form.Item
              name="username"
              rules={[
                {
                  required: true,
                  message: t('login.usernameRequired', '请输入用户名'),
                },
              ]}
            >
              <Input
                prefix={<UserOutlined />}
                placeholder={t('login.username', '用户名')}
                size="large"
              />
            </Form.Item>

            <Form.Item
              name="password"
              rules={[
                {
                  required: true,
                  message: t('login.passwordRequired', '请输入密码'),
                },
              ]}
            >
              <Input.Password
                prefix={<LockOutlined />}
                placeholder={t('login.password', '密码')}
                size="large"
              />
            </Form.Item>

            <Form.Item>
              <Button
                type="primary"
                htmlType="submit"
                size="large"
                block
                loading={isLoading}
              >
                {t('login.submit', '登录')}
              </Button>
            </Form.Item>
          </Form>
        </Space>
      </Card>
    </div>
  )
}
