/**
 * Users Page / 用户管理页面
 * Provides user CRUD operations with real backend API
 * 提供用户增删改查操作，对接真实后端API
 */
import { useState, useEffect } from 'react'
import {
  Card,
  Table,
  Tag,
  Button,
  Space,
  Modal,
  Form,
  Input,
  Select,
  message,
  Popconfirm,
  Tooltip,
} from 'antd'
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  StopOutlined,
  CheckCircleOutlined,
  ReloadOutlined,
} from '@ant-design/icons'
import { useTranslation } from 'react-i18next'
import { useSystemStore } from '@/stores/systemStore'
import type { SystemUser, CreateUserRequest, UpdateUserRequest } from '@/api/system'

// Role options / 角色选项
const ROLE_OPTIONS = [
  { value: 'admin', label: '管理员' },
  { value: 'trader', label: '交易员' },
  { value: 'researcher', label: '研究员' },
  { value: 'analyst', label: '分析师' },
  { value: 'viewer', label: '观察者' },
]

// Role colors / 角色颜色
const ROLE_COLORS: Record<string, string> = {
  admin: 'red',
  trader: 'blue',
  researcher: 'purple',
  analyst: 'green',
  viewer: 'default',
}

// Status colors / 状态颜色
const STATUS_COLORS: Record<string, string> = {
  active: 'success',
  disabled: 'default',
  locked: 'warning',
}

