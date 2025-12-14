# Requirements Document

## Introduction

本文档定义了AI量化投资决策平台Web前端应用的功能需求。该前端应用基于React + TypeScript技术栈，采用专业金融风格（深色主题），面向内部团队（研究员、交易员、风控员、审计员、管理员）和外部客户使用。

前端应用作为平台的主要用户界面，需要与后端FastAPI REST API无缝集成，支持WebSocket实时数据推送，并与现有的Streamlit研究工作台形成互补——Streamlit专注于研究员的探索性分析，而Web前端则提供生产级的交易监控、风控管理和系统管理功能。

**核心设计原则：**
- 研究/交易分离：研究环境高延迟容忍，交易环境低延迟要求（<100ms）
- 版本化追溯：支持策略版本(Git)、数据版本(DVC)、模型版本(MLflow)的完整追溯
- 可复现性：回测结果必须可精确复现
- 安全第一：RBAC权限控制、操作审计、敏感数据脱敏

## Glossary

- **Frontend**: 基于React + TypeScript的Web前端应用
- **Backend**: FastAPI提供的REST API服务（端口8000）
- **RBAC**: Role-Based Access Control，基于角色的访问控制
- **OHLCV**: Open/High/Low/Close/Volume，K线数据结构
- **OHLCVBar**: 标准K线数据模型，包含symbol、timestamp、open、high、low、close、volume、amount等字段
- **WebSocket**: 用于实时数据推送的双向通信协议
- **JWT**: JSON Web Token，用于用户认证，通过Authorization: Bearer {token}传递
- **Dashboard**: 仪表板，数据可视化展示页面
- **Backtest**: 回测，使用历史数据验证策略的过程
- **Signal**: 交易信号，包含signal_id、strategy_id、symbol、action、strength等字段
- **Order**: 订单，包含order_id、signal_id、symbol、order_type、status等字段
- **FeatureVector**: 特征向量，包含symbol、timestamp、features字典、feature_version
- **ModelPrediction**: 模型预测结果，包含prediction_id、model_id、value、confidence等
- **TimeGranularity**: 时间粒度枚举（tick、1m、5m、15m、30m、1h、4h、1d、1w、1M）
- **MarketType**: 市场类型枚举（a_share、us_stock、hk_stock、crypto、futures、options）
- **DVC**: Data Version Control，数据版本管理工具
- **MLflow**: 模型生命周期管理平台，用于模型版本管理
- **Kronos**: 平台集成的AI预测模型框架

---

## Requirements

### Requirement 1: 用户认证与授权

**User Story:** As a 平台用户, I want to 安全地登录系统并根据角色访问相应功能, so that 我可以在授权范围内使用平台功能。

#### Acceptance Criteria

1. WHEN 用户访问系统且未登录 THEN Frontend SHALL 重定向到登录页面并显示登录表单
2. WHEN 用户提交有效的用户名和密码 THEN Frontend SHALL 调用POST /api/v1/auth/login获取JWT令牌并存储到localStorage
3. WHEN 用户登录成功 THEN Frontend SHALL 根据用户角色（研究员/交易员/风控员/审计员/管理员）动态渲染可访问的菜单和功能模块
4. WHEN JWT令牌剩余有效期少于5分钟 THEN Frontend SHALL 自动调用POST /api/v1/auth/refresh刷新令牌
5. WHEN JWT令牌过期且刷新失败 THEN Frontend SHALL 清除本地存储并重定向到登录页面，显示"会话已过期"提示
6. WHEN 用户点击登出 THEN Frontend SHALL 调用POST /api/v1/auth/logout，清除本地令牌并重定向到登录页面
7. WHEN 用户尝试访问无权限的页面 THEN Frontend SHALL 显示403禁止访问页面，包含返回首页按钮
8. WHERE 外部客户登录 THEN Frontend SHALL 根据租户配置(X-Tenant-ID)仅显示其被授权的功能模块
9. THE Frontend SHALL 在所有API请求头中携带Authorization: Bearer {jwt_token}和X-Request-ID: {uuid}

---

### Requirement 2: 全局布局与导航

**User Story:** As a 平台用户, I want to 通过清晰的导航快速访问各功能模块, so that 我可以高效地完成工作任务。

#### Acceptance Criteria

