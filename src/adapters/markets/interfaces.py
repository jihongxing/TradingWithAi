"""
多市场适配器接口定义 / Multi-Market Adapter Interface Definitions

定义所有市场适配器、数据标准化器、成本模型等组件的抽象接口
Defines abstract interfaces for market adapters, data normalizers, cost models, etc.
"""

from abc import ABC, abstractmethod
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from src.adapters.markets.models import (
    MarketType,
    DataFrequency,
    OHLCVBar,
    MarketDepth,
    SymbolInfo,
    TradingSession,
    CostModelConfig,
    CostEstimate,
    DataQualityReport,
    DataLineageRecord,
)


class MarketAdapterInterface(ABC):
    """
    市场数据适配器接口 / Market Data Adapter Interface
    
    所有市场适配器必须实现此接口，提供统一的数据访问方式
    All market adapters must implement this interface for unified data access
    
    Requirements: 1.1, 1.3
    """
    
    @property
    @abstractmethod
    def market_type(self) -> MarketType:
        """
        获取市场类型 / Get market type
        
        Returns:
            MarketType: 市场类型 / Market type
        """
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """
        获取适配器名称 / Get adapter name
        
        Returns:
            str: 适配器名称 / Adapter name
        """
        pass
    
    @abstractmethod
    async def connect(self) -> bool:
        """
        建立连接 / Establish connection
        
        Returns:
            bool: 连接是否成功 / Whether connection succeeded
        """
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """
        断开连接 / Disconnect
        """
        pass
    
    @abstractmethod
    async def is_connected(self) -> bool:
        """
        检查连接状态 / Check connection status
        
        Returns:
            bool: 是否已连接 / Whether connected
        """
        pass
    
    @abstractmethod
    async def fetch_ohlcv(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        frequency: DataFrequency = DataFrequency.DAILY,
    ) -> List[OHLCVBar]:
        """
        获取OHLCV数据 / Fetch OHLCV data
        
        Args:
            symbol: 标的代码 / Symbol code
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            frequency: 数据频率 / Data frequency
            
        Returns:
            List[OHLCVBar]: OHLCV数据列表 / List of OHLCV bars
        """
        pass
    
    @abstractmethod
    async def fetch_depth(
        self,
        symbol: str,
        levels: int = 5,
    ) -> Optional[MarketDepth]:
        """
        获取市场深度数据 / Fetch market depth data
        
        Args:
            symbol: 标的代码 / Symbol code
            levels: 档位数量 / Number of levels
            
        Returns:
            Optional[MarketDepth]: 市场深度数据 / Market depth data
        """
        pass
    
    @abstractmethod
    async def get_symbol_info(self, symbol: str) -> Optional[SymbolInfo]:
        """
        获取标的信息 / Get symbol information
        
        Args:
            symbol: 标的代码 / Symbol code
            
        Returns:
            Optional[SymbolInfo]: 标的信息 / Symbol information
        """
        pass
    
    @abstractmethod
    async def list_symbols(
        self,
        exchange: Optional[str] = None,
        sector: Optional[str] = None,
    ) -> List[SymbolInfo]:
        """
        列出所有标的 / List all symbols
        
        Args:
            exchange: 交易所过滤 / Exchange filter
            sector: 行业过滤 / Sector filter
            
        Returns:
            List[SymbolInfo]: 标的列表 / List of symbols
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """
        健康检查 / Health check
        
        Returns:
            Dict[str, Any]: 健康状态信息 / Health status information
        """
        pass


class DataNormalizerInterface(ABC):
    """
    数据标准化器接口 / Data Normalizer Interface
    
    负责将不同市场的数据标准化为统一格式
    Responsible for normalizing data from different markets to unified format
    
    Requirements: 2.1, 2.2, 2.3, 2.4, 2.5
    """
    
    @abstractmethod
    def normalize_timezone(
        self,
        data: pd.DataFrame,
        source_tz: str,
        target_tz: str = "UTC",
    ) -> pd.DataFrame:
        """
        时区标准化 / Timezone normalization
        
        Args:
            data: 原始数据 / Raw data
            source_tz: 源时区 / Source timezone
            target_tz: 目标时区 / Target timezone
            
        Returns:
            pd.DataFrame: 标准化后的数据 / Normalized data
        """
        pass
    
    @abstractmethod
    def convert_currency(
        self,
        data: pd.DataFrame,
        source_currency: str,
        target_currency: str,
        exchange_rate: float,
    ) -> pd.DataFrame:
        """
        货币转换 / Currency conversion
        
        Args:
            data: 原始数据 / Raw data
            source_currency: 源货币 / Source currency
            target_currency: 目标货币 / Target currency
            exchange_rate: 汇率 / Exchange rate
            
        Returns:
            pd.DataFrame: 转换后的数据 / Converted data
        """
        pass
    
    @abstractmethod
    def standardize_volume(
        self,
        data: pd.DataFrame,
        lot_size: float = 1.0,
    ) -> pd.DataFrame:
        """
        成交量标准化 / Volume standardization
        
        Args:
            data: 原始数据 / Raw data
            lot_size: 手数大小 / Lot size
            
        Returns:
            pd.DataFrame: 标准化后的数据 / Normalized data
        """
        pass
    
    @abstractmethod
    def handle_missing_values(
        self,
        data: pd.DataFrame,
        strategy: str = "forward_fill",
    ) -> pd.DataFrame:
        """
        处理缺失值 / Handle missing values
        
        Args:
            data: 原始数据 / Raw data
            strategy: 处理策略 (forward_fill/interpolate/mark_nan) / Strategy
            
        Returns:
            pd.DataFrame: 处理后的数据 / Processed data
        """
        pass
    
    @abstractmethod
    def detect_outliers(
        self,
        data: pd.DataFrame,
        method: str = "zscore",
        threshold: float = 3.0,
    ) -> Tuple[pd.DataFrame, List[int]]:
        """
        异常值检测 / Outlier detection
        
        Args:
            data: 原始数据 / Raw data
            method: 检测方法 (zscore/iqr) / Detection method
            threshold: 阈值 / Threshold
            
        Returns:
            Tuple[pd.DataFrame, List[int]]: (标记后的数据, 异常索引) / (Marked data, outlier indices)
        """
        pass


class CostModelInterface(ABC):
    """
    成本模型接口 / Cost Model Interface
    
    定义交易成本计算的标准接口
    Defines standard interface for transaction cost calculation
    
    Requirements: 3.1, 3.2, 3.3, 3.4
    """
    
    @abstractmethod
    def calculate_commission(
        self,
        quantity: float,
        price: float,
        direction: str,
        config: CostModelConfig,
    ) -> float:
        """
        计算佣金 / Calculate commission
        
        Args:
            quantity: 交易数量 / Trade quantity
            price: 交易价格 / Trade price
            direction: 交易方向 (buy/sell) / Trade direction
            config: 成本模型配置 / Cost model configuration
            
        Returns:
            float: 佣金金额 / Commission amount
        """
        pass
    
    @abstractmethod
    def calculate_slippage(
        self,
        quantity: float,
        price: float,
        avg_volume: float,
        config: CostModelConfig,
    ) -> float:
        """
        计算滑点 / Calculate slippage
        
        Args:
            quantity: 交易数量 / Trade quantity
            price: 交易价格 / Trade price
            avg_volume: 平均成交量 / Average volume
            config: 成本模型配置 / Cost model configuration
            
        Returns:
            float: 滑点成本 / Slippage cost
        """
        pass
    
    @abstractmethod
    def calculate_market_impact(
        self,
        quantity: float,
        price: float,
        avg_volume: float,
        volatility: float,
        config: CostModelConfig,
    ) -> float:
        """
        计算市场冲击 / Calculate market impact
        
        Args:
            quantity: 交易数量 / Trade quantity
            price: 交易价格 / Trade price
            avg_volume: 平均成交量 / Average volume
            volatility: 波动率 / Volatility
            config: 成本模型配置 / Cost model configuration
            
        Returns:
            float: 市场冲击成本 / Market impact cost
        """
        pass
    
    @abstractmethod
    def estimate_total_cost(
        self,
        symbol: str,
        quantity: float,
        price: float,
        direction: str,
        config: CostModelConfig,
        avg_volume: Optional[float] = None,
        volatility: Optional[float] = None,
    ) -> CostEstimate:
        """
        估算总成本 / Estimate total cost
        
        Args:
            symbol: 标的代码 / Symbol code
            quantity: 交易数量 / Trade quantity
            price: 交易价格 / Trade price
            direction: 交易方向 / Trade direction
            config: 成本模型配置 / Cost model configuration
            avg_volume: 平均成交量 / Average volume
            volatility: 波动率 / Volatility
            
        Returns:
            CostEstimate: 成本估算结果 / Cost estimate result
        """
        pass


class MarketCalendarInterface(ABC):
    """
    市场日历接口 / Market Calendar Interface
    
    提供交易日、交易时段、节假日等查询功能
    Provides trading day, session, holiday query functions
    
    Requirements: 6.1, 6.2, 6.3, 6.4
    """
    
    @abstractmethod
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
        """
        pass
    
    @abstractmethod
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
        """
        pass
    
    @abstractmethod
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
        """
        pass
    
    @abstractmethod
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
        """
        pass
    
    @abstractmethod
    def convert_timezone(
        self,
        dt: datetime,
        market_type: MarketType,
        to_utc: bool = True,
    ) -> datetime:
        """
        时区转换 / Timezone conversion
        
        Args:
            dt: 日期时间 / Datetime
            market_type: 市场类型 / Market type
            to_utc: 是否转换为UTC / Whether to convert to UTC
            
        Returns:
            datetime: 转换后的日期时间 / Converted datetime
        """
        pass


class SymbolMapperInterface(ABC):
    """
    标的映射接口 / Symbol Mapper Interface
    
    处理不同数据源之间的标的代码映射
    Handles symbol code mapping between different data sources
    
    Requirements: 7.1, 7.2, 7.3, 7.4
    """
    
    @abstractmethod
    async def register_mapping(
        self,
        internal_symbol: str,
        external_symbol: str,
        source: str,
        market_type: MarketType,
    ) -> bool:
        """
        注册标的映射 / Register symbol mapping
        
        Args:
            internal_symbol: 内部标的代码 / Internal symbol code
            external_symbol: 外部标的代码 / External symbol code
            source: 数据源 / Data source
            market_type: 市场类型 / Market type
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        pass
    
    @abstractmethod
    async def to_external(
        self,
        internal_symbol: str,
        source: str,
        market_type: Optional[MarketType] = None,
    ) -> Optional[str]:
        """
        转换为外部代码 / Convert to external symbol
        
        Args:
            internal_symbol: 内部标的代码 / Internal symbol code
            source: 数据源 / Data source
            market_type: 市场类型 / Market type
            
        Returns:
            Optional[str]: 外部标的代码 / External symbol code
        """
        pass
    
    @abstractmethod
    async def to_internal(
        self,
        external_symbol: str,
        source: str,
        market_type: Optional[MarketType] = None,
    ) -> Optional[str]:
        """
        转换为内部代码 / Convert to internal symbol
        
        Args:
            external_symbol: 外部标的代码 / External symbol code
            source: 数据源 / Data source
            market_type: 市场类型 / Market type
            
        Returns:
            Optional[str]: 内部标的代码 / Internal symbol code
        """
        pass
    
    @abstractmethod
    async def fuzzy_match(
        self,
        query: str,
        market_type: Optional[MarketType] = None,
        limit: int = 10,
    ) -> List[Tuple[str, float]]:
        """
        模糊匹配 / Fuzzy match
        
        Args:
            query: 查询字符串 / Query string
            market_type: 市场类型 / Market type
            limit: 返回数量限制 / Result limit
            
        Returns:
            List[Tuple[str, float]]: 匹配结果 [(标的代码, 置信度)] / Match results
        """
        pass
    
    @abstractmethod
    async def disambiguate(
        self,
        symbol: str,
        exchange: Optional[str] = None,
        market_type: Optional[MarketType] = None,
    ) -> List[SymbolInfo]:
        """
        消歧义 / Disambiguate
        
        Args:
            symbol: 标的代码 / Symbol code
            exchange: 交易所 / Exchange
            market_type: 市场类型 / Market type
            
        Returns:
            List[SymbolInfo]: 可能的标的列表 / List of possible symbols
        """
        pass


