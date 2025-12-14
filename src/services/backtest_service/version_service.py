"""
版本服务 / Version Service

提供版本管理功能，用于回测的可复现性
Provides version management for backtest reproducibility
"""
import logging
import subprocess
from typing import Any, Dict, List, Optional

from .interfaces import IVersionService
from .models import VersionBinding
from .exceptions import VersionBindingError

logger = logging.getLogger(__name__)


class VersionService(IVersionService):
    """
    版本服务实现 / Version Service Implementation
    
    管理代码(Git)、数据(DVC)、模型(MLflow)版本
    Manages code (Git), data (DVC), model (MLflow) versions
    """
    
    def __init__(
        self,
        git_repo_path: str = ".",
        dvc_enabled: bool = True,
        mlflow_tracking_uri: Optional[str] = None
    ):
        """
        初始化版本服务 / Initialize version service
        
        Args:
            git_repo_path: Git仓库路径 / Git repository path
            dvc_enabled: 是否启用DVC / Whether DVC is enabled
            mlflow_tracking_uri: MLflow跟踪URI / MLflow tracking URI
        """
        self._git_repo_path = git_repo_path
        self._dvc_enabled = dvc_enabled
        self._mlflow_tracking_uri = mlflow_tracking_uri
    
    async def capture_current_versions(
        self,
        model_id: Optional[str] = None,
        model_version: Optional[int] = None
    ) -> VersionBinding:
        """
        捕获当前版本 / Capture current versions
        
        获取当前Git commit、DVC版本和模型版本
        Get current Git commit, DVC version, and model version
        
        Args:
            model_id: 模型ID(可选) / Model ID (optional)
            model_version: 模型版本(可选) / Model version (optional)
            
        Returns:
            VersionBinding: 版本绑定 / Version binding
        """
        # 获取Git版本 / Get Git version
        git_version = await self.get_git_version()
        
        # 获取DVC版本 / Get DVC version
        dvc_version = await self.get_dvc_version()
        
        # 获取模型版本 / Get model version
        mlflow_version = None
        if model_id and model_version:
            mlflow_version = await self.get_model_version(model_id, model_version)
        
        version_binding = VersionBinding(
            strategy_version=git_version,
            data_version=dvc_version,
            model_version=mlflow_version,
            model_id=model_id
        )
        
        logger.info(
            f"Captured versions: git={git_version[:8]}, "
            f"dvc={dvc_version}, model={mlflow_version}"
        )
        
        return version_binding
    
    async def get_git_version(self) -> str:
        """
        获取Git版本 / Get Git version
        
        获取当前Git commit hash
        Get current Git commit hash
        
        Returns:
            str: Git commit hash (40字符)
        """
        try:
            result = subprocess.run(
                ["git", "rev-parse", "HEAD"],
                cwd=self._git_repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                commit_hash = result.stdout.strip()
                # 验证格式 / Validate format
                if len(commit_hash) == 40 and all(c in "0123456789abcdef" for c in commit_hash):
                    return commit_hash
                else:
                    logger.warning(f"Invalid git commit hash format: {commit_hash}")
                    return "unknown"
            else:
                logger.warning(f"Git command failed: {result.stderr}")
                return "unknown"
                
        except subprocess.TimeoutExpired:
            logger.error("Git command timed out")
            return "unknown"
        except FileNotFoundError:
            logger.warning("Git not found in PATH")
            return "unknown"
        except Exception as e:
            logger.error(f"Failed to get git version: {e}")
            return "unknown"
    
    async def get_dvc_version(self) -> str:
        """
        获取DVC版本 / Get DVC version
        
        获取当前DVC数据版本
        Get current DVC data version
        
        Returns:
            str: DVC data version
        """
        if not self._dvc_enabled:
            return "disabled"
        
        try:
            # 尝试获取DVC版本 / Try to get DVC version
            result = subprocess.run(
                ["dvc", "version", "--json"],
                cwd=self._git_repo_path,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                # 使用DVC lock文件的hash作为版本 / Use DVC lock file hash as version
                lock_result = subprocess.run(
                    ["git", "hash-object", "dvc.lock"],
                    cwd=self._git_repo_path,
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                
                if lock_result.returncode == 0:
                    return lock_result.stdout.strip()[:12]
                
                return "v1"  # 默认版本 / Default version
            else:
                logger.warning("DVC not initialized or not available")
                return "not_initialized"
                
        except subprocess.TimeoutExpired:
            logger.error("DVC command timed out")
            return "timeout"
        except FileNotFoundError:
            logger.warning("DVC not found in PATH")
            return "not_installed"
        except Exception as e:
            logger.error(f"Failed to get DVC version: {e}")
            return "error"
    
    async def get_model_version(
        self,
        model_id: str,
        version: int
    ) -> Optional[str]:
        """
        获取模型版本 / Get model version
        
        从MLflow获取模型版本信息
        Get model version info from MLflow
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            
        Returns:
            Optional[str]: MLflow模型版本 / MLflow model version
        """
        if not self._mlflow_tracking_uri:
            logger.warning("MLflow tracking URI not configured")
            return str(version)
        
        try:
            # 这里应该调用MLflow API / Should call MLflow API here
            # 当前返回简单版本号 / Currently return simple version number
            return str(version)
            
        except Exception as e:
            logger.error(f"Failed to get model version: {e}")
            return None
    
    async def checkout_versions(
        self,
        version_binding: VersionBinding
    ) -> bool:
        """
        检出指定版本 / Checkout specified versions
        
        用于回测复现，检出指定的代码、数据、模型版本
        For backtest reproduction, checkout specified code, data, model versions
        
        Args:
            version_binding: 版本绑定 / Version binding
            
        Returns:
            bool: 是否成功 / Success status
        """
        errors = await self.validate_version_binding(version_binding)
        if errors:
            raise VersionBindingError(
                f"Invalid version binding: {'; '.join(errors)}",
                version_type="all",
                version_value=str(version_binding)
            )
        
        try:
            # 1. 检出Git版本 / Checkout Git version
            if version_binding.strategy_version and version_binding.strategy_version != "unknown":
                git_result = subprocess.run(
                    ["git", "checkout", version_binding.strategy_version],
                    cwd=self._git_repo_path,
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                if git_result.returncode != 0:
                    logger.error(f"Failed to checkout git version: {git_result.stderr}")
                    return False
            
            # 2. 检出DVC版本 / Checkout DVC version
            if self._dvc_enabled and version_binding.data_version not in ("disabled", "not_initialized"):
                dvc_result = subprocess.run(
                    ["dvc", "checkout"],
                    cwd=self._git_repo_path,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
                
                if dvc_result.returncode != 0:
                    logger.warning(f"DVC checkout warning: {dvc_result.stderr}")
            
            # 3. 模型版本由MLflow管理，不需要显式检出
            # Model version is managed by MLflow, no explicit checkout needed
            
            logger.info(f"Successfully checked out versions: {version_binding}")
            return True
            
        except subprocess.TimeoutExpired:
            logger.error("Version checkout timed out")
            return False
        except Exception as e:
            logger.error(f"Failed to checkout versions: {e}")
            return False
    
    async def validate_version_binding(
        self,
        version_binding: VersionBinding
    ) -> List[str]:
        """
        验证版本绑定 / Validate version binding
        
        检查版本绑定的完整性和有效性
        Check completeness and validity of version binding
        
        Args:
            version_binding: 版本绑定 / Version binding
            
        Returns:
            List[str]: 验证错误列表(空列表表示验证通过) / Validation errors
        """
        errors = []
        
        # 验证策略版本 / Validate strategy version
        if not version_binding.strategy_version:
            errors.append("Missing strategy_version (Git commit)")
        elif version_binding.strategy_version == "unknown":
            errors.append("Strategy version is unknown - Git may not be initialized")
        elif len(version_binding.strategy_version) != 40:
            # 允许短hash / Allow short hash
            if len(version_binding.strategy_version) < 7:
                errors.append("Strategy version hash too short (minimum 7 characters)")
        
        # 验证数据版本 / Validate data version
        if not version_binding.data_version:
            errors.append("Missing data_version (DVC)")
        elif version_binding.data_version in ("error", "timeout"):
            errors.append(f"Data version error: {version_binding.data_version}")
        
        # 验证模型版本(如果指定了模型ID) / Validate model version if model_id specified
        if version_binding.model_id:
            if not version_binding.model_version:
                errors.append("Model ID specified but model_version is missing")
        
        return errors
    
    async def get_version_diff(
        self,
        version1: VersionBinding,
        version2: VersionBinding
    ) -> Dict[str, Any]:
        """
        比较两个版本绑定的差异 / Compare differences between two version bindings
        
        Args:
            version1: 版本绑定1 / Version binding 1
            version2: 版本绑定2 / Version binding 2
            
        Returns:
            Dict[str, Any]: 差异信息 / Difference information
        """
        diff = {
            "strategy_version_changed": version1.strategy_version != version2.strategy_version,
            "data_version_changed": version1.data_version != version2.data_version,
            "model_version_changed": version1.model_version != version2.model_version,
            "model_id_changed": version1.model_id != version2.model_id,
            "details": {}
        }
        
        if diff["strategy_version_changed"]:
            diff["details"]["strategy_version"] = {
                "from": version1.strategy_version,
                "to": version2.strategy_version
            }
        
        if diff["data_version_changed"]:
            diff["details"]["data_version"] = {
                "from": version1.data_version,
                "to": version2.data_version
            }
        
        if diff["model_version_changed"]:
            diff["details"]["model_version"] = {
                "from": version1.model_version,
                "to": version2.model_version
            }
        
        return diff


# 需要导入Dict和Any / Need to import Dict and Any
from typing import Dict, Any
