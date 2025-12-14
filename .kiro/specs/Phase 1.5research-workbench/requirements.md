# Requirements Document

## Introduction

本需求文档定义了AI量化投资决策平台的研究工作台（Research Workbench）模块。研究工作台是Phase 1的核心交付物之一，采用Streamlit快速构建，为量化研究员提供一个集成化的Web界面，支持数据浏览、模型实验对比、策略编辑与回测可视化等功能。

研究工作台作为应用层的核心组件，整合数据管道、模型管理和回测引擎的功能，让研究员能够在统一界面中完成"获取数据 -> 训练模型 -> 编写策略 -> 进行回测 -> 分析结果"的完整研究流程。

## Glossary

- **Research_Workbench**: 研究工作台系统，基于Streamlit构建的Web应用，提供量化研究的统一界面
- **Data_Browser**: 数据浏览器组件，用于查看和探索市场数据、特征数据
- **Strategy_Editor**: 策略编辑器组件，用于编写和配置交易策略代码
- **Backtest_Visualizer**: 回测可视化组件，用于展示回测结果、绩效指标和交易明细
- **Model_Experiment_Panel**: 模型实验面板，用于查看和对比MLflow中的模型实验
- **Session_State**: Streamlit会话状态，用于在页面刷新间保持用户数据
- **OHLCV**: Open/High/Low/Close/Volume，标准K线数据格式
- **Equity_Curve**: 资金曲线，展示策略运行期间账户净值变化
- **Drawdown**: 回撤，从历史最高点到当前点的下跌幅度

## Requirements

### Requirement 1: 数据浏览与探索

**User Story:** As a 量化研究员, I want to 在统一界面中浏览和探索市场数据, so that 我可以快速了解数据质量和特征分布，为策略开发做准备。

#### Acceptance Criteria

1. WHEN 用户选择标的代码和时间范围 THEN Research_Workbench SHALL 从数据服务获取对应的OHLCV数据并以表格形式展示
2. WHEN 用户请求数据可视化 THEN Research_Workbench SHALL 生成包含K线图、成交量柱状图的交互式图表
3. WHEN 数据加载完成 THEN Research_Workbench SHALL 显示数据统计摘要，包括记录数、时间跨度、缺失值比例
4. WHEN 用户切换数据版本 THEN Research_Workbench SHALL 加载指定DVC版本的历史数据快照
5. IF 数据服务返回错误 THEN Research_Workbench SHALL 显示明确的错误提示信息，包含错误类型和建议操作

### Requirement 2: 策略编辑与配置

**User Story:** As a AI工程师, I want to 使用代码编辑器编写交易策略, so that 我可以将模型预测信号转化为具体的交易规则。

#### Acceptance Criteria

1. WHEN 用户打开策略编辑器 THEN Research_Workbench SHALL 提供支持Python语法高亮的代码编辑区域
2. WHEN 用户选择策略模板 THEN Research_Workbench SHALL 加载预定义的策略代码框架，包含必要的导入语句和函数签名
3. WHEN 用户配置策略参数 THEN Research_Workbench SHALL 提供表单界面设置回测时间范围、初始资金、交易成本模型
4. WHEN 用户保存策略 THEN Research_Workbench SHALL 将策略代码和配置持久化存储，并生成唯一的策略标识符
5. WHEN 用户编辑已有策略 THEN Research_Workbench SHALL 加载该策略的最新版本代码和配置
6. IF 策略代码存在语法错误 THEN Research_Workbench SHALL 在保存前显示错误位置和错误信息

### Requirement 3: 回测执行与监控

**User Story:** As a 量化研究员, I want to 一键运行回测并实时查看进度, so that 我可以快速验证策略想法并及时发现问题。

#### Acceptance Criteria

1. WHEN 用户点击"运行回测"按钮 THEN Research_Workbench SHALL 调用回测服务API提交回测任务
2. WHILE 回测任务执行中 THEN Research_Workbench SHALL 显示进度条和当前处理的时间点
3. WHEN 回测任务完成 THEN Research_Workbench SHALL 自动刷新页面展示回测结果
4. IF 回测任务失败 THEN Research_Workbench SHALL 显示错误详情，包含失败原因和堆栈信息
5. WHEN 用户取消正在运行的回测 THEN Research_Workbench SHALL 向回测服务发送取消请求并更新界面状态