1. THE Frontend SHALL 采用顶部导航栏+左侧菜单+主内容区的三栏布局结构
2. THE Frontend SHALL 在顶部导航栏显示Logo、主模块入口、通知图标和用户头像下拉菜单
3. THE Frontend SHALL 在左侧菜单显示当前模块的子功能菜单，支持折叠/展开
4. WHEN 用户切换主模块 THEN Frontend SHALL 更新左侧菜单内容并保持当前展开状态
5. THE Frontend SHALL 采用深色主题（Dark Theme）作为默认界面风格
6. THE Frontend SHALL 支持响应式布局，在不同屏幕尺寸下自适应显示
7. WHEN 系统有未读通知 THEN Frontend SHALL 在通知图标上显示红点提示

---

### Requirement 3: 数据管理模块

**User Story:** As a 数据管理员, I want to 管理数据源、采集任务和数据版本, so that 我可以确保平台数据的完整性和可追溯性。

#### Acceptance Criteria

1. WHEN 用户进入数据源管理页面 THEN Frontend SHALL 调用GET /api/v1/data/sources以表格形式展示所有数据源（Qlib/OpenBB/Tushare等）及其连接状态
2. WHEN 用户点击新增数据源 THEN Frontend SHALL 显示表单弹窗，包含数据源类型（枚举选择）、连接参数（JSON编辑器）、认证信息（密码脱敏显示）
3. WHEN 用户点击连接测试 THEN Frontend SHALL 调用POST /api/v1/data/sources/{id}/test并显示连接状态、延迟时间、错误信息
4. WHEN 用户进入采集任务页面 THEN Frontend SHALL 调用GET /api/v1/data/tasks展示任务列表，包含状态（pending/running/completed/failed）、上次执行时间、下次执行时间
5. WHEN 用户创建采集任务 THEN Frontend SHALL 提供可视化Cron表达式配置器、标的多选器（支持按市场类型MarketType筛选）、时间范围选择器
6. WHEN 用户进入数据版本页面 THEN Frontend SHALL 调用GET /api/v1/data/versions展示DVC版本列表，显示版本号、创建时间、描述、记录数
7. WHEN 用户选择两个版本进行对比 THEN Frontend SHALL 调用GET /api/v1/data/versions/compare以差异表格展示数据变更
8. WHEN 用户点击版本回滚 THEN Frontend SHALL 显示确认弹窗，确认后调用POST /api/v1/data/versions/{version}/rollback
9. WHEN 用户查看数据质量报告 THEN Frontend SHALL 以图表形式展示数据完整性（缺失率）、异常值统计、数据延迟监控
10. WHEN 用户进入特征工程页面 THEN Frontend SHALL 展示特征定义列表，支持查看特征计算公式、依赖字段、值域范围

---

### Requirement 4: 模型管理模块

**User Story:** As a 量化研究员, I want to 管理AI预测模型的训练、评估和部署, so that 我可以持续优化模型性能。

#### Acceptance Criteria

1. WHEN 用户进入模型列表页面 THEN Frontend SHALL 调用GET /api/v1/models展示所有模型，支持按类型（Kronos/LSTM/Transformer/XGBoost）、状态（active/archived/training）筛选和搜索
2. WHEN 用户创建训练任务 THEN Frontend SHALL 提供模型类型选择、超参数配置（JSON Schema表单）、数据集选择（关联DVC版本）、特征版本选择表单
3. WHEN 训练任务运行中 THEN Frontend SHALL 通过WebSocket实时展示训练进度、Loss曲线（ECharts折线图）、GPU/CPU资源使用情况
4. WHEN 用户查看模型评估 THEN Frontend SHALL 调用GET /api/v1/models/{model_id}/metrics以图表展示准确率、精确率、召回率、F1、AUC、MSE等指标
5. WHEN 用户查看特征重要性 THEN Frontend SHALL 以水平柱状图展示各特征的重要性得分和排名
6. WHEN 用户对比多个模型 THEN Frontend SHALL 支持多选模型（最多5个）并以雷达图/表格对比展示各项指标差异
7. WHEN 用户部署模型 THEN Frontend SHALL 调用POST /api/v1/models/{model_id}/deploy，提供目标环境（staging/production）、资源配置、缓存策略、负载均衡配置选项
8. WHEN 用户查看模型服务 THEN Frontend SHALL 展示API端点URL、调用示例代码、调用统计（QPS、成功率）、P50/P95/P99延迟折线图
9. WHEN 用户查看模型版本 THEN Frontend SHALL 展示MLflow版本列表，包含版本号、创建时间、输入特征列表、输出类型、元数据
10. WHEN 用户执行模型预测测试 THEN Frontend SHALL 提供特征输入表单，调用POST /api/v1/models/{model_id}/predict并展示预测结果（value、confidence、置信区间）

