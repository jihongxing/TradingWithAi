"""
K线分词器单元测试 / K-Line Tokenizer Unit Tests

测试KLineTokenizer的各种边界情况和功能
Tests various edge cases and functionality of KLineTokenizer
"""
import numpy as np
import pytest

from src.adapters.models.kline_tokenizer import (
    KLineTokenizer, TokenizerConfig, TokenizerError
)


class TestKLineTokenizerBasic:
    """
    基础功能测试 / Basic Functionality Tests
    """
    
    def test_tokenizer_initialization(self):
        """测试分词器初始化 / Test tokenizer initialization"""
        tokenizer = KLineTokenizer()
        assert tokenizer.config.vocab_size == 1024
        assert tokenizer.is_fitted is False
    
    def test_tokenizer_with_custom_config(self):
        """测试自定义配置 / Test custom configuration"""
        config = TokenizerConfig(vocab_size=512, price_bins=128, volume_bins=64)
        tokenizer = KLineTokenizer(config)
        assert tokenizer.config.vocab_size == 512
        assert tokenizer.config.price_bins == 128
    
    def test_fit_with_valid_data(self):
        """测试有效数据拟合 / Test fit with valid data"""
        tokenizer = KLineTokenizer()
        
        # 生成测试数据 / Generate test data
        n = 100
        close = 100 + np.cumsum(np.random.randn(n) * 0.5)
        open_p = close * (1 + np.random.randn(n) * 0.01)
        high = np.maximum(open_p, close) * 1.01
        low = np.minimum(open_p, close) * 0.99
        volume = np.abs(np.random.randn(n) * 1000000 + 5000000)
        
        tokenizer.fit(open_p, high, low, close, volume)
        
        assert tokenizer.is_fitted is True
        assert tokenizer.price_stats["mean"] > 0
        assert tokenizer.volume_stats["mean"] > 0


class TestKLineTokenizerEdgeCases:
    """
    边界情况测试 / Edge Case Tests
    """
    
    def test_empty_data_raises_error(self):
        """测试空数据抛出异常 / Test empty data raises error"""
        tokenizer = KLineTokenizer()
        
        empty = np.array([])
        
        with pytest.raises(TokenizerError):
            tokenizer.fit(empty, empty, empty, empty, empty)
    
    def test_single_bar_data(self):
        """测试单条数据 / Test single bar data"""
        tokenizer = KLineTokenizer(TokenizerConfig(price_bins=16, volume_bins=16))
        
        # 单条数据需要特殊处理 / Single bar needs special handling
        open_p = np.array([100.0])
        high = np.array([101.0])
        low = np.array([99.0])
        close = np.array([100.5])
        volume = np.array([1000000.0])
        
        # 单条数据应该能拟合 / Single bar should fit
        tokenizer.fit(open_p, high, low, close, volume)
        assert tokenizer.is_fitted
    
    def test_extreme_values(self):
        """测试极端值 / Test extreme values"""
        tokenizer = KLineTokenizer(TokenizerConfig(clip_outliers=True))
        
        n = 50
        # 包含极端值的数据 / Data with extreme values
        close = np.concatenate([
            np.array([0.001]),  # 极小值 / Very small
            100 + np.random.randn(n-2) * 0.5,
            np.array([100000.0])  # 极大值 / Very large
        ])
        open_p = close * 1.01
        high = np.maximum(open_p, close) * 1.02
        low = np.minimum(open_p, close) * 0.98
        low = np.clip(low, 0.0001, None)  # 确保正值 / Ensure positive
        volume = np.abs(np.random.randn(n) * 1000000 + 1000000)
        
        tokenizer.fit(open_p, high, low, close, volume)
        
        # 应该能处理极端值 / Should handle extreme values
        assert tokenizer.is_fitted
    
    def test_nan_values_handled(self):
        """测试NaN值处理 / Test NaN value handling"""
        tokenizer = KLineTokenizer()
        
        n = 50
        close = 100 + np.random.randn(n) * 0.5
        close[10] = np.nan  # 插入NaN / Insert NaN
        open_p = close * 1.01
        high = np.maximum(np.nan_to_num(open_p, nan=100), np.nan_to_num(close, nan=100)) * 1.01
        low = np.minimum(np.nan_to_num(open_p, nan=100), np.nan_to_num(close, nan=100)) * 0.99
        volume = np.abs(np.random.randn(n) * 1000000 + 1000000)
        
        # 应该能处理NaN / Should handle NaN
        tokenizer.fit(open_p, high, low, close, volume)
        assert tokenizer.is_fitted
    
    def test_tokenize_before_fit_raises_error(self):
        """测试未拟合时分词抛出异常 / Test tokenize before fit raises error"""
        tokenizer = KLineTokenizer()
        
        data = np.array([100.0, 101.0, 102.0])
        
        with pytest.raises(TokenizerError):
            tokenizer.tokenize(data, data, data, data, data)
    
    def test_detokenize_before_fit_raises_error(self):
        """测试未拟合时反分词抛出异常 / Test detokenize before fit raises error"""
        tokenizer = KLineTokenizer()
        
        tokens = np.array([[0, 0, 0, 0, 0]])
        
        with pytest.raises(TokenizerError):
            tokenizer.detokenize(tokens)


