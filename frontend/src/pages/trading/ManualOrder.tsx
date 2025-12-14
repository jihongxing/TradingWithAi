/**
 * 手动下单页面 / Manual Order Page
 * 手动创建和提交订单
 */
import React, { useState } from 'react';
import {
  Card,
  Form,
  Input,
  Select,
  InputNumber,
  Button,
  Space,
  Row,
  Col,
  Statistic,
  Alert,
  Divider,
  Tag,
  message,
  Modal,
  Descriptions,
} from 'antd';
import {
  ShoppingCartOutlined,
  DollarOutlined,
  WarningOutlined,
  CheckCircleOutlined,
} from '@ant-design/icons';
import { useTranslation } from 'react-i18next';

// 订单表单接口 / Order form interface
interface OrderForm {
  symbol: string;
  side: 'buy' | 'sell';
  type: 'market' | 'limit' | 'stop' | 'stop_limit';
  quantity: number;
  price?: number;
  stopPrice?: number;
  timeInForce: 'day' | 'gtc' | 'ioc' | 'fok';
  accountId: string;
}

// 模拟账户数据 / Mock account data
const mockAccounts = [
  { id: 'acc-001', name: '主交易账户', balance: 100000, available: 85000 },
  { id: 'acc-002', name: '测试账户', balance: 50000, available: 50000 },
];

// 模拟行情数据 / Mock quote data
const mockQuotes: Record<string, { last: number; bid: number; ask: number; change: number }> = {
  'AAPL': { last: 185.50, bid: 185.48, ask: 185.52, change: 2.35 },
  'GOOGL': { last: 141.20, bid: 141.18, ask: 141.22, change: -0.85 },
  'MSFT': { last: 402.50, bid: 402.45, ask: 402.55, change: 5.20 },
};

