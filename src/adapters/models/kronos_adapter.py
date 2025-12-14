"""
Kronos金融时序预测模型适配器 / Kronos Financial Time Series Prediction Model Adapter

封装Kronos模型的预测功能，提供统一的模型服务接口
Wraps Kronos model prediction functionality, provides unified model service interface
"""

import asyncio
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union, TYPE_CHECKING

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field

from src.core.exceptions import QuantPlatformError

# 延迟导入torch，避免启动时依赖问题 / Lazy import torch to avoid startup dependency issues
if TYPE_CHECKING:
    import torch


class KronosError(QuantPlatformError):
    """Kronos模型异常 / Kronos model error"""
    pass


def _get_default_device() -> str:
    """
    获取默认计算设备 / Get default compute device
    """
    try:
        import torch
        return "cuda:0" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


class KronosConfig(BaseModel):
    """
    Kronos适配器配置 / Kronos Adapter Configuration
    """
    # 模型配置 / Model configuration
    tokenizer_name: str = Field(
        default="NeoQuasar/Kronos-Tokenizer-base",
        description="Tokenizer模型名称 / Tokenizer model name"
    )
    model_name: str = Field(
        default="NeoQuasar/Kronos-small",
        description="预测模型名称 / Prediction model name"
    )
    
    # 设备配置 / Device configuration
    device: str = Field(
        default_factory=_get_default_device,
        description="计算设备 / Compute device"
    )
    
    # 预测参数 / Prediction parameters
    max_context: int = Field(default=512, ge=64, description="最大上下文长度 / Max context length")
    clip_value: float = Field(default=5.0, gt=0, description="数据裁剪值 / Data clip value")
    default_temperature: float = Field(default=1.0, gt=0, description="默认采样温度 / Default sampling temperature")
    default_top_p: float = Field(default=0.9, gt=0, le=1, description="默认Top-P采样 / Default Top-P sampling")
    default_sample_count: int = Field(default=5, ge=1, description="默认采样次数 / Default sample count")
    
    # 缓存配置 / Cache configuration
    enable_cache: bool = Field(default=True, description="启用预测缓存 / Enable prediction cache")
    cache_ttl_seconds: int = Field(default=3600, description="缓存过期时间(秒) / Cache TTL in seconds")
    
    # Mock模式 / Mock mode
    mock_mode: bool = Field(default=False, description="模拟模式 / Mock mode")


class PredictionResult(BaseModel):
    """
    预测结果 / Prediction Result
    """
    symbol: str = Field(..., description="标的代码 / Symbol code")
    predictions: List[Dict[str, float]] = Field(..., description="预测数据 / Prediction data")
    timestamps: List[datetime] = Field(..., description="预测时间戳 / Prediction timestamps")
    confidence: float = Field(default=0.0, description="预测置信度 / Prediction confidence")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据 / Metadata")
    
    # 预测统计 / Prediction statistics
    pred_len: int = Field(..., description="预测长度 / Prediction length")
    lookback_len: int = Field(..., description="回看长度 / Lookback length")
    model_name: str = Field(default="", description="模型名称 / Model name")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")