class DataQualityMonitorInterface(ABC):
    """
    数据质量监控接口 / Data Quality Monitor Interface
    
    监控数据质量，检测异常并触发告警
    Monitors data quality, detects anomalies and triggers alerts
    
    Requirements: 8.1, 8.2, 8.3, 8.4
    """
    
    @abstractmethod
    async def check_quality(
        self,
        symbol: str,
        market_type: MarketType,
        data: pd.DataFrame,
    ) -> DataQualityReport:
        """
        检查数据质量 / Check data quality
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            data: 待检查数据 / Data to check
            
        Returns:
            DataQualityReport: 质量报告 / Quality report
        """
        pass
    
    @abstractmethod
    async def check_freshness(
        self,
        symbol: str,
        market_type: MarketType,
        last_update: datetime,
    ) -> Tuple[bool, Optional[str]]:
        """
        检查数据新鲜度 / Check data freshness
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            last_update: 最后更新时间 / Last update time
            
        Returns:
            Tuple[bool, Optional[str]]: (是否新鲜, 告警信息) / (Is fresh, alert message)
        """
        pass
    
    @abstractmethod
    async def get_quality_history(
        self,
        symbol: str,
        market_type: MarketType,
        start_date: date,
        end_date: date,
    ) -> List[DataQualityReport]:
        """
        获取质量历史 / Get quality history
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            List[DataQualityReport]: 质量报告列表 / List of quality reports
        """
        pass