---

### Requirement 5: 策略管理模块

**User Story:** As a 量化研究员, I want to 创建、配置和管理交易策略, so that 我可以将研究成果转化为可执行的交易逻辑。

#### Acceptance Criteria

1. WHEN 用户进入策略列表页面 THEN Frontend SHALL 调用GET /api/v1/strategies展示所有策略，包含名称、类型（rule_based/ml_based/hybrid）、状态、创建者、Git版本号
2. WHEN 用户从模板创建策略 THEN Frontend SHALL 展示可用模板列表（动量策略/均值回归/趋势跟踪等）并支持参数自定义
3. WHEN 用户从代码创建策略 THEN Frontend SHALL 提供Monaco代码编辑器，支持Python语法高亮、自动补全、实时语法检查
4. WHEN 用户配置策略 THEN Frontend SHALL 提供以下配置表单：
   - 交易参数：买入/卖出阈值、仓位比例、交易频率
   - 风控规则：max_position_ratio、stop_loss_ratio、take_profit_ratio、max_daily_trades、max_drawdown、min_confidence
   - 标的配置：symbols列表（支持批量导入）、market类型
   - 模型绑定：model_id、model_version选择
5. WHEN 用户查看策略版本 THEN Frontend SHALL 展示Git commit列表，支持版本对比（diff视图）和回滚
6. WHEN 用户切换策略状态 THEN Frontend SHALL 支持状态流转：草稿→待审核→已发布→模拟运行→影子交易→实盘运行→已停用→已归档
7. WHEN 用户启动模拟运行 THEN Frontend SHALL 调用POST /api/v1/strategies/{id}/simulate并显示模拟交易信号
8. WHEN 用户启动影子交易 THEN Frontend SHALL 显示确认弹窗说明"信号将生成但不实际执行"，确认后调用POST /api/v1/strategies/{id}/shadow
9. WHEN 用户查看策略分析 THEN Frontend SHALL 展示信号统计（买入/卖出/持有分布）、持仓分析（行业/市值分布）、收益归因图表
10. WHEN 用户导入外部策略 THEN Frontend SHALL 支持上传.py文件，自动解析验证后创建策略

---

### Requirement 6: 回测分析模块

**User Story:** As a 量化研究员, I want to 对策略进行历史回测并分析结果, so that 我可以验证策略的有效性。

#### Acceptance Criteria

1. WHEN 用户创建回测任务 THEN Frontend SHALL 调用POST /api/v1/strategies/{id}/backtest，提供以下配置表单：
   - 策略选择：下拉选择已发布策略
   - 时间范围：start_date、end_date日期选择器
   - 初始资金：initial_capital数字输入（默认1,000,000）
   - 手续费率：commission_rate（默认0.0003）
   - 滑点率：slippage_rate（默认0.001）
   - 回测粒度：granularity选择（1d/1h/5m等）
   - 基准指数：benchmark选择（000300.SH/000905.SH等）
2. WHEN 用户指定版本回测 THEN Frontend SHALL 支持选择特定的strategy_version(Git commit)、data_version(DVC)、model_version(MLflow)，不指定则使用最新版本
3. WHEN 回测任务提交后 THEN Frontend SHALL 显示任务状态（pending/running/completed/failed），通过WebSocket实时更新进度和当前处理日期
4. WHEN 回测完成 THEN Frontend SHALL 展示结果概览卡片，包含：
   - 收益指标：total_return、annual_return、月均收益
   - 风险指标：max_drawdown、max_drawdown_duration、volatility
   - 风险调整收益：sharpe_ratio、sortino_ratio、calmar_ratio
   - 交易指标：total_trades、win_rate、profit_factor、avg_trade_return
