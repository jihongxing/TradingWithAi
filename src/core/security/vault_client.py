"""
HashiCorp Vault客户端 / HashiCorp Vault Client

提供与HashiCorp Vault的集成，支持密钥存储、检索、轮换和RBAC
Provides integration with HashiCorp Vault for secret storage, retrieval, rotation and RBAC
"""
import asyncio
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from pydantic import BaseModel, Field

from src.core.exceptions import QuantPlatformError


class VaultError(QuantPlatformError):
    """Vault基础异常 / Vault base error"""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, "VAULT_ERROR", details)


class VaultConnectionError(VaultError):
    """Vault连接异常 / Vault connection error"""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, details)
        self.error_code = "VAULT_CONNECTION_ERROR"


class VaultAccessDeniedError(VaultError):
    """Vault访问拒绝异常 / Vault access denied error"""
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, details)
        self.error_code = "VAULT_ACCESS_DENIED"


class VaultClientConfig(BaseModel):
    """
    Vault客户端配置 / Vault Client Configuration
    """
    # Vault服务器配置 / Vault server configuration
    vault_addr: str = Field(default="http://localhost:8200", description="Vault服务器地址")
    vault_token_env: str = Field(default="VAULT_TOKEN", description="Vault Token环境变量名")
    vault_namespace: str = Field(default="", description="Vault命名空间")
    
    # 路径配置 / Path configuration
    platform_secret_path: str = Field(default="secret/data/platform", description="平台密钥路径")
    user_secret_path: str = Field(default="secret/data/users", description="用户密钥路径")
    
    # 缓存配置 / Cache configuration
    enable_cache: bool = Field(default=True, description="启用缓存")
    cache_ttl_seconds: int = Field(default=300, description="缓存TTL(秒)")
    
    # 重试配置 / Retry configuration
    max_retries: int = Field(default=3, description="最大重试次数")
    retry_delay_seconds: float = Field(default=1.0, description="重试延迟(秒)")
    
    # Mock模式 / Mock mode
    mock_mode: bool = Field(default=False, description="模拟模式")
    mock_storage_path: str = Field(default=".vault_mock", description="模拟存储路径")


class VaultSecretMetadata(BaseModel):
    """
    Vault密钥元数据 / Vault Secret Metadata
    """
    path: str = Field(..., description="密钥路径")
    version: int = Field(default=1, description="版本号")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间")
    created_by: str = Field(default="", description="创建者")
    destroyed: bool = Field(default=False, description="是否已销毁")


class VaultAuditEntry(BaseModel):
    """
    Vault审计日志条目 / Vault Audit Log Entry
    """
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳")
    accessor_id: str = Field(..., description="访问者ID")
    accessor_type: str = Field(default="user", description="访问者类型")
    operation: str = Field(..., description="操作类型")
    secret_path: str = Field(..., description="密钥路径")
    success: bool = Field(default=True, description="是否成功")
    error_message: Optional[str] = Field(default=None, description="错误信息")
    client_ip: Optional[str] = Field(default=None, description="客户端IP")


class RBACPolicy(BaseModel):
    """
    RBAC策略 / RBAC Policy
    """
    role: str = Field(..., description="角色名称")
    allowed_paths: List[str] = Field(default_factory=list, description="允许的路径模式")
    denied_paths: List[str] = Field(default_factory=list, description="拒绝的路径模式")
    operations: List[str] = Field(default_factory=lambda: ["read"], description="允许的操作")