class DataLineageInterface(ABC):
    """
    数据血缘接口 / Data Lineage Interface
    
    追踪数据来源和转换历史
    Tracks data source and transformation history
    
    Requirements: 10.1, 10.2, 10.3, 10.4
    """
    
    @abstractmethod
    async def record_lineage(
        self,
        record: DataLineageRecord,
    ) -> bool:
        """
        记录数据血缘 / Record data lineage
        
        Args:
            record: 血缘记录 / Lineage record
            
        Returns:
            bool: 是否成功 / Whether successful
        """
        pass
    
    @abstractmethod
    async def get_lineage(
        self,
        symbol: str,
        market_type: MarketType,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[DataLineageRecord]:
        """
        获取数据血缘 / Get data lineage
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            
        Returns:
            List[DataLineageRecord]: 血缘记录列表 / List of lineage records
        """
        pass
    
    @abstractmethod
    async def get_lineage_chain(
        self,
        record_id: str,
    ) -> List[DataLineageRecord]:
        """
        获取血缘链 / Get lineage chain
        
        Args:
            record_id: 记录ID / Record ID
            
        Returns:
            List[DataLineageRecord]: 血缘链 / Lineage chain
        """
        pass
    
    @abstractmethod
    async def export_audit(
        self,
        symbol: str,
        market_type: MarketType,
        format: str = "json",
    ) -> str:
        """
        导出审计数据 / Export audit data
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            format: 导出格式 (json/csv) / Export format
            
        Returns:
            str: 导出数据 / Exported data
        """
        pass
