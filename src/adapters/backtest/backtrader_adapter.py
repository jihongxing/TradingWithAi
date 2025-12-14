"""
Backtrader适配器 / Backtrader Adapter

封装Backtrader回测引擎，提供统一的回测接口
Wraps Backtrader backtesting engine, provides unified backtest interface
"""
import logging
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple
from uuid import UUID, uuid4

from src.services.backtest_service.models import (
    BacktestConfig,
    TradeRecord,
    CommissionConfig,
    SlippageConfig,
)
from src.services.backtest_service.cost_model import CostModelService

logger = logging.getLogger(__name__)


class BacktraderDataFeed:
    """
    Backtrader数据源封装 / Backtrader Data Feed Wrapper
    
    将标准格式数据转换为Backtrader格式
    Converts standard format data to Backtrader format
    """
    
    def __init__(
        self,
        symbol: str,
        data: List[Dict[str, Any]],
        start_date: datetime,
        end_date: datetime
    ):
        """
        初始化数据源 / Initialize data feed
        
        Args:
            symbol: 标的代码 / Symbol code
            data: OHLCV数据列表 / OHLCV data list
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
        """
        self.symbol = symbol
        self._data = sorted(data, key=lambda x: x["timestamp"])
        self._start_date = start_date
        self._end_date = end_date
        self._current_idx = 0
        
        # 过滤日期范围 / Filter date range
        self._data = [
            d for d in self._data
            if start_date <= d["timestamp"] <= end_date
        ]
    
    def __len__(self) -> int:
        return len(self._data)
    
    def __iter__(self):
        self._current_idx = 0
        return self
    
    def __next__(self) -> Dict[str, Any]:
        if self._current_idx >= len(self._data):
            raise StopIteration
        
        bar = self._data[self._current_idx]
        self._current_idx += 1
        return bar
    
    def get_bar(self, idx: int) -> Optional[Dict[str, Any]]:
        """获取指定索引的K线 / Get bar at specified index"""
        if 0 <= idx < len(self._data):
            return self._data[idx]
        return None
    
    def get_current_bar(self) -> Optional[Dict[str, Any]]:
        """获取当前K线 / Get current bar"""
        if self._current_idx > 0:
            return self._data[self._current_idx - 1]
        return None