export default function Users() {
  const { t } = useTranslation()
  const [createModalOpen, setCreateModalOpen] = useState(false)
  const [editModalOpen, setEditModalOpen] = useState(false)
  const [roleModalOpen, setRoleModalOpen] = useState(false)
  const [selectedUser, setSelectedUser] = useState<SystemUser | null>(null)
  const [createForm] = Form.useForm()
  const [editForm] = Form.useForm()
  const [roleForm] = Form.useForm()

  // Store state and actions / 状态和操作
  const {
    userState,
    fetchUsers,
    createUser,
    updateUser,
    deleteUser,
    disableUser,
    enableUser,
    assignRole,
  } = useSystemStore()

  // Load users on mount / 组件挂载时加载用户
  useEffect(() => {
    fetchUsers().catch((err) => {
      message.error(`加载用户失败: ${err.message}`)
    })
  }, [fetchUsers])

  /**
   * Handle create user / 处理创建用户
   */
  const handleCreate = async (values: CreateUserRequest) => {
    try {
      await createUser(values)
      message.success('用户创建成功')
      setCreateModalOpen(false)
      createForm.resetFields()
    } catch (err) {
      message.error(`创建失败: ${err instanceof Error ? err.message : '未知错误'}`)
    }
  }

  /**
   * Handle update user / 处理更新用户
   */
  const handleUpdate = async (values: UpdateUserRequest) => {
    if (!selectedUser) return
    try {
      await updateUser(selectedUser.id, values)
      message.success('用户更新成功')
      setEditModalOpen(false)
      setSelectedUser(null)
      editForm.resetFields()
    } catch (err) {
      message.error(`更新失败: ${err instanceof Error ? err.message : '未知错误'}`)
    }
  }

  /**
   * Handle delete user / 处理删除用户
   */
  const handleDelete = async (userId: string) => {
    try {
      await deleteUser(userId)
      message.success('用户删除成功')
    } catch (err) {
      message.error(`删除失败: ${err instanceof Error ? err.message : '未知错误'}`)
    }
  }

  /**
   * Handle disable/enable user / 处理禁用/启用用户
   */
  const handleToggleStatus = async (user: SystemUser) => {
    try {
      if (user.status === 'active') {
        await disableUser(user.id)
        message.success('用户已禁用')
      } else {
        await enableUser(user.id)
        message.success('用户已启用')
      }
    } catch (err) {
      message.error(`操作失败: ${err instanceof Error ? err.message : '未知错误'}`)
    }
  }

  /**
   * Handle assign role / 处理分配角色
   */
  const handleAssignRole = async (values: { role: string }) => {
    if (!selectedUser) return
    try {
      await assignRole(selectedUser.id, values.role)
      message.success('角色分配成功')
      setRoleModalOpen(false)
      setSelectedUser(null)
      roleForm.resetFields()
    } catch (err) {
      message.error(`分配失败: ${err instanceof Error ? err.message : '未知错误'}`)
    }
  }

  /**
   * Open edit modal / 打开编辑弹窗
   */
  const openEditModal = (user: SystemUser) => {
    setSelectedUser(user)
    editForm.setFieldsValue({ email: user.email })
    setEditModalOpen(true)
  }

  /**
   * Open role modal / 打开角色弹窗
   */
  const openRoleModal = (user: SystemUser) => {
    setSelectedUser(user)
    roleForm.setFieldsValue({ role: user.role })
    setRoleModalOpen(true)
  }

  /**
   * Handle table pagination / 处理表格分页
   */
  const handleTableChange = (pagination: { current?: number; pageSize?: number }) => {
    fetchUsers({
      page: pagination.current,
      pageSize: pagination.pageSize,
    })
  }

  // Table columns / 表格列定义
  const columns = [
    {
      title: '用户名',
      dataIndex: 'username',
      key: 'username',
      width: 120,
    },
    {
      title: '邮箱',
      dataIndex: 'email',
      key: 'email',
      width: 200,
    },
    {
      title: '角色',
      dataIndex: 'role',
      key: 'role',
      width: 100,
      render: (role: string) => (
        <Tag color={ROLE_COLORS[role] || 'default'}>
          {ROLE_OPTIONS.find((r) => r.value === role)?.label || role}
        </Tag>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 80,
      render: (status: string) => (
        <Tag color={STATUS_COLORS[status] || 'default'}>
          {status === 'active' ? '启用' : status === 'disabled' ? '禁用' : '锁定'}
        </Tag>
      ),
    },
    {
      title: '最后登录',
      dataIndex: 'last_login',
      key: 'last_login',
      width: 180,
      render: (v: string | null) => v || '-',
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
    },
    {
      title: '操作',
      key: 'actions',
      width: 280,
      render: (_: unknown, record: SystemUser) => (
        <Space size="small">
          <Tooltip title="编辑">
            <Button
              size="small"
              icon={<EditOutlined />}
              onClick={() => openEditModal(record)}
            />
          </Tooltip>
          <Tooltip title="分配角色">
            <Button
              size="small"
              onClick={() => openRoleModal(record)}
            >
              角色
            </Button>
          </Tooltip>
          <Tooltip title={record.status === 'active' ? '禁用' : '启用'}>
            <Button
              size="small"
              icon={record.status === 'active' ? <StopOutlined /> : <CheckCircleOutlined />}
              onClick={() => handleToggleStatus(record)}
            />
          </Tooltip>
          <Popconfirm
            title="确认删除"
            description={`确定要删除用户 ${record.username} 吗？`}
            onConfirm={() => handleDelete(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Tooltip title="删除">
              <Button size="small" danger icon={<DeleteOutlined />} />
            </Tooltip>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <Card
      title={t('menu.users', '用户管理')}
      extra={
        <Space>
          <Button
            icon={<ReloadOutlined />}
            onClick={() => fetchUsers()}
            loading={userState.loading}
          >
            刷新
          </Button>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => setCreateModalOpen(true)}
          >
            新增用户
          </Button>
        </Space>
      }
    >
      <Table
        columns={columns}
        dataSource={userState.users}
        rowKey="id"
        loading={userState.loading}
        pagination={{
          current: userState.page,
          pageSize: userState.pageSize,
          total: userState.total,
          showSizeChanger: true,
          showQuickJumper: true,
          showTotal: (total) => `共 ${total} 条`,
        }}
        onChange={handleTableChange}
        scroll={{ x: 1200 }}
      />

      {/* Create User Modal / 创建用户弹窗 */}
      <Modal
        title="新增用户"
        open={createModalOpen}
        onCancel={() => {
          setCreateModalOpen(false)
          createForm.resetFields()
        }}
        onOk={() => createForm.submit()}
        okText="创建"
        cancelText="取消"
      >
        <Form form={createForm} layout="vertical" onFinish={handleCreate}>
          <Form.Item
            name="username"
            label="用户名"
            rules={[
              { required: true, message: '请输入用户名' },
              { min: 3, message: '用户名至少3个字符' },
            ]}
          >
            <Input placeholder="请输入用户名" />
          </Form.Item>
          <Form.Item
            name="email"
            label="邮箱"
            rules={[
              { required: true, message: '请输入邮箱' },
              { type: 'email', message: '请输入有效的邮箱地址' },
            ]}
          >
            <Input placeholder="请输入邮箱" />
          </Form.Item>
          <Form.Item
            name="password"
            label="密码"
            rules={[
              { required: true, message: '请输入密码' },
              { min: 6, message: '密码至少6个字符' },
            ]}
          >
            <Input.Password placeholder="请输入密码" />
          </Form.Item>
          <Form.Item
            name="role"
            label="角色"
            rules={[{ required: true, message: '请选择角色' }]}
            initialValue="viewer"
          >
            <Select options={ROLE_OPTIONS} placeholder="请选择角色" />
          </Form.Item>
        </Form>
      </Modal>

      {/* Edit User Modal / 编辑用户弹窗 */}
      <Modal
        title="编辑用户"
        open={editModalOpen}
        onCancel={() => {
          setEditModalOpen(false)
          setSelectedUser(null)
          editForm.resetFields()
        }}
        onOk={() => editForm.submit()}
        okText="保存"
        cancelText="取消"
      >
        <Form form={editForm} layout="vertical" onFinish={handleUpdate}>
          <Form.Item
            name="email"
            label="邮箱"
            rules={[{ type: 'email', message: '请输入有效的邮箱地址' }]}
          >
            <Input placeholder="请输入新邮箱" />
          </Form.Item>
          <Form.Item
            name="password"
            label="新密码"
            rules={[{ min: 6, message: '密码至少6个字符' }]}
          >
            <Input.Password placeholder="留空则不修改密码" />
          </Form.Item>
        </Form>
      </Modal>

      {/* Assign Role Modal / 分配角色弹窗 */}
      <Modal
        title="分配角色"
        open={roleModalOpen}
        onCancel={() => {
          setRoleModalOpen(false)
          setSelectedUser(null)
          roleForm.resetFields()
        }}
        onOk={() => roleForm.submit()}
        okText="确定"
        cancelText="取消"
      >
        <Form form={roleForm} layout="vertical" onFinish={handleAssignRole}>
          <Form.Item
            name="role"
            label="角色"
            rules={[{ required: true, message: '请选择角色' }]}
          >
            <Select options={ROLE_OPTIONS} placeholder="请选择角色" />
          </Form.Item>
        </Form>
      </Modal>
    </Card>
  )
}
