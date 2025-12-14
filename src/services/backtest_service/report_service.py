"""
报告服务 / Report Service

提供回测报告生成和指标计算功能
Provides backtest report generation and metrics calculation
"""
import logging
import math
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from .interfaces import IReportService
from .models import (
    TradeRecord,
    BacktestMetrics,
    EquityPoint,
)

logger = logging.getLogger(__name__)


class ReportService(IReportService):
    """
    报告服务实现 / Report Service Implementation
    
    提供权益曲线生成、指标计算、回撤分析等功能
    Provides equity curve generation, metrics calculation, drawdown analysis
    """
    
    def __init__(self, trading_days_per_year: int = 252):
        """
        初始化报告服务 / Initialize report service
        
        Args:
            trading_days_per_year: 每年交易日数 / Trading days per year
        """
        self._trading_days_per_year = trading_days_per_year
    
    def generate_equity_curve(
        self,
        trades: List[TradeRecord],
        initial_capital: float,
        start_date: datetime,
        end_date: datetime
    ) -> List[EquityPoint]:
        """
        生成权益曲线 / Generate equity curve
        
        根据交易记录计算每日权益变化
        Calculate daily equity changes based on trade records
        
        Args:
            trades: 交易记录列表 / List of trade records
            initial_capital: 初始资金 / Initial capital
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            List[EquityPoint]: 权益曲线点列表 / List of equity points
        """
        if not trades:
            # 无交易时返回初始状态 / Return initial state when no trades
            return [
                EquityPoint(
                    timestamp=start_date,
                    equity=initial_capital,
                    cash=initial_capital,
                    position_value=0.0,
                    daily_return=0.0,
                    cumulative_return=0.0,
                    drawdown=0.0
                )
            ]
        
        # 按时间排序交易 / Sort trades by timestamp
        sorted_trades = sorted(trades, key=lambda t: t.timestamp)
        
        # 初始化 / Initialize
        equity_curve: List[EquityPoint] = []
        cash = initial_capital
        positions: Dict[str, Dict[str, float]] = {}  # symbol -> {quantity, avg_price}
        peak_equity = initial_capital
        prev_equity = initial_capital
        
        # 生成日期序列 / Generate date sequence
        current_date = start_date
        trade_idx = 0
        
        while current_date <= end_date:
            # 处理当天的所有交易 / Process all trades for current day
            while (trade_idx < len(sorted_trades) and 
                   sorted_trades[trade_idx].timestamp.date() <= current_date.date()):
                trade = sorted_trades[trade_idx]
                
                if trade.side.lower() == "buy":
                    # 买入: 减少现金，增加持仓 / Buy: decrease cash, increase position
                    cash -= trade.net_value
                    if trade.symbol not in positions:
                        positions[trade.symbol] = {"quantity": 0, "avg_price": 0}
                    
                    # 更新平均成本 / Update average cost
                    old_qty = positions[trade.symbol]["quantity"]
                    old_avg = positions[trade.symbol]["avg_price"]
                    new_qty = old_qty + trade.quantity
                    if new_qty > 0:
                        positions[trade.symbol]["avg_price"] = (
                            (old_qty * old_avg + trade.quantity * trade.price) / new_qty
                        )
                    positions[trade.symbol]["quantity"] = new_qty
                else:
                    # 卖出: 增加现金，减少持仓 / Sell: increase cash, decrease position
                    cash += trade.net_value
                    if trade.symbol in positions:
                        positions[trade.symbol]["quantity"] -= trade.quantity
                        if positions[trade.symbol]["quantity"] <= 0:
                            del positions[trade.symbol]
                
                trade_idx += 1
            
            # 计算持仓市值(使用最近交易价格作为估值) / Calculate position value
            position_value = sum(
                pos["quantity"] * pos["avg_price"]
                for pos in positions.values()
            )
            
            # 计算总权益 / Calculate total equity
            equity = cash + position_value
            
            # 计算日收益率 / Calculate daily return
            daily_return = (equity - prev_equity) / prev_equity if prev_equity > 0 else 0.0
            
            # 计算累计收益率 / Calculate cumulative return
            cumulative_return = (equity - initial_capital) / initial_capital
            
            # 更新峰值和回撤 / Update peak and drawdown
            if equity > peak_equity:
                peak_equity = equity
            drawdown = (peak_equity - equity) / peak_equity if peak_equity > 0 else 0.0
            
            equity_curve.append(EquityPoint(
                timestamp=current_date,
                equity=round(equity, 2),
                cash=round(cash, 2),
                position_value=round(position_value, 2),
                daily_return=round(daily_return, 6),
                cumulative_return=round(cumulative_return, 6),
                drawdown=round(drawdown, 6)
            ))
            
            prev_equity = equity
            current_date += timedelta(days=1)
        
        logger.debug(f"Generated equity curve with {len(equity_curve)} points")
        return equity_curve
    
    def calculate_metrics(
        self,
        equity_curve: List[EquityPoint],
        trades: List[TradeRecord],
        initial_capital: float,
        risk_free_rate: float = 0.03
    ) -> BacktestMetrics:
        """
        计算回测指标 / Calculate backtest metrics
        
        计算各种性能指标，包括收益率、风险指标、交易统计等
        Calculate various performance metrics including returns, risk metrics, trade stats
        
        Args:
            equity_curve: 权益曲线 / Equity curve
            trades: 交易记录 / Trade records
            initial_capital: 初始资金 / Initial capital
            risk_free_rate: 无风险利率(年化) / Risk-free rate (annualized)
            
        Returns:
            BacktestMetrics: 回测指标 / Backtest metrics
        """
        if not equity_curve:
            return BacktestMetrics()
        
        # 提取日收益率序列 / Extract daily returns series
        daily_returns = [ep.daily_return for ep in equity_curve]
        
        # 计算总收益率 / Calculate total return
        final_equity = equity_curve[-1].equity
        total_return = (final_equity - initial_capital) / initial_capital
        
        # 计算年化收益率 / Calculate annual return
        num_days = len(equity_curve)
        if num_days > 1:
            annual_return = (1 + total_return) ** (self._trading_days_per_year / num_days) - 1
        else:
            annual_return = 0.0
        
        # 计算波动率(年化) / Calculate volatility (annualized)
        volatility = self._calculate_volatility(daily_returns)
        
        # 计算夏普比率 / Calculate Sharpe ratio
        sharpe_ratio = self._calculate_sharpe_ratio(
            daily_returns, risk_free_rate
        )
        
        # 计算索提诺比率 / Calculate Sortino ratio
        sortino_ratio = self._calculate_sortino_ratio(
            daily_returns, risk_free_rate
        )
        
        # 分析回撤 / Analyze drawdown
        drawdown_analysis = self.analyze_drawdown(equity_curve)
        max_drawdown = drawdown_analysis["max_drawdown"]
        
        # 计算卡玛比率 / Calculate Calmar ratio
        calmar_ratio = annual_return / max_drawdown if max_drawdown > 0 else 0.0
        
        # 计算交易统计 / Calculate trade statistics
        trade_stats = self._calculate_trade_stats(trades)
        
        # 计算成本统计 / Calculate cost statistics
        total_commission = sum(t.commission for t in trades)
        total_slippage = sum(t.slippage_cost for t in trades)
        total_stamp_duty = sum(t.stamp_duty for t in trades)
        
        # 计算毛收益和净收益 / Calculate gross and net return
        total_costs = total_commission + total_slippage + total_stamp_duty
        gross_return = (final_equity + total_costs - initial_capital) / initial_capital
        net_return = total_return
        
        metrics = BacktestMetrics(
            total_return=round(total_return, 6),
            annual_return=round(annual_return, 6),
            sharpe_ratio=round(sharpe_ratio, 4),
            sortino_ratio=round(sortino_ratio, 4),
            calmar_ratio=round(calmar_ratio, 4),
            max_drawdown=round(max_drawdown, 6),
            max_drawdown_duration=drawdown_analysis.get("drawdown_duration", 0),
            drawdown_start=drawdown_analysis.get("drawdown_start"),
            drawdown_end=drawdown_analysis.get("drawdown_end"),
            drawdown_recovery=drawdown_analysis.get("drawdown_recovery"),
            volatility=round(volatility, 6),
            win_rate=round(trade_stats["win_rate"], 4),
            profit_factor=round(trade_stats["profit_factor"], 4),
            total_trades=trade_stats["total_trades"],
            winning_trades=trade_stats["winning_trades"],
            losing_trades=trade_stats["losing_trades"],
            gross_return=round(gross_return, 6),
            net_return=round(net_return, 6),
            total_commission=round(total_commission, 2),
            total_slippage=round(total_slippage, 2),
            total_stamp_duty=round(total_stamp_duty, 2)
        )
        
        logger.debug(f"Calculated metrics: sharpe={sharpe_ratio:.4f}, return={total_return:.4%}")
        return metrics
    
    def _calculate_volatility(self, daily_returns: List[float]) -> float:
        """
        计算年化波动率 / Calculate annualized volatility
        
        Args:
            daily_returns: 日收益率序列 / Daily returns series
            
        Returns:
            float: 年化波动率 / Annualized volatility
        """
        if len(daily_returns) < 2:
            return 0.0
        
        # 计算标准差 / Calculate standard deviation
        mean_return = sum(daily_returns) / len(daily_returns)
        variance = sum((r - mean_return) ** 2 for r in daily_returns) / (len(daily_returns) - 1)
        daily_std = math.sqrt(variance)
        
        # 年化 / Annualize
        return daily_std * math.sqrt(self._trading_days_per_year)
    
    def _calculate_sharpe_ratio(
        self,
        daily_returns: List[float],
        risk_free_rate: float
    ) -> float:
        """
        计算夏普比率 / Calculate Sharpe ratio
        
        Sharpe = (年化收益 - 无风险利率) / 年化波动率
        Sharpe = (Annual Return - Risk-free Rate) / Annual Volatility
        
        Args:
            daily_returns: 日收益率序列 / Daily returns series
            risk_free_rate: 无风险利率(年化) / Risk-free rate (annualized)
            
        Returns:
            float: 夏普比率 / Sharpe ratio
        """
        if len(daily_returns) < 2:
            return 0.0
        
        # 计算年化收益 / Calculate annual return
        mean_daily = sum(daily_returns) / len(daily_returns)
        annual_return = mean_daily * self._trading_days_per_year
        
        # 计算年化波动率 / Calculate annual volatility
        volatility = self._calculate_volatility(daily_returns)
        
        if volatility == 0:
            return 0.0
        
        return (annual_return - risk_free_rate) / volatility
    
    def _calculate_sortino_ratio(
        self,
        daily_returns: List[float],
        risk_free_rate: float
    ) -> float:
        """
        计算索提诺比率 / Calculate Sortino ratio
        
        仅使用下行波动率
        Uses only downside volatility
        
        Args:
            daily_returns: 日收益率序列 / Daily returns series
            risk_free_rate: 无风险利率(年化) / Risk-free rate (annualized)
            
        Returns:
            float: 索提诺比率 / Sortino ratio
        """
        if len(daily_returns) < 2:
            return 0.0
        
        # 计算年化收益 / Calculate annual return
        mean_daily = sum(daily_returns) / len(daily_returns)
        annual_return = mean_daily * self._trading_days_per_year
        
        # 计算下行波动率 / Calculate downside volatility
        negative_returns = [r for r in daily_returns if r < 0]
        if not negative_returns:
            return float('inf') if annual_return > risk_free_rate else 0.0
        
        downside_variance = sum(r ** 2 for r in negative_returns) / len(negative_returns)
        downside_std = math.sqrt(downside_variance) * math.sqrt(self._trading_days_per_year)
        
        if downside_std == 0:
            return 0.0
        
        return (annual_return - risk_free_rate) / downside_std

    
    def _calculate_trade_stats(self, trades: List[TradeRecord]) -> Dict[str, Any]:
        """
        计算交易统计 / Calculate trade statistics
        
        Args:
            trades: 交易记录列表 / List of trade records
            
        Returns:
            Dict[str, Any]: 交易统计 / Trade statistics
        """
        if not trades:
            return {
                "total_trades": 0,
                "winning_trades": 0,
                "losing_trades": 0,
                "win_rate": 0.0,
                "profit_factor": 0.0,
                "avg_win": 0.0,
                "avg_loss": 0.0
            }
        
        # 计算每笔交易的盈亏 / Calculate PnL for each trade
        winning_trades = [t for t in trades if t.pnl > 0]
        losing_trades = [t for t in trades if t.pnl < 0]
        
        total_trades = len(trades)
        num_winning = len(winning_trades)
        num_losing = len(losing_trades)
        
        # 胜率 / Win rate
        win_rate = num_winning / total_trades if total_trades > 0 else 0.0
        
        # 盈亏比 / Profit factor
        total_profit = sum(t.pnl for t in winning_trades)
        total_loss = abs(sum(t.pnl for t in losing_trades))
        profit_factor = total_profit / total_loss if total_loss > 0 else float('inf')
        
        # 平均盈利/亏损 / Average win/loss
        avg_win = total_profit / num_winning if num_winning > 0 else 0.0
        avg_loss = total_loss / num_losing if num_losing > 0 else 0.0
        
        return {
            "total_trades": total_trades,
            "winning_trades": num_winning,
            "losing_trades": num_losing,
            "win_rate": win_rate,
            "profit_factor": profit_factor if profit_factor != float('inf') else 999.99,
            "avg_win": avg_win,
            "avg_loss": avg_loss
        }
    
    def analyze_drawdown(
        self,
        equity_curve: List[EquityPoint]
    ) -> Dict[str, Any]:
        """
        分析回撤 / Analyze drawdown
        
        识别最大回撤期间及其持续时间
        Identify maximum drawdown period and its duration
        
        Args:
            equity_curve: 权益曲线 / Equity curve
            
        Returns:
            Dict[str, Any]: 回撤分析结果 / Drawdown analysis result
        """
        if not equity_curve:
            return {
                "max_drawdown": 0.0,
                "drawdown_start": None,
                "drawdown_end": None,
                "drawdown_recovery": None,
                "drawdown_duration": 0,
                "recovery_duration": 0
            }
        
        max_drawdown = 0.0
        peak_equity = equity_curve[0].equity
        peak_date = equity_curve[0].timestamp
        
        drawdown_start: Optional[datetime] = None
        drawdown_end: Optional[datetime] = None
        drawdown_recovery: Optional[datetime] = None
        
        current_drawdown_start: Optional[datetime] = None
        in_drawdown = False
        
        for point in equity_curve:
            if point.equity > peak_equity:
                # 新高点 / New peak
                if in_drawdown:
                    # 回撤恢复 / Drawdown recovered
                    drawdown_recovery = point.timestamp
                    in_drawdown = False
                
                peak_equity = point.equity
                peak_date = point.timestamp
                current_drawdown_start = None
            else:
                # 在回撤中 / In drawdown
                current_dd = (peak_equity - point.equity) / peak_equity
                
                if not in_drawdown and current_dd > 0:
                    in_drawdown = True
                    current_drawdown_start = peak_date
                
                if current_dd > max_drawdown:
                    max_drawdown = current_dd
                    drawdown_start = current_drawdown_start
                    drawdown_end = point.timestamp
        
        # 计算回撤持续时间 / Calculate drawdown duration
        drawdown_duration = 0
        recovery_duration = 0
        
        if drawdown_start and drawdown_end:
            drawdown_duration = (drawdown_end - drawdown_start).days
            
            if drawdown_recovery:
                recovery_duration = (drawdown_recovery - drawdown_end).days
        
        return {
            "max_drawdown": max_drawdown,
            "drawdown_start": drawdown_start,
            "drawdown_end": drawdown_end,
            "drawdown_recovery": drawdown_recovery,
            "drawdown_duration": drawdown_duration,
            "recovery_duration": recovery_duration
        }
    
    def calculate_benchmark_comparison(
        self,
        equity_curve: List[EquityPoint],
        benchmark_returns: List[float]
    ) -> Dict[str, float]:
        """
        计算基准比较 / Calculate benchmark comparison
        
        计算相对于基准的各项指标
        Calculate metrics relative to benchmark
        
        Args:
            equity_curve: 权益曲线 / Equity curve
            benchmark_returns: 基准收益率序列 / Benchmark returns series
            
        Returns:
            Dict[str, float]: 比较结果 / Comparison result
        """
        if not equity_curve or not benchmark_returns:
            return {
                "benchmark_return": 0.0,
                "alpha": 0.0,
                "beta": 0.0,
                "information_ratio": 0.0,
                "tracking_error": 0.0
            }
        
        # 获取策略日收益率 / Get strategy daily returns
        strategy_returns = [ep.daily_return for ep in equity_curve]
        
        # 确保长度一致 / Ensure same length
        min_len = min(len(strategy_returns), len(benchmark_returns))
        strategy_returns = strategy_returns[:min_len]
        benchmark_returns = benchmark_returns[:min_len]
        
        if min_len < 2:
            return {
                "benchmark_return": 0.0,
                "alpha": 0.0,
                "beta": 0.0,
                "information_ratio": 0.0,
                "tracking_error": 0.0
            }
        
        # 计算基准总收益 / Calculate benchmark total return
        benchmark_cumulative = 1.0
        for r in benchmark_returns:
            benchmark_cumulative *= (1 + r)
        benchmark_return = benchmark_cumulative - 1
        
        # 计算Beta / Calculate Beta
        strategy_mean = sum(strategy_returns) / len(strategy_returns)
        benchmark_mean = sum(benchmark_returns) / len(benchmark_returns)
        
        covariance = sum(
            (s - strategy_mean) * (b - benchmark_mean)
            for s, b in zip(strategy_returns, benchmark_returns)
        ) / (len(strategy_returns) - 1)
        
        benchmark_variance = sum(
            (b - benchmark_mean) ** 2 for b in benchmark_returns
        ) / (len(benchmark_returns) - 1)
        
        beta = covariance / benchmark_variance if benchmark_variance > 0 else 0.0
        
        # 计算Alpha / Calculate Alpha
        strategy_annual = strategy_mean * self._trading_days_per_year
        benchmark_annual = benchmark_mean * self._trading_days_per_year
        alpha = strategy_annual - beta * benchmark_annual
        
        # 计算跟踪误差 / Calculate tracking error
        excess_returns = [s - b for s, b in zip(strategy_returns, benchmark_returns)]
        excess_mean = sum(excess_returns) / len(excess_returns)
        tracking_error_daily = math.sqrt(
            sum((r - excess_mean) ** 2 for r in excess_returns) / (len(excess_returns) - 1)
        )
        tracking_error = tracking_error_daily * math.sqrt(self._trading_days_per_year)
        
        # 计算信息比率 / Calculate information ratio
        information_ratio = (
            excess_mean * self._trading_days_per_year / tracking_error
            if tracking_error > 0 else 0.0
        )
        
        return {
            "benchmark_return": round(benchmark_return, 6),
            "alpha": round(alpha, 6),
            "beta": round(beta, 4),
            "information_ratio": round(information_ratio, 4),
            "tracking_error": round(tracking_error, 6)
        }
