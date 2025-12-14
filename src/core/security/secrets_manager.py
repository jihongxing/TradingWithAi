"""
本地密钥管理器 / Local Secrets Manager

提供安全的密钥存储和访问能力，支持加密存储和访问审计
Provides secure secret storage and access capabilities with encryption and audit logging
"""

import base64
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from pydantic import BaseModel, Field

from src.core.exceptions import QuantPlatformError


class SecretsError(QuantPlatformError):
    """密钥管理异常 / Secrets management error"""
    pass


class SecretMetadata(BaseModel):
    """
    密钥元数据 / Secret Metadata
    """
    key: str = Field(..., description="密钥名称 / Secret key name")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间 / Updated at")
    description: str = Field(default="", description="描述 / Description")
    tags: List[str] = Field(default_factory=list, description="标签 / Tags")
    version: int = Field(default=1, description="版本号 / Version number")
    access_count: int = Field(default=0, description="访问次数 / Access count")
    last_accessed_at: Optional[datetime] = Field(default=None, description="最后访问时间 / Last accessed at")


class SecretsManagerConfig(BaseModel):
    """
    密钥管理器配置 / Secrets Manager Configuration
    """
    # 存储路径 / Storage path
    storage_path: str = Field(
        default=".secrets",
        description="密钥存储目录 / Secrets storage directory"
    )
    
    # 主密钥环境变量名 / Master key environment variable name
    master_key_env: str = Field(
        default="SECRETS_MASTER_KEY",
        description="主密钥环境变量名 / Master key environment variable name"
    )
    
    # 是否启用审计日志 / Enable audit logging
    enable_audit: bool = Field(
        default=True,
        description="启用访问审计 / Enable access audit"
    )
    
    # 审计日志路径 / Audit log path
    audit_log_path: str = Field(
        default=".secrets/audit.log",
        description="审计日志路径 / Audit log path"
    )


