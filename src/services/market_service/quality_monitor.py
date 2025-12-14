"""
数据质量监控服务 / Data Quality Monitor Service

提供数据质量检查、新鲜度监控、告警触发等功能
Provides data quality checking, freshness monitoring, and alert triggering

Requirements: 8.1, 8.2, 8.3, 8.4
"""

import logging
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from src.adapters.markets.interfaces import DataQualityMonitorInterface
from src.adapters.markets.models import (
    MarketType,
    DataQualityReport,
    QualityCheckType,
)
from src.services.market_service.repository import DataQualityRepository

logger = logging.getLogger(__name__)


class DataQualityMonitor(DataQualityMonitorInterface):
    """
    数据质量监控服务实现 / Data Quality Monitor Service Implementation
    
    监控数据质量，检测异常并触发告警
    Monitors data quality, detects anomalies and triggers alerts
    
    Requirements: 8.1, 8.2, 8.3, 8.4
    """
    
    # 新鲜度阈值(分钟) / Freshness thresholds (minutes)
    FRESHNESS_THRESHOLDS = {
        MarketType.CN_STOCK: 30,  # A股收盘后30分钟 / 30 min after CN market close
        MarketType.US_STOCK: 30,  # 美股收盘后30分钟 / 30 min after US market close
        MarketType.CRYPTO: 5,     # 加密货币5分钟 / 5 min for crypto
    }
    
    # 质量分数权重 / Quality score weights
    SCORE_WEIGHTS = {
        "completeness": 0.3,
        "consistency": 0.3,
        "timeliness": 0.2,
        "accuracy": 0.2,
    }
    
    def __init__(
        self,
        repository: Optional[DataQualityRepository] = None,
        alert_callback: Optional[callable] = None,
    ):
        """
        初始化质量监控服务 / Initialize quality monitor service
        
        Args:
            repository: 质量数据仓储 / Quality repository
            alert_callback: 告警回调函数 / Alert callback function
        """
        self._repository = repository
        self._alert_callback = alert_callback
    
    async def check_quality(
        self,
        symbol: str,
        market_type: MarketType,
        data: pd.DataFrame,
    ) -> DataQualityReport:
        """
        检查数据质量 / Check data quality
        
        执行完整性、一致性、时效性、准确性检查
        Performs completeness, consistency, timeliness, accuracy checks
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            data: 待检查数据 / Data to check
            
        Returns:
            DataQualityReport: 质量报告 / Quality report
            
        Requirements: 8.1
        """
        issues = []
        
        # 1. 完整性检查 / Completeness check
        completeness_score, completeness_issues = self._check_completeness(data)
        issues.extend(completeness_issues)
        
        # 2. 一致性检查 / Consistency check
        consistency_score, consistency_issues = self._check_consistency(data)
        issues.extend(consistency_issues)
        
        # 3. 时效性检查 / Timeliness check
        timeliness_score, timeliness_issues = self._check_timeliness(data, market_type)
        issues.extend(timeliness_issues)
        
        # 4. 准确性检查 / Accuracy check
        accuracy_score, accuracy_issues = self._check_accuracy(data)
        issues.extend(accuracy_issues)
        
        # 计算综合分数 / Calculate overall score
        overall_score = (
            self.SCORE_WEIGHTS["completeness"] * completeness_score +
            self.SCORE_WEIGHTS["consistency"] * consistency_score +
            self.SCORE_WEIGHTS["timeliness"] * timeliness_score +
            self.SCORE_WEIGHTS["accuracy"] * accuracy_score
        )
        
        # 统计数据 / Statistics
        total_records = len(data)
        missing_records = data.isna().any(axis=1).sum()
        outlier_records = len(self._detect_outliers(data))
        
        # 构建报告 / Build report
        report = DataQualityReport(
            symbol=symbol,
            market_type=market_type,
            completeness_score=completeness_score,
            consistency_score=consistency_score,
            timeliness_score=timeliness_score,
            accuracy_score=accuracy_score,
            overall_score=overall_score,
            total_records=total_records,
            missing_records=missing_records,
            outlier_records=outlier_records,
            issues=issues,
        )
        
        # 保存报告 / Save report
        if self._repository:
            await self._repository.create(
                symbol=symbol,
                market_type=market_type,
                completeness_score=completeness_score,
                consistency_score=consistency_score,
                timeliness_score=timeliness_score,
                accuracy_score=accuracy_score,
                overall_score=overall_score,
                total_records=total_records,
                missing_records=missing_records,
                outlier_records=outlier_records,
                issues=issues,
            )
        
        # 触发告警 / Trigger alerts
        if overall_score < 0.7:
            await self._trigger_alert(symbol, market_type, report)
        
        return report
    
    def _check_completeness(
        self,
        data: pd.DataFrame,
    ) -> Tuple[float, List[Dict[str, Any]]]:
        """
        完整性检查 / Completeness check
        
        检查缺失值比例
        Checks missing value ratio
        """
        issues = []
        
        if data.empty:
            return 0.0, [{"type": "completeness", "message": "Empty dataset"}]
        
        # 计算缺失率 / Calculate missing rate
        total_cells = data.size
        missing_cells = data.isna().sum().sum()
        missing_rate = missing_cells / total_cells if total_cells > 0 else 0
        
        score = 1.0 - missing_rate
        
        # 检查必要列 / Check required columns
        required_cols = ["open", "high", "low", "close", "volume"]
        for col in required_cols:
            if col in data.columns:
                col_missing = data[col].isna().sum()
                if col_missing > 0:
                    issues.append({
                        "type": "completeness",
                        "column": col,
                        "message": f"Missing {col_missing} values in {col}",
                        "severity": "warning" if col_missing / len(data) < 0.1 else "error",
                    })
        
        return score, issues
    
    def _check_consistency(
        self,
        data: pd.DataFrame,
    ) -> Tuple[float, List[Dict[str, Any]]]:
        """
        一致性检查 / Consistency check
        
        检查OHLC数据逻辑一致性
        Checks OHLC data logical consistency
        """
        issues = []
        inconsistent_count = 0
        
        if data.empty:
            return 1.0, []
        
        # 检查OHLC关系 / Check OHLC relationships
        if all(col in data.columns for col in ["open", "high", "low", "close"]):
            # high >= low
            invalid_hl = (data["high"] < data["low"]).sum()
            if invalid_hl > 0:
                issues.append({
                    "type": "consistency",
                    "message": f"High < Low in {invalid_hl} records",
                    "severity": "error",
                })
                inconsistent_count += invalid_hl
            
            # high >= open, close
            invalid_ho = (data["high"] < data["open"]).sum()
            invalid_hc = (data["high"] < data["close"]).sum()
            if invalid_ho > 0 or invalid_hc > 0:
                issues.append({
                    "type": "consistency",
                    "message": f"High < Open/Close in {invalid_ho + invalid_hc} records",
                    "severity": "error",
                })
                inconsistent_count += invalid_ho + invalid_hc
            
            # low <= open, close
            invalid_lo = (data["low"] > data["open"]).sum()
            invalid_lc = (data["low"] > data["close"]).sum()
            if invalid_lo > 0 or invalid_lc > 0:
                issues.append({
                    "type": "consistency",
                    "message": f"Low > Open/Close in {invalid_lo + invalid_lc} records",
                    "severity": "error",
                })
                inconsistent_count += invalid_lo + invalid_lc
        
        # 检查成交量非负 / Check volume non-negative
        if "volume" in data.columns:
            negative_vol = (data["volume"] < 0).sum()
            if negative_vol > 0:
                issues.append({
                    "type": "consistency",
                    "message": f"Negative volume in {negative_vol} records",
                    "severity": "error",
                })
                inconsistent_count += negative_vol
        
        score = 1.0 - (inconsistent_count / len(data)) if len(data) > 0 else 1.0
        return max(0.0, score), issues
    
    def _check_timeliness(
        self,
        data: pd.DataFrame,
        market_type: MarketType,
    ) -> Tuple[float, List[Dict[str, Any]]]:
        """
        时效性检查 / Timeliness check
        
        检查数据是否及时更新
        Checks if data is timely updated
        """
        issues = []
        
        if data.empty:
            return 0.0, [{"type": "timeliness", "message": "No data to check"}]
        
        # 获取最新数据时间 / Get latest data time
        time_col = None
        for col in ["timestamp", "datetime", "date", "time"]:
            if col in data.columns:
                time_col = col
                break
        
        if time_col is None and isinstance(data.index, pd.DatetimeIndex):
            latest_time = data.index.max()
        elif time_col:
            latest_time = pd.to_datetime(data[time_col]).max()
        else:
            return 1.0, []  # 无法检查 / Cannot check
        
        # 计算延迟 / Calculate delay
        now = datetime.utcnow()
        if hasattr(latest_time, 'to_pydatetime'):
            latest_time = latest_time.to_pydatetime()
        
        if latest_time.tzinfo:
            latest_time = latest_time.replace(tzinfo=None)
        
        delay_minutes = (now - latest_time).total_seconds() / 60
        threshold = self.FRESHNESS_THRESHOLDS.get(market_type, 60)
        
        if delay_minutes > threshold:
            issues.append({
                "type": "timeliness",
                "message": f"Data is {delay_minutes:.0f} minutes old (threshold: {threshold})",
                "severity": "warning" if delay_minutes < threshold * 2 else "error",
            })
        
        # 计算分数 / Calculate score
        score = max(0.0, 1.0 - (delay_minutes / (threshold * 3)))
        return score, issues
    
    def _check_accuracy(
        self,
        data: pd.DataFrame,
    ) -> Tuple[float, List[Dict[str, Any]]]:
        """
        准确性检查 / Accuracy check
        
        检查异常值和数据范围
        Checks outliers and data ranges
        """
        issues = []
        outlier_count = 0
        
        if data.empty:
            return 1.0, []
        
        # 检测异常值 / Detect outliers
        outliers = self._detect_outliers(data)
        outlier_count = len(outliers)
        
        if outlier_count > 0:
            outlier_rate = outlier_count / len(data)
            issues.append({
                "type": "accuracy",
                "message": f"Found {outlier_count} outliers ({outlier_rate:.1%})",
                "severity": "warning" if outlier_rate < 0.05 else "error",
            })
        
        # 检查价格为零 / Check zero prices
        price_cols = ["open", "high", "low", "close"]
        for col in price_cols:
            if col in data.columns:
                zero_count = (data[col] == 0).sum()
                if zero_count > 0:
                    issues.append({
                        "type": "accuracy",
                        "message": f"Zero {col} in {zero_count} records",
                        "severity": "error",
                    })
        
        score = 1.0 - (outlier_count / len(data)) if len(data) > 0 else 1.0
        return max(0.0, score), issues
    
    def _detect_outliers(self, data: pd.DataFrame) -> List[int]:
        """
        检测异常值 / Detect outliers
        """
        outliers = []
        
        if "close" in data.columns:
            close = data["close"].dropna()
            if len(close) > 3:
                mean = close.mean()
                std = close.std()
                if std > 0:
                    z_scores = abs((close - mean) / std)
                    outliers = list(close.index[z_scores > 3])
        
        return outliers

    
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
            
        Requirements: 8.2
        """
        threshold = self.FRESHNESS_THRESHOLDS.get(market_type, 60)
        now = datetime.utcnow()
        
        if last_update.tzinfo:
            last_update = last_update.replace(tzinfo=None)
        
        delay_minutes = (now - last_update).total_seconds() / 60
        
        if delay_minutes > threshold:
            alert_msg = (
                f"Data for {symbol} is stale: "
                f"last update {delay_minutes:.0f} minutes ago "
                f"(threshold: {threshold} minutes)"
            )
            
            # 触发告警 / Trigger alert
            if self._alert_callback:
                await self._alert_callback(symbol, market_type, alert_msg)
            
            return False, alert_msg
        
        return True, None
    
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
            
        Requirements: 8.4
        """
        if not self._repository:
            return []
        
        start_dt = datetime.combine(start_date, datetime.min.time())
        end_dt = datetime.combine(end_date, datetime.max.time())
        
        records = await self._repository.get_history(symbol, market_type, start_dt, end_dt)
        
        reports = []
        for record in records:
            reports.append(DataQualityReport(
                symbol=record["symbol"],
                market_type=MarketType(record["market_type"]),
                check_time=record["check_time"],
                completeness_score=record["completeness_score"],
                consistency_score=record["consistency_score"],
                timeliness_score=record["timeliness_score"],
                accuracy_score=record["accuracy_score"],
                overall_score=record["overall_score"],
                total_records=record["total_records"],
                missing_records=record["missing_records"],
                outlier_records=record["outlier_records"],
                issues=record["issues"],
            ))
        
        return reports
    
    async def _trigger_alert(
        self,
        symbol: str,
        market_type: MarketType,
        report: DataQualityReport,
    ) -> None:
        """
        触发告警 / Trigger alert
        
        Args:
            symbol: 标的代码 / Symbol code
            market_type: 市场类型 / Market type
            report: 质量报告 / Quality report
            
        Requirements: 8.3
        """
        alert_msg = (
            f"Data quality alert for {symbol} ({market_type.value}): "
            f"Overall score {report.overall_score:.2f} "
            f"(completeness: {report.completeness_score:.2f}, "
            f"consistency: {report.consistency_score:.2f}, "
            f"timeliness: {report.timeliness_score:.2f}, "
            f"accuracy: {report.accuracy_score:.2f})"
        )
        
        logger.warning(alert_msg)
        
        if self._alert_callback:
            await self._alert_callback(symbol, market_type, alert_msg)
    
    async def get_quality_summary(
        self,
        market_type: MarketType,
        check_date: Optional[date] = None,
    ) -> Dict[str, Any]:
        """
        获取质量汇总 / Get quality summary
        
        Args:
            market_type: 市场类型 / Market type
            check_date: 检查日期 / Check date
            
        Returns:
            Dict[str, Any]: 质量汇总 / Quality summary
        """
        if check_date is None:
            check_date = date.today()
        
        # 这里应该从数据库聚合查询 / Should aggregate from database
        return {
            "market_type": market_type.value,
            "check_date": check_date.isoformat(),
            "avg_overall_score": 0.0,
            "symbols_checked": 0,
            "alerts_triggered": 0,
        }