const ManualOrder: React.FC = () => {
  const { t } = useTranslation();
  const [form] = Form.useForm();
  const [selectedSymbol, setSelectedSymbol] = useState<string>('');
  const [confirmVisible, setConfirmVisible] = useState(false);
  const [orderData, setOrderData] = useState<OrderForm | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const quote = selectedSymbol ? mockQuotes[selectedSymbol] : null;
  const selectedAccount = mockAccounts.find(a => a.id === form.getFieldValue('accountId'));

  const handleSymbolChange = (symbol: string) => {
    setSelectedSymbol(symbol);
    // 自动填充市价
    if (mockQuotes[symbol]) {
      const side = form.getFieldValue('side');
      form.setFieldValue('price', side === 'buy' ? mockQuotes[symbol].ask : mockQuotes[symbol].bid);
    }
  };

  const handleSubmit = (values: OrderForm) => {
    setOrderData(values);
    setConfirmVisible(true);
  };

  const handleConfirm = async () => {
    if (!orderData) return;
    setSubmitting(true);
    await new Promise(resolve => setTimeout(resolve, 1000));
    setSubmitting(false);
    setConfirmVisible(false);
    message.success('订单提交成功');
    form.resetFields();
    setSelectedSymbol('');
  };

  const estimateValue = () => {
    const quantity = form.getFieldValue('quantity') || 0;
    const price = form.getFieldValue('price') || (quote?.last || 0);
    return quantity * price;
  };

  return (
    <div style={{ padding: 24 }}>
      <Row gutter={24}>
        <Col span={16}>
          <Card title={<Space><ShoppingCartOutlined /><span>{t('trading.manualOrder', '手动下单')}</span></Space>}>
            <Alert message="风险提示" description="手动下单将绕过策略系统，请确认订单信息无误后再提交。" type="warning" showIcon style={{ marginBottom: 24 }} />

            <Form form={form} layout="vertical" onFinish={handleSubmit} initialValues={{ side: 'buy', type: 'limit', timeInForce: 'day' }}>
              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item name="accountId" label="交易账户" rules={[{ required: true, message: '请选择账户' }]}>
                    <Select placeholder="选择账户">
                      {mockAccounts.map(acc => (
                        <Select.Option key={acc.id} value={acc.id}>
                          {acc.name} (可用: ${acc.available.toLocaleString()})
                        </Select.Option>
                      ))}
                    </Select>
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item name="symbol" label="标的代码" rules={[{ required: true, message: '请选择标的' }]}>
                    <Select placeholder="选择标的" onChange={handleSymbolChange} showSearch>
                      {Object.keys(mockQuotes).map(s => <Select.Option key={s} value={s}>{s}</Select.Option>)}
                    </Select>
                  </Form.Item>
                </Col>
              </Row>

              <Row gutter={16}>
                <Col span={12}>
                  <Form.Item name="side" label="交易方向" rules={[{ required: true }]}>
                    <Select>
                      <Select.Option value="buy"><Tag color="green">买入</Tag></Select.Option>
                      <Select.Option value="sell"><Tag color="red">卖出</Tag></Select.Option>
                    </Select>
                  </Form.Item>
                </Col>
                <Col span={12}>
                  <Form.Item name="type" label="订单类型" rules={[{ required: true }]}>
                    <Select>
                      <Select.Option value="market">市价单</Select.Option>
                      <Select.Option value="limit">限价单</Select.Option>
                      <Select.Option value="stop">止损单</Select.Option>
                      <Select.Option value="stop_limit">止损限价单</Select.Option>
                    </Select>
                  </Form.Item>
                </Col>
              </Row>

              <Row gutter={16}>
                <Col span={8}>
                  <Form.Item name="quantity" label="数量" rules={[{ required: true, message: '请输入数量' }]}>
                    <InputNumber min={1} style={{ width: '100%' }} placeholder="输入数量" />
                  </Form.Item>
                </Col>
                <Col span={8}>
                  <Form.Item name="price" label="价格" rules={[{ required: form.getFieldValue('type') !== 'market' }]}>
                    <InputNumber min={0} step={0.01} style={{ width: '100%' }} placeholder="输入价格" prefix="$" />
                  </Form.Item>
                </Col>
                <Col span={8}>
                  <Form.Item name="timeInForce" label="有效期">
                    <Select>
                      <Select.Option value="day">当日有效</Select.Option>
                      <Select.Option value="gtc">撤销前有效</Select.Option>
                      <Select.Option value="ioc">立即成交或取消</Select.Option>
                      <Select.Option value="fok">全部成交或取消</Select.Option>
                    </Select>
                  </Form.Item>
                </Col>
              </Row>

              <Divider />

              <Row gutter={16}>
                <Col span={8}><Statistic title="预估金额" value={estimateValue()} precision={2} prefix="$" /></Col>
                <Col span={8}><Statistic title="可用资金" value={selectedAccount?.available || 0} precision={2} prefix="$" /></Col>
                <Col span={8}><Statistic title="预估手续费" value={estimateValue() * 0.001} precision={2} prefix="$" /></Col>
              </Row>

              <Divider />

              <Form.Item>
                <Space>
                  <Button type="primary" htmlType="submit" icon={<CheckCircleOutlined />}>提交订单</Button>
                  <Button onClick={() => { form.resetFields(); setSelectedSymbol(''); }}>重置</Button>
                </Space>
              </Form.Item>
            </Form>
          </Card>
        </Col>

        <Col span={8}>
          <Card title={<Space><DollarOutlined /><span>实时行情</span></Space>} size="small">
            {quote ? (
              <Descriptions column={1} size="small">
                <Descriptions.Item label="标的"><Tag>{selectedSymbol}</Tag></Descriptions.Item>
                <Descriptions.Item label="最新价"><span style={{ fontSize: 20, fontWeight: 'bold' }}>${quote.last.toFixed(2)}</span></Descriptions.Item>
                <Descriptions.Item label="涨跌"><span style={{ color: quote.change >= 0 ? '#3f8600' : '#cf1322' }}>{quote.change >= 0 ? '+' : ''}{quote.change.toFixed(2)}</span></Descriptions.Item>
                <Descriptions.Item label="买一价">${quote.bid.toFixed(2)}</Descriptions.Item>
                <Descriptions.Item label="卖一价">${quote.ask.toFixed(2)}</Descriptions.Item>
              </Descriptions>
            ) : (
              <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>请选择标的查看行情</div>
            )}
          </Card>
        </Col>
      </Row>

      <Modal title="确认订单" open={confirmVisible} onCancel={() => setConfirmVisible(false)} onOk={handleConfirm} confirmLoading={submitting} okText="确认提交" cancelText="取消">
        {orderData && (
          <Descriptions column={2} bordered size="small">
            <Descriptions.Item label="标的"><Tag>{orderData.symbol}</Tag></Descriptions.Item>
            <Descriptions.Item label="方向"><Tag color={orderData.side === 'buy' ? 'green' : 'red'}>{orderData.side === 'buy' ? '买入' : '卖出'}</Tag></Descriptions.Item>
            <Descriptions.Item label="类型">{orderData.type}</Descriptions.Item>
            <Descriptions.Item label="数量">{orderData.quantity}</Descriptions.Item>
            <Descriptions.Item label="价格">${orderData.price?.toFixed(2) || '市价'}</Descriptions.Item>
            <Descriptions.Item label="预估金额">${estimateValue().toFixed(2)}</Descriptions.Item>
          </Descriptions>
        )}
        <Alert message="请仔细核对订单信息，提交后将立即执行" type="warning" showIcon style={{ marginTop: 16 }} />
      </Modal>
    </div>
  );
};

export default ManualOrder;
