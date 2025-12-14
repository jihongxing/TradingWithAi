/**
 * Confirm Modal Component / 确认弹窗组件
 * For dangerous operation confirmation / 用于危险操作的二次确认
 */
import { Modal, Typography } from 'antd'
import { ExclamationCircleOutlined } from '@ant-design/icons'
import { useTranslation } from 'react-i18next'

const { Text } = Typography

interface ConfirmModalProps {
  title?: string
  content: string
  onConfirm: () => void | Promise<void>
  danger?: boolean
}

/**
 * Show confirm modal / 显示确认弹窗
 */
export function showConfirm({
  title,
  content,
  onConfirm,
  danger = false,
}: ConfirmModalProps) {
  Modal.confirm({
    title: title || '确认操作',
    icon: <ExclamationCircleOutlined />,
    content: <Text>{content}</Text>,
    okText: '确认',
    cancelText: '取消',
    okButtonProps: { danger },
    onOk: onConfirm,
  })
}

/**
 * Show delete confirm / 显示删除确认
 */
export function showDeleteConfirm(name: string, onConfirm: () => void | Promise<void>) {
  showConfirm({
    title: '确认删除',
    content: `确定要删除 "${name}" 吗？此操作不可撤销。`,
    onConfirm,
    danger: true,
  })
}

export default { showConfirm, showDeleteConfirm }
