# Requirements Document

## Introduction

本需求文档定义了AI量化投资决策平台Phase 2的核心组件——交易环境微服务系统。该系统包含三个核心微服务：信号服务(Signal Service)、风控服务(Risk Control Service)和订单服务(Order Service)。这些服务构成交易环境的核心，负责将研究环境产出的策略信号转化为实际的交易执行，同时确保所有交易都经过严格的风控检查。

系统采用Active-Standby高可用架构，核心服务无状态化设计，状态信息存入Redis集群，实现RTO < 3分钟的快速故障切换。

## Glossary

- **Signal Service (信号服务)**: 接收实时行情数据，调用模型服务生成交易信号的微服务
- **Risk Control Service (风控服务)**: 对交易指令进行风险检查和拦截的微服务
- **Order Service (订单服务)**: 负责订单路由、执行和状态管理的微服务
- **Trading Signal (交易信号)**: 由模型预测生成的买入/卖出/持有建议，包含标的、方向、置信度等信息
- **Risk Rule (风控规则)**: 预设的风险控制条件，如止损、仓位限制、最大回撤等
- **Order (订单)**: 发送给券商执行的交易指令，包含标的、方向、数量、价格等
- **Circuit Breaker (熔断机制)**: 当模型置信度低于阈值时自动触发的保护机制
- **Active-Standby (主备架构)**: 主节点处理请求，备用节点待命，故障时自动切换
- **RTO (Recovery Time Objective)**: 恢复时间目标，系统从故障到恢复正常的最大允许时间
- **Kafka**: 分布式消息队列，用于实时行情数据订阅
- **Redis Stream**: 低延迟消息总线，用于服务间通信
- **gRPC**: 高性能RPC框架，用于服务间同步调用

## Requirements

### Requirement 1

**User Story:** As a 交易员, I want 信号服务能够实时接收行情数据并生成交易信号, so that 我可以及时获得基于AI模型的交易建议。

#### Acceptance Criteria

1. WHEN 信号服务接收到Kafka行情Tick数据 THEN Signal_Service SHALL 在100ms内完成信号计算并输出交易信号
2. WHEN 信号服务调用模型服务获取预测结果 THEN Signal_Service SHALL 将预测结果转换为标准化的Trading_Signal数据结构
3. WHEN 模型服务返回的置信度低于配置阈值 THEN Signal_Service SHALL 生成"暂停交易"或"减仓"类型的信号
4. WHILE 信号服务运行中 THEN Signal_Service SHALL 将生成的信号发布到Redis_Stream供下游服务消费
5. WHEN 信号服务生成信号 THEN Signal_Service SHALL 记录信号的模型版本、输入数据快照和时间戳以支持审计追溯

### Requirement 2

**User Story:** As a 风控人员, I want 所有交易指令在执行前必须经过风控服务检查, so that 我可以确保交易符合预设的风险控制规则。

#### Acceptance Criteria

1. WHEN 风控服务接收到交易指令 THEN Risk_Control_Service SHALL 按照配置的规则优先级顺序执行所有风控检查
2. WHEN 交易指令违反任一风控规则 THEN Risk_Control_Service SHALL 拦截该指令并返回包含违规规则ID和原因的拒绝响应
3. WHEN 风控服务拦截交易指令 THEN Risk_Control_Service SHALL 生成风控告警事件并发布到告警通道
4. WHILE 风控服务运行中 THEN Risk_Control_Service SHALL 维护实时的仓位、盈亏、交易频率等风控状态数据于Redis中
5. WHEN 账户累计亏损达到止损线 THEN Risk_Control_Service SHALL 触发熔断机制并拒绝该账户的所有新开仓指令
6. WHEN 风控检查完成 THEN Risk_Control_Service SHALL 记录检查结果(通过/拒绝)、触发的规则列表和检查耗时

### Requirement 3

**User Story:** As a 交易员, I want 订单服务能够可靠地执行交易指令, so that 我的交易策略能够准确地在市场上执行。

#### Acceptance Criteria

1. WHEN 订单服务接收到经风控通过的交易指令 THEN Order_Service SHALL 将指令转换为券商API格式并提交执行
2. WHEN 订单提交到券商 THEN Order_Service SHALL 持久化订单状态(pending/submitted/filled/cancelled/rejected)到数据库
3. WHEN 券商返回订单执行结果 THEN Order_Service SHALL 在1秒内更新订单状态并通知相关服务
4. IF 订单提交失败 THEN Order_Service SHALL 按照配置的重试策略进行重试(最多3次，指数退避)
5. WHEN 订单状态变更 THEN Order_Service SHALL 发布订单事件到Redis_Stream供监控和审计服务消费
6. WHEN 订单执行完成 THEN Order_Service SHALL 记录实际成交价格、数量、滑点和执行时间