class BacktraderAdapter:
    """
    Backtrader适配器 / Backtrader Adapter
    
    封装Backtrader回测引擎，提供统一接口
    Wraps Backtrader backtesting engine, provides unified interface
    
    Note: 当前为简化实现，后续将集成真正的Backtrader
    Currently simplified implementation, will integrate real Backtrader later
    """
    
    def __init__(
        self,
        cost_model: Optional[CostModelService] = None
    ):
        """
        初始化适配器 / Initialize adapter
        
        Args:
            cost_model: 成本模型服务 / Cost model service
        """
        self._cost_model = cost_model or CostModelService()
        self._data_feeds: Dict[str, BacktraderDataFeed] = {}
        self._trades: List[TradeRecord] = []
        self._positions: Dict[str, Dict[str, float]] = {}
        self._cash: float = 0.0
        self._initial_capital: float = 0.0
        self._backtest_id: Optional[UUID] = None
        self._config: Optional[BacktestConfig] = None
        self._current_date: Optional[datetime] = None
        self._processed_bars: int = 0
        self._total_bars: int = 0
    
    def add_data_feed(
        self,
        symbol: str,
        data: List[Dict[str, Any]],
        start_date: datetime,
        end_date: datetime
    ) -> None:
        """
        添加数据源 / Add data feed
        
        Args:
            symbol: 标的代码 / Symbol code
            data: OHLCV数据列表 / OHLCV data list
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
        """
        feed = BacktraderDataFeed(symbol, data, start_date, end_date)
        self._data_feeds[symbol] = feed
        self._total_bars += len(feed)
        
        logger.debug(f"Added data feed for {symbol}: {len(feed)} bars")
    
    def set_config(
        self,
        config: BacktestConfig,
        backtest_id: UUID
    ) -> None:
        """
        设置回测配置 / Set backtest configuration
        
        Args:
            config: 回测配置 / Backtest configuration
            backtest_id: 回测ID / Backtest ID
        """
        self._config = config
        self._backtest_id = backtest_id
        self._initial_capital = config.initial_capital
        self._cash = config.initial_capital
        self._positions = {}
        self._trades = []
        self._processed_bars = 0
    
    def run(
        self,
        strategy_func: Callable[[Dict[str, Any], "BacktraderAdapter"], List[Dict[str, Any]]],
        progress_callback: Optional[Callable[[int, int, datetime], None]] = None
    ) -> Tuple[List[TradeRecord], Dict[str, Any]]:
        """
        执行回测 / Run backtest
        
        按时间顺序处理数据，调用策略函数生成交易信号
        Process data chronologically, call strategy function to generate signals
        
        Args:
            strategy_func: 策略函数 / Strategy function
                接收当前市场数据和适配器实例，返回订单列表
                Receives current market data and adapter instance, returns order list
            progress_callback: 进度回调 / Progress callback
                接收(已处理数, 总数, 当前日期) / Receives (processed, total, current_date)
            
        Returns:
            Tuple[List[TradeRecord], Dict[str, Any]]: (交易记录, 最终状态)
        """
        if not self._config:
            raise ValueError("Config not set. Call set_config() first.")
        
        if not self._data_feeds:
            raise ValueError("No data feeds added. Call add_data_feed() first.")
        
        # 合并所有数据源的时间戳 / Merge timestamps from all data feeds
        all_timestamps = set()
        for feed in self._data_feeds.values():
            for bar in feed._data:
                all_timestamps.add(bar["timestamp"])
        
        # 按时间排序 / Sort by time
        sorted_timestamps = sorted(all_timestamps)
        
        logger.info(
            f"Starting backtest: {len(sorted_timestamps)} timestamps, "
            f"{len(self._data_feeds)} symbols"
        )
        
        # 按时间顺序处理 / Process chronologically
        for idx, timestamp in enumerate(sorted_timestamps):
            self._current_date = timestamp
            
            # 收集当前时间点的所有数据 / Collect all data at current timestamp
            current_data = {
                "timestamp": timestamp,
                "bars": {}
            }
            
            for symbol, feed in self._data_feeds.items():
                # 查找该时间点的数据 / Find data at this timestamp
                for bar in feed._data:
                    if bar["timestamp"] == timestamp:
                        current_data["bars"][symbol] = bar
                        break
            
            # 调用策略函数 / Call strategy function
            orders = strategy_func(current_data, self)
            
            # 执行订单 / Execute orders
            for order in orders:
                self._execute_order(order, timestamp)
            
            self._processed_bars += 1
            
            # 进度回调 / Progress callback
            if progress_callback:
                progress_callback(
                    self._processed_bars,
                    len(sorted_timestamps),
                    timestamp
                )
        
        # 返回结果 / Return results
        final_state = {
            "cash": self._cash,
            "positions": self._positions.copy(),
            "total_value": self._calculate_total_value(),
            "processed_bars": self._processed_bars
        }
        
        logger.info(
            f"Backtest completed: {len(self._trades)} trades, "
            f"final value: {final_state['total_value']:.2f}"
        )
        
        return self._trades, final_state
    
    def _execute_order(
        self,
        order: Dict[str, Any],
        timestamp: datetime
    ) -> Optional[TradeRecord]:
        """
        执行订单 / Execute order
        
        应用成本模型，记录交易
        Apply cost model, record trade
        
        Args:
            order: 订单信息 / Order information
            timestamp: 执行时间 / Execution timestamp
            
        Returns:
            Optional[TradeRecord]: 交易记录 / Trade record
        """
        symbol = order.get("symbol")
        side = order.get("side", "buy").lower()
        quantity = order.get("quantity", 0)
        price = order.get("price", 0)
        
        if not symbol or quantity <= 0 or price <= 0:
            logger.warning(f"Invalid order: {order}")
            return None
        
        # 计算成本 / Calculate costs
        cost_breakdown = self._cost_model.calculate_total_cost(
            price=price,
            quantity=quantity,
            side=side,
            commission_config=self._config.commission,
            slippage_config=self._config.slippage,
            stamp_duty_rate=self._config.stamp_duty_rate
        )
        
        # 检查资金是否足够(买入) / Check if enough cash (for buy)
        if side == "buy":
            if cost_breakdown["net_value"] > self._cash:
                logger.warning(
                    f"Insufficient cash for order: need {cost_breakdown['net_value']:.2f}, "
                    f"have {self._cash:.2f}"
                )
                return None
            
            # 扣除现金 / Deduct cash
            self._cash -= cost_breakdown["net_value"]
            
            # 更新持仓 / Update position
            if symbol not in self._positions:
                self._positions[symbol] = {"quantity": 0, "avg_price": 0}
            
            old_qty = self._positions[symbol]["quantity"]
            old_avg = self._positions[symbol]["avg_price"]
            new_qty = old_qty + quantity
            
            if new_qty > 0:
                self._positions[symbol]["avg_price"] = (
                    (old_qty * old_avg + quantity * cost_breakdown["execution_price"]) / new_qty
                )
            self._positions[symbol]["quantity"] = new_qty
            
        else:  # sell
            # 检查持仓是否足够 / Check if enough position
            if symbol not in self._positions or self._positions[symbol]["quantity"] < quantity:
                logger.warning(f"Insufficient position for sell order: {symbol}")
                return None
            
            # 计算盈亏 / Calculate PnL
            avg_cost = self._positions[symbol]["avg_price"]
            pnl = (cost_breakdown["execution_price"] - avg_cost) * quantity - cost_breakdown["total_cost"]
            
            # 增加现金 / Add cash
            self._cash += cost_breakdown["net_value"]
            
            # 更新持仓 / Update position
            self._positions[symbol]["quantity"] -= quantity
            if self._positions[symbol]["quantity"] <= 0:
                del self._positions[symbol]
        
        # 创建交易记录 / Create trade record
        trade = TradeRecord(
            trade_id=uuid4(),
            backtest_id=self._backtest_id,
            timestamp=timestamp,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=cost_breakdown["execution_price"],
            gross_value=cost_breakdown["gross_value"],
            commission=cost_breakdown["commission"],
            slippage_cost=cost_breakdown["slippage_cost"],
            stamp_duty=cost_breakdown["stamp_duty"],
            net_value=cost_breakdown["net_value"],
            pnl=pnl if side == "sell" else 0.0
        )
        
        self._trades.append(trade)
        
        logger.debug(
            f"Executed {side} order: {symbol} x{quantity} @ {cost_breakdown['execution_price']:.4f}"
        )
        
        return trade
    
    def _calculate_total_value(self) -> float:
        """
        计算总资产价值 / Calculate total asset value
        
        Returns:
            float: 总价值 / Total value
        """
        position_value = sum(
            pos["quantity"] * pos["avg_price"]
            for pos in self._positions.values()
        )
        return self._cash + position_value
    
    def get_position(self, symbol: str) -> Dict[str, float]:
        """
        获取持仓 / Get position
        
        Args:
            symbol: 标的代码 / Symbol code
            
        Returns:
            Dict[str, float]: 持仓信息 / Position info
        """
        return self._positions.get(symbol, {"quantity": 0, "avg_price": 0})
    
    def get_cash(self) -> float:
        """获取现金 / Get cash"""
        return self._cash
    
    def get_total_value(self) -> float:
        """获取总价值 / Get total value"""
        return self._calculate_total_value()
    
    def get_current_date(self) -> Optional[datetime]:
        """获取当前日期 / Get current date"""
        return self._current_date
    
    def get_progress(self) -> Tuple[int, int]:
        """获取进度 / Get progress"""
        return self._processed_bars, self._total_bars
