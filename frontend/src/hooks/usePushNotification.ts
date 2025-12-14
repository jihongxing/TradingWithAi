/**
 * 推送通知Hook / Push Notification Hook
 * 管理浏览器推送通知
 */
import { useState, useEffect, useCallback } from 'react';

// 通知权限状态 / Notification permission state
type PermissionState = 'default' | 'granted' | 'denied';

interface UsePushNotificationReturn {
  permission: PermissionState;
  isSupported: boolean;
  requestPermission: () => Promise<boolean>;
  sendNotification: (title: string, options?: NotificationOptions) => void;
}

/**
 * 推送通知Hook / Push notification hook
 * @returns 推送通知相关方法和状态
 */
export const usePushNotification = (): UsePushNotificationReturn => {
  const [permission, setPermission] = useState<PermissionState>('default');
  const isSupported = 'Notification' in window;

  // 初始化权限状态 / Initialize permission state
  useEffect(() => {
    if (isSupported) {
      setPermission(Notification.permission as PermissionState);
    }
  }, [isSupported]);

  // 请求通知权限 / Request notification permission
  const requestPermission = useCallback(async (): Promise<boolean> => {
    if (!isSupported) {
      console.warn('Notifications not supported');
      return false;
    }

    try {
      const result = await Notification.requestPermission();
      setPermission(result as PermissionState);
      return result === 'granted';
    } catch (error) {
      console.error('Failed to request notification permission:', error);
      return false;
    }
  }, [isSupported]);

  // 发送通知 / Send notification
  const sendNotification = useCallback(
    (title: string, options?: NotificationOptions) => {
      if (!isSupported || permission !== 'granted') {
        console.warn('Cannot send notification: not supported or not permitted');
        return;
      }

      try {
        const notification = new Notification(title, {
          icon: '/pwa-192x192.png',
          badge: '/pwa-192x192.png',
          ...options,
        });

        // 点击通知时聚焦窗口 / Focus window on notification click
        notification.onclick = () => {
          window.focus();
          notification.close();
        };
      } catch (error) {
        console.error('Failed to send notification:', error);
      }
    },
    [isSupported, permission]
  );

  return {
    permission,
    isSupported,
    requestPermission,
    sendNotification,
  };
};

export default usePushNotification;
