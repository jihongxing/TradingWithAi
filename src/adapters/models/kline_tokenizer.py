"""
K线分词器 / K-Line Tokenizer

将OHLCV数据转换为离散token序列，用于Kronos模型输入
Converts OHLCV data to discrete token sequences for Kronos model input
"""
import hashlib
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from pydantic import BaseModel, Field

from src.core.exceptions import QuantPlatformError


class TokenizerError(QuantPlatformError):
    """分词器异常 / Tokenizer error"""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "TOKENIZER_ERROR", details)


class TokenizerConfig(BaseModel):
    """
    分词器配置 / Tokenizer Configuration
    """
    vocab_size: int = Field(default=1024, ge=64, le=65536, description="词汇表大小")
    price_bins: int = Field(default=256, ge=16, description="价格分箱数量")
    volume_bins: int = Field(default=128, ge=16, description="成交量分箱数量")
    use_log_scale: bool = Field(default=True, description="使用对数刻度")
    clip_outliers: bool = Field(default=True, description="裁剪异常值")
    outlier_std: float = Field(default=3.0, gt=0, description="异常值标准差阈值")


class KLineTokenizer:
    """
    K线分词器 / K-Line Tokenizer
    
    将OHLCV数据转换为离散token序列，支持：
    - 价格和成交量的分箱编码
    - 可配置的词汇表大小
    - 对数刻度转换
    - 异常值处理
    
    Converts OHLCV data to discrete token sequences, supports:
    - Price and volume binning encoding
    - Configurable vocabulary size
    - Log scale transformation
    - Outlier handling
    
    使用示例 / Usage Example:
        tokenizer = KLineTokenizer(config=TokenizerConfig(vocab_size=1024))
        tokenizer.fit(historical_ohlcv)
        tokens = tokenizer.tokenize(new_ohlcv)
        reconstructed = tokenizer.detokenize(tokens)
    """
    
    # 特征列名 / Feature column names
    FEATURES = ["open", "high", "low", "close", "volume"]
    
    def __init__(self, config: Optional[TokenizerConfig] = None):
        """
        初始化分词器 / Initialize tokenizer
        
        Args:
            config: 分词器配置 / Tokenizer configuration
        """
        self.config = config or TokenizerConfig()
        self._price_edges: Optional[np.ndarray] = None
        self._volume_edges: Optional[np.ndarray] = None
        self._price_stats: Dict[str, float] = {}
        self._volume_stats: Dict[str, float] = {}
        self._fitted = False

    
    def fit(
        self,
        open_prices: np.ndarray,
        high_prices: np.ndarray,
        low_prices: np.ndarray,
        close_prices: np.ndarray,
        volumes: np.ndarray
    ) -> "KLineTokenizer":
        """
        拟合分词器 / Fit tokenizer on historical data
        
        根据历史数据计算分箱边界
        Calculate bin edges based on historical data
        
        Args:
            open_prices: 开盘价数组 / Open prices array
            high_prices: 最高价数组 / High prices array
            low_prices: 最低价数组 / Low prices array
            close_prices: 收盘价数组 / Close prices array
            volumes: 成交量数组 / Volumes array
        
        Returns:
            KLineTokenizer: 自身实例 / Self instance
        """
        # 合并所有价格数据 / Merge all price data
        all_prices = np.concatenate([
            open_prices.flatten(),
            high_prices.flatten(),
            low_prices.flatten(),
            close_prices.flatten()
        ])
        all_volumes = volumes.flatten()
        
        # 移除无效值 / Remove invalid values
        all_prices = all_prices[~np.isnan(all_prices) & ~np.isinf(all_prices)]
        all_volumes = all_volumes[~np.isnan(all_volumes) & ~np.isinf(all_volumes)]
        all_volumes = all_volumes[all_volumes > 0]  # 成交量必须为正 / Volume must be positive
        
        if len(all_prices) == 0 or len(all_volumes) == 0:
            raise TokenizerError("数据为空或全部无效 / Data is empty or all invalid")
        
        # 计算统计量 / Calculate statistics
        self._price_stats = {
            "mean": float(np.mean(all_prices)),
            "std": float(np.std(all_prices)),
            "min": float(np.min(all_prices)),
            "max": float(np.max(all_prices))
        }
        self._volume_stats = {
            "mean": float(np.mean(all_volumes)),
            "std": float(np.std(all_volumes)),
            "min": float(np.min(all_volumes)),
            "max": float(np.max(all_volumes))
        }
        
        # 裁剪异常值 / Clip outliers
        if self.config.clip_outliers:
            price_lower = self._price_stats["mean"] - self.config.outlier_std * self._price_stats["std"]
            price_upper = self._price_stats["mean"] + self.config.outlier_std * self._price_stats["std"]
            all_prices = np.clip(all_prices, price_lower, price_upper)
            
            vol_lower = max(0, self._volume_stats["mean"] - self.config.outlier_std * self._volume_stats["std"])
            vol_upper = self._volume_stats["mean"] + self.config.outlier_std * self._volume_stats["std"]
            all_volumes = np.clip(all_volumes, vol_lower, vol_upper)
        
        # 计算分箱边界 / Calculate bin edges
        if self.config.use_log_scale:
            # 对数刻度分箱 / Log scale binning
            log_prices = np.log1p(all_prices - all_prices.min() + 1)
            self._price_edges = np.exp(np.linspace(
                log_prices.min(), log_prices.max(), self.config.price_bins + 1
            )) + all_prices.min() - 1
            
            log_volumes = np.log1p(all_volumes)
            self._volume_edges = np.exp(np.linspace(
                log_volumes.min(), log_volumes.max(), self.config.volume_bins + 1
            )) - 1
        else:
            # 线性分箱 / Linear binning
            self._price_edges = np.linspace(
                all_prices.min(), all_prices.max(), self.config.price_bins + 1
            )
            self._volume_edges = np.linspace(
                all_volumes.min(), all_volumes.max(), self.config.volume_bins + 1
            )
        
        self._fitted = True
        return self

    
    def tokenize(
        self,
        open_prices: np.ndarray,
        high_prices: np.ndarray,
        low_prices: np.ndarray,
        close_prices: np.ndarray,
        volumes: np.ndarray
    ) -> np.ndarray:
        """
        将OHLCV转换为token序列 / Convert OHLCV to token sequence
        
        Args:
            open_prices: 开盘价数组 / Open prices array
            high_prices: 最高价数组 / High prices array
            low_prices: 最低价数组 / Low prices array
            close_prices: 收盘价数组 / Close prices array
            volumes: 成交量数组 / Volumes array
        
        Returns:
            np.ndarray: Token序列，shape (seq_len, 5) / Token sequence
        """
        if not self._fitted:
            raise TokenizerError("分词器未拟合 / Tokenizer not fitted")
        
        seq_len = len(open_prices)
        tokens = np.zeros((seq_len, 5), dtype=np.int32)
        
        # 编码价格 / Encode prices
        tokens[:, 0] = self._encode_prices(open_prices)
        tokens[:, 1] = self._encode_prices(high_prices)
        tokens[:, 2] = self._encode_prices(low_prices)
        tokens[:, 3] = self._encode_prices(close_prices)
        
        # 编码成交量 / Encode volumes
        tokens[:, 4] = self._encode_volumes(volumes)
        
        return tokens
    
    def _encode_prices(self, prices: np.ndarray) -> np.ndarray:
        """
        编码价格 / Encode prices
        """
        # 裁剪到边界范围 / Clip to edge range
        clipped = np.clip(prices, self._price_edges[0], self._price_edges[-1])
        # 数字化 / Digitize
        tokens = np.digitize(clipped, self._price_edges[1:-1])
        return tokens.astype(np.int32)
    
    def _encode_volumes(self, volumes: np.ndarray) -> np.ndarray:
        """
        编码成交量 / Encode volumes
        """
        clipped = np.clip(volumes, self._volume_edges[0], self._volume_edges[-1])
        tokens = np.digitize(clipped, self._volume_edges[1:-1])
        return tokens.astype(np.int32)
    
    def detokenize(self, tokens: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        将token序列还原为OHLCV / Convert tokens back to OHLCV
        
        Args:
            tokens: Token序列，shape (seq_len, 5) / Token sequence
        
        Returns:
            Tuple: (open, high, low, close, volume) 数组 / Arrays
        """
        if not self._fitted:
            raise TokenizerError("分词器未拟合 / Tokenizer not fitted")
        
        seq_len = tokens.shape[0]
        
        # 解码价格 / Decode prices
        open_prices = self._decode_prices(tokens[:, 0])
        high_prices = self._decode_prices(tokens[:, 1])
        low_prices = self._decode_prices(tokens[:, 2])
        close_prices = self._decode_prices(tokens[:, 3])
        
        # 解码成交量 / Decode volumes
        volumes = self._decode_volumes(tokens[:, 4])
        
        return open_prices, high_prices, low_prices, close_prices, volumes
    
    def _decode_prices(self, tokens: np.ndarray) -> np.ndarray:
        """
        解码价格 / Decode prices
        """
        # 使用分箱中点 / Use bin midpoints
        tokens = np.clip(tokens, 0, len(self._price_edges) - 2)
        lower = self._price_edges[tokens]
        upper = self._price_edges[tokens + 1]
        return (lower + upper) / 2
    
    def _decode_volumes(self, tokens: np.ndarray) -> np.ndarray:
        """
        解码成交量 / Decode volumes
        """
        tokens = np.clip(tokens, 0, len(self._volume_edges) - 2)
        lower = self._volume_edges[tokens]
        upper = self._volume_edges[tokens + 1]
        return (lower + upper) / 2

    
    def get_vocab_size(self) -> int:
        """
        获取词汇表大小 / Get vocabulary size
        
        Returns:
            int: 词汇表大小 / Vocabulary size
        """
        return self.config.price_bins + self.config.volume_bins
    
    def get_state(self) -> Dict[str, Any]:
        """
        获取分词器状态 / Get tokenizer state
        
        用于序列化和持久化
        For serialization and persistence
        
        Returns:
            Dict: 状态字典 / State dictionary
        """
        return {
            "config": self.config.model_dump(),
            "price_edges": self._price_edges.tolist() if self._price_edges is not None else None,
            "volume_edges": self._volume_edges.tolist() if self._volume_edges is not None else None,
            "price_stats": self._price_stats,
            "volume_stats": self._volume_stats,
            "fitted": self._fitted
        }
    
    def load_state(self, state: Dict[str, Any]) -> "KLineTokenizer":
        """
        加载分词器状态 / Load tokenizer state
        
        Args:
            state: 状态字典 / State dictionary
        
        Returns:
            KLineTokenizer: 自身实例 / Self instance
        """
        self.config = TokenizerConfig(**state["config"])
        self._price_edges = np.array(state["price_edges"]) if state["price_edges"] else None
        self._volume_edges = np.array(state["volume_edges"]) if state["volume_edges"] else None
        self._price_stats = state["price_stats"]
        self._volume_stats = state["volume_stats"]
        self._fitted = state["fitted"]
        return self
    
    @property
    def is_fitted(self) -> bool:
        """是否已拟合 / Whether fitted"""
        return self._fitted
    
    @property
    def price_stats(self) -> Dict[str, float]:
        """价格统计量 / Price statistics"""
        return self._price_stats.copy()
    
    @property
    def volume_stats(self) -> Dict[str, float]:
        """成交量统计量 / Volume statistics"""
        return self._volume_stats.copy()
