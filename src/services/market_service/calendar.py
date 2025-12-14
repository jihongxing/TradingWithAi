"""
市场日历服务 / Market Calendar Service

提供交易日、交易时段、节假日查询和时区转换功能
Provides trading day, session, holiday queries and timezone conversion

Requirements: 6.1, 6.2, 6.3, 6.4
"""

import logging
from datetime import date, datetime, time, timedelta
from typing import List, Optional, Tuple

from pytz import timezone, UTC

from src.adapters.markets.interfaces import MarketCalendarInterface
from src.adapters.markets.models import (
    MarketType,
    SessionType,
    TradingSession,
)

logger = logging.getLogger(__name__)


class MarketCalendarService(MarketCalendarInterface):
    """
    市场日历服务实现 / Market Calendar Service Implementation
    
    提供交易日、交易时段、节假日等查询功能
    Provides trading day, session, holiday query functions
    
    Requirements: 6.1, 6.2, 6.3, 6.4
    """
    
    # 市场时区映射 / Market timezone mapping
    MARKET_TIMEZONES = {
        MarketType.CN_STOCK: "Asia/Shanghai",
        MarketType.US_STOCK: "America/New_York",
        MarketType.HK_STOCK: "Asia/Hong_Kong",
        MarketType.CRYPTO: "UTC",
        MarketType.FOREX: "UTC",
        MarketType.FUTURES: "Asia/Shanghai",
    }
    
    # 默认交易时段 / Default trading sessions
    DEFAULT_SESSIONS = {
        MarketType.CN_STOCK: [
            TradingSession(
                session_type=SessionType.REGULAR,
                start_time=time(9, 30),
                end_time=time(11, 30),
                timezone="Asia/Shanghai",
                market_type=MarketType.CN_STOCK,
            ),
            TradingSession(
                session_type=SessionType.REGULAR,
                start_time=time(13, 0),
                end_time=time(15, 0),
                timezone="Asia/Shanghai",
                market_type=MarketType.CN_STOCK,
            ),
        ],
        MarketType.US_STOCK: [
            TradingSession(
                session_type=SessionType.PRE_MARKET,
                start_time=time(4, 0),
                end_time=time(9, 30),
                timezone="America/New_York",
                market_type=MarketType.US_STOCK,
            ),
            TradingSession(
                session_type=SessionType.REGULAR,
                start_time=time(9, 30),
                end_time=time(16, 0),
                timezone="America/New_York",
                market_type=MarketType.US_STOCK,
            ),
            TradingSession(
                session_type=SessionType.AFTER_HOURS,
                start_time=time(16, 0),
                end_time=time(20, 0),
                timezone="America/New_York",
                market_type=MarketType.US_STOCK,
            ),
        ],
        MarketType.CRYPTO: [
            TradingSession(
                session_type=SessionType.CONTINUOUS,
                start_time=time(0, 0),
                end_time=time(23, 59, 59),
                timezone="UTC",
                market_type=MarketType.CRYPTO,
            ),
        ],
    }
    
    # 固定节假日(月-日格式) / Fixed holidays (month-day format)
    FIXED_HOLIDAYS = {
        MarketType.CN_STOCK: [
            (1, 1),   # 元旦 / New Year
            (5, 1),   # 劳动节 / Labor Day
            (10, 1),  # 国庆节 / National Day
            (10, 2),
            (10, 3),
        ],
        MarketType.US_STOCK: [
            (1, 1),   # 新年 / New Year
            (7, 4),   # 独立日 / Independence Day
            (12, 25), # 圣诞节 / Christmas
        ],
    }
    
    def __init__(self, repository=None):
        """
        初始化日历服务 / Initialize calendar service
        
        Args:
            repository: 日历数据仓储(可选) / Calendar repository (optional)
        """
        self._repository = repository
        self._cache = {}  # 简单缓存 / Simple cache
    
    def is_trading_day(
        self,
        market_type: MarketType,
        check_date: date,
    ) -> bool:
        """
        判断是否为交易日 / Check if trading day
        
        Args:
            market_type: 市场类型 / Market type
            check_date: 检查日期 / Date to check
            
        Returns:
            bool: 是否为交易日 / Whether trading day
            
        Requirements: 6.1
        """
        # 加密货币24/7交易 / Crypto trades 24/7
        if market_type == MarketType.CRYPTO:
            return True
        
        # 检查周末 / Check weekend
        if check_date.weekday() >= 5:  # 周六=5, 周日=6 / Saturday=5, Sunday=6
            return False
        
        # 检查固定节假日 / Check fixed holidays
        fixed_holidays = self.FIXED_HOLIDAYS.get(market_type, [])
        if (check_date.month, check_date.day) in fixed_holidays:
            return False
        
        # 如果有仓储，查询数据库 / Query database if repository available
        # (实际实现中会查询数据库获取完整节假日列表)
        
        return True
    
    def get_trading_days(
        self,
        market_type: MarketType,
        start_date: date,
        end_date: date,
    ) -> List[date]:
        """
        获取交易日列表 / Get trading days list
        
        Args:
            market_type: 市场类型 / Market type
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            List[date]: 交易日列表 / List of trading days
            
        Requirements: 6.1
        """
        trading_days = []
        current = start_date
        
        while current <= end_date:
            if self.is_trading_day(market_type, current):
                trading_days.append(current)
            current += timedelta(days=1)
        
        return trading_days
    
    def get_sessions(
        self,
        market_type: MarketType,
        check_date: date,
    ) -> List[TradingSession]:
        """
        获取交易时段 / Get trading sessions
        
        Args:
            market_type: 市场类型 / Market type
            check_date: 检查日期 / Date to check
            
        Returns:
            List[TradingSession]: 交易时段列表 / List of trading sessions
            
        Requirements: 6.2
        """
        # 非交易日返回空列表 / Return empty for non-trading days
        if not self.is_trading_day(market_type, check_date):
            return []
        
        # 返回默认时段 / Return default sessions
        return self.DEFAULT_SESSIONS.get(market_type, [])
    
    def get_holidays(
        self,
        market_type: MarketType,
        year: int,
    ) -> List[Tuple[date, str]]:
        """
        获取节假日列表 / Get holidays list
        
        Args:
            market_type: 市场类型 / Market type
            year: 年份 / Year
            
        Returns:
            List[Tuple[date, str]]: 节假日列表 [(日期, 名称)] / List of holidays
            
        Requirements: 6.3
        """
        holidays = []
        
        # 固定节假日 / Fixed holidays
        holiday_names = {
            MarketType.CN_STOCK: {
                (1, 1): "元旦 / New Year",
                (5, 1): "劳动节 / Labor Day",
                (10, 1): "国庆节 / National Day",
                (10, 2): "国庆节 / National Day",
                (10, 3): "国庆节 / National Day",
            },
            MarketType.US_STOCK: {
                (1, 1): "New Year's Day",
                (7, 4): "Independence Day",
                (12, 25): "Christmas Day",
            },
        }
        
        names = holiday_names.get(market_type, {})
        for (month, day), name in names.items():
            try:
                holiday_date = date(year, month, day)
                holidays.append((holiday_date, name))
            except ValueError:
                continue
        
        # 按日期排序 / Sort by date
        holidays.sort(key=lambda x: x[0])
        
        return holidays

    
    def convert_timezone(
        self,
        dt: datetime,
        market_type: MarketType,
        to_utc: bool = True,
    ) -> datetime:
        """
        时区转换 / Timezone conversion
        
        在市场本地时间和UTC之间转换
        Converts between market local time and UTC
        
        Args:
            dt: 日期时间 / Datetime
            market_type: 市场类型 / Market type
            to_utc: 是否转换为UTC / Whether to convert to UTC
            
        Returns:
            datetime: 转换后的日期时间 / Converted datetime
            
        Requirements: 6.4
        """
        market_tz_str = self.MARKET_TIMEZONES.get(market_type, "UTC")
        market_tz = timezone(market_tz_str)
        
        if to_utc:
            # 从市场时区转换为UTC / Convert from market timezone to UTC
            if dt.tzinfo is None:
                # 假设输入是市场本地时间 / Assume input is market local time
                dt = market_tz.localize(dt)
            return dt.astimezone(UTC)
        else:
            # 从UTC转换为市场时区 / Convert from UTC to market timezone
            if dt.tzinfo is None:
                dt = UTC.localize(dt)
            return dt.astimezone(market_tz)
    
    def get_next_trading_day(
        self,
        market_type: MarketType,
        from_date: date,
    ) -> date:
        """
        获取下一个交易日 / Get next trading day
        
        Args:
            market_type: 市场类型 / Market type
            from_date: 起始日期 / Start date
            
        Returns:
            date: 下一个交易日 / Next trading day
        """
        current = from_date + timedelta(days=1)
        max_days = 10  # 最多查找10天 / Max 10 days search
        
        for _ in range(max_days):
            if self.is_trading_day(market_type, current):
                return current
            current += timedelta(days=1)
        
        return current
    
    def get_prev_trading_day(
        self,
        market_type: MarketType,
        from_date: date,
    ) -> date:
        """
        获取上一个交易日 / Get previous trading day
        
        Args:
            market_type: 市场类型 / Market type
            from_date: 起始日期 / Start date
            
        Returns:
            date: 上一个交易日 / Previous trading day
        """
        current = from_date - timedelta(days=1)
        max_days = 10
        
        for _ in range(max_days):
            if self.is_trading_day(market_type, current):
                return current
            current -= timedelta(days=1)
        
        return current
    
    def is_market_open(
        self,
        market_type: MarketType,
        check_time: Optional[datetime] = None,
    ) -> bool:
        """
        检查市场是否开盘 / Check if market is open
        
        Args:
            market_type: 市场类型 / Market type
            check_time: 检查时间(UTC) / Time to check (UTC)
            
        Returns:
            bool: 是否开盘 / Whether market is open
        """
        if check_time is None:
            check_time = datetime.utcnow()
        
        # 加密货币24/7 / Crypto is 24/7
        if market_type == MarketType.CRYPTO:
            return True
        
        # 转换为市场本地时间 / Convert to market local time
        local_time = self.convert_timezone(check_time, market_type, to_utc=False)
        
        # 检查是否为交易日 / Check if trading day
        if not self.is_trading_day(market_type, local_time.date()):
            return False
        
        # 检查是否在交易时段内 / Check if within trading session
        sessions = self.get_sessions(market_type, local_time.date())
        current_time = local_time.time()
        
        for session in sessions:
            if session.session_type == SessionType.REGULAR:
                if session.start_time <= current_time <= session.end_time:
                    return True
        
        return False
    
    def get_trading_days_count(
        self,
        market_type: MarketType,
        start_date: date,
        end_date: date,
    ) -> int:
        """
        获取交易日数量 / Get trading days count
        
        Args:
            market_type: 市场类型 / Market type
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            int: 交易日数量 / Trading days count
        """
        return len(self.get_trading_days(market_type, start_date, end_date))
