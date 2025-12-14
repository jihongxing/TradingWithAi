/**
 * Roles Page / 角色权限页面
 */
import { Card, Table, Tag, Tree, Row, Col } from 'antd'
import { useTranslation } from 'react-i18next'
import { UserRole } from '@/types/enums'
import { PERMISSIONS } from '@/stores/authStore'

export default function Roles() {
  const { t } = useTranslation()

  const roles = [
    { role: UserRole.ADMIN, description: '系统管理员，拥有所有权限', user_count: 2 },
    { role: UserRole.TRADER, description: '交易员，可执行交易操作', user_count: 5 },
    { role: UserRole.ANALYST, description: '分析师，可进行数据分析和模型训练', user_count: 3 },
    { role: UserRole.VIEWER, description: '观察者，只读权限', user_count: 10 },
  ]

  const permissionTree = [
    {
      title: '数据管理',
      key: 'data',
      children: [
        { title: '查看数据', key: PERMISSIONS.DATA_VIEW },
        { title: '管理数据', key: PERMISSIONS.DATA_MANAGE },
      ],
    },
    {
      title: '模型管理',
      key: 'model',
      children: [
        { title: '查看模型', key: PERMISSIONS.MODEL_VIEW },
        { title: '训练模型', key: PERMISSIONS.MODEL_TRAIN },
        { title: '部署模型', key: PERMISSIONS.MODEL_DEPLOY },
      ],
    },
    {
      title: '策略管理',
      key: 'strategy',
      children: [
        { title: '查看策略', key: PERMISSIONS.STRATEGY_VIEW },
        { title: '创建策略', key: PERMISSIONS.STRATEGY_CREATE },
        { title: '编辑策略', key: PERMISSIONS.STRATEGY_EDIT },
        { title: '删除策略', key: PERMISSIONS.STRATEGY_DELETE },
      ],
    },
    {
      title: '交易执行',
      key: 'trading',
      children: [
        { title: '查看交易', key: PERMISSIONS.TRADING_VIEW },
        { title: '执行交易', key: PERMISSIONS.TRADING_EXECUTE },
        { title: '手动下单', key: PERMISSIONS.TRADING_MANUAL },
      ],
    },
  ]

  const columns = [
    { title: '角色', dataIndex: 'role', key: 'role', render: (v: string) => <Tag>{v}</Tag> },
    { title: '描述', dataIndex: 'description', key: 'description' },
    { title: '用户数', dataIndex: 'user_count', key: 'user_count' },
  ]

  return (
    <Row gutter={16}>
      <Col span={12}>
        <Card title={t('menu.roles', '角色列表')}>
          <Table columns={columns} dataSource={roles} rowKey="role" pagination={false} />
        </Card>
      </Col>
      <Col span={12}>
        <Card title="权限配置">
          <Tree checkable defaultExpandAll treeData={permissionTree} />
        </Card>
      </Col>
    </Row>
  )
}