### Requirement 4

**User Story:** As a 系统管理员, I want 交易微服务具备高可用性, so that 交易系统能够在故障时快速恢复，不丢失订单状态。

#### Acceptance Criteria

1. WHILE 交易微服务运行中 THEN Trading_Microservices SHALL 将所有关键状态(风控计数器、待处理订单)持久化到Redis集群
2. WHEN 主节点健康检查失败超过30秒 THEN Trading_Microservices SHALL 自动将流量切换至备用节点
3. WHEN 故障切换发生 THEN Trading_Microservices SHALL 在3分钟内完成切换并恢复正常服务(RTO < 3分钟)
4. WHEN 故障切换完成 THEN Trading_Microservices SHALL 确保无重复下单或漏单
5. WHILE 服务运行中 THEN Trading_Microservices SHALL 通过/health端点暴露健康状态供负载均衡器检测

### Requirement 5

**User Story:** As a 研究员, I want 交易微服务支持影子交易模式, so that 我可以在不实际下单的情况下验证策略的实时表现。

#### Acceptance Criteria

1. WHEN 策略配置为影子模式 THEN Trading_Microservices SHALL 完整执行信号生成和风控检查流程但跳过实际下单
2. WHEN 影子模式生成拟下单记录 THEN Trading_Microservices SHALL 记录拟下单时间、价格、数量和当时的市场价格
3. WHEN 影子交易运行中 THEN Trading_Microservices SHALL 计算并记录拟订单与实际市场价格的模拟盈亏
4. WHEN 用户请求切换影子策略到实盘 THEN Trading_Microservices SHALL 验证策略配置完整性后执行模式切换

### Requirement 6

**User Story:** As a 风控人员, I want 能够动态配置和管理风控规则, so that 我可以根据市场情况及时调整风控参数。

#### Acceptance Criteria

1. WHEN 风控人员通过API更新风控规则 THEN Risk_Control_Service SHALL 在不重启服务的情况下热加载新规则
2. WHEN 风控规则变更 THEN Risk_Control_Service SHALL 记录变更前后的规则内容、变更人和变更时间
3. WHILE 风控服务运行中 THEN Risk_Control_Service SHALL 支持以下预置规则类型：单笔止损、总仓位限制、单标的持仓比例、日交易频率限制、最大回撤
4. WHEN 配置自定义风控规则 THEN Risk_Control_Service SHALL 验证规则表达式语法正确性后才允许保存

### Requirement 7

**User Story:** As a 开发人员, I want 交易微服务之间通过标准化接口通信, so that 服务可以独立部署和扩展。

#### Acceptance Criteria

1. WHILE 服务间同步调用 THEN Trading_Microservices SHALL 使用gRPC协议和Protobuf消息格式
2. WHILE 服务间异步通信 THEN Trading_Microservices SHALL 使用Redis_Stream作为消息总线
3. WHEN 服务启动 THEN Trading_Microservices SHALL 从配置中心读取所有配置项，禁止硬编码
4. WHEN 服务处理请求 THEN Trading_Microservices SHALL 在日志和响应中包含trace_id以支持链路追踪
5. WHEN 服务间调用超时 THEN Trading_Microservices SHALL 返回明确的超时错误并记录调用链路信息

### Requirement 8

**User Story:** As a 合规人员, I want 所有交易相关操作都有完整的审计记录, so that 我可以追溯任意交易的完整决策链路。

#### Acceptance Criteria

1. WHEN 信号生成 THEN Trading_Microservices SHALL 记录信号ID、模型ID、输入数据摘要、输出信号和时间戳
2. WHEN 风控检查完成 THEN Trading_Microservices SHALL 记录检查ID、关联信号ID、检查规则列表、检查结果和耗时
3. WHEN 订单状态变更 THEN Trading_Microservices SHALL 记录订单ID、关联信号ID、状态变更、执行详情和时间戳
4. WHEN 查询交易审计记录 THEN Trading_Microservices SHALL 支持通过交易ID关联查询完整的信号-风控-订单链路
5. WHEN 导出审计日志 THEN Trading_Microservices SHALL 支持CSV和JSON格式导出指定时间范围的记录
