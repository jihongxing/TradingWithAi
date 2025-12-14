/**
 * Router Configuration / 路由配置
 * Defines application routes with authentication guards / 定义带认证守卫的应用路由
 */
import { lazy } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import AppLayout from './components/layout/AppLayout'
import { useAuthStore, PERMISSIONS } from './stores/authStore'

// Lazy load pages / 懒加载页面
const Login = lazy(() => import('./pages/auth/Login'))
const Forbidden = lazy(() => import('./pages/auth/Forbidden'))
const Dashboard = lazy(() => import('./pages/Dashboard'))

// Data pages / 数据页面
const DataSources = lazy(() => import('./pages/data/DataSources'))
const DataTasks = lazy(() => import('./pages/data/DataTasks'))
const DataVersions = lazy(() => import('./pages/data/DataVersions'))
const DataQuality = lazy(() => import('./pages/data/DataQuality'))
const Features = lazy(() => import('./pages/data/Features'))
const DataBrowser = lazy(() => import('./pages/data/DataBrowser'))

// Model pages / 模型页面
const ModelList = lazy(() => import('./pages/models/ModelList'))
const ModelTraining = lazy(() => import('./pages/models/ModelTraining'))
const ModelEvaluation = lazy(() => import('./pages/models/ModelEvaluation'))
const ModelDeployment = lazy(() => import('./pages/models/ModelDeployment'))

// Strategy pages / 策略页面
const StrategyList = lazy(() => import('./pages/strategies/StrategyList'))
const StrategyCreate = lazy(() => import('./pages/strategies/StrategyCreate'))
const StrategyConfig = lazy(() => import('./pages/strategies/StrategyConfig'))

// Backtest pages / 回测页面
const BacktestCreate = lazy(() => import('./pages/backtest/BacktestCreate'))
const BacktestList = lazy(() => import('./pages/backtest/BacktestList'))
const BacktestResult = lazy(() => import('./pages/backtest/BacktestResult'))
const BacktestProgress = lazy(() => import('./pages/backtest/BacktestProgress'))
const BacktestCompare = lazy(() => import('./pages/backtest/BacktestCompare'))

// Trading pages / 交易页面
const TradingOverview = lazy(() => import('./pages/trading/TradingOverview'))
const Orders = lazy(() => import('./pages/trading/Orders'))
const Positions = lazy(() => import('./pages/trading/Positions'))
const Signals = lazy(() => import('./pages/trading/Signals'))

// Risk pages / 风控页面
const RiskDashboard = lazy(() => import('./pages/risk/RiskDashboard'))
const RiskRules = lazy(() => import('./pages/risk/RiskRules'))
const RiskEvents = lazy(() => import('./pages/risk/RiskEvents'))

// Monitor pages / 监控页面
const MonitorDashboard = lazy(() => import('./pages/monitor/Dashboard'))
const Alerts = lazy(() => import('./pages/monitor/Alerts'))
const Performance = lazy(() => import('./pages/monitor/Performance'))

// Research pages / 研究页面
const DataExplorer = lazy(() => import('./pages/research/DataExplorer'))
const SqlQuery = lazy(() => import('./pages/research/SqlQuery'))

// Audit pages / 审计页面
const AuditLogs = lazy(() => import('./pages/audit/AuditLogs'))

// System pages / 系统页面
const Users = lazy(() => import('./pages/system/Users'))
const Roles = lazy(() => import('./pages/system/Roles'))
const Settings = lazy(() => import('./pages/system/Settings'))

/**
 * Protected Route Component / 受保护路由组件
 */
interface ProtectedRouteProps {
  children: React.ReactNode
  permission?: string
}

function ProtectedRoute({ children, permission }: ProtectedRouteProps) {
  const { isAuthenticated, hasPermission } = useAuthStore()

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  if (permission && !hasPermission(permission)) {
    return <Navigate to="/403" replace />
  }

  return <>{children}</>
}

/**
 * Auth Guard Component / 认证守卫组件
 * Redirects to login if not authenticated / 未认证时重定向到登录页
 */
