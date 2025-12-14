"""
CSV数据源适配器 / CSV Data Source Adapter

从本地CSV文件读取行情数据，适合离线测试和自定义数据
Reads market data from local CSV files, suitable for offline testing and custom data

使用方法 / Usage:
    1. 将CSV文件放入 data/ 目录
    2. 文件命名: {symbol}.csv (如 000001.SZ.csv)
    3. CSV格式: date,open,high,low,close,volume
"""
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from pydantic import Field

from src.adapters.data.base import AdapterConfig, DataSourceAdapter
from src.adapters.data.registry import register_adapter


class CSVAdapterConfig(AdapterConfig):
    """
    CSV适配器配置 / CSV Adapter Configuration
    """
    # 数据目录 / Data directory
    data_dir: str = Field(
        default="data",
        description="CSV数据目录 / CSV data directory"
    )
    
    # 日期列名 / Date column name
    date_column: str = Field(
        default="date",
        description="日期列名 / Date column name"
    )
    
    # 日期格式 / Date format
    date_format: str = Field(
        default="%Y-%m-%d",
        description="日期格式 / Date format"
    )


@register_adapter("csv")
class CSVDataAdapter(DataSourceAdapter):
    """
    CSV数据源适配器 / CSV Data Source Adapter
    
    从本地CSV文件读取行情数据
    Reads market data from local CSV files
    
    使用示例 / Usage Example:
        config = CSVAdapterConfig(data_dir="data")
        adapter = CSVDataAdapter(config=config)
        
        async with adapter:
            df = await adapter.fetch_market_data(
                symbol="000001.SZ",
                start_date=datetime(2023, 1, 1),
                end_date=datetime(2023, 12, 31)
            )
    """
    
    name = "csv"
    description = "CSV数据源适配器，从本地文件读取数据 / CSV adapter for local file data"
    
    def __init__(self, config: Optional[CSVAdapterConfig] = None):
        """
        初始化CSV适配器 / Initialize CSV adapter
        """
        super().__init__(config or CSVAdapterConfig())
        self._data_cache: Dict[str, pd.DataFrame] = {}
    
    async def initialize(self) -> None:
        """
        初始化适配器 / Initialize adapter
        """
        await super().initialize()
        
        # 确保数据目录存在 / Ensure data directory exists
        data_path = Path(self.config.data_dir)
        data_path.mkdir(parents=True, exist_ok=True)
    
    async def fetch_market_data(
        self,
        symbol: str,
        start_date: datetime,
        end_date: datetime,
        interval: str = "1d"
    ) -> pd.DataFrame:
        """
        获取行情数据 / Fetch market data
        
        Args:
            symbol: 标的代码 / Symbol code
            start_date: 开始日期 / Start date
            end_date: 结束日期 / End date
            interval: 时间间隔 / Time interval
        
        Returns:
            pd.DataFrame: OHLCV数据 / OHLCV data
        """
        # 检查缓存 / Check cache
        if symbol in self._data_cache:
            df = self._data_cache[symbol]
        else:
            df = await self._load_csv(symbol)
            self._data_cache[symbol] = df
        
        if df.empty:
            return df
        
        # 过滤日期范围 / Filter date range
        mask = (df.index >= start_date) & (df.index <= end_date)
        return df.loc[mask].copy()
    
    async def _load_csv(self, symbol: str) -> pd.DataFrame:
        """
        加载CSV文件 / Load CSV file
        """
        # 尝试多种文件名格式 / Try multiple filename formats
        data_path = Path(self.config.data_dir)
        possible_files = [
            data_path / f"{symbol}.csv",
            data_path / f"{symbol.replace('.', '_')}.csv",
            data_path / f"{symbol.lower()}.csv",
        ]
        
        for file_path in possible_files:
            if file_path.exists():
                df = pd.read_csv(
                    file_path,
                    parse_dates=[self.config.date_column],
                    index_col=self.config.date_column
                )
                
                # 标准化列名 / Standardize column names
                df.columns = df.columns.str.lower()
                
                return df
        
        # 文件不存在，返回空DataFrame / File not found, return empty DataFrame
        return pd.DataFrame()
    
    async def get_symbols(self) -> List[str]:
        """
        获取可用标的列表 / Get available symbols
        """
        data_path = Path(self.config.data_dir)
        symbols = []
        
        for file_path in data_path.glob("*.csv"):
            symbol = file_path.stem
            symbols.append(symbol)
        
        return sorted(symbols)
    
    async def cleanup(self) -> None:
        """
        清理资源 / Cleanup resources
        """
        self._data_cache.clear()
        await super().cleanup()
