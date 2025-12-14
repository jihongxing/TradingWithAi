/**
 * Header Component / 顶部导航组件
 * Top navigation bar with logo, notifications, and user menu / 包含Logo、通知和用户菜单的顶部导航栏
 */
import { Layout, Button, Badge, Dropdown, Avatar, Space, Popover, List, Typography } from 'antd'
import {
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  BellOutlined,
  UserOutlined,
  LogoutOutlined,
  LockOutlined,
  GlobalOutlined,
} from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useAuthStore } from '@/stores/authStore'
import { useNotificationStore } from '@/stores/notificationStore'
import dayjs from 'dayjs'
import relativeTime from 'dayjs/plugin/relativeTime'
import 'dayjs/locale/zh-cn'

dayjs.extend(relativeTime)

const { Header: AntHeader } = Layout
const { Text } = Typography

interface HeaderProps {
  collapsed: boolean
  onCollapse: (collapsed: boolean) => void
}

/**
 * Header Component / 顶部导航组件
 */
export default function Header({ collapsed, onCollapse }: HeaderProps) {
  const navigate = useNavigate()
  const { t, i18n } = useTranslation()
  const { user, logout, lock } = useAuthStore()
  const { notifications, unreadCount, markAsRead, markAllAsRead } =
    useNotificationStore()

  // Handle logout / 处理登出
  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  // Handle lock screen / 处理锁屏
  const handleLock = () => {
    lock()
  }

  // Handle language change / 处理语言切换
  const handleLanguageChange = (lang: string) => {
    i18n.changeLanguage(lang)
    dayjs.locale(lang === 'zh-CN' ? 'zh-cn' : 'en')
  }

  // User menu items / 用户菜单项
  const userMenuItems = [
    {
      key: 'lock',
      icon: <LockOutlined />,
      label: t('header.lock', '锁定屏幕'),
      onClick: handleLock,
    },
    {
      key: 'logout',
      icon: <LogoutOutlined />,
      label: t('header.logout', '退出登录'),
      onClick: handleLogout,
    },
  ]

  // Language menu items / 语言菜单项
  const languageMenuItems = [
    {
      key: 'zh-CN',
      label: '简体中文',
      onClick: () => handleLanguageChange('zh-CN'),
    },
    {
      key: 'en-US',
      label: 'English',
      onClick: () => handleLanguageChange('en-US'),
    },
  ]

  // Notification content / 通知内容
  const notificationContent = (
    <div style={{ width: 320 }}>
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          padding: '8px 12px',
          borderBottom: '1px solid #303030',
        }}
      >
        <Text strong>{t('header.notifications', '通知')}</Text>
        <Button type="link" size="small" onClick={markAllAsRead}>
          {t('header.markAllRead', '全部已读')}
        </Button>
      </div>
      <List
        dataSource={notifications.slice(0, 5)}
        renderItem={(item) => (
          <List.Item
            style={{
              padding: '8px 12px',
              cursor: 'pointer',
              background: item.read ? 'transparent' : 'rgba(24, 144, 255, 0.1)',
            }}
            onClick={() => markAsRead(item.id)}
          >
            <List.Item.Meta
              title={<Text style={{ fontSize: 13 }}>{item.title}</Text>}
              description={
                <Space direction="vertical" size={0}>
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    {item.message}
                  </Text>
                  <Text type="secondary" style={{ fontSize: 11 }}>
                    {dayjs(item.created_at).fromNow()}
                  </Text>
                </Space>
              }
            />
          </List.Item>
        )}
        locale={{ emptyText: t('header.noNotifications', '暂无通知') }}
      />
    </div>
  )

  return (
    <AntHeader
      style={{
        padding: '0 16px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        background: '#1f1f1f',
        borderBottom: '1px solid #303030',
      }}
    >
      <Space>
        <Button
          type="text"
          icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
          onClick={() => onCollapse(!collapsed)}
          style={{ fontSize: 16 }}
        />
      </Space>

      <Space size="middle">
        {/* Language Switcher / 语言切换 */}
        <Dropdown menu={{ items: languageMenuItems }} placement="bottomRight">
          <Button type="text" icon={<GlobalOutlined />} />
        </Dropdown>

        {/* Notifications / 通知 */}
        <Popover
          content={notificationContent}
          trigger="click"
          placement="bottomRight"
        >
          <Badge count={unreadCount} size="small">
            <Button type="text" icon={<BellOutlined />} />
          </Badge>
        </Popover>

        {/* User Menu / 用户菜单 */}
        <Dropdown menu={{ items: userMenuItems }} placement="bottomRight">
          <Space style={{ cursor: 'pointer' }}>
            <Avatar size="small" icon={<UserOutlined />} />
            <Text>{user?.username}</Text>
          </Space>
        </Dropdown>
      </Space>
    </AntHeader>
  )
}