### Requirement 4: 回测结果可视化

**User Story:** As a 量化研究员, I want to 通过图表和报表分析回测结果, so that 我可以评估策略表现并识别改进方向。

#### Acceptance Criteria

1. WHEN 回测结果加载完成 THEN Research_Workbench SHALL 显示资金曲线图，包含策略净值和基准对比
2. WHEN 回测结果加载完成 THEN Research_Workbench SHALL 显示关键绩效指标卡片，包括年化收益率、夏普比率、最大回撤、胜率
3. WHEN 用户查看交易明细 THEN Research_Workbench SHALL 以分页表格展示所有交易记录，包含时间、方向、价格、数量、盈亏
4. WHEN 用户点击资金曲线上的回撤区域 THEN Research_Workbench SHALL 高亮显示该时段的交易明细
5. WHEN 用户请求导出报告 THEN Research_Workbench SHALL 生成包含所有图表和指标的PDF或HTML报告文件

### Requirement 5: 模型实验对比

**User Story:** As a 研究员, I want to 在界面中查看和对比不同模型实验的结果, so that 我可以选择最优模型用于策略开发。

#### Acceptance Criteria

1. WHEN 用户打开模型实验面板 THEN Research_Workbench SHALL 从MLflow获取并展示实验列表，包含实验名称、创建时间、状态
2. WHEN 用户选择多个实验进行对比 THEN Research_Workbench SHALL 生成对比表格，展示各实验的超参数和评估指标
3. WHEN 用户查看单个实验详情 THEN Research_Workbench SHALL 显示该实验的完整参数、指标、产物列表
4. WHEN 用户选择模型用于策略 THEN Research_Workbench SHALL 记录模型版本号并关联到当前策略配置
5. IF MLflow服务不可用 THEN Research_Workbench SHALL 显示服务状态提示并提供重试选项

### Requirement 6: 版本追溯与复现

**User Story:** As a 研究员, I want to 查看历史回测的版本信息并能够复现任意历史结果, so that 我可以确保研究结果的可追溯性和可复现性。

#### Acceptance Criteria

1. WHEN 回测完成 THEN Research_Workbench SHALL 自动记录并显示策略代码Git哈希、数据DVC版本、模型MLflow版本
2. WHEN 用户查看历史回测列表 THEN Research_Workbench SHALL 展示所有历史回测记录，包含版本信息和关键指标
3. WHEN 用户点击"复现回测" THEN Research_Workbench SHALL 使用历史版本的代码、数据、模型重新执行回测
4. WHEN 复现回测完成 THEN Research_Workbench SHALL 对比原始结果和复现结果，验证一致性
5. IF 历史版本资源不可用 THEN Research_Workbench SHALL 显示具体缺失的资源信息和恢复建议

### Requirement 7: 用户界面与交互

**User Story:** As a 用户, I want to 使用响应式、直观的界面进行研究工作, so that 我可以高效地完成日常研究任务。

#### Acceptance Criteria

1. WHEN 用户访问研究工作台 THEN Research_Workbench SHALL 在3秒内完成页面首次加载
2. WHEN 用户在不同功能模块间切换 THEN Research_Workbench SHALL 保持Session_State中的用户数据不丢失
3. WHEN 用户执行耗时操作 THEN Research_Workbench SHALL 显示加载指示器并禁用重复提交
4. WHEN 操作成功或失败 THEN Research_Workbench SHALL 通过Toast通知向用户反馈结果
5. WHEN 用户调整浏览器窗口大小 THEN Research_Workbench SHALL 自适应调整布局，保持可用性

### Requirement 8: API集成与错误处理

**User Story:** As a 系统, I want to 与后端服务可靠地通信, so that 用户操作能够正确执行并获得及时反馈。

#### Acceptance Criteria

1. WHEN Research_Workbench调用后端API THEN Research_Workbench SHALL 在请求头中包含有效的JWT认证令牌
2. WHEN API响应时间超过10秒 THEN Research_Workbench SHALL 显示超时提示并提供重试选项
3. WHEN API返回401未授权错误 THEN Research_Workbench SHALL 重定向用户到登录页面
4. WHEN API返回业务错误 THEN Research_Workbench SHALL 解析错误响应并显示用户友好的错误消息
5. WHEN 网络连接中断 THEN Research_Workbench SHALL 检测连接状态并提示用户检查网络