function AuthGuard({ children }: { children: React.ReactNode }) {
  const { isAuthenticated } = useAuthStore()
  
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }
  
  return <>{children}</>
}

/**
 * App Router / 应用路由
 */
export default function AppRouter() {
  const { isAuthenticated } = useAuthStore()
  
  return (
    <Routes>
      {/* Public routes / 公开路由 */}
      <Route path="/login" element={
        isAuthenticated ? <Navigate to="/dashboard" replace /> : <Login />
      } />
      <Route path="/403" element={<Forbidden />} />

      {/* Protected routes / 受保护路由 */}
      <Route path="/" element={
        <AuthGuard>
          <AppLayout />
        </AuthGuard>
      }>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />

        {/* Data routes / 数据路由 */}
        <Route
          path="data/sources"
          element={
            <ProtectedRoute permission={PERMISSIONS.DATA_VIEW}>
              <DataSources />
            </ProtectedRoute>
          }
        />
        <Route
          path="data/tasks"
          element={
            <ProtectedRoute permission={PERMISSIONS.DATA_VIEW}>
              <DataTasks />
            </ProtectedRoute>
          }
        />
        <Route
          path="data/versions"
          element={
            <ProtectedRoute permission={PERMISSIONS.DATA_VIEW}>
              <DataVersions />
            </ProtectedRoute>
          }
        />
        <Route
          path="data/quality"
          element={
            <ProtectedRoute permission={PERMISSIONS.DATA_VIEW}>
              <DataQuality />
            </ProtectedRoute>
          }
        />
        <Route
          path="data/features"
          element={
            <ProtectedRoute permission={PERMISSIONS.DATA_VIEW}>
              <Features />
            </ProtectedRoute>
          }
        />
        <Route
          path="data/browser"
          element={
            <ProtectedRoute permission={PERMISSIONS.DATA_VIEW}>
              <DataBrowser />
            </ProtectedRoute>
          }
        />

        {/* Model routes / 模型路由 */}
        <Route
          path="models/list"
          element={
            <ProtectedRoute permission={PERMISSIONS.MODEL_VIEW}>
              <ModelList />
            </ProtectedRoute>
          }
        />
        <Route
          path="models/training"
          element={
            <ProtectedRoute permission={PERMISSIONS.MODEL_TRAIN}>
              <ModelTraining />
            </ProtectedRoute>
          }
        />
        <Route
          path="models/evaluation"
          element={
            <ProtectedRoute permission={PERMISSIONS.MODEL_VIEW}>
              <ModelEvaluation />
            </ProtectedRoute>
          }
        />
        <Route
          path="models/deployment"
          element={
            <ProtectedRoute permission={PERMISSIONS.MODEL_DEPLOY}>
              <ModelDeployment />
            </ProtectedRoute>
          }
        />

        {/* Strategy routes / 策略路由 */}
        <Route
          path="strategies/list"
          element={
            <ProtectedRoute permission={PERMISSIONS.STRATEGY_VIEW}>
              <StrategyList />
            </ProtectedRoute>
          }
        />
        <Route
          path="strategies/create"
          element={
            <ProtectedRoute permission={PERMISSIONS.STRATEGY_CREATE}>
              <StrategyCreate />
            </ProtectedRoute>
          }
        />
        <Route
          path="strategies/:id/config"
          element={
            <ProtectedRoute permission={PERMISSIONS.STRATEGY_EDIT}>
              <StrategyConfig />
            </ProtectedRoute>
          }
        />

        {/* Backtest routes / 回测路由 */}
        <Route
          path="backtest/create"
          element={
            <ProtectedRoute permission={PERMISSIONS.STRATEGY_VIEW}>
              <BacktestCreate />
            </ProtectedRoute>
          }
        />
        <Route
          path="backtest/results"
          element={
            <ProtectedRoute permission={PERMISSIONS.STRATEGY_VIEW}>
              <BacktestList />
            </ProtectedRoute>
          }
        />
        <Route
          path="backtest/result/:id"
          element={
            <ProtectedRoute permission={PERMISSIONS.STRATEGY_VIEW}>
              <BacktestResult />
            </ProtectedRoute>
          }
        />
        <Route
          path="backtest/progress/:id"
          element={
            <ProtectedRoute permission={PERMISSIONS.STRATEGY_VIEW}>
              <BacktestProgress />
            </ProtectedRoute>
          }
        />
        <Route
          path="backtest/compare"
          element={
            <ProtectedRoute permission={PERMISSIONS.STRATEGY_VIEW}>
              <BacktestCompare />
            </ProtectedRoute>
          }
        />

        {/* Trading routes / 交易路由 */}
        <Route
          path="trading/overview"
          element={
            <ProtectedRoute permission={PERMISSIONS.TRADING_VIEW}>
              <TradingOverview />
            </ProtectedRoute>
          }
        />
        <Route
          path="trading/orders"
          element={
            <ProtectedRoute permission={PERMISSIONS.TRADING_VIEW}>
              <Orders />
            </ProtectedRoute>
          }
        />
        <Route
          path="trading/positions"
          element={
            <ProtectedRoute permission={PERMISSIONS.TRADING_VIEW}>
              <Positions />
            </ProtectedRoute>
          }
        />
        <Route
          path="trading/signals"
          element={
            <ProtectedRoute permission={PERMISSIONS.TRADING_VIEW}>
              <Signals />
            </ProtectedRoute>
          }
        />

        {/* Risk routes / 风控路由 */}
        <Route
          path="risk/dashboard"
          element={
            <ProtectedRoute permission={PERMISSIONS.RISK_VIEW}>
              <RiskDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="risk/rules"
          element={
            <ProtectedRoute permission={PERMISSIONS.RISK_MANAGE}>
              <RiskRules />
            </ProtectedRoute>
          }
        />
        <Route
          path="risk/events"
          element={
            <ProtectedRoute permission={PERMISSIONS.RISK_VIEW}>
              <RiskEvents />
            </ProtectedRoute>
          }
        />

        {/* Monitor routes / 监控路由 */}
        <Route path="monitor/dashboard" element={<MonitorDashboard />} />
        <Route path="monitor/alerts" element={<Alerts />} />
        <Route path="monitor/performance" element={<Performance />} />

        {/* Research routes / 研究路由 */}
        <Route
          path="research/explorer"
          element={
            <ProtectedRoute permission={PERMISSIONS.DATA_VIEW}>
              <DataExplorer />
            </ProtectedRoute>
          }
        />
        <Route
          path="research/sql"
          element={
            <ProtectedRoute permission={PERMISSIONS.DATA_VIEW}>
              <SqlQuery />
            </ProtectedRoute>
          }
        />

        {/* Audit routes / 审计路由 */}
        <Route
          path="audit"
          element={
            <ProtectedRoute permission={PERMISSIONS.AUDIT_VIEW}>
              <AuditLogs />
            </ProtectedRoute>
          }
        />

        {/* System routes / 系统路由 */}
        <Route
          path="system/users"
          element={
            <ProtectedRoute permission={PERMISSIONS.USER_MANAGE}>
              <Users />
            </ProtectedRoute>
          }
        />
        <Route
          path="system/roles"
          element={
            <ProtectedRoute permission={PERMISSIONS.SYSTEM_ADMIN}>
              <Roles />
            </ProtectedRoute>
          }
        />
        <Route
          path="system/settings"
          element={
            <ProtectedRoute permission={PERMISSIONS.SYSTEM_ADMIN}>
              <Settings />
            </ProtectedRoute>
          }
        />
      </Route>

      {/* Catch all - redirect to login if not authenticated, otherwise to dashboard */}
      {/* 捕获所有 - 未认证时重定向到登录页，否则重定向到仪表盘 */}
      <Route path="*" element={
        isAuthenticated ? <Navigate to="/dashboard" replace /> : <Navigate to="/login" replace />
      } />
    </Routes>
  )
}
