"""
回测服务接口定义 / Backtest Service Interface Definitions

定义回测相关的抽象接口
Defines abstract interfaces for backtest operations
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from .models import (
    MarketType,
    BacktestStatus,
    CommissionConfig,
    SlippageConfig,
    CostTemplate,
    BacktestConfig,
    VersionBinding,
    TradeRecord,
    BacktestMetrics,
    BacktestResult,
    BacktestProgress,
    EquityPoint,
)


class ICostModelService(ABC):
    """
    成本模型服务接口 / Cost Model Service Interface
    
    定义交易成本计算相关的操作
    Defines operations for trading cost calculation
    """
    
    @abstractmethod
    def calculate_commission(
        self,
        trade_value: float,
        quantity: float,
        config: CommissionConfig
    ) -> float:
        """
        计算佣金 / Calculate commission
        
        Args:
            trade_value: 交易金额 / Trade value
            quantity: 交易数量 / Trade quantity
            config: 佣金配置 / Commission configuration
            
        Returns:
            float: 佣金金额 / Commission amount
        """
        pass
    
    @abstractmethod
    def calculate_slippage(
        self,
        price: float,
        side: str,
        config: SlippageConfig
    ) -> Tuple[float, float]:
        """
        计算滑点 / Calculate slippage
        
        Args:
            price: 原始价格 / Original price
            side: 买卖方向 ("buy"/"sell") / Side
            config: 滑点配置 / Slippage configuration
            
        Returns:
            Tuple[float, float]: (调整后价格, 滑点成本) / (Adjusted price, slippage cost)
        """
        pass
    
    @abstractmethod
    def calculate_stamp_duty(
        self,
        trade_value: float,
        side: str,
        rate: float
    ) -> float:
        """
        计算印花税 / Calculate stamp duty
        
        仅卖出时收取 / Only charged on sell
        
        Args:
            trade_value: 交易金额 / Trade value
            side: 买卖方向 / Side
            rate: 印花税率 / Stamp duty rate
            
        Returns:
            float: 印花税金额 / Stamp duty amount
        """
        pass
    
    @abstractmethod
    def calculate_total_cost(
        self,
        price: float,
        quantity: float,
        side: str,
        commission_config: CommissionConfig,
        slippage_config: SlippageConfig,
        stamp_duty_rate: float = 0.0
    ) -> Dict[str, float]:
        """
        计算总交易成本 / Calculate total trading cost
        
        Args:
            price: 价格 / Price
            quantity: 数量 / Quantity
            side: 买卖方向 / Side
            commission_config: 佣金配置 / Commission config
            slippage_config: 滑点配置 / Slippage config
            stamp_duty_rate: 印花税率 / Stamp duty rate
            
        Returns:
            Dict[str, float]: 成本明细 / Cost breakdown
                - execution_price: 执行价格 / Execution price
                - gross_value: 交易总值 / Gross value
                - commission: 佣金 / Commission
                - slippage_cost: 滑点成本 / Slippage cost
                - stamp_duty: 印花税 / Stamp duty
                - total_cost: 总成本 / Total cost
                - net_value: 净值 / Net value
        """
        pass
    
    @abstractmethod
    def get_template(self, market_type: MarketType) -> CostTemplate:
        """
        获取市场成本模板 / Get market cost template
        
        Args:
            market_type: 市场类型 / Market type
            
        Returns:
            CostTemplate: 成本模板 / Cost template
        """
        pass
    
    @abstractmethod
    def list_templates(self) -> List[CostTemplate]:
        """
        列出所有成本模板 / List all cost templates
        
        Returns:
            List[CostTemplate]: 模板列表 / List of templates
        """
        pass


class IReportService(ABC):
    """
    报告服务接口 / Report Service Interface
    
    定义回测报告生成相关的操作
    Defines operations for backtest report generation
    """
    
    @abstractmethod
    def generate_equity_curve(
        self,
        trades: List[TradeRecord],
        initial_capital: float,
        start_date: datetime,
        end_date: datetime
    ) -> List[EquityPoint]:
        """
        生成权益曲线 / Generate equity curve
        
        Args:
            trades: 交易记录列表 / List of trade records
            initial_capital: 初始资金 / Initial capital
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            List[EquityPoint]: 权益曲线点列表 / List of equity points
        """
        pass
    
    @abstractmethod
    def calculate_metrics(
        self,
        equity_curve: List[EquityPoint],
        trades: List[TradeRecord],
        initial_capital: float,
        risk_free_rate: float = 0.03
    ) -> BacktestMetrics:
        """
        计算回测指标 / Calculate backtest metrics
        
        Args:
            equity_curve: 权益曲线 / Equity curve
            trades: 交易记录 / Trade records
            initial_capital: 初始资金 / Initial capital
            risk_free_rate: 无风险利率 / Risk-free rate
            
        Returns:
            BacktestMetrics: 回测指标 / Backtest metrics
        """
        pass
    
    @abstractmethod
    def analyze_drawdown(
        self,
        equity_curve: List[EquityPoint]
    ) -> Dict[str, Any]:
        """
        分析回撤 / Analyze drawdown
        
        Args:
            equity_curve: 权益曲线 / Equity curve
            
        Returns:
            Dict[str, Any]: 回撤分析结果 / Drawdown analysis result
                - max_drawdown: 最大回撤 / Max drawdown
                - drawdown_start: 回撤开始日期 / Drawdown start
                - drawdown_end: 回撤结束日期 / Drawdown end
                - drawdown_recovery: 回撤恢复日期 / Drawdown recovery
                - drawdown_duration: 回撤持续天数 / Drawdown duration
        """
        pass
    
    @abstractmethod
    def calculate_benchmark_comparison(
        self,
        equity_curve: List[EquityPoint],
        benchmark_returns: List[float]
    ) -> Dict[str, float]:
        """
        计算基准比较 / Calculate benchmark comparison
        
        Args:
            equity_curve: 权益曲线 / Equity curve
            benchmark_returns: 基准收益率序列 / Benchmark returns series
            
        Returns:
            Dict[str, float]: 比较结果 / Comparison result
                - benchmark_return: 基准收益率 / Benchmark return
                - alpha: 阿尔法 / Alpha
                - beta: 贝塔 / Beta
                - information_ratio: 信息比率 / Information ratio
        """
        pass


class IVersionService(ABC):
    """
    版本服务接口 / Version Service Interface
    
    定义版本管理相关的操作
    Defines operations for version management
    """
    
    @abstractmethod
    async def capture_current_versions(
        self,
        model_id: Optional[str] = None,
        model_version: Optional[int] = None
    ) -> VersionBinding:
        """
        捕获当前版本 / Capture current versions
        
        Args:
            model_id: 模型ID(可选) / Model ID (optional)
            model_version: 模型版本(可选) / Model version (optional)
            
        Returns:
            VersionBinding: 版本绑定 / Version binding
        """
        pass
    
    @abstractmethod
    async def get_git_version(self) -> str:
        """
        获取Git版本 / Get Git version
        
        Returns:
            str: Git commit hash
        """
        pass
    
    @abstractmethod
    async def get_dvc_version(self) -> str:
        """
        获取DVC版本 / Get DVC version
        
        Returns:
            str: DVC data version
        """
        pass
    
    @abstractmethod
    async def get_model_version(
        self,
        model_id: str,
        version: int
    ) -> Optional[str]:
        """
        获取模型版本 / Get model version
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            
        Returns:
            Optional[str]: MLflow模型版本 / MLflow model version
        """
        pass
    
    @abstractmethod
    async def checkout_versions(
        self,
        version_binding: VersionBinding
    ) -> bool:
        """
        检出指定版本 / Checkout specified versions
        
        Args:
            version_binding: 版本绑定 / Version binding
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
    async def validate_version_binding(
        self,
        version_binding: VersionBinding
    ) -> List[str]:
        """
        验证版本绑定 / Validate version binding
        
        Args:
            version_binding: 版本绑定 / Version binding
            
        Returns:
            List[str]: 验证错误列表(空列表表示验证通过) / Validation errors
        """
        pass