5. WHEN 用户查看回测详情 THEN Frontend SHALL 展示：
   - 资金曲线图：策略收益 vs 基准指数对比折线图
   - 回撤图：历史回撤面积图
   - 月度收益热力图：按年月展示收益分布
6. WHEN 用户查看交易明细 THEN Frontend SHALL 调用GET /api/v1/strategies/{id}/backtest/{backtest_id}/trades以表格展示每笔交易记录（trade_id、symbol、action、timestamp、price、quantity、commission、pnl），支持筛选和导出CSV
7. WHEN 用户对比多个回测 THEN Frontend SHALL 支持多选回测（最多4个）并以对比图表展示绩效差异
8. WHEN 用户点击一键复现 THEN Frontend SHALL 调用POST /api/v1/strategies/{id}/backtest/{backtest_id}/reproduce，使用完全相同的版本参数重新执行回测
9. WHEN 复现完成 THEN Frontend SHALL 自动对比原始结果与复现结果，显示is_reproducible状态和差异报告
10. WHEN 用户导出报告 THEN Frontend SHALL 支持导出PDF（包含图表）、Excel（包含交易明细）格式的回测报告

---

### Requirement 7: 交易执行模块

**User Story:** As a 交易员, I want to 监控和管理交易订单与持仓, so that 我可以及时响应市场变化。

#### Acceptance Criteria

1. WHEN 用户进入交易概览页面 THEN Frontend SHALL 调用GET /api/v1/trading/account展示以下实时数据卡片（每5秒刷新）：
   - 今日概览：交易笔数、成交金额、盈亏金额
   - 持仓汇总：持仓市值、浮动盈亏、盈亏比例
   - 资金状况：总资产、可用资金、冻结资金
2. WHEN 用户查看当日订单 THEN Frontend SHALL 调用GET /api/v1/trading/orders以表格展示订单列表，包含order_id、symbol、order_type、action、quantity、price、status、created_time
3. WHEN 订单状态变化 THEN Frontend SHALL 通过WebSocket实时更新订单状态（pending→submitted→partial→filled/cancelled/rejected）
4. WHEN 用户手动下单 THEN Frontend SHALL 提供以下表单并调用POST /api/v1/trading/orders：
   - 标的搜索：支持代码/名称模糊搜索
   - 订单类型：market/limit/stop/stop_limit
   - 买卖方向：buy/sell
   - 数量/金额：支持按数量或金额下单
   - 限价/止损价：根据订单类型显示
5. WHEN 用户查看当前持仓 THEN Frontend SHALL 调用GET /api/v1/trading/positions展示持仓列表，包含symbol、quantity、cost_price、current_price、pnl、pnl_ratio，盈亏以红绿色区分
6. WHEN 用户查看持仓分析 THEN Frontend SHALL 以饼图展示行业分布、市值分布，以柱状图展示集中度（单标的占比）
7. WHEN 用户监控实时信号 THEN Frontend SHALL 通过WebSocket订阅signals频道，实时展示交易信号（signal_id、strategy_id、symbol、action、strength、signal_time），支持按策略/标的/方向过滤
8. WHEN 用户点击执行信号 THEN Frontend SHALL 显示订单确认弹窗，展示建议价格、数量、止损止盈价，确认后生成订单
9. WHEN 用户点击一键平仓 THEN Frontend SHALL 显示二次确认弹窗（包含预估成交金额），确认后批量提交平仓订单
10. WHEN 用户查看券商连接 THEN Frontend SHALL 展示连接状态（connected/disconnected/reconnecting）、最后心跳时间，支持手动重新连接
11. WHEN 券商连接断开 THEN Frontend SHALL 在页面顶部显示红色警告横幅，并自动尝试重连（最多3次）

---

### Requirement 8: 风控管理模块

**User Story:** As a 风控员, I want to 配置风控规则并监控风险指标, so that 我可以及时发现和处理风险事件。

#### Acceptance Criteria

