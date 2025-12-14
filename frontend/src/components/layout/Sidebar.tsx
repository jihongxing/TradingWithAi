/**
 * Sidebar Component / 侧边栏组件
 * Navigation menu with role-based rendering / 基于角色动态渲染的导航菜单
 */
import { useMemo } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import { Layout, Menu, Typography } from 'antd'
import type { MenuProps } from 'antd'
import {
  DashboardOutlined,
  DatabaseOutlined,
  ExperimentOutlined,
  RocketOutlined,
  LineChartOutlined,
  SwapOutlined,
  SafetyOutlined,
  AlertOutlined,
  SettingOutlined,
  AuditOutlined,
  SearchOutlined,
} from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useAuthStore, PERMISSIONS } from '@/stores/authStore'

const { Sider } = Layout
const { Title } = Typography

interface SidebarProps {
  collapsed: boolean
}

type MenuItem = Required<MenuProps>['items'][number]

/**
 * Sidebar Component / 侧边栏组件
 */
export default function Sidebar({ collapsed }: SidebarProps) {
  const navigate = useNavigate()
  const location = useLocation()
  const { t } = useTranslation()
  const { hasPermission } = useAuthStore()

  // Build menu items based on permissions / 根据权限构建菜单项
  const menuItems: MenuItem[] = useMemo(() => {
    const items: MenuItem[] = []

    // Dashboard / 仪表盘
    items.push({
      key: '/dashboard',
      icon: <DashboardOutlined />,
      label: t('menu.dashboard', '仪表盘'),
    })

    // Data Management / 数据管理
    if (hasPermission(PERMISSIONS.DATA_VIEW)) {
      items.push({
        key: '/data',
        icon: <DatabaseOutlined />,
        label: t('menu.data', '数据管理'),
        children: [
          { key: '/data/sources', label: t('menu.dataSources', '数据源') },
          { key: '/data/tasks', label: t('menu.dataTasks', '采集任务') },
          { key: '/data/browser', label: t('menu.dataBrowser', '数据浏览') },
          { key: '/data/versions', label: t('menu.dataVersions', '数据版本') },
          { key: '/data/quality', label: t('menu.dataQuality', '数据质量') },
          { key: '/data/features', label: t('menu.features', '特征工程') },
        ],
      })
    }

    // Model Management / 模型管理
    if (hasPermission(PERMISSIONS.MODEL_VIEW)) {
      items.push({
        key: '/models',
        icon: <ExperimentOutlined />,
        label: t('menu.models', '模型管理'),
        children: [
          { key: '/models/list', label: t('menu.modelList', '模型列表') },
          { key: '/models/training', label: t('menu.modelTraining', '模型训练') },
          { key: '/models/evaluation', label: t('menu.modelEvaluation', '模型评估') },
          { key: '/models/deployment', label: t('menu.modelDeployment', '模型部署') },
        ],
      })
    }

    // Strategy Management / 策略管理
    if (hasPermission(PERMISSIONS.STRATEGY_VIEW)) {
      items.push({
        key: '/strategies',
        icon: <RocketOutlined />,
        label: t('menu.strategies', '策略管理'),
        children: [
          { key: '/strategies/list', label: t('menu.strategyList', '策略列表') },
          { key: '/strategies/create', label: t('menu.strategyCreate', '创建策略') },
        ],
      })
    }

    // Backtest / 回测分析
    if (hasPermission(PERMISSIONS.STRATEGY_VIEW)) {
      items.push({
        key: '/backtest',
        icon: <LineChartOutlined />,
        label: t('menu.backtest', '回测分析'),
        children: [
          { key: '/backtest/create', label: t('menu.backtestCreate', '创建回测') },
          { key: '/backtest/results', label: t('menu.backtestResults', '回测结果') },
          { key: '/backtest/compare', label: t('menu.backtestCompare', '回测对比') },
        ],
      })
    }

    // Trading / 交易执行
    if (hasPermission(PERMISSIONS.TRADING_VIEW)) {
      items.push({
        key: '/trading',
        icon: <SwapOutlined />,
        label: t('menu.trading', '交易执行'),
        children: [
          { key: '/trading/overview', label: t('menu.tradingOverview', '交易概览') },
          { key: '/trading/orders', label: t('menu.orders', '订单管理') },
          { key: '/trading/positions', label: t('menu.positions', '持仓管理') },
          { key: '/trading/signals', label: t('menu.signals', '信号监控') },
        ],
      })
    }

    // Risk Management / 风控管理
    if (hasPermission(PERMISSIONS.RISK_VIEW)) {
      items.push({
        key: '/risk',
        icon: <SafetyOutlined />,
        label: t('menu.risk', '风控管理'),
        children: [
          { key: '/risk/dashboard', label: t('menu.riskDashboard', '风控面板') },
          { key: '/risk/rules', label: t('menu.riskRules', '风控规则') },
          { key: '/risk/events', label: t('menu.riskEvents', '风控事件') },
        ],
      })
    }

    // Monitoring / 监控告警
    items.push({
      key: '/monitor',
      icon: <AlertOutlined />,
      label: t('menu.monitor', '监控告警'),
      children: [
        { key: '/monitor/dashboard', label: t('menu.monitorDashboard', '监控大屏') },
        { key: '/monitor/alerts', label: t('menu.alerts', '告警管理') },
        { key: '/monitor/performance', label: t('menu.performance', '性能监控') },
      ],
    })

    // Research / 研究工作台
    if (hasPermission(PERMISSIONS.DATA_VIEW)) {
      items.push({
        key: '/research',
        icon: <SearchOutlined />,
        label: t('menu.research', '研究工作台'),
        children: [
          { key: '/research/explorer', label: t('menu.dataExplorer', '数据探索') },
          { key: '/research/sql', label: t('menu.sqlQuery', 'SQL查询') },
        ],
      })
    }

    // Audit / 审计日志
    if (hasPermission(PERMISSIONS.AUDIT_VIEW)) {
      items.push({
        key: '/audit',
        icon: <AuditOutlined />,
        label: t('menu.audit', '审计日志'),
      })
    }

    // System / 系统管理
    if (hasPermission(PERMISSIONS.SYSTEM_ADMIN)) {
      items.push({
        key: '/system',
        icon: <SettingOutlined />,
        label: t('menu.system', '系统管理'),
        children: [
          { key: '/system/users', label: t('menu.users', '用户管理') },
          { key: '/system/roles', label: t('menu.roles', '角色权限') },
          { key: '/system/settings', label: t('menu.settings', '系统配置') },
        ],
      })
    }

    return items
  }, [hasPermission, t])

  // Handle menu click / 处理菜单点击
  const handleMenuClick: MenuProps['onClick'] = ({ key }) => {
    navigate(key)
  }

  // Get selected keys / 获取选中的菜单项
  const selectedKeys = useMemo(() => {
    return [location.pathname]
  }, [location.pathname])

  // Get open keys / 获取展开的菜单项
  const openKeys = useMemo(() => {
    const path = location.pathname
    const parts = path.split('/').filter(Boolean)
    if (parts.length > 1) {
      return [`/${parts[0]}`]
    }
    return []
  }, [location.pathname])

  return (
    <Sider
      trigger={null}
      collapsible
      collapsed={collapsed}
      width={220}
      style={{
        background: '#1f1f1f',
        borderRight: '1px solid #303030',
      }}
    >
      <div
        style={{
          height: 64,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          borderBottom: '1px solid #303030',
        }}
      >
        {collapsed ? (
          <Title level={4} style={{ margin: 0, color: '#1890ff' }}>
            AI
          </Title>
        ) : (
          <Title level={5} style={{ margin: 0, color: '#1890ff' }}>
            AI量化平台
          </Title>
        )}
      </div>
      <Menu
        theme="dark"
        mode="inline"
        selectedKeys={selectedKeys}
        defaultOpenKeys={openKeys}
        items={menuItems}
        onClick={handleMenuClick}
        style={{ background: 'transparent', borderRight: 0 }}
      />
    </Sider>
  )
}