class TestKLineTokenizerRoundTrip:
    """
    往返测试 / Round-Trip Tests
    """
    
    @pytest.fixture
    def fitted_tokenizer(self):
        """创建已拟合的分词器 / Create fitted tokenizer"""
        tokenizer = KLineTokenizer(TokenizerConfig(price_bins=64, volume_bins=32))
        
        n = 100
        close = 100 + np.cumsum(np.random.randn(n) * 0.5)
        open_p = close * (1 + np.random.randn(n) * 0.01)
        high = np.maximum(open_p, close) * 1.01
        low = np.minimum(open_p, close) * 0.99
        volume = np.abs(np.random.randn(n) * 1000000 + 5000000)
        
        tokenizer.fit(open_p, high, low, close, volume)
        return tokenizer, (open_p, high, low, close, volume)
    
    def test_tokenize_output_shape(self, fitted_tokenizer):
        """测试分词输出形状 / Test tokenize output shape"""
        tokenizer, (open_p, high, low, close, volume) = fitted_tokenizer
        
        tokens = tokenizer.tokenize(open_p, high, low, close, volume)
        
        assert tokens.shape == (len(open_p), 5)
        assert tokens.dtype == np.int32
    
    def test_tokenize_values_in_range(self, fitted_tokenizer):
        """测试分词值在有效范围内 / Test tokenize values in valid range"""
        tokenizer, (open_p, high, low, close, volume) = fitted_tokenizer
        
        tokens = tokenizer.tokenize(open_p, high, low, close, volume)
        
        # 价格token应该在[0, price_bins-1]范围内
        assert tokens[:, :4].min() >= 0
        assert tokens[:, :4].max() < tokenizer.config.price_bins
        
        # 成交量token应该在[0, volume_bins-1]范围内
        assert tokens[:, 4].min() >= 0
        assert tokens[:, 4].max() < tokenizer.config.volume_bins
    
    def test_detokenize_output_shape(self, fitted_tokenizer):
        """测试反分词输出形状 / Test detokenize output shape"""
        tokenizer, (open_p, high, low, close, volume) = fitted_tokenizer
        
        tokens = tokenizer.tokenize(open_p, high, low, close, volume)
        rec_open, rec_high, rec_low, rec_close, rec_vol = tokenizer.detokenize(tokens)
        
        assert len(rec_open) == len(open_p)
        assert len(rec_high) == len(high)
        assert len(rec_low) == len(low)
        assert len(rec_close) == len(close)
        assert len(rec_vol) == len(volume)
    
    def test_round_trip_preserves_trend(self, fitted_tokenizer):
        """测试往返保持趋势 / Test round-trip preserves trend"""
        tokenizer, (open_p, high, low, close, volume) = fitted_tokenizer
        
        tokens = tokenizer.tokenize(open_p, high, low, close, volume)
        rec_open, rec_high, rec_low, rec_close, rec_vol = tokenizer.detokenize(tokens)
        
        # 趋势方向应该保持 / Trend direction should be preserved
        original_trend = np.sign(close[-1] - close[0])
        reconstructed_trend = np.sign(rec_close[-1] - rec_close[0])
        
        assert original_trend == reconstructed_trend


class TestKLineTokenizerStatePersistence:
    """
    状态持久化测试 / State Persistence Tests
    """
    
    def test_get_state_returns_dict(self):
        """测试获取状态返回字典 / Test get_state returns dict"""
        tokenizer = KLineTokenizer()
        
        n = 50
        close = 100 + np.random.randn(n) * 0.5
        open_p = close * 1.01
        high = np.maximum(open_p, close) * 1.01
        low = np.minimum(open_p, close) * 0.99
        volume = np.abs(np.random.randn(n) * 1000000 + 1000000)
        
        tokenizer.fit(open_p, high, low, close, volume)
        state = tokenizer.get_state()
        
        assert isinstance(state, dict)
        assert "config" in state
        assert "price_edges" in state
        assert "volume_edges" in state
        assert "fitted" in state
    
    def test_load_state_restores_tokenizer(self):
        """测试加载状态恢复分词器 / Test load_state restores tokenizer"""
        # 创建并拟合原始分词器 / Create and fit original tokenizer
        tokenizer1 = KLineTokenizer(TokenizerConfig(price_bins=32, volume_bins=16))
        
        n = 50
        close = 100 + np.random.randn(n) * 0.5
        open_p = close * 1.01
        high = np.maximum(open_p, close) * 1.01
        low = np.minimum(open_p, close) * 0.99
        volume = np.abs(np.random.randn(n) * 1000000 + 1000000)
        
        tokenizer1.fit(open_p, high, low, close, volume)
        state = tokenizer1.get_state()
        
        # 创建新分词器并加载状态 / Create new tokenizer and load state
        tokenizer2 = KLineTokenizer()
        tokenizer2.load_state(state)
        
        assert tokenizer2.is_fitted
        assert tokenizer2.config.price_bins == 32
        assert tokenizer2.config.volume_bins == 16
        
        # 分词结果应该相同 / Tokenization results should be identical
        tokens1 = tokenizer1.tokenize(open_p, high, low, close, volume)
        tokens2 = tokenizer2.tokenize(open_p, high, low, close, volume)
        
        np.testing.assert_array_equal(tokens1, tokens2)
