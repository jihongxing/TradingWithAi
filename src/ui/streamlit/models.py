# -*- coding: utf-8 -*-
"""
数据模型定义
Data model definitions

定义研究工作台使用的所有Pydantic数据模型
Defines all Pydantic data models used by the research workbench
"""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class BacktestStatus(str, Enum):
    """
    回测状态枚举
    Backtest status enum
    """
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ExperimentStatus(str, Enum):
    """
    实验状态枚举
    Experiment status enum
    """
    RUNNING = "running"
    FINISHED = "finished"
    FAILED = "failed"


class TradeDirection(str, Enum):
    """
    交易方向枚举
    Trade direction enum
    """
    BUY = "buy"
    SELL = "sell"


class StrategyConfig(BaseModel):
    """
    策略配置
    Strategy configuration
    """
    start_date: datetime = Field(..., description="回测开始日期 / Backtest start date")
    end_date: datetime = Field(..., description="回测结束日期 / Backtest end date")
    initial_capital: float = Field(
        default=100000.0, ge=0, description="初始资金 / Initial capital"
    )
    commission_rate: float = Field(
        default=0.001, ge=0, le=0.1, description="手续费率 / Commission rate"
    )
    slippage: float = Field(
        default=0.001, ge=0, le=0.1, description="滑点 / Slippage"
    )
    benchmark_symbol: Optional[str] = Field(
        default=None, description="基准标的 / Benchmark symbol"
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "start_date": "2023-01-01T00:00:00Z",
                "end_date": "2023-12-31T00:00:00Z",
                "initial_capital": 100000.0,
                "commission_rate": 0.001,
                "slippage": 0.001,
                "benchmark_symbol": "000300.SH",
            }
        }
    }


class BacktestConfig(BaseModel):
    """
    回测配置
    Backtest configuration
    """
    strategy_id: str = Field(..., description="策略ID / Strategy ID")
    strategy_config: StrategyConfig = Field(..., description="策略配置 / Strategy config")
    data_version: Optional[str] = Field(
        default=None, description="数据版本 / Data version"
    )
    model_version: Optional[str] = Field(
        default=None, description="模型版本 / Model version"
    )


class Trade(BaseModel):
    """
    交易记录
    Trade record
    """
    timestamp: datetime = Field(..., description="交易时间 / Trade timestamp")
    symbol: str = Field(..., description="标的代码 / Symbol code")
    direction: TradeDirection = Field(..., description="交易方向 / Trade direction")
    price: float = Field(..., ge=0, description="成交价格 / Trade price")
    quantity: float = Field(..., ge=0, description="成交数量 / Trade quantity")
    commission: float = Field(default=0.0, ge=0, description="手续费 / Commission")
    pnl: float = Field(default=0.0, description="盈亏 / Profit and loss")

    model_config = {
        "json_schema_extra": {
            "example": {
                "timestamp": "2023-06-15T09:30:00Z",
                "symbol": "600000.SH",
                "direction": "buy",
                "price": 10.50,
                "quantity": 1000,
                "commission": 10.5,
                "pnl": 0.0,
            }
        }
    }


class PerformanceMetrics(BaseModel):
    """
    绩效指标
    Performance metrics
    """
    annual_return: float = Field(..., description="年化收益率 / Annual return")
    sharpe_ratio: float = Field(..., description="夏普比率 / Sharpe ratio")
    max_drawdown: float = Field(..., le=0, description="最大回撤 / Max drawdown")
    win_rate: float = Field(..., ge=0, le=1, description="胜率 / Win rate")
    total_trades: int = Field(..., ge=0, description="总交易次数 / Total trades")
    profit_factor: float = Field(..., ge=0, description="盈亏比 / Profit factor")

    model_config = {
        "json_schema_extra": {
            "example": {
                "annual_return": 0.15,
                "sharpe_ratio": 1.5,
                "max_drawdown": -0.10,
                "win_rate": 0.55,
                "total_trades": 120,
                "profit_factor": 1.8,
            }
        }
    }


class VersionInfo(BaseModel):
    """
    版本信息
    Version information
    """
    git_hash: str = Field(..., description="Git提交哈希 / Git commit hash")
    data_version: str = Field(..., description="数据版本 / Data version")
    model_version: str = Field(..., description="模型版本 / Model version")


