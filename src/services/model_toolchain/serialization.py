"""
模型序列化模块 / Model Serialization Module

提供模型包序列化和反序列化功能，支持压缩和校验
Provides model package serialization and deserialization with compression and validation
"""
import hashlib
import struct
import zlib
from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from .exceptions import SerializationError, ErrorCode


# 魔数和版本 / Magic number and version
MAGIC_BYTES = b"MTPK"  # Model Toolchain Package
FORMAT_VERSION = 1


class ModelPackage(BaseModel):
    """
    模型包 / Model Package
    
    封装模型数据和元信息，支持序列化和反序列化
    Encapsulates model data and metadata, supports serialization and deserialization
    
    Attributes:
        model_id: 模型ID / Model ID
        version: 模型版本 / Model version
        model_bytes: 模型二进制数据 / Model binary data
        metadata: 元数据 / Metadata
        checksum: 校验和 / Checksum
        created_at: 创建时间 / Created at
    """
    model_id: UUID = Field(..., description="模型ID / Model ID")
    version: int = Field(..., ge=1, description="模型版本 / Model version")
    model_bytes: bytes = Field(..., description="模型二进制数据 / Model binary data")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据 / Metadata")
    checksum: str = Field(default="", description="SHA256校验和 / SHA256 checksum")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")

    
    def compute_checksum(self) -> str:
        """
        计算模型数据的SHA256校验和 / Compute SHA256 checksum of model data
        
        Returns:
            str: SHA256哈希值 / SHA256 hash value
        """
        return hashlib.sha256(self.model_bytes).hexdigest()
    
    def validate_checksum(self) -> bool:
        """
        验证校验和 / Validate checksum
        
        Returns:
            bool: 校验和是否匹配 / Whether checksum matches
        """
        if not self.checksum:
            return True
        return self.checksum == self.compute_checksum()
    
    def to_bytes(self) -> bytes:
        """
        序列化为字节 / Serialize to bytes
        
        格式 / Format:
        - 4 bytes: 魔数 / Magic bytes
        - 2 bytes: 版本号 / Version number
        - 16 bytes: 模型ID (UUID) / Model ID
        - 4 bytes: 模型版本 / Model version
        - 64 bytes: SHA256校验和 / SHA256 checksum
        - 4 bytes: 元数据长度 / Metadata length
        - N bytes: 压缩的元数据JSON / Compressed metadata JSON
        - 4 bytes: 模型数据长度 / Model data length
        - M bytes: 压缩的模型数据 / Compressed model data
        
        Returns:
            bytes: 序列化后的字节 / Serialized bytes
        """
        import json
        
        # 计算校验和 / Compute checksum
        checksum = self.compute_checksum()
        
        # 压缩元数据 / Compress metadata
        metadata_json = json.dumps(self.metadata).encode("utf-8")
        compressed_metadata = zlib.compress(metadata_json, level=6)
        
        # 压缩模型数据 / Compress model data
        compressed_model = zlib.compress(self.model_bytes, level=6)
        
        # 构建字节流 / Build byte stream
        result = bytearray()
        
        # 魔数 / Magic bytes
        result.extend(MAGIC_BYTES)
        
        # 版本号 / Version number
        result.extend(struct.pack(">H", FORMAT_VERSION))
        
        # 模型ID / Model ID
        result.extend(self.model_id.bytes)
        
        # 模型版本 / Model version
        result.extend(struct.pack(">I", self.version))
        
        # 校验和 / Checksum
        result.extend(checksum.encode("utf-8"))
        
        # 元数据长度和数据 / Metadata length and data
        result.extend(struct.pack(">I", len(compressed_metadata)))
        result.extend(compressed_metadata)
        
        # 模型数据长度和数据 / Model data length and data
        result.extend(struct.pack(">I", len(compressed_model)))
        result.extend(compressed_model)
        
        return bytes(result)

    
    @classmethod
    def from_bytes(cls, data: bytes) -> "ModelPackage":
        """
        从字节反序列化 / Deserialize from bytes
        
        Args:
            data: 序列化的字节 / Serialized bytes
            
        Returns:
            ModelPackage: 反序列化的模型包 / Deserialized model package
            
        Raises:
            SerializationError: 反序列化失败 / Deserialization failed
        """
        import json
        from uuid import UUID as UUIDType
        
        try:
            offset = 0
            
            # 验证魔数 / Validate magic bytes
            magic = data[offset:offset + 4]
            if magic != MAGIC_BYTES:
                raise SerializationError(
                    message=f"Invalid magic bytes: {magic!r}, expected {MAGIC_BYTES!r}",
                    code=ErrorCode.SER_MAGIC_INVALID,
                    data_type="ModelPackage"
                )
            offset += 4
            
            # 读取版本号 / Read version number
            version_format = struct.unpack(">H", data[offset:offset + 2])[0]
            if version_format != FORMAT_VERSION:
                raise SerializationError(
                    message=f"Version mismatch: {version_format}, expected {FORMAT_VERSION}",
                    code=ErrorCode.SER_VERSION_MISMATCH,
                    data_type="ModelPackage"
                )
            offset += 2
            
            # 读取模型ID / Read model ID
            model_id = UUIDType(bytes=data[offset:offset + 16])
            offset += 16
            
            # 读取模型版本 / Read model version
            model_version = struct.unpack(">I", data[offset:offset + 4])[0]
            offset += 4
            
            # 读取校验和 / Read checksum
            checksum = data[offset:offset + 64].decode("utf-8")
            offset += 64
            
            # 读取元数据 / Read metadata
            metadata_len = struct.unpack(">I", data[offset:offset + 4])[0]
            offset += 4
            compressed_metadata = data[offset:offset + metadata_len]
            offset += metadata_len
            metadata_json = zlib.decompress(compressed_metadata)
            metadata = json.loads(metadata_json.decode("utf-8"))
            
            # 读取模型数据 / Read model data
            model_len = struct.unpack(">I", data[offset:offset + 4])[0]
            offset += 4
            compressed_model = data[offset:offset + model_len]
            model_bytes = zlib.decompress(compressed_model)
            
            # 创建模型包 / Create model package
            package = cls(
                model_id=model_id,
                version=model_version,
                model_bytes=model_bytes,
                metadata=metadata,
                checksum=checksum
            )
            
            # 验证校验和 / Validate checksum
            if not package.validate_checksum():
                raise SerializationError(
                    message="Checksum mismatch after deserialization",
                    code=ErrorCode.SER_CHECKSUM_MISMATCH,
                    expected_checksum=checksum,
                    actual_checksum=package.compute_checksum()
                )
            
            return package
            
        except SerializationError:
            raise
        except Exception as e:
            raise SerializationError(
                message=f"Failed to deserialize ModelPackage: {str(e)}",
                code=ErrorCode.SER_DECODE_FAILED,
                data_type="ModelPackage"
            )
