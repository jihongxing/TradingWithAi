"""
数据标准化服务 / Data Normalizer Service

提供时区转换、货币转换、成交量标准化、缺失值处理、异常值检测等功能
Provides timezone conversion, currency conversion, volume standardization,
missing value handling, and outlier detection

Requirements: 2.1, 2.2, 2.3, 2.4, 2.5
"""

import logging
from datetime import datetime
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd
from pytz import timezone, UTC

from src.adapters.markets.interfaces import DataNormalizerInterface

logger = logging.getLogger(__name__)


class DataNormalizer(DataNormalizerInterface):
    """
    数据标准化器实现 / Data Normalizer Implementation
    
    将不同市场的数据标准化为统一格式
    Normalizes data from different markets to unified format
    
    Requirements: 2.1, 2.2, 2.3, 2.4, 2.5
    """
    
    # 市场时区映射 / Market timezone mapping
    MARKET_TIMEZONES = {
        "cn_stock": "Asia/Shanghai",
        "us_stock": "America/New_York",
        "hk_stock": "Asia/Hong_Kong",
        "crypto": "UTC",
        "forex": "UTC",
        "futures": "Asia/Shanghai",
    }
    
    def normalize_timezone(
        self,
        data: pd.DataFrame,
        source_tz: str,
        target_tz: str = "UTC",
    ) -> pd.DataFrame:
        """
        时区标准化 / Timezone normalization
        
        将数据从源时区转换为目标时区，处理夏令时转换
        Converts data from source timezone to target timezone, handles DST
        
        Args:
            data: 原始数据(需包含timestamp列) / Raw data with timestamp column
            source_tz: 源时区 / Source timezone
            target_tz: 目标时区 / Target timezone
            
        Returns:
            pd.DataFrame: 标准化后的数据 / Normalized data
            
        Requirements: 2.1
        """
        if data.empty:
            return data
        
        result = data.copy()
        
        # 确定时间列 / Determine timestamp column
        time_col = None
        for col in ["timestamp", "datetime", "date", "time"]:
            if col in result.columns:
                time_col = col
                break
        
        if time_col is None and isinstance(result.index, pd.DatetimeIndex):
            # 使用索引作为时间 / Use index as timestamp
            result.index = self._convert_timezone(result.index, source_tz, target_tz)
        elif time_col:
            # 转换时间列 / Convert timestamp column
            result[time_col] = self._convert_timezone(
                pd.to_datetime(result[time_col]), source_tz, target_tz
            )
        
        return result
    
    def _convert_timezone(
        self,
        timestamps: pd.DatetimeIndex,
        source_tz: str,
        target_tz: str,
    ) -> pd.DatetimeIndex:
        """
        转换时区 / Convert timezone
        
        Args:
            timestamps: 时间戳序列 / Timestamp series
            source_tz: 源时区 / Source timezone
            target_tz: 目标时区 / Target timezone
            
        Returns:
            pd.DatetimeIndex: 转换后的时间戳 / Converted timestamps
        """
        try:
            # 如果没有时区信息，先添加源时区 / Add source tz if not present
            if timestamps.tz is None:
                timestamps = timestamps.tz_localize(source_tz, ambiguous="NaT", nonexistent="NaT")
            
            # 转换到目标时区 / Convert to target timezone
            return timestamps.tz_convert(target_tz)
            
        except Exception as e:
            logger.warning(f"Timezone conversion failed: {e}")
            return timestamps
    
    def convert_currency(
        self,
        data: pd.DataFrame,
        source_currency: str,
        target_currency: str,
        exchange_rate: float,
    ) -> pd.DataFrame:
        """
        货币转换 / Currency conversion
        
        将价格数据从源货币转换为目标货币
        Converts price data from source currency to target currency
        
        Args:
            data: 原始数据 / Raw data
            source_currency: 源货币 / Source currency
            target_currency: 目标货币 / Target currency
            exchange_rate: 汇率(目标/源) / Exchange rate (target/source)
            
        Returns:
            pd.DataFrame: 转换后的数据 / Converted data
            
        Requirements: 2.2
        """
        if data.empty or exchange_rate <= 0:
            return data
        
        result = data.copy()
        
        # 价格相关列 / Price-related columns
        price_columns = ["open", "high", "low", "close", "price", "turnover", "amount"]
        
        for col in price_columns:
            if col in result.columns:
                result[col] = result[col] * exchange_rate
        
        # 添加货币转换元数据 / Add currency conversion metadata
        result.attrs["source_currency"] = source_currency
        result.attrs["target_currency"] = target_currency
        result.attrs["exchange_rate"] = exchange_rate
        
        logger.debug(f"Converted {source_currency} to {target_currency} with rate {exchange_rate}")
        
        return result
    
    def standardize_volume(
        self,
        data: pd.DataFrame,
        lot_size: float = 1.0,
    ) -> pd.DataFrame:
        """
        成交量标准化 / Volume standardization
        
        将成交量转换为标准单位(股/手)
        Converts volume to standard units (shares/lots)
        
        Args:
            data: 原始数据 / Raw data
            lot_size: 手数大小(如A股100股=1手) / Lot size
            
        Returns:
            pd.DataFrame: 标准化后的数据 / Normalized data
            
        Requirements: 2.3
        """
        if data.empty or lot_size <= 0:
            return data
        
        result = data.copy()
        
        # 成交量相关列 / Volume-related columns
        volume_columns = ["volume", "vol", "qty", "quantity"]
        
        for col in volume_columns:
            if col in result.columns:
                # 转换为股数(如果原始是手数) / Convert to shares
                result[col] = result[col] * lot_size
        
        # 添加标准化元数据 / Add standardization metadata
        result.attrs["lot_size"] = lot_size
        result.attrs["volume_unit"] = "shares"
        
        return result

    
    def handle_missing_values(
        self,
        data: pd.DataFrame,
        strategy: str = "forward_fill",
    ) -> pd.DataFrame:
        """
        处理缺失值 / Handle missing values
        
        支持多种缺失值处理策略
        Supports multiple missing value handling strategies
        
        Args:
            data: 原始数据 / Raw data
            strategy: 处理策略 / Strategy
                - forward_fill: 前向填充 / Forward fill
                - backward_fill: 后向填充 / Backward fill
                - interpolate: 线性插值 / Linear interpolation
                - mark_nan: 标记为NaN / Mark as NaN
                - drop: 删除缺失行 / Drop missing rows
                - mean: 均值填充 / Mean fill
                - median: 中位数填充 / Median fill
            
        Returns:
            pd.DataFrame: 处理后的数据 / Processed data
            
        Requirements: 2.4
        """
        if data.empty:
            return data
        
        result = data.copy()
        
        # 记录原始缺失数量 / Record original missing count
        original_missing = result.isna().sum().sum()
        
        if strategy == "forward_fill":
            result = result.ffill()
        elif strategy == "backward_fill":
            result = result.bfill()
        elif strategy == "interpolate":
            # 对数值列进行线性插值 / Linear interpolation for numeric columns
            numeric_cols = result.select_dtypes(include=[np.number]).columns
            result[numeric_cols] = result[numeric_cols].interpolate(method="linear")
        elif strategy == "mark_nan":
            # 保持NaN不变 / Keep NaN as is
            pass
        elif strategy == "drop":
            result = result.dropna()
        elif strategy == "mean":
            numeric_cols = result.select_dtypes(include=[np.number]).columns
            result[numeric_cols] = result[numeric_cols].fillna(result[numeric_cols].mean())
        elif strategy == "median":
            numeric_cols = result.select_dtypes(include=[np.number]).columns
            result[numeric_cols] = result[numeric_cols].fillna(result[numeric_cols].median())
        else:
            logger.warning(f"Unknown strategy: {strategy}, using forward_fill")
            result = result.ffill()
        
        # 记录处理后缺失数量 / Record processed missing count
        final_missing = result.isna().sum().sum()
        
        logger.debug(
            f"Missing value handling: {original_missing} -> {final_missing} "
            f"(strategy: {strategy})"
        )
        
        # 添加处理元数据 / Add processing metadata
        result.attrs["missing_strategy"] = strategy
        result.attrs["original_missing"] = original_missing
        result.attrs["final_missing"] = final_missing
        
        return result
    
    def detect_outliers(
        self,
        data: pd.DataFrame,
        method: str = "zscore",
        threshold: float = 3.0,
    ) -> Tuple[pd.DataFrame, List[int]]:
        """
        异常值检测 / Outlier detection
        
        检测数据中的异常值并标记
        Detects and marks outliers in data
        
        Args:
            data: 原始数据 / Raw data
            method: 检测方法 / Detection method
                - zscore: Z分数方法 / Z-score method
                - iqr: 四分位距方法 / IQR method
                - mad: 中位数绝对偏差 / Median Absolute Deviation
            threshold: 阈值 / Threshold
                - zscore: 标准差倍数(默认3) / Standard deviation multiplier
                - iqr: IQR倍数(默认1.5) / IQR multiplier
                - mad: MAD倍数(默认3) / MAD multiplier
            
        Returns:
            Tuple[pd.DataFrame, List[int]]: (标记后的数据, 异常索引) / (Marked data, outlier indices)
            
        Requirements: 2.5
        """
        if data.empty:
            return data, []
        
        result = data.copy()
        outlier_indices = []
        
        # 获取数值列 / Get numeric columns
        numeric_cols = result.select_dtypes(include=[np.number]).columns
        
        # 价格相关列优先检测 / Prioritize price-related columns
        price_cols = [c for c in ["close", "high", "low", "open", "price"] if c in numeric_cols]
        cols_to_check = price_cols if price_cols else list(numeric_cols)
        
        for col in cols_to_check:
            col_data = result[col].dropna()
            
            if len(col_data) < 3:
                continue
            
            if method == "zscore":
                outliers = self._detect_zscore_outliers(col_data, threshold)
            elif method == "iqr":
                outliers = self._detect_iqr_outliers(col_data, threshold)
            elif method == "mad":
                outliers = self._detect_mad_outliers(col_data, threshold)
            else:
                logger.warning(f"Unknown method: {method}, using zscore")
                outliers = self._detect_zscore_outliers(col_data, threshold)
            
            outlier_indices.extend(outliers)
        
        # 去重 / Remove duplicates
        outlier_indices = list(set(outlier_indices))
        
        # 添加异常标记列 / Add outlier flag column
        result["_is_outlier"] = False
        if outlier_indices:
            result.loc[result.index.isin(outlier_indices), "_is_outlier"] = True
        
        logger.debug(f"Detected {len(outlier_indices)} outliers using {method} method")
        
        return result, outlier_indices
    
    def _detect_zscore_outliers(
        self,
        data: pd.Series,
        threshold: float,
    ) -> List[int]:
        """
        Z分数异常检测 / Z-score outlier detection
        """
        mean = data.mean()
        std = data.std()
        
        if std == 0:
            return []
        
        z_scores = np.abs((data - mean) / std)
        return list(data.index[z_scores > threshold])
    
    def _detect_iqr_outliers(
        self,
        data: pd.Series,
        threshold: float,
    ) -> List[int]:
        """
        IQR异常检测 / IQR outlier detection
        """
        q1 = data.quantile(0.25)
        q3 = data.quantile(0.75)
        iqr = q3 - q1
        
        lower_bound = q1 - threshold * iqr
        upper_bound = q3 + threshold * iqr
        
        return list(data.index[(data < lower_bound) | (data > upper_bound)])
    
    def _detect_mad_outliers(
        self,
        data: pd.Series,
        threshold: float,
    ) -> List[int]:
        """
        MAD异常检测 / MAD outlier detection
        """
        median = data.median()
        mad = np.median(np.abs(data - median))
        
        if mad == 0:
            return []
        
        # 使用常数1.4826使MAD与标准差可比 / Use constant to make MAD comparable to std
        modified_z_scores = 0.6745 * (data - median) / mad
        return list(data.index[np.abs(modified_z_scores) > threshold])
    
    def normalize_ohlcv(
        self,
        data: pd.DataFrame,
        source_tz: str,
        target_tz: str = "UTC",
        lot_size: float = 1.0,
        missing_strategy: str = "forward_fill",
        detect_outliers: bool = True,
    ) -> Tuple[pd.DataFrame, List[int]]:
        """
        完整的OHLCV数据标准化 / Complete OHLCV data normalization
        
        组合所有标准化步骤
        Combines all normalization steps
        
        Args:
            data: 原始OHLCV数据 / Raw OHLCV data
            source_tz: 源时区 / Source timezone
            target_tz: 目标时区 / Target timezone
            lot_size: 手数大小 / Lot size
            missing_strategy: 缺失值处理策略 / Missing value strategy
            detect_outliers: 是否检测异常值 / Whether to detect outliers
            
        Returns:
            Tuple[pd.DataFrame, List[int]]: (标准化数据, 异常索引) / (Normalized data, outlier indices)
        """
        # 1. 时区标准化 / Timezone normalization
        result = self.normalize_timezone(data, source_tz, target_tz)
        
        # 2. 成交量标准化 / Volume standardization
        result = self.standardize_volume(result, lot_size)
        
        # 3. 缺失值处理 / Missing value handling
        result = self.handle_missing_values(result, missing_strategy)
        
        # 4. 异常值检测 / Outlier detection
        outlier_indices = []
        if detect_outliers:
            result, outlier_indices = self.detect_outliers(result)
        
        return result, outlier_indices
