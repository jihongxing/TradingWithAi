/**
 * 移动端底部导航组件 / Mobile Bottom Navigation Component
 * 提供移动端的底部导航栏
 */
import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  HomeOutlined,
  LineChartOutlined,
  SwapOutlined,
  BellOutlined,
  UserOutlined,
} from '@ant-design/icons';
import { Badge } from 'antd';
import { useTranslation } from 'react-i18next';

// 导航项接口 / Navigation item interface
interface NavItem {
  key: string;
  path: string;
  icon: React.ReactNode;
  label: string;
  badge?: number;
}

const MobileNav: React.FC = () => {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const location = useLocation();

  // 导航项配置 / Navigation items config
  const navItems: NavItem[] = [
    { key: 'home', path: '/', icon: <HomeOutlined />, label: t('nav.home', '首页') },
    { key: 'market', path: '/trading/overview', icon: <LineChartOutlined />, label: t('nav.market', '行情') },
    { key: 'trade', path: '/trading/orders', icon: <SwapOutlined />, label: t('nav.trade', '交易') },
    { key: 'alerts', path: '/monitor/alerts', icon: <BellOutlined />, label: t('nav.alerts', '消息'), badge: 3 },
    { key: 'profile', path: '/system/settings', icon: <UserOutlined />, label: t('nav.profile', '我的') },
  ];

  const isActive = (path: string) => {
    if (path === '/') return location.pathname === '/';
    return location.pathname.startsWith(path);
  };

  return (
    <div className="mobile-bottom-nav">
      {navItems.map(item => (
        <div
          key={item.key}
          className={`mobile-bottom-nav-item ${isActive(item.path) ? 'active' : ''}`}
          onClick={() => navigate(item.path)}
        >
          {item.badge ? (
            <Badge count={item.badge} size="small" offset={[5, 0]}>
              {item.icon}
            </Badge>
          ) : (
            item.icon
          )}
          <span>{item.label}</span>
        </div>
      ))}
    </div>
  );
};

export default MobileNav;