class KronosAdapter:
    """
    Kronos模型适配器 / Kronos Model Adapter
    
    封装Kronos金融时序预测模型，提供价格和趋势预测能力
    Wraps Kronos financial time series prediction model, provides price and trend prediction
    
    使用示例 / Usage Example:
        config = KronosConfig(device="cuda:0")
        adapter = KronosAdapter(config=config)
        await adapter.initialize()
        
        # 预测未来价格 / Predict future prices
        result = await adapter.predict(
            df=historical_data,
            x_timestamp=historical_timestamps,
            y_timestamp=future_timestamps,
            pred_len=30
        )
    """
    
    # 价格列 / Price columns
    PRICE_COLS = ["open", "high", "low", "close"]
    VOL_COL = "volume"
    AMT_COL = "amount"
    TIME_COLS = ["minute", "hour", "weekday", "day", "month"]
    
    def __init__(self, config: Optional[KronosConfig] = None):
        """
        初始化Kronos适配器 / Initialize Kronos adapter
        
        Args:
            config: 适配器配置 / Adapter configuration
        """
        self.config = config or KronosConfig()
        self._tokenizer = None
        self._model = None
        self._predictor = None
        self._initialized = False
        self._cache: Dict[str, Tuple[PredictionResult, datetime]] = {}

    async def initialize(self) -> None:
        """
        初始化模型 / Initialize model
        
        从HuggingFace加载Kronos模型和Tokenizer
        Load Kronos model and Tokenizer from HuggingFace
        """
        if self._initialized:
            return
        
        if self.config.mock_mode:
            self._initialized = True
            return
        
        def _load_models():
            # 动态导入Kronos模块 / Dynamically import Kronos modules
            try:
                # 尝试从本地导入 / Try to import from local
                import sys
                kronos_path = Path("temp_kronos")
                if kronos_path.exists():
                    sys.path.insert(0, str(kronos_path))
                
                from model.kronos import Kronos, KronosTokenizer, KronosPredictor
                
                # 加载Tokenizer / Load Tokenizer
                tokenizer = KronosTokenizer.from_pretrained(self.config.tokenizer_name)
                
                # 加载模型 / Load model
                model = Kronos.from_pretrained(self.config.model_name)
                
                # 创建预测器 / Create predictor
                predictor = KronosPredictor(
                    model=model,
                    tokenizer=tokenizer,
                    device=self.config.device,
                    max_context=self.config.max_context,
                    clip=self.config.clip_value
                )
                
                return tokenizer, model, predictor
                
            except ImportError as e:
                raise KronosError(
                    f"Kronos模块导入失败，请确保已克隆Kronos仓库 / "
                    f"Kronos module import failed, ensure Kronos repo is cloned: {e}"
                )
            except Exception as e:
                raise KronosError(f"模型加载失败 / Model loading failed: {e}")
        
        loop = asyncio.get_event_loop()
        self._tokenizer, self._model, self._predictor = await loop.run_in_executor(
            None, _load_models
        )
        self._initialized = True
    
    async def cleanup(self) -> None:
        """
        清理资源 / Cleanup resources
        """
        self._tokenizer = None
        self._model = None
        self._predictor = None
        self._cache.clear()
        self._initialized = False
    
    def _calc_time_stamps(self, timestamps: pd.DatetimeIndex) -> pd.DataFrame:
        """
        计算时间特征 / Calculate time features
        
        Args:
            timestamps: 时间戳序列 / Timestamp series
        
        Returns:
            pd.DataFrame: 时间特征DataFrame / Time features DataFrame
        """
        return pd.DataFrame({
            "minute": timestamps.minute,
            "hour": timestamps.hour,
            "weekday": timestamps.weekday,
            "day": timestamps.day,
            "month": timestamps.month
        })
    
    def _prepare_data(
        self,
        df: pd.DataFrame,
        x_timestamp: pd.DatetimeIndex,
        y_timestamp: pd.DatetimeIndex
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        准备预测数据 / Prepare prediction data
        
        Args:
            df: 历史数据DataFrame / Historical data DataFrame
            x_timestamp: 历史时间戳 / Historical timestamps
            y_timestamp: 预测时间戳 / Prediction timestamps
        
        Returns:
            Tuple: (x, x_stamp, y_stamp, x_mean, x_std)
        """
        # 确保必要列存在 / Ensure required columns exist
        df = df.copy()
        
        if self.VOL_COL not in df.columns:
            df[self.VOL_COL] = 0.0
        if self.AMT_COL not in df.columns:
            df[self.AMT_COL] = df[self.VOL_COL] * df[self.PRICE_COLS].mean(axis=1)
        
        # 提取特征 / Extract features
        x = df[self.PRICE_COLS + [self.VOL_COL, self.AMT_COL]].values.astype(np.float32)
        x_stamp = self._calc_time_stamps(x_timestamp).values.astype(np.float32)
        y_stamp = self._calc_time_stamps(y_timestamp).values.astype(np.float32)
        
        # 标准化 / Normalize
        x_mean = np.mean(x, axis=0)
        x_std = np.std(x, axis=0)
        
        return x, x_stamp, y_stamp, x_mean, x_std
    
    def _get_cache_key(
        self,
        symbol: str,
        lookback_len: int,
        pred_len: int,
        last_timestamp: datetime
    ) -> str:
        """
        生成缓存键 / Generate cache key
        """
        return f"{symbol}_{lookback_len}_{pred_len}_{last_timestamp.isoformat()}"
    
    def _check_cache(self, cache_key: str) -> Optional[PredictionResult]:
        """
        检查缓存 / Check cache
        """
        if not self.config.enable_cache:
            return None
        
        if cache_key in self._cache:
            result, cached_at = self._cache[cache_key]
            if (datetime.utcnow() - cached_at).total_seconds() < self.config.cache_ttl_seconds:
                return result
            else:
                del self._cache[cache_key]
        
        return None
    
    def _set_cache(self, cache_key: str, result: PredictionResult) -> None:
        """
        设置缓存 / Set cache
        """
        if self.config.enable_cache:
            self._cache[cache_key] = (result, datetime.utcnow())
    
    async def predict(
        self,
        df: pd.DataFrame,
        x_timestamp: pd.DatetimeIndex,
        y_timestamp: pd.DatetimeIndex,
        pred_len: int,
        symbol: str = "unknown",
        temperature: Optional[float] = None,
        top_k: int = 0,
        top_p: Optional[float] = None,
        sample_count: Optional[int] = None,
        verbose: bool = False
    ) -> PredictionResult:
        """
        执行预测 / Execute prediction
        
        Args:
            df: 历史数据DataFrame，必须包含open/high/low/close列
                Historical data DataFrame, must contain open/high/low/close columns
            x_timestamp: 历史数据时间戳 / Historical data timestamps
            y_timestamp: 预测目标时间戳 / Prediction target timestamps
            pred_len: 预测长度 / Prediction length
            symbol: 标的代码 / Symbol code
            temperature: 采样温度 / Sampling temperature
            top_k: Top-K采样 / Top-K sampling
            top_p: Top-P采样 / Top-P sampling
            sample_count: 采样次数 / Sample count
            verbose: 是否显示进度 / Whether to show progress
        
        Returns:
            PredictionResult: 预测结果 / Prediction result
        """
        if not self._initialized:
            await self.initialize()
        
        # 使用默认参数 / Use default parameters
        temperature = temperature or self.config.default_temperature
        top_p = top_p or self.config.default_top_p
        sample_count = sample_count or self.config.default_sample_count
        
        # 检查缓存 / Check cache
        cache_key = self._get_cache_key(
            symbol, len(df), pred_len,
            x_timestamp[-1] if len(x_timestamp) > 0 else datetime.utcnow()
        )
        cached_result = self._check_cache(cache_key)
        if cached_result:
            return cached_result
        
        # Mock模式 / Mock mode
        if self.config.mock_mode:
            return self._generate_mock_prediction(
                df, x_timestamp, y_timestamp, pred_len, symbol
            )
        
        # 执行预测 / Execute prediction
        def _predict():
            pred_df = self._predictor.predict(
                df=df,
                x_timestamp=x_timestamp,
                y_timestamp=y_timestamp,
                pred_len=pred_len,
                T=temperature,
                top_k=top_k,
                top_p=top_p,
                sample_count=sample_count,
                verbose=verbose
            )
            return pred_df
        
        loop = asyncio.get_event_loop()
        pred_df = await loop.run_in_executor(None, _predict)
        
        # 构建结果 / Build result
        predictions = []
        for idx, row in pred_df.iterrows():
            predictions.append({
                "timestamp": idx.isoformat() if hasattr(idx, "isoformat") else str(idx),
                "open": float(row["open"]),
                "high": float(row["high"]),
                "low": float(row["low"]),
                "close": float(row["close"]),
                "volume": float(row.get(self.VOL_COL, 0)),
                "amount": float(row.get(self.AMT_COL, 0))
            })
        
        result = PredictionResult(
            symbol=symbol,
            predictions=predictions,
            timestamps=list(y_timestamp),
            confidence=self._calculate_confidence(pred_df, df),
            pred_len=pred_len,
            lookback_len=len(df),
            model_name=self.config.model_name,
            metadata={
                "temperature": temperature,
                "top_p": top_p,
                "sample_count": sample_count
            }
        )
        
        # 设置缓存 / Set cache
        self._set_cache(cache_key, result)
        
        return result

    def _calculate_confidence(
        self,
        pred_df: pd.DataFrame,
        historical_df: pd.DataFrame
    ) -> float:
        """
        计算预测置信度 / Calculate prediction confidence
        
        基于预测值的波动性和历史数据的一致性计算置信度
        Calculate confidence based on prediction volatility and historical data consistency
        
        Args:
            pred_df: 预测结果DataFrame / Prediction result DataFrame
            historical_df: 历史数据DataFrame / Historical data DataFrame
        
        Returns:
            float: 置信度(0-1) / Confidence (0-1)
        """
        try:
            # 计算预测收益率的标准差 / Calculate std of predicted returns
            pred_returns = pred_df["close"].pct_change().dropna()
            hist_returns = historical_df["close"].pct_change().dropna()
            
            if len(pred_returns) == 0 or len(hist_returns) == 0:
                return 0.5
            
            pred_std = pred_returns.std()
            hist_std = hist_returns.std()
            
            # 如果预测波动性与历史相近，置信度较高
            # Higher confidence if prediction volatility is similar to historical
            if hist_std > 0:
                volatility_ratio = min(pred_std / hist_std, hist_std / pred_std)
            else:
                volatility_ratio = 0.5
            
            # 置信度范围 0.3 - 0.9 / Confidence range 0.3 - 0.9
            confidence = 0.3 + 0.6 * volatility_ratio
            return min(max(confidence, 0.0), 1.0)
            
        except Exception:
            return 0.5
    
    def _generate_mock_prediction(
        self,
        df: pd.DataFrame,
        x_timestamp: pd.DatetimeIndex,
        y_timestamp: pd.DatetimeIndex,
        pred_len: int,
        symbol: str
    ) -> PredictionResult:
        """
        生成模拟预测结果 / Generate mock prediction result
        
        用于测试和开发环境
        Used for testing and development environment
        """
        # 基于历史数据生成模拟预测 / Generate mock prediction based on historical data
        last_close = df["close"].iloc[-1]
        last_volume = df["volume"].iloc[-1] if "volume" in df.columns else 1000000
        
        np.random.seed(hash(symbol) % 2**32)
        
        predictions = []
        current_price = last_close
        
        for i, ts in enumerate(y_timestamp[:pred_len]):
            # 随机游走 / Random walk
            change = np.random.randn() * 0.02
            current_price = current_price * (1 + change)
            
            daily_range = abs(np.random.randn()) * 0.01 + 0.005
            open_price = current_price * (1 + np.random.randn() * 0.005)
            high_price = max(open_price, current_price) * (1 + daily_range)
            low_price = min(open_price, current_price) * (1 - daily_range)
            
            predictions.append({
                "timestamp": ts.isoformat() if hasattr(ts, "isoformat") else str(ts),
                "open": float(open_price),
                "high": float(high_price),
                "low": float(low_price),
                "close": float(current_price),
                "volume": float(last_volume * (0.8 + np.random.rand() * 0.4)),
                "amount": float(last_volume * current_price * (0.8 + np.random.rand() * 0.4))
            })
        
        return PredictionResult(
            symbol=symbol,
            predictions=predictions,
            timestamps=list(y_timestamp[:pred_len]),
            confidence=0.6 + np.random.rand() * 0.2,
            pred_len=pred_len,
            lookback_len=len(df),
            model_name="mock_model",
            metadata={"mock": True}
        )
    
    async def predict_batch(
        self,
        data_list: List[Tuple[pd.DataFrame, pd.DatetimeIndex, pd.DatetimeIndex]],
        symbols: List[str],
        pred_len: int,
        **kwargs
    ) -> List[PredictionResult]:
        """
        批量预测 / Batch prediction
        
        Args:
            data_list: 数据列表，每个元素为(df, x_timestamp, y_timestamp)
                       Data list, each element is (df, x_timestamp, y_timestamp)
            symbols: 标的代码列表 / Symbol code list
            pred_len: 预测长度 / Prediction length
            **kwargs: 其他预测参数 / Other prediction parameters
        
        Returns:
            List[PredictionResult]: 预测结果列表 / Prediction result list
        """
        results = []
        
        for (df, x_ts, y_ts), symbol in zip(data_list, symbols):
            result = await self.predict(
                df=df,
                x_timestamp=x_ts,
                y_timestamp=y_ts,
                pred_len=pred_len,
                symbol=symbol,
                **kwargs
            )
            results.append(result)
        
        return results
    
    async def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息 / Get model information
        
        Returns:
            Dict: 模型信息 / Model information
        """
        return {
            "tokenizer_name": self.config.tokenizer_name,
            "model_name": self.config.model_name,
            "device": self.config.device,
            "max_context": self.config.max_context,
            "initialized": self._initialized,
            "cache_enabled": self.config.enable_cache,
            "cache_size": len(self._cache),
            "mock_mode": self.config.mock_mode
        }
    
    async def clear_cache(self) -> int:
        """
        清除预测缓存 / Clear prediction cache
        
        Returns:
            int: 清除的缓存条目数 / Number of cleared cache entries
        """
        count = len(self._cache)
        self._cache.clear()
        return count
    
    async def __aenter__(self) -> "KronosAdapter":
        """异步上下文管理器入口 / Async context manager entry"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """异步上下文管理器出口 / Async context manager exit"""
        await self.cleanup()


class KronosTrendAnalyzer:
    """
    Kronos趋势分析器 / Kronos Trend Analyzer
    
    基于Kronos预测结果进行趋势分析和信号生成
    Perform trend analysis and signal generation based on Kronos predictions
    """
    
    def __init__(self, adapter: KronosAdapter):
        """
        初始化趋势分析器 / Initialize trend analyzer
        
        Args:
            adapter: Kronos适配器 / Kronos adapter
        """
        self._adapter = adapter
    
    def analyze_trend(self, result: PredictionResult) -> Dict[str, Any]:
        """
        分析预测趋势 / Analyze prediction trend
        
        Args:
            result: 预测结果 / Prediction result
        
        Returns:
            Dict: 趋势分析结果 / Trend analysis result
        """
        if not result.predictions:
            return {"trend": "unknown", "strength": 0.0}
        
        closes = [p["close"] for p in result.predictions]
        
        if len(closes) < 2:
            return {"trend": "unknown", "strength": 0.0}
        
        # 计算趋势 / Calculate trend
        first_close = closes[0]
        last_close = closes[-1]
        change_pct = (last_close - first_close) / first_close * 100
        
        # 计算趋势强度 / Calculate trend strength
        returns = [(closes[i] - closes[i-1]) / closes[i-1] for i in range(1, len(closes))]
        positive_days = sum(1 for r in returns if r > 0)
        consistency = positive_days / len(returns) if change_pct > 0 else (len(returns) - positive_days) / len(returns)
        
        # 确定趋势方向 / Determine trend direction
        if change_pct > 2:
            trend = "bullish"
        elif change_pct < -2:
            trend = "bearish"
        else:
            trend = "neutral"
        
        return {
            "trend": trend,
            "change_pct": change_pct,
            "strength": consistency,
            "confidence": result.confidence,
            "pred_len": result.pred_len,
            "first_close": first_close,
            "last_close": last_close,
            "max_close": max(closes),
            "min_close": min(closes)
        }
    
    def generate_signal(
        self,
        result: PredictionResult,
        threshold_buy: float = 0.65,
        threshold_sell: float = 0.65
    ) -> Dict[str, Any]:
        """
        生成交易信号 / Generate trading signal
        
        Args:
            result: 预测结果 / Prediction result
            threshold_buy: 买入阈值 / Buy threshold
            threshold_sell: 卖出阈值 / Sell threshold
        
        Returns:
            Dict: 交易信号 / Trading signal
        """
        trend = self.analyze_trend(result)
        
        signal = "hold"
        signal_strength = 0.0
        
        if trend["trend"] == "bullish" and trend["strength"] >= threshold_buy:
            signal = "buy"
            signal_strength = trend["strength"] * result.confidence
        elif trend["trend"] == "bearish" and trend["strength"] >= threshold_sell:
            signal = "sell"
            signal_strength = trend["strength"] * result.confidence
        
        return {
            "signal": signal,
            "strength": signal_strength,
            "trend": trend,
            "symbol": result.symbol,
            "timestamp": datetime.utcnow().isoformat(),
            "model": result.model_name
        }