1. WHEN 用户进入风控规则页面 THEN Frontend SHALL 调用GET /api/v1/risk/rules展示规则列表，包含规则名称、类型、参数、状态、优先级，支持拖拽调整优先级
2. WHEN 用户创建风控规则 THEN Frontend SHALL 提供以下规则类型和参数配置：
   - 仓位限制：单标的上限(%)、总仓位上限(%)
   - 止损规则：止损比例(%)、止损金额
   - 止盈规则：止盈比例(%)、止盈金额
   - 回撤限制：最大回撤比例(%)
   - 交易频率：每日最大交易次数、最小交易间隔(秒)
   - 单笔限制：单笔最大金额、单笔最大数量
   - 集中度限制：单行业上限(%)、单标的上限(%)
   - 波动率限制：波动率阈值、限制动作
   - 置信度限制：最低置信度阈值
   - 时间限制：禁止交易时段
3. WHEN 用户查看风控监控面板 THEN Frontend SHALL 以仪表盘形式实时展示（每5秒刷新）：
   - 总仓位：当前值、阈值、状态（正常/预警/危险）
   - 单标的仓位：最大持仓标的及占比
   - 当日回撤：当前回撤、最大回撤阈值
   - 累计回撤：历史最大回撤
   - 交易次数：今日交易次数、上限
   - 拦截次数：今日风控拦截次数
4. WHEN 风控指标触发预警 THEN Frontend SHALL 以黄色高亮显示（70%阈值）并发出视觉提示
5. WHEN 风控指标触发危险 THEN Frontend SHALL 以红色高亮显示（85%阈值）并发出声音提示
6. WHEN 熔断触发 THEN Frontend SHALL 在页面顶部显示醒目的红色熔断状态横幅，显示熔断级别（一级/二级/三级/紧急）和触发原因
7. WHEN 用户查看风控事件 THEN Frontend SHALL 调用GET /api/v1/risk/events展示事件列表（待处理/处理中/已处理/已忽略），支持查看详情和处理操作
8. WHEN 用户处理风控事件 THEN Frontend SHALL 提供处理表单（处理意见、处理动作），调用PUT /api/v1/risk/events/{id}更新状态
9. WHEN 用户查看拦截记录 THEN Frontend SHALL 调用GET /api/v1/risk/blocks展示被拦截的交易，包含拦截时间、订单信息、拦截原因、触发规则
10. WHEN 用户人工审核拦截订单 THEN Frontend SHALL 支持"放行"（加入白名单）或"确认拦截"操作
11. WHEN 用户查看风险分析 THEN Frontend SHALL 展示：
    - 组合风险：VaR值、预期损失
    - 集中度分析：行业/标的集中度柱状图
    - 相关性热力图：持仓标的间的相关性矩阵
    - 压力测试：不同市场情景下的预估损失

---

### Requirement 9: 监控告警模块

**User Story:** As a 运维人员, I want to 监控系统运行状态并管理告警, so that 我可以确保系统稳定运行。

#### Acceptance Criteria

1. WHEN 用户进入监控大屏 THEN Frontend SHALL 以全屏仪表板形式展示系统概览、服务状态、性能指标
2. THE Frontend SHALL 每5秒自动刷新监控大屏数据
3. WHEN 用户查看告警列表 THEN Frontend SHALL 展示当前告警，按严重程度排序，支持确认和处理
4. WHEN 用户配置告警规则 THEN Frontend SHALL 提供监控指标、告警条件、通知方式配置表单
5. WHEN 用户查看性能监控 THEN Frontend SHALL 以折线图展示API延迟、错误率、QPS趋势
6. WHEN 用户查看资源监控 THEN Frontend SHALL 以仪表盘展示CPU、内存、磁盘、网络使用率
7. WHEN 用户查看服务健康 THEN Frontend SHALL 以拓扑图展示服务依赖关系和健康状态
8. WHEN 有新告警产生 THEN Frontend SHALL 通过WebSocket推送并显示桌面通知

---

### Requirement 10: 系统管理模块

**User Story:** As a 系统管理员, I want to 管理用户、角色和系统配置, so that 我可以维护平台的安全和正常运行。

#### Acceptance Criteria

