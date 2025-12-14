/**
 * Root Application Component / 根应用组件
 */
import { BrowserRouter } from 'react-router-dom'
import { Suspense } from 'react'
import { Spin } from 'antd'
import AppRouter from './router'
import ErrorBoundary from './components/common/ErrorBoundary'

function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <Suspense
          fallback={
            <div
              style={{
                height: '100vh',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <Spin size="large" tip="加载中..." />
            </div>
          }
        >
          <AppRouter />
        </Suspense>
      </BrowserRouter>
    </ErrorBoundary>
  )
}

export default App