class VaultClient:
    """
    HashiCorp Vault客户端 / HashiCorp Vault Client
    
    提供与HashiCorp Vault的集成，支持：
    - 密钥存储和检索
    - 密钥版本管理
    - 密钥轮换
    - RBAC权限控制
    - 访问审计日志
    - 缓存和故障转移
    
    Provides integration with HashiCorp Vault, supports:
    - Secret storage and retrieval
    - Secret version management
    - Secret rotation
    - RBAC access control
    - Access audit logging
    - Caching and failover
    
    使用示例 / Usage Example:
        client = VaultClient(config=VaultClientConfig())
        await client.initialize()
        
        # 存储密钥 / Store secret
        await client.put_secret("api/openai", {"key": "sk-xxx"}, user_id="user1")
        
        # 获取密钥 / Get secret
        secret = await client.get_secret("api/openai", user_id="user1")
    """
    
    # 默认RBAC策略 / Default RBAC policies
    DEFAULT_POLICIES = [
        RBACPolicy(role="admin", allowed_paths=["*"], operations=["read", "write", "delete", "rotate"]),
        RBACPolicy(role="operator", allowed_paths=["platform/*"], operations=["read", "rotate"]),
        RBACPolicy(role="user", allowed_paths=["users/{user_id}/*"], operations=["read", "write"]),
        RBACPolicy(role="readonly", allowed_paths=["*"], operations=["read"]),
    ]
    
    def __init__(self, config: Optional[VaultClientConfig] = None):
        """
        初始化Vault客户端 / Initialize Vault client
        
        Args:
            config: 客户端配置 / Client configuration
        """
        self.config = config or VaultClientConfig()
        self._client = None
        self._initialized = False
        self._cache: Dict[str, tuple] = {}  # path -> (data, expires_at)
        self._audit_log: List[VaultAuditEntry] = []
        self._policies: Dict[str, RBACPolicy] = {p.role: p for p in self.DEFAULT_POLICIES}
        self._user_roles: Dict[str, str] = {}  # user_id -> role
        self._revoked_users: Set[str] = set()
        self._mock_storage: Dict[str, Dict[str, Any]] = {}
        self._mock_versions: Dict[str, int] = {}

    
    async def initialize(self) -> None:
        """
        初始化客户端 / Initialize client
        """
        if self._initialized:
            return
        
        if self.config.mock_mode:
            # Mock模式：加载本地存储 / Mock mode: load local storage
            await self._load_mock_storage()
        else:
            # 真实模式：连接Vault / Real mode: connect to Vault
            await self._connect_vault()
        
        self._initialized = True
    
    async def _connect_vault(self) -> None:
        """
        连接Vault服务器 / Connect to Vault server
        """
        import os
        try:
            import hvac
            
            token = os.environ.get(self.config.vault_token_env)
            if not token:
                raise VaultConnectionError(
                    f"Vault token未设置 / Vault token not set: {self.config.vault_token_env}"
                )
            
            self._client = hvac.Client(
                url=self.config.vault_addr,
                token=token,
                namespace=self.config.vault_namespace or None
            )
            
            if not self._client.is_authenticated():
                raise VaultConnectionError("Vault认证失败 / Vault authentication failed")
                
        except ImportError:
            raise VaultConnectionError(
                "hvac库未安装，请运行: pip install hvac / "
                "hvac library not installed, please run: pip install hvac"
            )
        except Exception as e:
            if isinstance(e, VaultError):
                raise
            raise VaultConnectionError(f"Vault连接失败 / Vault connection failed: {e}")
    
    async def _load_mock_storage(self) -> None:
        """
        加载Mock存储 / Load mock storage
        """
        storage_path = Path(self.config.mock_storage_path)
        storage_path.mkdir(parents=True, exist_ok=True)
        
        secrets_file = storage_path / "secrets.json"
        if secrets_file.exists():
            with open(secrets_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                self._mock_storage = data.get("secrets", {})
                self._mock_versions = data.get("versions", {})
    
    async def _save_mock_storage(self) -> None:
        """
        保存Mock存储 / Save mock storage
        """
        storage_path = Path(self.config.mock_storage_path)
        storage_path.mkdir(parents=True, exist_ok=True)
        
        secrets_file = storage_path / "secrets.json"
        with open(secrets_file, "w", encoding="utf-8") as f:
            json.dump({
                "secrets": self._mock_storage,
                "versions": self._mock_versions
            }, f, indent=2, default=str)

    
    def _check_access(self, user_id: str, path: str, operation: str) -> bool:
        """
        检查访问权限 / Check access permission
        
        Args:
            user_id: 用户ID / User ID
            path: 密钥路径 / Secret path
            operation: 操作类型 / Operation type
        
        Returns:
            bool: 是否允许访问 / Whether access is allowed
        """
        # 检查是否被撤销 / Check if revoked
        if user_id in self._revoked_users:
            return False
        
        # 获取用户角色 / Get user role
        role = self._user_roles.get(user_id, "user")
        policy = self._policies.get(role)
        
        if not policy:
            return False
        
        # 检查操作权限 / Check operation permission
        if operation not in policy.operations:
            return False
        
        # 检查路径权限 / Check path permission
        for denied in policy.denied_paths:
            if self._match_path(path, denied, user_id):
                return False
        
        for allowed in policy.allowed_paths:
            if self._match_path(path, allowed, user_id):
                return True
        
        return False
    
    def _match_path(self, path: str, pattern: str, user_id: str) -> bool:
        """
        匹配路径模式 / Match path pattern
        """
        # 替换用户ID占位符 / Replace user ID placeholder
        pattern = pattern.replace("{user_id}", user_id)
        
        if pattern == "*":
            return True
        
        if pattern.endswith("/*"):
            prefix = pattern[:-2]
            return path.startswith(prefix)
        
        return path == pattern
    
    def _log_audit(
        self,
        accessor_id: str,
        operation: str,
        secret_path: str,
        success: bool,
        error_message: Optional[str] = None
    ) -> None:
        """
        记录审计日志 / Log audit entry
        """
        entry = VaultAuditEntry(
            accessor_id=accessor_id,
            operation=operation,
            secret_path=secret_path,
            success=success,
            error_message=error_message
        )
        self._audit_log.append(entry)
    
    def _get_cache(self, path: str) -> Optional[Dict[str, Any]]:
        """
        获取缓存 / Get cache
        """
        if not self.config.enable_cache:
            return None
        
        if path in self._cache:
            data, expires_at = self._cache[path]
            if datetime.utcnow() < expires_at:
                return data
            del self._cache[path]
        return None
    
    def _set_cache(self, path: str, data: Dict[str, Any]) -> None:
        """
        设置缓存 / Set cache
        """
        if self.config.enable_cache:
            expires_at = datetime.utcnow() + timedelta(seconds=self.config.cache_ttl_seconds)
            self._cache[path] = (data, expires_at)

    
    async def get_secret(
        self,
        path: str,
        user_id: str = "system",
        version: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        获取密钥 / Get secret
        
        Args:
            path: 密钥路径 / Secret path
            user_id: 用户ID / User ID
            version: 版本号，None表示最新 / Version, None for latest
        
        Returns:
            Dict: 密钥数据 / Secret data
        """
        if not self._initialized:
            await self.initialize()
        
        # 检查权限 / Check permission
        if not self._check_access(user_id, path, "read"):
            self._log_audit(user_id, "read", path, False, "Access denied")
            raise VaultAccessDeniedError(f"无权访问密钥 / Access denied: {path}")
        
        # 检查缓存 / Check cache
        cached = self._get_cache(path)
        if cached and version is None:
            self._log_audit(user_id, "read", path, True)
            return cached
        
        try:
            if self.config.mock_mode:
                data = await self._mock_get_secret(path, version)
            else:
                data = await self._vault_get_secret(path, version)
            
            self._set_cache(path, data)
            self._log_audit(user_id, "read", path, True)
            return data
            
        except Exception as e:
            self._log_audit(user_id, "read", path, False, str(e))
            if isinstance(e, VaultError):
                raise
            raise VaultError(f"获取密钥失败 / Failed to get secret: {e}")
    
    async def _mock_get_secret(self, path: str, version: Optional[int]) -> Dict[str, Any]:
        """Mock获取密钥 / Mock get secret"""
        if path not in self._mock_storage:
            raise VaultError(f"密钥不存在 / Secret not found: {path}")
        return self._mock_storage[path].copy()
    
    async def _vault_get_secret(self, path: str, version: Optional[int]) -> Dict[str, Any]:
        """Vault获取密钥 / Vault get secret"""
        try:
            response = self._client.secrets.kv.v2.read_secret_version(
                path=path,
                version=version
            )
            return response["data"]["data"]
        except Exception as e:
            raise VaultError(f"Vault读取失败 / Vault read failed: {e}")

    
    async def put_secret(
        self,
        path: str,
        data: Dict[str, Any],
        user_id: str = "system"
    ) -> VaultSecretMetadata:
        """
        存储密钥 / Store secret
        
        Args:
            path: 密钥路径 / Secret path
            data: 密钥数据 / Secret data
            user_id: 用户ID / User ID
        
        Returns:
            VaultSecretMetadata: 密钥元数据 / Secret metadata
        """
        if not self._initialized:
            await self.initialize()
        
        if not self._check_access(user_id, path, "write"):
            self._log_audit(user_id, "write", path, False, "Access denied")
            raise VaultAccessDeniedError(f"无权写入密钥 / Write access denied: {path}")
        
        try:
            if self.config.mock_mode:
                metadata = await self._mock_put_secret(path, data, user_id)
            else:
                metadata = await self._vault_put_secret(path, data, user_id)
            
            # 清除缓存 / Clear cache
            if path in self._cache:
                del self._cache[path]
            
            self._log_audit(user_id, "write", path, True)
            return metadata
            
        except Exception as e:
            self._log_audit(user_id, "write", path, False, str(e))
            if isinstance(e, VaultError):
                raise
            raise VaultError(f"存储密钥失败 / Failed to store secret: {e}")
    
    async def _mock_put_secret(
        self, path: str, data: Dict[str, Any], user_id: str
    ) -> VaultSecretMetadata:
        """Mock存储密钥 / Mock store secret"""
        version = self._mock_versions.get(path, 0) + 1
        self._mock_storage[path] = data.copy()
        self._mock_versions[path] = version
        await self._save_mock_storage()
        
        return VaultSecretMetadata(
            path=path,
            version=version,
            created_by=user_id,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
    
    async def _vault_put_secret(
        self, path: str, data: Dict[str, Any], user_id: str
    ) -> VaultSecretMetadata:
        """Vault存储密钥 / Vault store secret"""
        response = self._client.secrets.kv.v2.create_or_update_secret(
            path=path,
            secret=data
        )
        version = response["data"]["version"]
        return VaultSecretMetadata(
            path=path,
            version=version,
            created_by=user_id
        )

    
    async def rotate_secret(
        self,
        path: str,
        new_data: Dict[str, Any],
        user_id: str = "system"
    ) -> VaultSecretMetadata:
        """
        轮换密钥 / Rotate secret
        
        Args:
            path: 密钥路径 / Secret path
            new_data: 新密钥数据 / New secret data
            user_id: 用户ID / User ID
        
        Returns:
            VaultSecretMetadata: 密钥元数据 / Secret metadata
        """
        if not self._check_access(user_id, path, "rotate"):
            self._log_audit(user_id, "rotate", path, False, "Access denied")
            raise VaultAccessDeniedError(f"无权轮换密钥 / Rotate access denied: {path}")
        
        metadata = await self.put_secret(path, new_data, user_id)
        self._log_audit(user_id, "rotate", path, True)
        return metadata
    
    async def list_secrets(
        self,
        path_prefix: str,
        user_id: str = "system"
    ) -> List[str]:
        """
        列出密钥 / List secrets
        
        Args:
            path_prefix: 路径前缀 / Path prefix
            user_id: 用户ID / User ID
        
        Returns:
            List[str]: 密钥路径列表 / Secret path list
        """
        if not self._initialized:
            await self.initialize()
        
        if not self._check_access(user_id, path_prefix, "read"):
            self._log_audit(user_id, "list", path_prefix, False, "Access denied")
            raise VaultAccessDeniedError(f"无权列出密钥 / List access denied: {path_prefix}")
        
        try:
            if self.config.mock_mode:
                paths = [p for p in self._mock_storage.keys() if p.startswith(path_prefix)]
            else:
                response = self._client.secrets.kv.v2.list_secrets(path=path_prefix)
                paths = [f"{path_prefix}/{k}" for k in response["data"]["keys"]]
            
            self._log_audit(user_id, "list", path_prefix, True)
            return paths
            
        except Exception as e:
            self._log_audit(user_id, "list", path_prefix, False, str(e))
            if isinstance(e, VaultError):
                raise
            return []
    
    async def revoke_access(self, user_id: str) -> None:
        """
        撤销用户访问 / Revoke user access
        
        Args:
            user_id: 用户ID / User ID
        """
        self._revoked_users.add(user_id)
        self._log_audit("system", "revoke", f"user:{user_id}", True)
    
    def set_user_role(self, user_id: str, role: str) -> None:
        """
        设置用户角色 / Set user role
        
        Args:
            user_id: 用户ID / User ID
            role: 角色名称 / Role name
        """
        if role not in self._policies:
            raise VaultError(f"角色不存在 / Role not found: {role}")
        self._user_roles[user_id] = role
    
    def get_audit_logs(
        self,
        user_id: Optional[str] = None,
        operation: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[VaultAuditEntry]:
        """
        获取审计日志 / Get audit logs
        """
        logs = self._audit_log
        if user_id:
            logs = [l for l in logs if l.accessor_id == user_id]
        if operation:
            logs = [l for l in logs if l.operation == operation]
        if start_time:
            logs = [l for l in logs if l.timestamp >= start_time]
        if end_time:
            logs = [l for l in logs if l.timestamp <= end_time]
        return logs