1. WHEN 用户进入用户管理页面 THEN Frontend SHALL 展示用户列表，支持搜索、筛选、批量操作
2. WHEN 用户创建新用户 THEN Frontend SHALL 提供用户信息表单和角色分配选项
3. WHEN 用户配置角色权限 THEN Frontend SHALL 以树形结构展示权限项，支持勾选配置
4. WHEN 用户管理API密钥 THEN Frontend SHALL 展示密钥列表，支持创建、轮换、撤销操作
5. WHEN 用户配置系统设置 THEN Frontend SHALL 提供基础配置、交易配置、风控配置、通知配置表单
6. WHEN 用户使用运维工具 THEN Frontend SHALL 提供缓存管理、任务调度、日志查看功能
7. WHEN 用户查看系统信息 THEN Frontend SHALL 展示版本信息、许可证状态、系统资源使用

---

### Requirement 11: 审计日志模块

**User Story:** As a 审计员, I want to 查询和分析系统操作日志, so that 我可以进行合规审计和问题追溯。

#### Acceptance Criteria

1. WHEN 用户查询操作日志 THEN Frontend SHALL 调用GET /api/v1/audit/logs提供以下筛选条件：
   - 时间范围：开始时间、结束时间
   - 用户：用户ID/用户名
   - 操作类型：CREATE/UPDATE/DELETE/QUERY
   - 操作对象：策略/订单/模型/用户等
   - 结果：成功/失败
2. WHEN 用户查看日志详情 THEN Frontend SHALL 展示完整的操作信息：
   - 基本信息：日志ID、时间戳、用户ID、用户名
   - 操作信息：操作类型、操作对象、对象ID、操作详情
   - 请求信息：请求ID(X-Request-ID)、IP地址、设备信息(User-Agent)
   - 结果信息：操作结果、错误信息（如有）
3. WHEN 用户进行链路追踪 THEN Frontend SHALL 调用GET /api/v1/audit/trace/{trace_id}以时间轴形式展示完整链路：
   - 交易链路：数据更新→特征计算→模型预测→信号生成→风控检查→订单生成→订单执行
   - 每个节点显示：节点ID、时间戳、耗时、状态
4. WHEN 用户查看统计分析 THEN Frontend SHALL 以图表展示：
   - 操作统计：按操作类型的分布饼图
   - 用户活跃度：按用户的操作次数柱状图
   - 异常趋势：失败操作的时间趋势折线图
   - 高频操作：操作频率TOP10
5. WHEN 用户导出日志 THEN Frontend SHALL 支持导出CSV、Excel格式的日志数据（最多10万条）
6. WHEN 用户生成审计报告 THEN Frontend SHALL 支持选择报告类型（操作审计/交易审计/风控审计/用户行为/合规检查）和时间范围，生成PDF报告
7. WHEN 用户配置日志保留策略 THEN Frontend SHALL 提供各类日志的保留期限配置（操作日志180天、登录日志365天、交易日志永久）

---

### Requirement 12: 数据可视化组件

**User Story:** As a 平台用户, I want to 通过专业的图表查看金融数据, so that 我可以快速理解数据趋势和模式。

#### Acceptance Criteria

1. THE Frontend SHALL 提供K线图组件（基于TradingView Lightweight Charts或ECharts），支持：
   - 缩放、平移、十字光标
   - 技术指标叠加：MA(5/10/20/60)、MACD、RSI、BOLL、KDJ
   - 成交量柱状图联动
   - 时间粒度切换（1m/5m/15m/30m/1h/4h/1d/1w/1M）
   - 标记买卖点位
2. THE Frontend SHALL 提供资金曲线图组件，支持：
   - 策略收益曲线 vs 基准指数对比
   - 超额收益曲线
   - 鼠标悬停显示具体日期和收益率
   - 区间选择和缩放
3. THE Frontend SHALL 提供收益分布图组件，以柱状图展示日/周/月收益分布，标注均值和标准差
4. THE Frontend SHALL 提供回撤图组件，以面积图展示历史回撤情况，标注最大回撤点和持续时间
5. THE Frontend SHALL 提供热力图组件，用于展示：
   - 相关性矩阵：持仓标的间的相关系数
   - 月度收益热力图：按年月展示收益
   - 风险分布：不同风险因子的暴露度
6. THE Frontend SHALL 提供实时行情组件，支持：
   - WebSocket订阅quotes频道实时更新
   - 涨跌幅颜色标识（红涨绿跌/绿涨红跌可配置）
   - 闪烁动画提示价格变化
