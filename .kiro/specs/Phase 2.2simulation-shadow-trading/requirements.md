# Requirements Document

## Introduction

本需求文档定义了AI量化投资决策平台Phase 2的模拟与影子交易引擎。该系统提供两种交易验证模式：

1. **模拟交易(Simulation Trading)**: 基于历史数据快照或实时数据流的完整交易模拟环境，用于策略验证
2. **影子交易(Shadow Trading)**: 与实盘并行运行，产生信号和拟订单但不实际下单，用于观察策略实时表现

模拟交易是策略发布到实盘的**必经关卡**，影子交易则用于在实盘环境中验证策略的实际表现。两种模式都需要完整经过风控检查流程。

## Glossary

- **Simulation Trading (模拟交易)**: 使用历史或实时数据进行的虚拟交易，不涉及真实资金
- **Shadow Trading (影子交易)**: 与实盘并行运行的策略，产生拟订单但不实际执行
- **Paper Trading (纸上交易)**: 模拟交易的另一种称呼
- **Virtual Account (虚拟账户)**: 模拟交易使用的虚拟资金账户
- **Simulated Order (模拟订单)**: 在模拟环境中执行的订单
- **Shadow Order (影子订单)**: 影子模式下生成的拟订单记录
- **Market Replay (行情回放)**: 按历史时间顺序回放行情数据
- **Slippage Model (滑点模型)**: 模拟真实交易中的价格滑点
- **Fill Model (成交模型)**: 模拟订单的成交逻辑
- **Data Recording (数据录制)**: 记录实时行情和信号用于事后分析

## Requirements

### Requirement 1

**User Story:** As a 研究员, I want 在模拟环境中测试我的策略, so that 我可以在不承担真实资金风险的情况下验证策略表现。

#### Acceptance Criteria

1. WHEN 用户创建模拟交易会话 THEN Simulation_Engine SHALL 初始化一个包含指定初始资金的虚拟账户
2. WHEN 模拟交易运行中 THEN Simulation_Engine SHALL 使用与实盘相同的信号生成和风控检查流程
3. WHEN 模拟订单提交 THEN Simulation_Engine SHALL 根据配置的成交模型计算成交价格和数量
4. WHILE 模拟交易运行中 THEN Simulation_Engine SHALL 实时更新虚拟账户的持仓、资金和盈亏
5. WHEN 模拟交易结束 THEN Simulation_Engine SHALL 生成包含收益指标、交易明细的完整报告

### Requirement 2

**User Story:** As a 研究员, I want 使用历史数据进行行情回放模拟, so that 我可以测试策略在特定历史时期的表现。

#### Acceptance Criteria

1. WHEN 用户配置历史回放模式 THEN Simulation_Engine SHALL 按照原始时间戳顺序回放指定时间范围的行情数据
2. WHEN 历史回放运行中 THEN Simulation_Engine SHALL 确保策略只能访问当前回放时间点之前的数据(防止未来函数)
3. WHEN 历史回放中生成订单 THEN Simulation_Engine SHALL 使用回放时间点的市场价格进行成交模拟
4. WHEN 历史回放完成 THEN Simulation_Engine SHALL 记录回放使用的数据版本号以支持结果复现
5. WHERE 用户选择加速回放 THEN Simulation_Engine SHALL 支持1x到100x的回放速度调节

### Requirement 3

**User Story:** As a 交易员, I want 在影子模式下运行新策略, so that 我可以观察策略在实盘环境中的实际表现而不承担风险。

#### Acceptance Criteria

1. WHEN 策略配置为影子模式 THEN Shadow_Engine SHALL 接收与实盘完全相同的实时数据源
2. WHEN 影子模式生成交易信号 THEN Shadow_Engine SHALL 完整执行风控检查流程
3. WHEN 影子模式产生拟订单 THEN Shadow_Engine SHALL 记录拟下单时间、价格、数量和当时的市场价格
4. WHILE 影子模式运行中 THEN Shadow_Engine SHALL 持续计算拟订单与实际市场价格的模拟盈亏
5. WHEN 影子模式运行中 THEN Shadow_Engine SHALL 记录数据延迟指标以评估信号时效性

### Requirement 4

**User Story:** As a 交易员, I want 将影子策略一键切换到实盘, so that 我可以在验证策略表现后快速上线。

#### Acceptance Criteria

