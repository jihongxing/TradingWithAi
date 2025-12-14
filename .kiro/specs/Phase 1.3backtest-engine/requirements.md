# Requirements Document

## Introduction

回测引擎是AI量化投资平台的核心模块，负责基于历史数据验证交易策略的有效性。该模块基于Backtrader构建，支持可配置的交易成本模型、版本化回测结果，确保回测结果的完全可复现性。

Backtest Engine is a core module of the AI Quantitative Investment Platform, responsible for validating trading strategy effectiveness based on historical data. This module is built on Backtrader, supports configurable transaction cost models and versioned backtest results, ensuring complete reproducibility of backtest results.

## Glossary

- **Backtest**: 回测，使用历史数据模拟策略执行以评估其表现
- **Backtrader**: 开源Python回测框架，提供灵活的策略开发能力
- **Strategy**: 策略，定义交易规则的代码逻辑
- **Commission Model**: 手续费模型，定义交易成本计算方式
- **Slippage Model**: 滑点模型，模拟实际成交价与预期价格的偏差
- **Drawdown**: 回撤，从峰值到谷值的最大跌幅
- **Sharpe Ratio**: 夏普比率，风险调整后收益指标
- **Version Binding**: 版本绑定，将回测结果与代码、数据、模型版本关联

## Requirements

### Requirement 1

**User Story:** As a 量化研究员, I want to 运行策略回测, so that 我可以在历史数据上验证策略有效性.

#### Acceptance Criteria

1. WHEN a user submits a backtest request THEN the Backtest Engine SHALL execute the strategy on specified historical data
2. WHEN executing a backtest THEN the Backtest Engine SHALL process daily OHLCV data in chronological order
3. WHEN a backtest completes THEN the Backtest Engine SHALL return performance metrics (total return, Sharpe ratio, max drawdown)
4. WHEN a backtest runs THEN the Backtest Engine SHALL record all trade executions with timestamp, price, quantity, and direction
5. IF a backtest exceeds timeout (default 5 minutes) THEN the Backtest Engine SHALL terminate and return partial results with timeout indicator

### Requirement 2

**User Story:** As a 量化研究员, I want to 配置交易成本模型, so that 回测结果能真实反映实际交易成本.

#### Acceptance Criteria

1. WHEN configuring a backtest THEN the Backtest Engine SHALL accept commission rate parameter (percentage or fixed amount)
2. WHEN configuring a backtest THEN the Backtest Engine SHALL accept slippage model parameter (percentage or tick-based)
3. WHEN executing trades in backtest THEN the Backtest Engine SHALL deduct commission from account balance
4. WHEN executing trades in backtest THEN the Backtest Engine SHALL apply slippage to execution price
5. WHEN displaying results THEN the Backtest Engine SHALL show gross return and net return (after costs) separately

### Requirement 3

**User Story:** As a 量化研究员, I want to 回测结果完全可复现, so that 我可以精确重现任何历史回测.

#### Acceptance Criteria

1. WHEN a backtest starts THEN the Backtest Engine SHALL capture strategy code Git commit hash
2. WHEN a backtest starts THEN the Backtest Engine SHALL capture data version (DVC version)
3. WHEN a backtest starts THEN the Backtest Engine SHALL capture model version (MLflow version) if model is used
4. WHEN a user requests backtest reproduction THEN the Backtest Engine SHALL checkout specified versions and re-execute
5. WHEN reproducing a backtest with same versions THEN the Backtest Engine SHALL produce identical results (within floating-point tolerance)

### Requirement 4

**User Story:** As a 量化研究员, I want to 查看详细的回测报告, so that 我可以深入分析策略表现.

#### Acceptance Criteria

1. WHEN a backtest completes THEN the Backtest Engine SHALL generate equity curve data (daily portfolio value)
2. WHEN a backtest completes THEN the Backtest Engine SHALL calculate risk metrics (volatility, Calmar ratio, Sortino ratio)
3. WHEN a backtest completes THEN the Backtest Engine SHALL identify maximum drawdown period (start date, end date, recovery date)
4. WHEN a backtest completes THEN the Backtest Engine SHALL provide trade-by-trade analysis (win rate, average profit, average loss)
5. WHEN generating report THEN the Backtest Engine SHALL include benchmark comparison if benchmark is specified

### Requirement 5

**User Story:** As a 量化研究员, I want to 使用预设的市场成本模板, so that 我不需要手动配置每个市场的成本参数.

#### Acceptance Criteria

1. WHEN a user selects A-share market THEN the Backtest Engine SHALL apply default commission (0.03%) and stamp duty (0.1% sell only)
2. WHEN a user selects US stock market THEN the Backtest Engine SHALL apply default commission ($0.005 per share, min $1)
3. WHEN a user selects crypto market THEN the Backtest Engine SHALL apply default commission (0.1% maker/taker)
4. WHEN a user provides custom parameters THEN the Backtest Engine SHALL override default template values
5. WHEN listing available templates THEN the API SHALL return all supported market templates with their default parameters

### Requirement 6

**User Story:** As a 量化研究员, I want to 管理和查询历史回测, so that 我可以比较不同策略和参数的表现.

#### Acceptance Criteria

1. WHEN a backtest completes THEN the Backtest Engine SHALL persist results to database with unique backtest ID
2. WHEN a user queries backtest history THEN the API SHALL return backtests filtered by strategy, date range, or performance metrics
3. WHEN a user requests backtest comparison THEN the API SHALL return side-by-side metrics for multiple backtests
4. WHEN a user deletes a backtest THEN the Backtest Engine SHALL soft-delete the record preserving audit trail
5. WHEN listing backtests THEN the API SHALL support pagination and sorting by any metric field

### Requirement 7

**User Story:** As a 量化研究员, I want to 在回测中使用模型预测信号, so that 我可以验证AI模型驱动的策略.

#### Acceptance Criteria

1. WHEN a strategy requests model prediction THEN the Backtest Engine SHALL call Model Service with historical features
2. WHEN calling Model Service THEN the Backtest Engine SHALL use point-in-time data to prevent look-ahead bias
3. WHEN model prediction fails THEN the Backtest Engine SHALL log error and skip that trading signal
4. WHEN backtest uses model THEN the Backtest Engine SHALL record model_id and model_version in result metadata
5. WHEN model latency affects backtest THEN the Backtest Engine SHALL cache predictions to improve performance

### Requirement 8

**User Story:** As a 运维人员, I want to 监控回测任务状态, so that 我可以管理系统资源和排查问题.

#### Acceptance Criteria

1. WHEN a backtest is running THEN the Backtest Engine SHALL expose progress metrics (percentage complete, elapsed time)
2. WHEN a backtest fails THEN the Backtest Engine SHALL log detailed error information with stack trace
3. WHEN multiple backtests run concurrently THEN the Backtest Engine SHALL enforce resource limits per task
4. WHEN backtest queue is full THEN the Backtest Engine SHALL reject new requests with appropriate error message
5. WHEN querying system status THEN the API SHALL return active backtest count, queue depth, and resource utilization

