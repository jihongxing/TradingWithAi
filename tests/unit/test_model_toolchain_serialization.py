"""
模型序列化单元测试 / Model Serialization Unit Tests

测试序列化往返一致性和边界情况
Tests serialization round-trip identity and edge cases
"""
import pytest
from uuid import uuid4
from hypothesis import given, strategies as st, settings

from src.services.model_toolchain.serialization import (
    ModelPackage,
    MAGIC_BYTES,
    FORMAT_VERSION,
)
from src.services.model_toolchain.exceptions import SerializationError, ErrorCode


class TestSerializationRoundTrip:
    """序列化往返测试 / Serialization Round-Trip Tests"""
    
    def test_basic_round_trip(self):
        """测试基本往返序列化 / Test basic round-trip serialization"""
        model_id = uuid4()
        original = ModelPackage(
            model_id=model_id,
            version=1,
            model_bytes=b"test model data",
            metadata={"framework": "pytorch", "accuracy": 0.95}
        )
        
        # 序列化 / Serialize
        serialized = original.to_bytes()
        
        # 反序列化 / Deserialize
        restored = ModelPackage.from_bytes(serialized)
        
        # 验证 / Verify
        assert restored.model_id == original.model_id
        assert restored.version == original.version
        assert restored.model_bytes == original.model_bytes
        assert restored.metadata == original.metadata
    
    def test_empty_metadata_round_trip(self):
        """测试空元数据往返 / Test empty metadata round-trip"""
        model_id = uuid4()
        original = ModelPackage(
            model_id=model_id,
            version=1,
            model_bytes=b"model data",
            metadata={}
        )
        
        serialized = original.to_bytes()
        restored = ModelPackage.from_bytes(serialized)
        
        assert restored.metadata == {}
        assert restored.model_bytes == original.model_bytes

    
    @given(
        model_bytes=st.binary(min_size=1, max_size=1000),
        version=st.integers(min_value=1, max_value=100),
        metadata_keys=st.lists(st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1, max_size=10), min_size=0, max_size=3),
        metadata_values=st.lists(st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789", min_size=0, max_size=20), min_size=0, max_size=3)
    )
    @settings(max_examples=20, deadline=None)
    def test_property_round_trip_identity(
        self,
        model_bytes: bytes,
        version: int,
        metadata_keys: list,
        metadata_values: list
    ):
        """
        Property 15: 序列化往返一致性 / Serialization Round-Trip Identity
        
        验证: 对于任意有效的ModelPackage，序列化后再反序列化应得到相同的数据
        Validates: For any valid ModelPackage, serializing then deserializing should yield identical data
        """
        # 构建元数据 / Build metadata
        metadata = {}
        for i, key in enumerate(metadata_keys):
            if i < len(metadata_values):
                metadata[key] = metadata_values[i]
        
        model_id = uuid4()
        original = ModelPackage(
            model_id=model_id,
            version=version,
            model_bytes=model_bytes,
            metadata=metadata
        )
        
        # 往返序列化 / Round-trip serialization
        serialized = original.to_bytes()
        restored = ModelPackage.from_bytes(serialized)
        
        # 验证一致性 / Verify identity
        assert restored.model_id == original.model_id
        assert restored.version == original.version
        assert restored.model_bytes == original.model_bytes
        assert restored.metadata == original.metadata
        assert restored.validate_checksum()


