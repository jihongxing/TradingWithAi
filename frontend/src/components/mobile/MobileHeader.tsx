/**
 * 移动端头部组件 / Mobile Header Component
 * 提供移动端的顶部导航栏
 */
import React from 'react';
import { Button, Space, Badge, Drawer } from 'antd';
import {
  MenuOutlined,
  BellOutlined,
  SearchOutlined,
} from '@ant-design/icons';
import { useTranslation } from 'react-i18next';

interface MobileHeaderProps {
  title: string;
  onMenuClick: () => void;
  notificationCount?: number;
}

const MobileHeader: React.FC<MobileHeaderProps> = ({
  title,
  onMenuClick,
  notificationCount = 0,
}) => {
  const { t } = useTranslation();

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '12px 16px',
        background: '#141414',
        borderBottom: '1px solid #303030',
        position: 'sticky',
        top: 0,
        zIndex: 100,
      }}
    >
      <Button
        type="text"
        icon={<MenuOutlined />}
        onClick={onMenuClick}
        style={{ color: '#fff' }}
      />
      
      <span style={{ fontSize: 16, fontWeight: 'bold', color: '#fff' }}>
        {title}
      </span>
      
      <Space>
        <Button type="text" icon={<SearchOutlined />} style={{ color: '#fff' }} />
        <Badge count={notificationCount} size="small">
          <Button type="text" icon={<BellOutlined />} style={{ color: '#fff' }} />
        </Badge>
      </Space>
    </div>
  );
};

export default MobileHeader;
