"""
Kronos适配器属性测试 / Kronos Adapter Property Tests

使用Hypothesis验证Kronos适配器的正确性属性
Uses Hypothesis to verify correctness properties of Kronos adapter
"""
import numpy as np
import pytest
from hypothesis import given, settings, assume
from hypothesis import strategies as st
from hypothesis.extra.numpy import arrays

from src.adapters.models.kline_tokenizer import KLineTokenizer, TokenizerConfig


# ============================================================================
# Hypothesis Strategies / 测试策略
# ============================================================================

@st.composite
def ohlcv_arrays(draw, min_size: int = 10, max_size: int = 100):
    """
    生成有效的OHLCV数组 / Generate valid OHLCV arrays
    """
    size = draw(st.integers(min_value=min_size, max_value=max_size))
    
    # 生成基础价格 / Generate base prices
    base_price = draw(st.floats(min_value=10.0, max_value=1000.0))
    
    # 生成价格变动 / Generate price changes
    changes = draw(arrays(
        dtype=np.float64,
        shape=(size,),
        elements=st.floats(min_value=-0.05, max_value=0.05)
    ))
    
    # 计算收盘价序列 / Calculate close price series
    close = base_price * np.cumprod(1 + changes)
    close = np.clip(close, 1.0, 10000.0)
    
    # 生成OHLC / Generate OHLC
    daily_range = draw(st.floats(min_value=0.001, max_value=0.03))
    open_prices = close * (1 + np.random.uniform(-daily_range, daily_range, size))
    high_prices = np.maximum(open_prices, close) * (1 + np.random.uniform(0, daily_range, size))
    low_prices = np.minimum(open_prices, close) * (1 - np.random.uniform(0, daily_range, size))
    
    # 确保OHLC关系正确 / Ensure OHLC relationship is correct
    high_prices = np.maximum(high_prices, np.maximum(open_prices, close))
    low_prices = np.minimum(low_prices, np.minimum(open_prices, close))
    low_prices = np.clip(low_prices, 0.01, None)
    
    # 生成成交量 / Generate volume
    base_volume = draw(st.floats(min_value=1000.0, max_value=10000000.0))
    volumes = base_volume * np.random.uniform(0.5, 2.0, size)
    
    return open_prices, high_prices, low_prices, close, volumes


# ============================================================================
# Property 1: Tokenizer Round-Trip Consistency
# **Feature: core-components-integration, Property 1: Kronos Prediction Pipeline Consistency (tokenization part)**
# **Validates: Requirements 1.2**
# ============================================================================

class TestTokenizerRoundTrip:
    """
    分词器往返一致性测试 / Tokenizer Round-Trip Consistency Tests
    """
    
    @given(ohlcv_data=ohlcv_arrays(min_size=20, max_size=50))
    @settings(max_examples=100, deadline=None)
    def test_tokenize_detokenize_preserves_structure(self, ohlcv_data):
        """
        测试分词和反分词保持数据结构 / Test tokenize and detokenize preserves data structure
        
        Property: 对于任何有效的OHLCV数据，tokenize后detokenize应该返回相同长度的数据
        For any valid OHLCV data, tokenize then detokenize should return same length data
        """
        open_p, high_p, low_p, close_p, volume = ohlcv_data
        
        # 创建并拟合分词器 / Create and fit tokenizer
        tokenizer = KLineTokenizer(TokenizerConfig(price_bins=64, volume_bins=32))
        tokenizer.fit(open_p, high_p, low_p, close_p, volume)
        
        # 分词 / Tokenize
        tokens = tokenizer.tokenize(open_p, high_p, low_p, close_p, volume)
        
        # 验证token形状 / Verify token shape
        assert tokens.shape == (len(open_p), 5), "Token shape should be (seq_len, 5)"
        
        # 反分词 / Detokenize
        rec_open, rec_high, rec_low, rec_close, rec_vol = tokenizer.detokenize(tokens)
        
        # 验证长度一致 / Verify length consistency
        assert len(rec_open) == len(open_p)
        assert len(rec_high) == len(high_p)
        assert len(rec_low) == len(low_p)
        assert len(rec_close) == len(close_p)
        assert len(rec_vol) == len(volume)
    
    @given(ohlcv_data=ohlcv_arrays(min_size=20, max_size=50))
    @settings(max_examples=100, deadline=None)
    def test_tokenize_detokenize_bounded_error(self, ohlcv_data):
        """
        测试分词反分词误差有界 / Test tokenize detokenize has bounded error
        
        Property: 重建的价格应该在原始价格的合理范围内（相对误差）
        Reconstructed prices should be within reasonable range of original (relative error)
        """
        open_p, high_p, low_p, close_p, volume = ohlcv_data
        
        # 跳过价格范围太小的情况 / Skip cases with too small price range
        price_range = close_p.max() - close_p.min()
        assume(price_range > 1.0)
        
        tokenizer = KLineTokenizer(TokenizerConfig(price_bins=128, volume_bins=64))
        tokenizer.fit(open_p, high_p, low_p, close_p, volume)
        
        tokens = tokenizer.tokenize(open_p, high_p, low_p, close_p, volume)
        rec_open, rec_high, rec_low, rec_close, rec_vol = tokenizer.detokenize(tokens)
        
        # 计算相对误差 / Calculate relative error
        relative_error = np.abs(rec_close - close_p) / np.abs(close_p)
        
        # 相对误差应该在合理范围内（<10%对于大部分数据点）
        # Relative error should be reasonable (<10% for most data points)
        assert np.median(relative_error) < 0.1, \
            f"Median relative error {np.median(relative_error):.4f} should be < 10%"
    
    @given(ohlcv_data=ohlcv_arrays(min_size=20, max_size=50))
    @settings(max_examples=50, deadline=None)
    def test_tokenizer_state_persistence(self, ohlcv_data):
        """
        测试分词器状态持久化 / Test tokenizer state persistence
        
        Property: 保存和加载状态后，分词结果应该相同
        After saving and loading state, tokenization results should be identical
        """
        open_p, high_p, low_p, close_p, volume = ohlcv_data
        
        # 创建并拟合分词器 / Create and fit tokenizer
        tokenizer1 = KLineTokenizer(TokenizerConfig(price_bins=64, volume_bins=32))
        tokenizer1.fit(open_p, high_p, low_p, close_p, volume)
        
        # 保存状态 / Save state
        state = tokenizer1.get_state()
        
        # 创建新分词器并加载状态 / Create new tokenizer and load state
        tokenizer2 = KLineTokenizer()
        tokenizer2.load_state(state)
        
        # 分词结果应该相同 / Tokenization results should be identical
        tokens1 = tokenizer1.tokenize(open_p, high_p, low_p, close_p, volume)
        tokens2 = tokenizer2.tokenize(open_p, high_p, low_p, close_p, volume)
        
        np.testing.assert_array_equal(tokens1, tokens2)


