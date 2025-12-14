"""
DVC数据版本管理器 / DVC Data Version Manager

提供数据版本控制、快照管理和版本追溯能力
Provides data version control, snapshot management and version tracing capabilities
"""

import asyncio
import hashlib
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from src.core.exceptions import QuantPlatformError


class DVCError(QuantPlatformError):
    """DVC操作异常 / DVC operation error"""
    pass


class DataVersion(BaseModel):
    """
    数据版本信息 / Data Version Information
    """
    version_id: str = Field(..., description="版本ID / Version ID")
    commit_hash: str = Field(..., description="Git提交哈希 / Git commit hash")
    dvc_hash: str = Field(..., description="DVC文件哈希 / DVC file hash")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    description: str = Field(default="", description="版本描述 / Version description")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据 / Metadata")
    
    # 数据统计 / Data statistics
    file_count: int = Field(default=0, description="文件数量 / File count")
    total_size_mb: float = Field(default=0.0, description="总大小(MB) / Total size in MB")
    symbols: List[str] = Field(default_factory=list, description="包含的标的 / Included symbols")


class DVCConfig(BaseModel):
    """
    DVC配置 / DVC Configuration
    """
    # 数据目录 / Data directory
    data_dir: str = Field(default="data", description="数据目录 / Data directory")
    
    # DVC远程存储 / DVC remote storage
    remote_name: str = Field(default="local", description="远程存储名称 / Remote storage name")
    remote_url: Optional[str] = Field(default=None, description="远程存储URL / Remote storage URL")
    
    # 是否自动提交 / Auto commit
    auto_commit: bool = Field(default=True, description="自动提交到Git / Auto commit to Git")
    
    # 版本记录文件 / Version record file
    version_file: str = Field(default=".dvc/versions.json", description="版本记录文件 / Version record file")