class IBacktestService(ABC):
    """
    回测服务接口 / Backtest Service Interface
    
    定义回测执行相关的操作
    Defines operations for backtest execution
    """
    
    @abstractmethod
    async def run_backtest(
        self,
        config: BacktestConfig,
        user_id: Optional[UUID] = None
    ) -> BacktestResult:
        """
        执行回测 / Run backtest
        
        Args:
            config: 回测配置 / Backtest configuration
            user_id: 用户ID / User ID
            
        Returns:
            BacktestResult: 回测结果 / Backtest result
        """
        pass
    
    @abstractmethod
    async def get_backtest(self, backtest_id: UUID) -> Optional[BacktestResult]:
        """
        获取回测结果 / Get backtest result
        
        Args:
            backtest_id: 回测ID / Backtest ID
            
        Returns:
            Optional[BacktestResult]: 回测结果 / Backtest result
        """
        pass
    
    @abstractmethod
    async def list_backtests(
        self,
        strategy_id: Optional[str] = None,
        status: Optional[BacktestStatus] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Tuple[List[BacktestResult], int]:
        """
        列出回测记录 / List backtest records
        
        Args:
            strategy_id: 策略ID过滤 / Strategy ID filter
            status: 状态过滤 / Status filter
            start_date: 开始日期过滤 / Start date filter
            end_date: 结束日期过滤 / End date filter
            page: 页码 / Page number
            page_size: 每页数量 / Page size
            
        Returns:
            Tuple[List[BacktestResult], int]: (回测列表, 总数) / (Backtest list, total)
        """
        pass
    
    @abstractmethod
    async def reproduce_backtest(
        self,
        backtest_id: UUID
    ) -> BacktestResult:
        """
        复现回测 / Reproduce backtest
        
        使用存储的版本绑定重新执行回测
        Re-execute backtest using stored version binding
        
        Args:
            backtest_id: 原始回测ID / Original backtest ID
            
        Returns:
            BacktestResult: 复现的回测结果 / Reproduced backtest result
        """
        pass
    
    @abstractmethod
    async def delete_backtest(
        self,
        backtest_id: UUID,
        hard_delete: bool = False
    ) -> bool:
        """
        删除回测 / Delete backtest
        
        Args:
            backtest_id: 回测ID / Backtest ID
            hard_delete: 是否硬删除 / Hard delete flag
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
    async def compare_backtests(
        self,
        backtest_ids: List[UUID]
    ) -> Dict[str, Any]:
        """
        比较多个回测 / Compare multiple backtests
        
        Args:
            backtest_ids: 回测ID列表 / List of backtest IDs
            
        Returns:
            Dict[str, Any]: 比较结果 / Comparison result
        """
        pass


class ITaskManager(ABC):
    """
    任务管理器接口 / Task Manager Interface
    
    定义回测任务队列管理相关的操作
    Defines operations for backtest task queue management
    """
    
    @abstractmethod
    async def submit_task(
        self,
        config: BacktestConfig,
        user_id: Optional[UUID] = None
    ) -> UUID:
        """
        提交回测任务 / Submit backtest task
        
        Args:
            config: 回测配置 / Backtest configuration
            user_id: 用户ID / User ID
            
        Returns:
            UUID: 任务ID / Task ID
        """
        pass
    
    @abstractmethod
    async def get_progress(self, backtest_id: UUID) -> Optional[BacktestProgress]:
        """
        获取任务进度 / Get task progress
        
        Args:
            backtest_id: 回测ID / Backtest ID
            
        Returns:
            Optional[BacktestProgress]: 进度信息 / Progress information
        """
        pass
    
    @abstractmethod
    async def cancel_task(self, backtest_id: UUID) -> bool:
        """
        取消任务 / Cancel task
        
        Args:
            backtest_id: 回测ID / Backtest ID
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
    
    @abstractmethod
    async def get_queue_status(self) -> Dict[str, Any]:
        """
        获取队列状态 / Get queue status
        
        Returns:
            Dict[str, Any]: 队列状态信息 / Queue status information
                - queue_depth: 队列深度 / Queue depth
                - active_tasks: 活跃任务数 / Active tasks
                - max_concurrent: 最大并发数 / Max concurrent
                - resource_utilization: 资源利用率 / Resource utilization
        """
        pass
    
    @abstractmethod
    async def set_timeout(
        self,
        backtest_id: UUID,
        timeout_seconds: int
    ) -> bool:
        """
        设置任务超时 / Set task timeout
        
        Args:
            backtest_id: 回测ID / Backtest ID
            timeout_seconds: 超时时间(秒) / Timeout in seconds
            
        Returns:
            bool: 是否成功 / Success status
        """
        pass