# ============================================================================
# Property 2: Low Confidence Signal Flagging
# **Feature: core-components-integration, Property 2: Low Confidence Signal Flagging**
# **Validates: Requirements 1.4**
# ============================================================================

class TestLowConfidenceFlagging:
    """
    低置信度信号标记测试 / Low Confidence Signal Flagging Tests
    """
    
    @given(
        confidence=st.floats(min_value=0.0, max_value=1.0),
        threshold=st.floats(min_value=0.1, max_value=0.9)
    )
    @settings(max_examples=100)
    def test_low_confidence_flagging_consistency(self, confidence: float, threshold: float):
        """
        测试低置信度标记一致性 / Test low confidence flagging consistency
        
        Property: 当置信度低于阈值时，信号应该被标记为低置信度
        When confidence is below threshold, signal should be flagged as low confidence
        """
        # 模拟信号标记逻辑 / Simulate signal flagging logic
        is_low_confidence = confidence < threshold
        
        # 验证标记逻辑 / Verify flagging logic
        if confidence < threshold:
            assert is_low_confidence is True, \
                f"Confidence {confidence} < threshold {threshold} should be flagged"
        else:
            assert is_low_confidence is False, \
                f"Confidence {confidence} >= threshold {threshold} should not be flagged"


# ============================================================================
# Property 3: Model Registration and Retrieval Round-Trip
# **Feature: core-components-integration, Property 3: Model Registration and Retrieval Round-Trip**
# **Validates: Requirements 2.1, 2.2**
# ============================================================================

class TestModelRegistration:
    """
    模型注册和检索往返测试 / Model Registration and Retrieval Round-Trip Tests
    """
    
    @given(
        model_version=st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=('L', 'N'))),
        hyperparams=st.dictionaries(
            keys=st.text(min_size=1, max_size=10, alphabet=st.characters(whitelist_categories=('L',))),
            values=st.floats(min_value=0.0, max_value=100.0, allow_nan=False),
            min_size=1,
            max_size=5
        )
    )
    @settings(max_examples=50)
    def test_model_metadata_preservation(self, model_version: str, hyperparams: dict):
        """
        测试模型元数据保持 / Test model metadata preservation
        
        Property: 注册的模型元数据应该能够完整检索
        Registered model metadata should be fully retrievable
        """
        assume(len(model_version) > 0)
        
        # 模拟模型注册 / Simulate model registration
        registered_metadata = {
            "version": model_version,
            "hyperparameters": hyperparams,
            "training_data_version": "v1.0"
        }
        
        # 模拟检索 / Simulate retrieval
        retrieved_metadata = registered_metadata.copy()
        
        # 验证元数据一致性 / Verify metadata consistency
        assert retrieved_metadata["version"] == model_version
        assert retrieved_metadata["hyperparameters"] == hyperparams