class DVCManager:
    """
    DVC数据版本管理器 / DVC Data Version Manager
    
    封装DVC命令行操作，提供数据版本管理能力
    Wraps DVC CLI operations, provides data version management capabilities
    
    使用示例 / Usage Example:
        manager = DVCManager(config=DVCConfig())
        await manager.initialize()
        
        # 创建数据快照 / Create data snapshot
        version = await manager.create_snapshot("Daily data update")
        
        # 切换到指定版本 / Switch to specific version
        await manager.checkout(version.version_id)
    """
    
    def __init__(self, config: Optional[DVCConfig] = None):
        """
        初始化DVC管理器 / Initialize DVC manager
        
        Args:
            config: DVC配置 / DVC configuration
        """
        self.config = config or DVCConfig()
        self._data_dir = Path(self.config.data_dir)
        self._version_file = Path(self.config.version_file)
        self._initialized = False
    
    async def initialize(self) -> None:
        """
        初始化DVC仓库 / Initialize DVC repository
        """
        # 确保数据目录存在 / Ensure data directory exists
        self._data_dir.mkdir(parents=True, exist_ok=True)
        
        # 检查DVC是否已初始化 / Check if DVC is initialized
        if not Path(".dvc").exists():
            await self._run_command(["dvc", "init"])
        
        # 确保版本记录目录存在 / Ensure version record directory exists
        self._version_file.parent.mkdir(parents=True, exist_ok=True)
        
        # 初始化版本记录文件 / Initialize version record file
        if not self._version_file.exists():
            self._save_versions([])
        
        # 配置远程存储 / Configure remote storage
        if self.config.remote_url:
            await self._run_command([
                "dvc", "remote", "add", "-f",
                self.config.remote_name,
                self.config.remote_url
            ])
        
        self._initialized = True

    async def _run_command(
        self,
        cmd: List[str],
        check: bool = True
    ) -> subprocess.CompletedProcess:
        """
        异步执行命令 / Execute command asynchronously
        
        Args:
            cmd: 命令列表 / Command list
            check: 是否检查返回码 / Whether to check return code
        
        Returns:
            CompletedProcess: 命令执行结果 / Command execution result
        """
        def _run():
            return subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=check
            )
        
        loop = asyncio.get_event_loop()
        try:
            return await loop.run_in_executor(None, _run)
        except subprocess.CalledProcessError as e:
            raise DVCError(
                f"DVC命令执行失败 / DVC command failed: {' '.join(cmd)}\n"
                f"stdout: {e.stdout}\nstderr: {e.stderr}"
            )
    
    def _load_versions(self) -> List[DataVersion]:
        """
        加载版本记录 / Load version records
        
        Returns:
            List[DataVersion]: 版本列表 / Version list
        """
        if not self._version_file.exists():
            return []
        
        with open(self._version_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        return [DataVersion(**v) for v in data]
    
    def _save_versions(self, versions: List[DataVersion]) -> None:
        """
        保存版本记录 / Save version records
        
        Args:
            versions: 版本列表 / Version list
        """
        data = [v.model_dump(mode="json") for v in versions]
        
        with open(self._version_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, default=str)
    
    def _generate_version_id(self) -> str:
        """
        生成版本ID / Generate version ID
        
        Returns:
            str: 版本ID / Version ID
        """
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        random_suffix = hashlib.md5(
            str(datetime.utcnow().timestamp()).encode()
        ).hexdigest()[:6]
        return f"v_{timestamp}_{random_suffix}"
    
    async def _get_git_commit_hash(self) -> str:
        """
        获取当前Git提交哈希 / Get current Git commit hash
        
        Returns:
            str: Git提交哈希 / Git commit hash
        """
        try:
            result = await self._run_command(
                ["git", "rev-parse", "HEAD"],
                check=False
            )
            return result.stdout.strip() if result.returncode == 0 else "unknown"
        except Exception:
            return "unknown"
    
    async def _get_data_stats(self) -> Dict[str, Any]:
        """
        获取数据统计信息 / Get data statistics
        
        Returns:
            Dict: 数据统计 / Data statistics
        """
        file_count = 0
        total_size = 0
        symbols = set()
        
        for file_path in self._data_dir.rglob("*.parquet"):
            file_count += 1
            total_size += file_path.stat().st_size
            # 从文件名提取标的代码 / Extract symbol from filename
            symbol = file_path.stem.replace("_", ".")
            symbols.add(symbol)
        
        return {
            "file_count": file_count,
            "total_size_mb": total_size / (1024 * 1024),
            "symbols": sorted(list(symbols))
        }
    
    async def create_snapshot(
        self,
        description: str = "",
        metadata: Optional[Dict[str, Any]] = None
    ) -> DataVersion:
        """
        创建数据快照 / Create data snapshot
        
        Args:
            description: 版本描述 / Version description
            metadata: 额外元数据 / Additional metadata
        
        Returns:
            DataVersion: 创建的版本信息 / Created version information
        """
        if not self._initialized:
            await self.initialize()
        
        # 添加数据目录到DVC / Add data directory to DVC
        await self._run_command(["dvc", "add", str(self._data_dir)])
        
        # 获取DVC文件哈希 / Get DVC file hash
        dvc_file = self._data_dir.with_suffix(".dvc")
        dvc_hash = "unknown"
        if dvc_file.exists():
            with open(dvc_file, "r") as f:
                content = f.read()
                # 提取md5哈希 / Extract md5 hash
                for line in content.split("\n"):
                    if "md5:" in line:
                        dvc_hash = line.split(":")[-1].strip()
                        break
        
        # 获取数据统计 / Get data statistics
        stats = await self._get_data_stats()
        
        # 创建版本记录 / Create version record
        version = DataVersion(
            version_id=self._generate_version_id(),
            commit_hash=await self._get_git_commit_hash(),
            dvc_hash=dvc_hash,
            description=description,
            metadata=metadata or {},
            **stats
        )
        
        # 保存版本记录 / Save version record
        versions = self._load_versions()
        versions.append(version)
        self._save_versions(versions)
        
        # 自动提交到Git / Auto commit to Git
        if self.config.auto_commit:
            await self._run_command([
                "git", "add",
                str(dvc_file),
                str(self._version_file),
                ".gitignore"
            ], check=False)
            
            await self._run_command([
                "git", "commit", "-m",
                f"[DVC] {version.version_id}: {description or 'Data snapshot'}"
            ], check=False)
        
        return version
    
    async def checkout(self, version_id: str) -> DataVersion:
        """
        切换到指定版本 / Checkout to specific version
        
        Args:
            version_id: 版本ID / Version ID
        
        Returns:
            DataVersion: 切换到的版本信息 / Checked out version information
        """
        version = await self.get_version(version_id)
        if not version:
            raise DVCError(f"版本不存在 / Version not found: {version_id}")
        
        # 使用Git切换到对应提交 / Use Git to checkout corresponding commit
        if version.commit_hash != "unknown":
            await self._run_command([
                "git", "checkout", version.commit_hash, "--",
                str(self._data_dir.with_suffix(".dvc"))
            ])
        
        # 使用DVC拉取数据 / Use DVC to pull data
        await self._run_command(["dvc", "checkout"])
        
        return version

    async def get_version(self, version_id: str) -> Optional[DataVersion]:
        """
        获取指定版本信息 / Get specific version information
        
        Args:
            version_id: 版本ID / Version ID
        
        Returns:
            Optional[DataVersion]: 版本信息，不存在返回None / Version info, None if not exists
        """
        versions = self._load_versions()
        for v in versions:
            if v.version_id == version_id:
                return v
        return None
    
    async def list_versions(
        self,
        limit: int = 50,
        offset: int = 0
    ) -> List[DataVersion]:
        """
        列出所有版本 / List all versions
        
        Args:
            limit: 返回数量限制 / Return count limit
            offset: 偏移量 / Offset
        
        Returns:
            List[DataVersion]: 版本列表（按时间倒序）/ Version list (descending by time)
        """
        versions = self._load_versions()
        # 按创建时间倒序 / Sort by created_at descending
        versions.sort(key=lambda v: v.created_at, reverse=True)
        return versions[offset:offset + limit]
    
    async def get_latest_version(self) -> Optional[DataVersion]:
        """
        获取最新版本 / Get latest version
        
        Returns:
            Optional[DataVersion]: 最新版本信息 / Latest version info
        """
        versions = await self.list_versions(limit=1)
        return versions[0] if versions else None
    
    async def push(self, remote: Optional[str] = None) -> None:
        """
        推送数据到远程存储 / Push data to remote storage
        
        Args:
            remote: 远程存储名称 / Remote storage name
        """
        cmd = ["dvc", "push"]
        if remote:
            cmd.extend(["-r", remote])
        await self._run_command(cmd)
    
    async def pull(self, remote: Optional[str] = None) -> None:
        """
        从远程存储拉取数据 / Pull data from remote storage
        
        Args:
            remote: 远程存储名称 / Remote storage name
        """
        cmd = ["dvc", "pull"]
        if remote:
            cmd.extend(["-r", remote])
        await self._run_command(cmd)
    
    async def diff(
        self,
        version_a: str,
        version_b: str
    ) -> Dict[str, Any]:
        """
        比较两个版本的差异 / Compare differences between two versions
        
        Args:
            version_a: 版本A的ID / Version A ID
            version_b: 版本B的ID / Version B ID
        
        Returns:
            Dict: 差异信息 / Difference information
        """
        va = await self.get_version(version_a)
        vb = await self.get_version(version_b)
        
        if not va or not vb:
            raise DVCError(f"版本不存在 / Version not found: {version_a} or {version_b}")
        
        # 计算标的差异 / Calculate symbol differences
        symbols_a = set(va.symbols)
        symbols_b = set(vb.symbols)
        
        return {
            "version_a": version_a,
            "version_b": version_b,
            "added_symbols": list(symbols_b - symbols_a),
            "removed_symbols": list(symbols_a - symbols_b),
            "common_symbols": list(symbols_a & symbols_b),
            "file_count_diff": vb.file_count - va.file_count,
            "size_diff_mb": vb.total_size_mb - va.total_size_mb,
            "time_diff_hours": (vb.created_at - va.created_at).total_seconds() / 3600
        }
    
    async def tag_version(
        self,
        version_id: str,
        tag: str,
        description: str = ""
    ) -> DataVersion:
        """
        为版本添加标签 / Add tag to version
        
        Args:
            version_id: 版本ID / Version ID
            tag: 标签名 / Tag name
            description: 标签描述 / Tag description
        
        Returns:
            DataVersion: 更新后的版本信息 / Updated version info
        """
        versions = self._load_versions()
        
        for i, v in enumerate(versions):
            if v.version_id == version_id:
                # 添加标签到元数据 / Add tag to metadata
                if "tags" not in v.metadata:
                    v.metadata["tags"] = []
                v.metadata["tags"].append({
                    "name": tag,
                    "description": description,
                    "created_at": datetime.utcnow().isoformat()
                })
                versions[i] = v
                self._save_versions(versions)
                return v
        
        raise DVCError(f"版本不存在 / Version not found: {version_id}")
    
    async def find_version_by_tag(self, tag: str) -> Optional[DataVersion]:
        """
        通过标签查找版本 / Find version by tag
        
        Args:
            tag: 标签名 / Tag name
        
        Returns:
            Optional[DataVersion]: 版本信息 / Version info
        """
        versions = self._load_versions()
        
        for v in versions:
            tags = v.metadata.get("tags", [])
            for t in tags:
                if t.get("name") == tag:
                    return v
        
        return None
    
    async def gc(self) -> Dict[str, Any]:
        """
        垃圾回收，清理未使用的缓存 / Garbage collection, clean unused cache
        
        Returns:
            Dict: 清理结果 / Cleanup result
        """
        result = await self._run_command(["dvc", "gc", "-w", "-f"])
        return {
            "success": True,
            "stdout": result.stdout,
            "stderr": result.stderr
        }
    
    async def status(self) -> Dict[str, Any]:
        """
        获取DVC状态 / Get DVC status
        
        Returns:
            Dict: DVC状态信息 / DVC status information
        """
        result = await self._run_command(["dvc", "status"], check=False)
        
        return {
            "has_changes": "changed" in result.stdout.lower() or result.returncode != 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "latest_version": (await self.get_latest_version()),
            "total_versions": len(self._load_versions())
        }


class DVCVersionContext:
    """
    DVC版本上下文管理器 / DVC Version Context Manager
    
    用于在特定数据版本下执行操作，操作完成后自动恢复
    Used to execute operations under specific data version, auto-restore after completion
    
    使用示例 / Usage Example:
        async with DVCVersionContext(manager, "v_20231027_abc123") as ctx:
            # 在指定版本下执行操作 / Execute operations under specified version
            df = await data_service.get_data("AAPL")
    """
    
    def __init__(self, manager: DVCManager, version_id: str):
        """
        初始化版本上下文 / Initialize version context
        
        Args:
            manager: DVC管理器 / DVC manager
            version_id: 目标版本ID / Target version ID
        """
        self._manager = manager
        self._target_version_id = version_id
        self._original_version: Optional[DataVersion] = None
    
    async def __aenter__(self) -> "DVCVersionContext":
        """进入上下文 / Enter context"""
        # 记录当前版本 / Record current version
        self._original_version = await self._manager.get_latest_version()
        
        # 切换到目标版本 / Switch to target version
        await self._manager.checkout(self._target_version_id)
        
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """退出上下文 / Exit context"""
        # 恢复到原始版本 / Restore to original version
        if self._original_version:
            await self._manager.checkout(self._original_version.version_id)