1. WHEN 用户请求切换影子策略到实盘 THEN Shadow_Engine SHALL 验证策略配置的完整性(风控规则、资金配置)
2. WHEN 切换验证通过 THEN Shadow_Engine SHALL 保留影子交易的历史记录作为评估依据
3. WHEN 切换执行 THEN Shadow_Engine SHALL 在不中断信号生成的情况下完成模式切换
4. IF 切换验证失败 THEN Shadow_Engine SHALL 返回详细的验证失败原因列表
5. WHEN 切换完成 THEN Shadow_Engine SHALL 记录切换操作的审计日志

### Requirement 5

**User Story:** As a 风控人员, I want 模拟和影子交易都必须经过风控检查, so that 我可以确保策略在上线前已经过风控验证。

#### Acceptance Criteria

1. WHILE 模拟交易运行中 THEN Simulation_Engine SHALL 对所有订单执行与实盘相同的风控规则检查
2. WHILE 影子交易运行中 THEN Shadow_Engine SHALL 对所有拟订单执行与实盘相同的风控规则检查
3. WHEN 风控规则拦截模拟/影子订单 THEN Trading_Engine SHALL 记录拦截详情供分析
4. WHEN 策略申请切换到实盘 THEN Trading_Engine SHALL 检查该策略在模拟/影子阶段的风控触发记录

### Requirement 6

**User Story:** As a 研究员, I want 配置真实的交易成本模型, so that 模拟结果能够更接近实际交易表现。

#### Acceptance Criteria

1. WHEN 配置模拟交易 THEN Simulation_Engine SHALL 支持配置手续费率(固定/百分比)
2. WHEN 配置模拟交易 THEN Simulation_Engine SHALL 支持配置滑点模型(固定/百分比/基于成交量)
3. WHEN 模拟订单成交 THEN Simulation_Engine SHALL 根据配置的成本模型计算实际成交价格
4. WHEN 生成模拟报告 THEN Simulation_Engine SHALL 分别展示扣除成本前后的收益指标
5. WHERE 用户选择市场预设 THEN Simulation_Engine SHALL 提供A股、美股、加密货币的默认成本模型模板

### Requirement 7

**User Story:** As a 运维人员, I want 录制实时行情和信号数据, so that 我可以用于事后分析和问题复现。

#### Acceptance Criteria

1. WHEN 启用数据录制功能 THEN Recording_Service SHALL 记录指定标的的实时行情数据
2. WHEN 启用数据录制功能 THEN Recording_Service SHALL 记录策略产生的所有信号和订单
3. WHEN 录制运行中 THEN Recording_Service SHALL 记录每条数据的接收时间戳和处理延迟
4. WHEN 用户请求回放录制数据 THEN Recording_Service SHALL 支持按原始时间顺序回放
5. WHEN 导出录制数据 THEN Recording_Service SHALL 支持导出为标准格式(Parquet/CSV)供离线分析

### Requirement 8

**User Story:** As a 交易员, I want 在监控面板实时查看影子交易表现, so that 我可以及时评估策略的实际效果。

#### Acceptance Criteria

1. WHILE 影子交易运行中 THEN Monitoring_Dashboard SHALL 实时展示拟订单列表和模拟盈亏(延迟<3秒)
2. WHEN 影子交易产生信号 THEN Monitoring_Dashboard SHALL 展示信号与实际市场价格的对比
3. WHEN 影子交易运行中 THEN Monitoring_Dashboard SHALL 展示累计模拟收益曲线
4. WHEN 风控规则触发 THEN Monitoring_Dashboard SHALL 高亮显示被拦截的拟订单
5. WHEN 用户查看影子交易详情 THEN Monitoring_Dashboard SHALL 支持查看完整的信号-风控-拟订单链路

### Requirement 9

**User Story:** As a 合规人员, I want 模拟和影子交易的所有操作都有审计记录, so that 我可以追溯策略的验证过程。

#### Acceptance Criteria

1. WHEN 创建模拟/影子交易会话 THEN Audit_System SHALL 记录会话配置、创建人和创建时间
2. WHEN 模拟/影子订单生成 THEN Audit_System SHALL 记录订单详情和关联的信号ID
3. WHEN 模拟/影子订单成交 THEN Audit_System SHALL 记录成交详情和使用的成本模型
4. WHEN 策略从影子切换到实盘 THEN Audit_System SHALL 记录切换决策依据和审批信息
5. WHEN 查询审计记录 THEN Audit_System SHALL 支持按会话ID、策略ID、时间范围进行查询