class BacktestResult(BaseModel):
    """
    回测结果
    Backtest result
    """
    backtest_id: str = Field(..., description="回测ID / Backtest ID")
    strategy_id: str = Field(..., description="策略ID / Strategy ID")
    status: BacktestStatus = Field(..., description="回测状态 / Backtest status")
    config: BacktestConfig = Field(..., description="回测配置 / Backtest config")
    metrics: Optional[PerformanceMetrics] = Field(
        default=None, description="绩效指标 / Performance metrics"
    )
    equity_curve: Optional[List[Dict[str, Any]]] = Field(
        default=None, description="资金曲线 / Equity curve"
    )
    trades: Optional[List[Trade]] = Field(
        default=None, description="交易记录 / Trade records"
    )
    version_info: Optional[VersionInfo] = Field(
        default=None, description="版本信息 / Version info"
    )
    error_message: Optional[str] = Field(
        default=None, description="错误信息 / Error message"
    )
    error_stack_trace: Optional[str] = Field(
        default=None, description="错误堆栈 / Error stack trace"
    )
    created_at: datetime = Field(..., description="创建时间 / Created at")
    completed_at: Optional[datetime] = Field(
        default=None, description="完成时间 / Completed at"
    )


class ValidationError(BaseModel):
    """
    验证错误
    Validation error
    """
    line: Optional[int] = Field(default=None, description="错误行号 / Error line number")
    column: Optional[int] = Field(default=None, description="错误列号 / Error column")
    message: str = Field(..., description="错误信息 / Error message")
    code: Optional[str] = Field(default=None, description="错误代码 / Error code")


class ValidationResult(BaseModel):
    """
    验证结果
    Validation result
    """
    is_valid: bool = Field(..., description="是否有效 / Is valid")
    errors: List[ValidationError] = Field(
        default_factory=list, description="错误列表 / Error list"
    )
    warnings: List[ValidationError] = Field(
        default_factory=list, description="警告列表 / Warning list"
    )


class Experiment(BaseModel):
    """
    MLflow实验
    MLflow experiment
    """
    experiment_id: str = Field(..., description="实验ID / Experiment ID")
    name: str = Field(..., description="实验名称 / Experiment name")
    status: ExperimentStatus = Field(..., description="实验状态 / Experiment status")
    created_at: datetime = Field(..., description="创建时间 / Created at")
    metrics: Dict[str, float] = Field(
        default_factory=dict, description="评估指标 / Evaluation metrics"
    )
    params: Dict[str, Any] = Field(
        default_factory=dict, description="超参数 / Hyperparameters"
    )


class ExperimentDetail(Experiment):
    """
    实验详情
    Experiment detail
    """
    artifacts: List[str] = Field(
        default_factory=list, description="产物列表 / Artifact list"
    )
    tags: Dict[str, str] = Field(
        default_factory=dict, description="标签 / Tags"
    )
    run_id: Optional[str] = Field(default=None, description="运行ID / Run ID")


class DataStatistics(BaseModel):
    """
    数据统计摘要
    Data statistics summary
    """
    record_count: int = Field(..., ge=0, description="记录数 / Record count")
    start_date: datetime = Field(..., description="开始日期 / Start date")
    end_date: datetime = Field(..., description="结束日期 / End date")
    missing_ratio: float = Field(
        ..., ge=0, le=1, description="缺失值比例 / Missing ratio"
    )
    symbols: List[str] = Field(
        default_factory=list, description="包含的标的 / Included symbols"
    )


class DataVersion(BaseModel):
    """
    数据版本
    Data version
    """
    version: str = Field(..., description="版本号 / Version number")
    created_at: datetime = Field(..., description="创建时间 / Created at")
    description: Optional[str] = Field(
        default=None, description="版本描述 / Version description"
    )


class BacktestSummary(BaseModel):
    """
    回测摘要
    Backtest summary
    """
    backtest_id: str = Field(..., description="回测ID / Backtest ID")
    strategy_id: str = Field(..., description="策略ID / Strategy ID")
    status: BacktestStatus = Field(..., description="回测状态 / Backtest status")
    annual_return: Optional[float] = Field(
        default=None, description="年化收益率 / Annual return"
    )
    sharpe_ratio: Optional[float] = Field(
        default=None, description="夏普比率 / Sharpe ratio"
    )
    max_drawdown: Optional[float] = Field(
        default=None, description="最大回撤 / Max drawdown"
    )
    version_info: Optional[VersionInfo] = Field(
        default=None, description="版本信息 / Version info"
    )
    created_at: datetime = Field(..., description="创建时间 / Created at")


class ComparisonResult(BaseModel):
    """
    实验对比结果
    Experiment comparison result
    """
    experiment_ids: List[str] = Field(..., description="实验ID列表 / Experiment IDs")
    params_comparison: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict, description="参数对比 / Params comparison"
    )
    metrics_comparison: Dict[str, Dict[str, float]] = Field(
        default_factory=dict, description="指标对比 / Metrics comparison"
    )


class Strategy(BaseModel):
    """
    策略
    Strategy
    """
    strategy_id: str = Field(..., description="策略ID / Strategy ID")
    name: str = Field(..., description="策略名称 / Strategy name")
    code: str = Field(..., description="策略代码 / Strategy code")
    config: StrategyConfig = Field(..., description="策略配置 / Strategy config")
    created_at: datetime = Field(..., description="创建时间 / Created at")
    updated_at: datetime = Field(..., description="更新时间 / Updated at")