class SecretsManager:
    """
    本地密钥管理器 / Local Secrets Manager
    
    提供加密的密钥存储，支持：
    - AES-256加密存储
    - 密钥版本管理
    - 访问审计日志
    - 环境变量集成
    
    Provides encrypted secret storage with:
    - AES-256 encrypted storage
    - Secret version management
    - Access audit logging
    - Environment variable integration
    
    使用示例 / Usage Example:
        manager = SecretsManager()
        
        # 存储密钥 / Store secret
        await manager.set("api_key", "sk-xxx", description="OpenAI API Key")
        
        # 获取密钥 / Get secret
        api_key = await manager.get("api_key")
        
        # 列出所有密钥 / List all secrets
        secrets = await manager.list_secrets()
    """
    
    def __init__(self, config: Optional[SecretsManagerConfig] = None):
        """
        初始化密钥管理器 / Initialize secrets manager
        
        Args:
            config: 配置 / Configuration
        """
        self.config = config or SecretsManagerConfig()
        self._storage_path = Path(self.config.storage_path)
        self._secrets_file = self._storage_path / "secrets.enc"
        self._metadata_file = self._storage_path / "metadata.json"
        self._fernet: Optional[Fernet] = None
        self._initialized = False
    
    def _get_master_key(self) -> bytes:
        """
        获取主密钥 / Get master key
        
        从环境变量获取，如果不存在则生成新的
        Get from environment variable, generate new if not exists
        
        Returns:
            bytes: 主密钥 / Master key
        """
        master_key = os.environ.get(self.config.master_key_env)
        
        if master_key:
            return master_key.encode()
        
        # 生成新的主密钥 / Generate new master key
        key_file = self._storage_path / ".master_key"
        
        if key_file.exists():
            return key_file.read_bytes()
        
        # 创建新密钥 / Create new key
        new_key = Fernet.generate_key()
        self._storage_path.mkdir(parents=True, exist_ok=True)
        key_file.write_bytes(new_key)
        
        # 设置文件权限（仅所有者可读写）/ Set file permissions (owner read/write only)
        try:
            os.chmod(key_file, 0o600)
        except Exception:
            pass  # Windows可能不支持 / Windows may not support
        
        return new_key
    
    def _derive_key(self, master_key: bytes, salt: bytes) -> bytes:
        """
        派生加密密钥 / Derive encryption key
        
        Args:
            master_key: 主密钥 / Master key
            salt: 盐值 / Salt
        
        Returns:
            bytes: 派生密钥 / Derived key
        """
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(master_key))
        return key
    
    def initialize(self) -> None:
        """
        初始化密钥管理器 / Initialize secrets manager
        """
        if self._initialized:
            return
        
        # 创建存储目录 / Create storage directory
        self._storage_path.mkdir(parents=True, exist_ok=True)
        
        # 获取或生成主密钥 / Get or generate master key
        master_key = self._get_master_key()
        
        # 获取或生成盐值 / Get or generate salt
        salt_file = self._storage_path / ".salt"
        if salt_file.exists():
            salt = salt_file.read_bytes()
        else:
            salt = os.urandom(16)
            salt_file.write_bytes(salt)
            try:
                os.chmod(salt_file, 0o600)
            except Exception:
                pass
        
        # 派生加密密钥 / Derive encryption key
        derived_key = self._derive_key(master_key, salt)
        self._fernet = Fernet(derived_key)
        
        # 初始化元数据文件 / Initialize metadata file
        if not self._metadata_file.exists():
            self._save_metadata({})
        
        self._initialized = True

    def _load_secrets(self) -> Dict[str, str]:
        """
        加载加密的密钥 / Load encrypted secrets
        
        Returns:
            Dict: 密钥字典 / Secrets dictionary
        """
        if not self._secrets_file.exists():
            return {}
        
        encrypted_data = self._secrets_file.read_bytes()
        decrypted_data = self._fernet.decrypt(encrypted_data)
        return json.loads(decrypted_data.decode())
    
    def _save_secrets(self, secrets: Dict[str, str]) -> None:
        """
        保存加密的密钥 / Save encrypted secrets
        
        Args:
            secrets: 密钥字典 / Secrets dictionary
        """
        data = json.dumps(secrets).encode()
        encrypted_data = self._fernet.encrypt(data)
        self._secrets_file.write_bytes(encrypted_data)
    
    def _load_metadata(self) -> Dict[str, Dict[str, Any]]:
        """
        加载元数据 / Load metadata
        
        Returns:
            Dict: 元数据字典 / Metadata dictionary
        """
        if not self._metadata_file.exists():
            return {}
        
        with open(self._metadata_file, "r", encoding="utf-8") as f:
            return json.load(f)
    
    def _save_metadata(self, metadata: Dict[str, Dict[str, Any]]) -> None:
        """
        保存元数据 / Save metadata
        
        Args:
            metadata: 元数据字典 / Metadata dictionary
        """
        with open(self._metadata_file, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2, default=str)
    
    def _audit_log(self, action: str, key: str, success: bool, details: str = "") -> None:
        """
        记录审计日志 / Record audit log
        
        Args:
            action: 操作类型 / Action type
            key: 密钥名称 / Secret key name
            success: 是否成功 / Whether successful
            details: 详细信息 / Details
        """
        if not self.config.enable_audit:
            return
        
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "key": key,
            "success": success,
            "details": details
        }
        
        audit_path = Path(self.config.audit_log_path)
        audit_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(audit_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")
    
    async def set(
        self,
        key: str,
        value: str,
        description: str = "",
        tags: Optional[List[str]] = None
    ) -> SecretMetadata:
        """
        设置密钥 / Set secret
        
        Args:
            key: 密钥名称 / Secret key name
            value: 密钥值 / Secret value
            description: 描述 / Description
            tags: 标签列表 / Tag list
        
        Returns:
            SecretMetadata: 密钥元数据 / Secret metadata
        """
        if not self._initialized:
            self.initialize()
        
        try:
            # 加载现有密钥 / Load existing secrets
            secrets = self._load_secrets()
            metadata_dict = self._load_metadata()
            
            # 更新密钥 / Update secret
            secrets[key] = value
            
            # 更新元数据 / Update metadata
            now = datetime.utcnow()
            if key in metadata_dict:
                meta = SecretMetadata(**metadata_dict[key])
                meta.updated_at = now
                meta.version += 1
            else:
                meta = SecretMetadata(
                    key=key,
                    created_at=now,
                    updated_at=now,
                    description=description,
                    tags=tags or [],
                    version=1
                )
            
            if description:
                meta.description = description
            if tags:
                meta.tags = tags
            
            metadata_dict[key] = meta.model_dump(mode="json")
            
            # 保存 / Save
            self._save_secrets(secrets)
            self._save_metadata(metadata_dict)
            
            self._audit_log("SET", key, True, f"version={meta.version}")
            
            return meta
            
        except Exception as e:
            self._audit_log("SET", key, False, str(e))
            raise SecretsError(f"设置密钥失败 / Failed to set secret: {e}")
    
    async def get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """
        获取密钥 / Get secret
        
        Args:
            key: 密钥名称 / Secret key name
            default: 默认值 / Default value
        
        Returns:
            Optional[str]: 密钥值 / Secret value
        """
        if not self._initialized:
            self.initialize()
        
        try:
            secrets = self._load_secrets()
            value = secrets.get(key, default)
            
            if value is not None and key in secrets:
                # 更新访问统计 / Update access statistics
                metadata_dict = self._load_metadata()
                if key in metadata_dict:
                    metadata_dict[key]["access_count"] = metadata_dict[key].get("access_count", 0) + 1
                    metadata_dict[key]["last_accessed_at"] = datetime.utcnow().isoformat()
                    self._save_metadata(metadata_dict)
            
            self._audit_log("GET", key, True)
            return value
            
        except Exception as e:
            self._audit_log("GET", key, False, str(e))
            raise SecretsError(f"获取密钥失败 / Failed to get secret: {e}")
    
    async def delete(self, key: str) -> bool:
        """
        删除密钥 / Delete secret
        
        Args:
            key: 密钥名称 / Secret key name
        
        Returns:
            bool: 是否删除成功 / Whether deletion was successful
        """
        if not self._initialized:
            self.initialize()
        
        try:
            secrets = self._load_secrets()
            metadata_dict = self._load_metadata()
            
            if key not in secrets:
                self._audit_log("DELETE", key, False, "not found")
                return False
            
            del secrets[key]
            if key in metadata_dict:
                del metadata_dict[key]
            
            self._save_secrets(secrets)
            self._save_metadata(metadata_dict)
            
            self._audit_log("DELETE", key, True)
            return True
            
        except Exception as e:
            self._audit_log("DELETE", key, False, str(e))
            raise SecretsError(f"删除密钥失败 / Failed to delete secret: {e}")
    
    async def list_secrets(self) -> List[SecretMetadata]:
        """
        列出所有密钥元数据 / List all secret metadata
        
        Returns:
            List[SecretMetadata]: 密钥元数据列表 / Secret metadata list
        """
        if not self._initialized:
            self.initialize()
        
        metadata_dict = self._load_metadata()
        return [SecretMetadata(**meta) for meta in metadata_dict.values()]
    
    async def exists(self, key: str) -> bool:
        """
        检查密钥是否存在 / Check if secret exists
        
        Args:
            key: 密钥名称 / Secret key name
        
        Returns:
            bool: 是否存在 / Whether exists
        """
        if not self._initialized:
            self.initialize()
        
        secrets = self._load_secrets()
        return key in secrets
    
    async def get_metadata(self, key: str) -> Optional[SecretMetadata]:
        """
        获取密钥元数据 / Get secret metadata
        
        Args:
            key: 密钥名称 / Secret key name
        
        Returns:
            Optional[SecretMetadata]: 元数据 / Metadata
        """
        if not self._initialized:
            self.initialize()
        
        metadata_dict = self._load_metadata()
        if key in metadata_dict:
            return SecretMetadata(**metadata_dict[key])
        return None
    
    async def rotate(self, key: str, new_value: str) -> SecretMetadata:
        """
        轮换密钥 / Rotate secret
        
        Args:
            key: 密钥名称 / Secret key name
            new_value: 新密钥值 / New secret value
        
        Returns:
            SecretMetadata: 更新后的元数据 / Updated metadata
        """
        meta = await self.get_metadata(key)
        if not meta:
            raise SecretsError(f"密钥不存在 / Secret not found: {key}")
        
        return await self.set(key, new_value, meta.description, meta.tags)
    
    async def export_env(self, prefix: str = "") -> Dict[str, str]:
        """
        导出为环境变量格式 / Export as environment variable format
        
        Args:
            prefix: 环境变量前缀 / Environment variable prefix
        
        Returns:
            Dict: 环境变量字典 / Environment variable dictionary
        """
        if not self._initialized:
            self.initialize()
        
        secrets = self._load_secrets()
        
        result = {}
        for key, value in secrets.items():
            env_key = f"{prefix}{key}".upper().replace("-", "_").replace(".", "_")
            result[env_key] = value
        
        return result
    
    async def import_from_env(
        self,
        prefix: str = "",
        keys: Optional[List[str]] = None
    ) -> int:
        """
        从环境变量导入 / Import from environment variables
        
        Args:
            prefix: 环境变量前缀 / Environment variable prefix
            keys: 要导入的密钥列表 / Keys to import
        
        Returns:
            int: 导入的密钥数量 / Number of imported secrets
        """
        count = 0
        
        for env_key, value in os.environ.items():
            if prefix and not env_key.startswith(prefix):
                continue
            
            # 转换环境变量名为密钥名 / Convert env var name to secret key
            secret_key = env_key[len(prefix):].lower().replace("_", "-")
            
            if keys and secret_key not in keys:
                continue
            
            await self.set(secret_key, value, description=f"Imported from {env_key}")
            count += 1
        
        return count


# 全局密钥管理器实例 / Global secrets manager instance
_secrets_manager: Optional[SecretsManager] = None


def get_secrets_manager() -> SecretsManager:
    """
    获取全局密钥管理器实例 / Get global secrets manager instance
    
    Returns:
        SecretsManager: 密钥管理器实例 / Secrets manager instance
    """
    global _secrets_manager
    if _secrets_manager is None:
        _secrets_manager = SecretsManager()
    return _secrets_manager