class TestSerializationEdgeCases:
    """序列化边界情况测试 / Serialization Edge Cases Tests"""
    
    def test_empty_model_bytes(self):
        """测试空模型数据 / Test empty model bytes"""
        model_id = uuid4()
        # 空字节应该能正常处理 / Empty bytes should be handled
        original = ModelPackage(
            model_id=model_id,
            version=1,
            model_bytes=b"",
            metadata={}
        )
        
        serialized = original.to_bytes()
        restored = ModelPackage.from_bytes(serialized)
        
        assert restored.model_bytes == b""
    
    def test_large_model_bytes(self):
        """测试大模型数据 / Test large model bytes"""
        model_id = uuid4()
        large_data = b"x" * 100000  # 100KB
        
        original = ModelPackage(
            model_id=model_id,
            version=1,
            model_bytes=large_data,
            metadata={"size": "large"}
        )
        
        serialized = original.to_bytes()
        restored = ModelPackage.from_bytes(serialized)
        
        assert restored.model_bytes == large_data
        # 验证压缩有效 / Verify compression is effective
        assert len(serialized) < len(large_data)

    
    def test_invalid_magic_bytes(self):
        """测试无效魔数 / Test invalid magic bytes"""
        model_id = uuid4()
        original = ModelPackage(
            model_id=model_id,
            version=1,
            model_bytes=b"test",
            metadata={}
        )
        
        serialized = bytearray(original.to_bytes())
        # 修改魔数 / Modify magic bytes
        serialized[0:4] = b"XXXX"
        
        with pytest.raises(SerializationError) as exc_info:
            ModelPackage.from_bytes(bytes(serialized))
        
        assert exc_info.value.code == ErrorCode.SER_MAGIC_INVALID
    
    def test_version_mismatch(self):
        """测试版本不匹配 / Test version mismatch"""
        model_id = uuid4()
        original = ModelPackage(
            model_id=model_id,
            version=1,
            model_bytes=b"test",
            metadata={}
        )
        
        serialized = bytearray(original.to_bytes())
        # 修改版本号为99 / Modify version to 99
        import struct
        serialized[4:6] = struct.pack(">H", 99)
        
        with pytest.raises(SerializationError) as exc_info:
            ModelPackage.from_bytes(bytes(serialized))
        
        assert exc_info.value.code == ErrorCode.SER_VERSION_MISMATCH
    
    def test_corrupted_data(self):
        """测试损坏数据 / Test corrupted data"""
        model_id = uuid4()
        original = ModelPackage(
            model_id=model_id,
            version=1,
            model_bytes=b"test model data",
            metadata={"key": "value"}
        )
        
        serialized = bytearray(original.to_bytes())
        # 损坏压缩数据 / Corrupt compressed data
        if len(serialized) > 100:
            serialized[100] = (serialized[100] + 1) % 256
        
        with pytest.raises(SerializationError) as exc_info:
            ModelPackage.from_bytes(bytes(serialized))
        
        # 应该是解码失败或校验和不匹配 / Should be decode failed or checksum mismatch
        assert exc_info.value.code in [
            ErrorCode.SER_DECODE_FAILED,
            ErrorCode.SER_CHECKSUM_MISMATCH
        ]
    
    def test_truncated_data(self):
        """测试截断数据 / Test truncated data"""
        model_id = uuid4()
        original = ModelPackage(
            model_id=model_id,
            version=1,
            model_bytes=b"test",
            metadata={}
        )
        
        serialized = original.to_bytes()
        # 截断数据 / Truncate data
        truncated = serialized[:50]
        
        with pytest.raises(SerializationError) as exc_info:
            ModelPackage.from_bytes(truncated)
        
        assert exc_info.value.code == ErrorCode.SER_DECODE_FAILED


class TestChecksum:
    """校验和测试 / Checksum Tests"""
    
    def test_checksum_computation(self):
        """测试校验和计算 / Test checksum computation"""
        model_id = uuid4()
        package = ModelPackage(
            model_id=model_id,
            version=1,
            model_bytes=b"test data",
            metadata={}
        )
        
        checksum = package.compute_checksum()
        assert len(checksum) == 64  # SHA256 hex length
        assert checksum == package.compute_checksum()  # 一致性 / Consistency
    
    def test_checksum_validation_success(self):
        """测试校验和验证成功 / Test checksum validation success"""
        model_id = uuid4()
        package = ModelPackage(
            model_id=model_id,
            version=1,
            model_bytes=b"test data",
            metadata={},
            checksum=""
        )
        package.checksum = package.compute_checksum()
        
        assert package.validate_checksum() is True
    
    def test_checksum_validation_failure(self):
        """测试校验和验证失败 / Test checksum validation failure"""
        model_id = uuid4()
        package = ModelPackage(
            model_id=model_id,
            version=1,
            model_bytes=b"test data",
            metadata={},
            checksum="invalid_checksum"
        )
        
        assert package.validate_checksum() is False
