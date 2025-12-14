/**
 * Forbidden Page / 禁止访问页面
 */
import { useNavigate } from 'react-router-dom'
import { Result, Button } from 'antd'
import { useTranslation } from 'react-i18next'

/**
 * Forbidden Page Component / 禁止访问页面组件
 */
export default function Forbidden() {
  const navigate = useNavigate()
  const { t } = useTranslation()

  return (
    <div
      style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        background: '#141414',
      }}
    >
      <Result
        status="403"
        title="403"
        subTitle={t('forbidden.message', '抱歉，您没有权限访问此页面')}
        extra={
          <Button type="primary" onClick={() => navigate('/dashboard')}>
            {t('forbidden.backHome', '返回首页')}
          </Button>
        }
      />
    </div>
  )
}