7. THE Frontend SHALL 提供特征重要性图组件，以水平柱状图展示模型特征重要性排名
8. THE Frontend SHALL 提供预测置信度图组件，展示预测值、置信区间、历史准确率
9. THE Frontend SHALL 所有图表支持深色主题样式，配色方案与专业金融终端一致
10. THE Frontend SHALL 所有图表支持导出为PNG/SVG图片

---

### Requirement 13: 表格与数据展示

**User Story:** As a 平台用户, I want to 高效地浏览和操作大量数据, so that 我可以快速找到所需信息。

#### Acceptance Criteria

1. THE Frontend SHALL 提供高性能表格组件，支持虚拟滚动处理大数据量
2. THE Frontend SHALL 表格支持列排序、列筛选、列固定、列宽调整功能
3. THE Frontend SHALL 表格支持行选择、批量操作、右键菜单功能
4. THE Frontend SHALL 表格支持数据导出为CSV、Excel格式
5. THE Frontend SHALL 提供统一的分页组件，支持页码跳转和每页条数设置
6. THE Frontend SHALL 提供统一的搜索组件，支持模糊搜索和高级筛选
7. WHEN 数据加载中 THEN Frontend SHALL 显示骨架屏或加载动画

---

### Requirement 14: 实时数据与通知

**User Story:** As a 交易员, I want to 实时接收市场数据和系统通知, so that 我可以及时响应重要事件。

#### Acceptance Criteria

1. THE Frontend SHALL 建立WebSocket连接用于接收实时数据推送
2. WHEN WebSocket连接断开 THEN Frontend SHALL 自动尝试重连并显示连接状态提示
3. WHEN 收到实时行情数据 THEN Frontend SHALL 更新相关组件显示，无需刷新页面
4. WHEN 收到交易信号 THEN Frontend SHALL 在信号监控页面实时追加显示
5. WHEN 收到系统告警 THEN Frontend SHALL 显示桌面通知和页面内通知
6. THE Frontend SHALL 提供通知中心，展示历史通知列表，支持标记已读
7. WHEN 用户配置通知偏好 THEN Frontend SHALL 支持设置接收哪些类型的通知

---

### Requirement 15: 错误处理与用户体验

**User Story:** As a 平台用户, I want to 在遇到错误时获得清晰的提示和引导, so that 我可以理解问题并采取正确的行动。

#### Acceptance Criteria

1. WHEN API请求失败 THEN Frontend SHALL 显示友好的错误提示，包含错误码和建议操作
2. WHEN 网络连接中断 THEN Frontend SHALL 显示离线提示并在恢复后自动重试
3. WHEN 表单验证失败 THEN Frontend SHALL 在对应字段下方显示具体的错误信息
4. WHEN 操作成功 THEN Frontend SHALL 显示成功提示，3秒后自动消失
5. WHEN 执行危险操作 THEN Frontend SHALL 显示二次确认弹窗
6. THE Frontend SHALL 提供全局错误边界，捕获未处理异常并显示友好的错误页面
7. THE Frontend SHALL 所有加载状态显示统一的加载指示器

---

### Requirement 16: 国际化与本地化

**User Story:** As a 国际用户, I want to 使用我熟悉的语言和格式查看系统, so that 我可以更高效地使用平台。

#### Acceptance Criteria

1. THE Frontend SHALL 支持中文（简体）和英文两种语言
2. WHEN 用户切换语言 THEN Frontend SHALL 立即更新所有界面文本，无需刷新页面
3. THE Frontend SHALL 根据用户语言设置显示对应格式的日期时间
4. THE Frontend SHALL 根据用户语言设置显示对应格式的数字和货币
5. THE Frontend SHALL 将语言偏好存储到用户设置，下次登录自动应用

---

### Requirement 17: 性能与安全

**User Story:** As a 平台用户, I want to 快速、安全地使用系统, so that 我可以高效完成工作且数据安全有保障。

#### Acceptance Criteria

1. THE Frontend SHALL 首屏加载时间控制在3秒以内（正常网络环境），LCP指标小于2.5秒
2. THE Frontend SHALL 采用代码分割和懒加载优化包体积，主包大小控制在500KB以内（gzip后）
3. THE Frontend SHALL 对敏感数据进行脱敏处理：
   - API密钥：仅显示前4位和后4位，中间用*替代
   - 手机号：中间4位用*替代
   - 邮箱：@前仅显示前2位
