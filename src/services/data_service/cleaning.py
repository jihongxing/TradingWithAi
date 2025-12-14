"""
数据清洗服务 / Data Cleaning Service
"""
import logging
from datetime import datetime
from typing import Dict, Any, Optional
import pandas as pd
import numpy as np
from src.services.data_service.exceptions import DataQualityError

logger = logging.getLogger(__name__)
DEFAULT_PRICE_JUMP_THRESHOLD = 0.10
DEFAULT_MISSING_RATE_THRESHOLD = 0.05
DEFAULT_ANOMALY_RATE_THRESHOLD = 0.01


class DataCleaningService:
    def __init__(self, price_jump_threshold: float = DEFAULT_PRICE_JUMP_THRESHOLD,
                 missing_rate_threshold: float = DEFAULT_MISSING_RATE_THRESHOLD,
                 anomaly_rate_threshold: float = DEFAULT_ANOMALY_RATE_THRESHOLD):
        self.price_jump_threshold = price_jump_threshold
        self.missing_rate_threshold = missing_rate_threshold
        self.anomaly_rate_threshold = anomaly_rate_threshold

    async def clean_data(self, df: pd.DataFrame, fill_missing: bool = True,
                         normalize_timestamps: bool = True, remove_anomalies: bool = False) -> pd.DataFrame:
        if df.empty:
            return df.copy()
        result = df.copy()
        if normalize_timestamps:
            result = await self.normalize_timestamps(result)
        if fill_missing:
            result = await self.fill_missing_values(result)
        anomalies = await self.detect_anomalies(result)
        if remove_anomalies and len(anomalies) > 0:
            result = result.drop(anomalies.index)
        return result

    async def fill_missing_values(self, df: pd.DataFrame, method: str = "ffill") -> pd.DataFrame:
        if df.empty:
            return df.copy()
        result = df.copy()
        numeric_cols = ["open", "high", "low", "close", "volume"]
        existing_cols = [col for col in numeric_cols if col in result.columns]
        if "symbol" in result.columns:
            for col in existing_cols:
                if method == "ffill":
                    result[col] = result.groupby("symbol")[col].ffill()
                result[col] = result.groupby("symbol")[col].bfill()
        else:
            for col in existing_cols:
                result[col] = result[col].ffill().bfill()
        return result

    async def detect_anomalies(self, df: pd.DataFrame, threshold: Optional[float] = None) -> pd.DataFrame:
        if df.empty or "close" not in df.columns:
            return pd.DataFrame()
        threshold = threshold or self.price_jump_threshold
        result = df.copy()
        if "symbol" in result.columns:
            result["price_change"] = result.groupby("symbol")["close"].pct_change().abs()
        else:
            result["price_change"] = result["close"].pct_change().abs()
        anomalies = result[result["price_change"] > threshold].copy()
        if "price_change" in anomalies.columns:
            anomalies = anomalies.drop(columns=["price_change"])
        return anomalies

    async def normalize_timestamps(self, df: pd.DataFrame, target_tz: str = "UTC") -> pd.DataFrame:
        if df.empty or "timestamp" not in df.columns:
            return df.copy()
        result = df.copy()
        if not pd.api.types.is_datetime64_any_dtype(result["timestamp"]):
            result["timestamp"] = pd.to_datetime(result["timestamp"])
        if result["timestamp"].dt.tz is None:
            result["timestamp"] = result["timestamp"].dt.tz_localize(target_tz)
        else:
            result["timestamp"] = result["timestamp"].dt.tz_convert(target_tz)
        return result

    async def validate_quality(self, df: pd.DataFrame, raise_on_failure: bool = False) -> Dict[str, Any]:
        if df.empty:
            return {"passed": True, "missing_rate": 0.0, "anomaly_rate": 0.0, "quality_score": 1.0, "issues": [], "row_count": 0}
        issues = []
        numeric_cols = ["open", "high", "low", "close", "volume"]
        existing_cols = [col for col in numeric_cols if col in df.columns]
        total_cells = len(df) * len(existing_cols)
        missing_cells = df[existing_cols].isna().sum().sum()
        missing_rate = missing_cells / total_cells if total_cells > 0 else 0.0
        if missing_rate > self.missing_rate_threshold:
            issues.append(f"Missing rate {missing_rate:.2%} exceeds threshold")
        anomalies = await self.detect_anomalies(df)
        anomaly_rate = len(anomalies) / len(df) if len(df) > 0 else 0.0
        if anomaly_rate > self.anomaly_rate_threshold:
            issues.append(f"Anomaly rate {anomaly_rate:.2%} exceeds threshold")
        quality_score = max(0.0, min(1.0, 1.0 - (0.5 * missing_rate + 0.5 * anomaly_rate)))
        passed = len(issues) == 0
        report = {"passed": passed, "missing_rate": missing_rate, "anomaly_rate": anomaly_rate,
                  "quality_score": quality_score, "issues": issues, "row_count": len(df), "anomaly_count": len(anomalies)}
        if not passed and raise_on_failure:
            raise DataQualityError("Data quality validation failed", quality_score=quality_score, issues=issues,
                                   missing_rate=missing_rate, anomaly_rate=anomaly_rate)
        return report

    async def get_quality_metrics(self, df: pd.DataFrame) -> Dict[str, float]:
        if df.empty:
            return {"completeness": 1.0, "consistency": 1.0, "validity": 1.0, "overall": 1.0}
        numeric_cols = ["open", "high", "low", "close", "volume"]
        existing_cols = [col for col in numeric_cols if col in df.columns]
        completeness = 1.0 - df[existing_cols].isna().mean().mean()
        consistency_checks = []
        if all(col in df.columns for col in ["high", "low"]):
            consistency_checks.append((df["high"] >= df["low"]).mean())
        consistency = np.mean(consistency_checks) if consistency_checks else 1.0
        validity_checks = []
        for col in ["open", "high", "low", "close"]:
            if col in df.columns:
                validity_checks.append((df[col] > 0).mean())
        validity = np.mean(validity_checks) if validity_checks else 1.0
        overall = (completeness + consistency + validity) / 3
        return {"completeness": float(completeness), "consistency": float(consistency),
                "validity": float(validity), "overall": float(overall)}
