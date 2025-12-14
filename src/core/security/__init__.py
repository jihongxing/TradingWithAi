"""
安全模块 / Security Module

提供代码沙箱、密钥管理和Vault客户端功能
Provides code sandbox, secrets management and Vault client functionality
"""
from .sandbox import (
    CodeSandbox,
    StaticAnalyzer,
    SandboxConfig,
    SandboxError,
    SecurityViolation,
    AnalysisResult,
    ExecutionResult,
)
from .secrets_manager import (
    SecretsManager,
    SecretsManagerConfig,
    SecretsError,
    SecretMetadata,
    get_secrets_manager,
)
from .vault_client import (
    VaultClient,
    VaultClientConfig,
    VaultError,
    VaultConnectionError,
    VaultAccessDeniedError,
    VaultSecretMetadata,
)

__all__ = [
    # Sandbox / 沙箱
    "CodeSandbox",
    "StaticAnalyzer",
    "SandboxConfig",
    "SandboxError",
    "SecurityViolation",
    "AnalysisResult",
    "ExecutionResult",
    # Secrets Manager / 密钥管理器
    "SecretsManager",
    "SecretsManagerConfig",
    "SecretsError",
    "SecretMetadata",
    "get_secrets_manager",
    # Vault Client / Vault客户端
    "VaultClient",
    "VaultClientConfig",
    "VaultError",
    "VaultConnectionError",
    "VaultAccessDeniedError",
    "VaultSecretMetadata",
]
