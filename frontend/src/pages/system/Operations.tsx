/**
 * 运维工具页面 / Operations Tools Page
 * 系统运维管理工具
 */
import React, { useState } from 'react';
import {
  Card,
  Row,
  Col,
  Button,
  Space,
  Modal,
  Form,
  Input,
  Select,
  message,
  Alert,
  Descriptions,
  Progress,
  Timeline,
  Tag,
  Divider,
} from 'antd';
import {
  ToolOutlined,
  ClearOutlined,
  DatabaseOutlined,
  SyncOutlined,
  CloudDownloadOutlined,
  CloudUploadOutlined,
  WarningOutlined,
  CheckCircleOutlined,
} from '@ant-design/icons';
import { useTranslation } from 'react-i18next';

// 任务状态接口 / Task status interface
interface TaskStatus {
  id: string;
  name: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  progress: number;
  startTime: string;
  message: string;
}

const Operations: React.FC = () => {
  const { t } = useTranslation();
  const [tasks, setTasks] = useState<TaskStatus[]>([]);
  const [confirmVisible, setConfirmVisible] = useState(false);
  const [currentAction, setCurrentAction] = useState<string>('');

  const executeTask = async (taskName: string, taskId: string) => {
    const newTask: TaskStatus = {
      id: taskId,
      name: taskName,
      status: 'running',
      progress: 0,
      startTime: new Date().toLocaleTimeString(),
      message: '任务启动中...',
    };
    setTasks(prev => [...prev, newTask]);

    // 模拟任务进度 / Simulate task progress
    for (let i = 0; i <= 100; i += 10) {
      await new Promise(resolve => setTimeout(resolve, 500));
      setTasks(prev => prev.map(t => t.id === taskId ? { ...t, progress: i, message: `处理中 ${i}%` } : t));
    }

    setTasks(prev => prev.map(t => t.id === taskId ? { ...t, status: 'completed', progress: 100, message: '任务完成' } : t));
    message.success(`${taskName} 完成`);
  };

  const handleAction = (action: string) => {
    setCurrentAction(action);
    setConfirmVisible(true);
  };

  const confirmAction = () => {
    setConfirmVisible(false);
    const taskId = `task-${Date.now()}`;
    executeTask(currentAction, taskId);
  };

  const tools = [
    { key: 'cache', icon: <ClearOutlined />, title: '清理缓存', desc: '清理Redis缓存和临时文件', danger: false },
    { key: 'db-vacuum', icon: <DatabaseOutlined />, title: '数据库优化', desc: '执行VACUUM和ANALYZE', danger: false },
    { key: 'sync-data', icon: <SyncOutlined />, title: '同步数据', desc: '同步外部数据源', danger: false },
    { key: 'backup', icon: <CloudDownloadOutlined />, title: '备份数据', desc: '创建数据库备份', danger: false },
    { key: 'restore', icon: <CloudUploadOutlined />, title: '恢复数据', desc: '从备份恢复数据', danger: true },
    { key: 'reset', icon: <WarningOutlined />, title: '重置系统', desc: '重置系统到初始状态', danger: true },
  ];

  return (
    <div style={{ padding: 24 }}>
      <Alert message="操作提示" description="运维操作可能影响系统运行，请谨慎执行。危险操作需要二次确认。" type="warning" showIcon style={{ marginBottom: 16 }} />

      <Row gutter={[16, 16]}>
        {tools.map(tool => (
          <Col span={8} key={tool.key}>
            <Card hoverable>
              <Space direction="vertical" style={{ width: '100%' }}>
                <Space>
                  {tool.icon}
                  <span style={{ fontWeight: 'bold' }}>{tool.title}</span>
                </Space>
                <span style={{ color: '#999' }}>{tool.desc}</span>
                <Button type={tool.danger ? 'default' : 'primary'} danger={tool.danger} block onClick={() => handleAction(tool.title)}>
                  执行
                </Button>
              </Space>
            </Card>
          </Col>
        ))}
      </Row>

      {tasks.length > 0 && (
        <Card title={<Space><ToolOutlined /><span>任务进度</span></Space>} style={{ marginTop: 16 }}>
          <Timeline
            items={tasks.map(task => ({
              color: task.status === 'completed' ? 'green' : task.status === 'failed' ? 'red' : 'blue',
              dot: task.status === 'running' ? <SyncOutlined spin /> : task.status === 'completed' ? <CheckCircleOutlined /> : undefined,
              children: (
                <div>
                  <Space>
                    <Tag>{task.startTime}</Tag>
                    <span style={{ fontWeight: 'bold' }}>{task.name}</span>
                  </Space>
                  <Progress percent={task.progress} size="small" status={task.status === 'failed' ? 'exception' : task.status === 'completed' ? 'success' : 'active'} />
                  <span style={{ color: '#999' }}>{task.message}</span>
                </div>
              ),
            }))}
          />
        </Card>
      )}

      <Modal title="确认操作" open={confirmVisible} onCancel={() => setConfirmVisible(false)} onOk={confirmAction} okText="确认执行" cancelText="取消" okButtonProps={{ danger: tools.find(t => t.title === currentAction)?.danger }}>
        <Alert message={`确定要执行 "${currentAction}" 吗？`} description="此操作可能需要一些时间，请耐心等待。" type={tools.find(t => t.title === currentAction)?.danger ? 'error' : 'info'} showIcon />
      </Modal>
    </div>
  );
};

export default Operations;