4. THE Frontend SHALL 所有API请求携带JWT令牌（Authorization: Bearer {token}）和请求追踪ID（X-Request-ID）
5. THE Frontend SHALL 实现CSRF防护机制，使用SameSite Cookie属性
6. THE Frontend SHALL 对用户输入进行XSS防护处理，使用DOMPurify进行HTML净化
7. WHEN 用户15分钟无操作 THEN Frontend SHALL 自动锁定屏幕，需重新输入密码验证身份
8. THE Frontend SHALL 禁止在localStorage中存储敏感信息（密码、完整API密钥等）
9. THE Frontend SHALL 实现请求重试机制，网络错误自动重试3次（指数退避）
10. THE Frontend SHALL 实现请求取消机制，页面切换时取消未完成的请求

---

### Requirement 18: 研究工作台集成

**User Story:** As a 量化研究员, I want to 在Web前端访问研究工作台功能, so that 我可以在统一界面完成数据探索和策略研究。

#### Acceptance Criteria

1. WHEN 用户进入数据探索页面 THEN Frontend SHALL 提供以下功能：
   - 行情数据浏览：调用GET /api/v1/data/symbols/{symbol}/ohlcv获取K线数据并以图表展示
   - 标的搜索：支持按代码、名称、市场类型搜索
   - 时间范围选择：支持预设（近1月/3月/6月/1年/3年）和自定义
   - 数据粒度选择：支持TimeGranularity枚举的所有粒度
2. WHEN 用户查看特征数据 THEN Frontend SHALL 调用POST /api/v1/data/features展示特征向量，支持：
   - 特征选择：多选特征名称
   - 特征值表格展示
   - 特征趋势图表
3. WHEN 用户查看数据质量 THEN Frontend SHALL 展示：
   - 数据完整性：缺失率统计
   - 数据新鲜度：最后更新时间、数据延迟
   - 异常值检测：超出3倍标准差的数据点
4. WHEN 用户执行自定义查询 THEN Frontend SHALL 提供SQL编辑器（Monaco Editor），支持语法高亮、自动补全、执行查询、结果导出
5. THE Frontend SHALL 提供Jupyter环境入口链接，点击后在新标签页打开JupyterHub

---

### Requirement 19: 多市场支持

**User Story:** As a 量化研究员, I want to 在同一平台管理多个市场的数据和策略, so that 我可以进行跨市场投资研究。

#### Acceptance Criteria

1. THE Frontend SHALL 支持以下市场类型（MarketType枚举）：
   - A股（a_share）：支持沪深两市股票
   - 美股（us_stock）：支持NYSE、NASDAQ股票
   - 港股（hk_stock）：支持港交所股票
   - 加密货币（crypto）：支持主流交易所
   - 期货（futures）：支持国内期货品种
   - 期权（options）：支持ETF期权
2. WHEN 用户切换市场 THEN Frontend SHALL 更新标的列表、交易时段显示、货币单位
3. THE Frontend SHALL 根据市场类型显示对应的交易时段（如A股9:30-15:00，美股21:30-04:00）
4. THE Frontend SHALL 支持多市场持仓汇总，按市场分组展示并计算总市值（统一换算为人民币）

---

### Requirement 20: 移动端适配

**User Story:** As a 交易员, I want to 在移动设备上查看关键信息和接收告警, so that 我可以随时随地监控交易状态。

#### Acceptance Criteria

1. THE Frontend SHALL 采用响应式设计，支持桌面端（>1200px）、平板端（768-1200px）、移动端（<768px）
2. WHEN 在移动端访问 THEN Frontend SHALL 优先展示以下核心功能：
   - 交易概览：持仓汇总、盈亏统计
   - 实时信号：最新交易信号列表
   - 告警通知：风控告警、系统告警
   - 订单管理：当日订单状态
3. THE Frontend SHALL 在移动端隐藏复杂功能（策略编辑器、回测配置等），引导用户使用桌面端
4. THE Frontend SHALL 支持PWA（Progressive Web App），可添加到手机主屏幕
5. WHEN 有紧急告警 THEN Frontend SHALL 支持发送浏览器推送通知（需用户授权）

