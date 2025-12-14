# -*- coding: utf-8 -*-
"""
数据统计计算器
Data statistics calculator

计算数据集的统计摘要
Calculates statistical summary of datasets
"""
from datetime import datetime
from typing import List

import pandas as pd

from src.ui.streamlit.models import DataStatistics


def calculate_data_statistics(
    df: pd.DataFrame,
    symbol_column: str = "symbol"
) -> DataStatistics:
    """
    计算数据统计摘要
    Calculate data statistics summary
    
    Args:
        df: 数据DataFrame / Data DataFrame
        symbol_column: 标的代码列名 / Symbol column name
        
    Returns:
        DataStatistics: 数据统计摘要 / Data statistics summary
    """
    if df.empty:
        return DataStatistics(
            record_count=0,
            start_date=datetime.now(),
            end_date=datetime.now(),
            missing_ratio=0.0,
            symbols=[]
        )
    
    # 记录数 / Record count
    record_count = len(df)
    
    # 时间范围 / Time range
    if "timestamp" in df.columns:
        timestamps = pd.to_datetime(df["timestamp"])
        start_date = timestamps.min().to_pydatetime()
        end_date = timestamps.max().to_pydatetime()
    elif isinstance(df.index, pd.DatetimeIndex):
        start_date = df.index.min().to_pydatetime()
        end_date = df.index.max().to_pydatetime()
    else:
        start_date = datetime.now()
        end_date = datetime.now()
    
    # 缺失值比例 / Missing ratio
    total_cells = df.size
    missing_cells = df.isna().sum().sum()
    missing_ratio = missing_cells / total_cells if total_cells > 0 else 0.0
    
    # 标的列表 / Symbol list
    symbols: List[str] = []
    if symbol_column in df.columns:
        symbols = df[symbol_column].unique().tolist()
    
    return DataStatistics(
        record_count=record_count,
        start_date=start_date,
        end_date=end_date,
        missing_ratio=missing_ratio,
        symbols=symbols
    )


def calculate_ohlcv_statistics(df: pd.DataFrame) -> dict:
    """
    计算OHLCV数据的详细统计
    Calculate detailed statistics for OHLCV data
    
    Args:
        df: OHLCV数据DataFrame / OHLCV data DataFrame
        
    Returns:
        dict: 详细统计信息 / Detailed statistics
    """
    stats = {}
    
    if df.empty:
        return stats
    
    # 价格统计 / Price statistics
    if "close" in df.columns:
        stats["price_mean"] = df["close"].mean()
        stats["price_std"] = df["close"].std()
        stats["price_min"] = df["close"].min()
        stats["price_max"] = df["close"].max()
    
    # 成交量统计 / Volume statistics
    if "volume" in df.columns:
        stats["volume_mean"] = df["volume"].mean()
        stats["volume_total"] = df["volume"].sum()
    
    # 收益率统计 / Return statistics
    if "close" in df.columns:
        returns = df["close"].pct_change().dropna()
        if len(returns) > 0:
            stats["return_mean"] = returns.mean()
            stats["return_std"] = returns.std()
            stats["return_min"] = returns.min()
            stats["return_max"] = returns.max()
    
    return stats
