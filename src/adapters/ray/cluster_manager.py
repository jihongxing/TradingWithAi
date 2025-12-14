"""
Ray集群管理器适配器 / Ray Cluster Manager Adapter

实现Ray集群的连接、资源管理和健康监控
Implements Ray cluster connection, resource management and health monitoring
"""
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from src.services.training_service.interfaces import ClusterManagerInterface
from src.services.training_service.models import ClusterNode, ResourceRequirement
from src.services.training_service.exceptions import (
    ClusterError,
    ResourceError,
    TrainingErrorCode,
    insufficient_resources,
)
from src.services.training_service.repository import ClusterNodeRepository

logger = logging.getLogger(__name__)


class RayClusterManager(ClusterManagerInterface):
    """
    Ray集群管理器 / Ray Cluster Manager
    
    通过适配器模式封装Ray集群操作
    Encapsulates Ray cluster operations through adapter pattern
    """
    
    def __init__(self, node_repository: Optional[ClusterNodeRepository] = None):
        """
        初始化集群管理器 / Initialize cluster manager
        
        Args:
            node_repository: 节点仓库 / Node repository
        """
        self._node_repo = node_repository or ClusterNodeRepository()
        self._is_initialized = False
        self._cluster_address: Optional[str] = None
        self._allocated_resources: Dict[str, ResourceRequirement] = {}  # job_id -> resources
        self._job_queue: List[str] = []  # 等待资源的作业队列 / Queue of jobs waiting for resources
        
        # Prometheus指标 / Prometheus metrics
        self._metrics = {
            "node_count": 0,
            "active_job_count": 0,
            "total_cpu": 0.0,
            "total_gpu": 0.0,
            "total_memory_gb": 0.0,
            "available_cpu": 0.0,
            "available_gpu": 0.0,
            "available_memory_gb": 0.0,
        }
    
    async def initialize(self, address: Optional[str] = None) -> bool:
        """
        初始化集群连接 / Initialize cluster connection
        
        Args:
            address: Ray集群地址(如 "ray://localhost:10001") / Ray cluster address
            
        Returns:
            bool: 是否成功连接 / Whether connection succeeded
            
        Raises:
            ClusterError: 连接失败 / Connection failed
        """
        try:
            # 在实际实现中，这里会调用 ray.init()
            # In actual implementation, this would call ray.init()
            self._cluster_address = address or "auto"
            self._is_initialized = True
            
            # 模拟发现节点 / Simulate node discovery
            await self._discover_nodes()
            
            logger.info(f"Ray cluster initialized with address: {self._cluster_address}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Ray cluster: {e}")
            raise ClusterError(
                code=TrainingErrorCode.CLUSTER_CONNECTION_FAILED,
                message=f"Failed to connect to Ray cluster: {str(e)}",
                details={"address": address},
            )
    
    async def _discover_nodes(self) -> None:
        """
        发现并注册集群节点 / Discover and register cluster nodes
        """
        # 在实际实现中，这里会调用 ray.nodes() 获取节点信息
        # In actual implementation, this would call ray.nodes()
        
        # 模拟头节点 / Simulate head node
        head_node = ClusterNode(
            node_id="head-node-001",
            hostname="ray-head",
            ip_address="192.168.1.100",
            is_head=True,
            total_cpu=8.0,
            total_gpu=1.0,
            total_memory_gb=32.0,
            available_cpu=8.0,
            available_gpu=1.0,
            available_memory_gb=32.0,
            is_healthy=True,
            last_heartbeat=datetime.utcnow(),
        )
        await self._node_repo.create_or_update(head_node)
        
        # 更新指标 / Update metrics
        await self._update_metrics()
    
    async def _update_metrics(self) -> None:
        """
        更新Prometheus指标 / Update Prometheus metrics
        """
        resources = await self._node_repo.get_total_resources()
        nodes = await self._node_repo.list(healthy_only=True)
        
        self._metrics.update({
            "node_count": len(nodes),
            "active_job_count": len(self._allocated_resources),
            "total_cpu": resources["total_cpu"],
            "total_gpu": resources["total_gpu"],
            "total_memory_gb": resources["total_memory_gb"],
            "available_cpu": resources["available_cpu"],
            "available_gpu": resources["available_gpu"],
            "available_memory_gb": resources["available_memory_gb"],
        })
    
    async def get_nodes(self) -> List[ClusterNode]:
        """
        获取所有节点 / Get all nodes
        
        Returns:
            List[ClusterNode]: 节点列表 / List of nodes
        """
        return await self._node_repo.list()
    
    async def get_available_resources(self) -> Dict[str, float]:
        """
        获取可用资源 / Get available resources
        
        Returns:
            Dict[str, float]: 可用资源字典 / Available resources dictionary
        """
        resources = await self._node_repo.get_total_resources()
        return {
            "cpu": resources["available_cpu"],
            "gpu": resources["available_gpu"],
            "memory_gb": resources["available_memory_gb"],
        }
    
    async def allocate_resources(
        self,
        job_id: str,
        cpu: float,
        gpu: float,
        memory_gb: float,
    ) -> bool:
        """
        分配资源 / Allocate resources
        
        Args:
            job_id: 作业ID / Job ID
            cpu: CPU核心数 / CPU cores
            gpu: GPU数量 / GPU count
            memory_gb: 内存(GB) / Memory in GB
            
        Returns:
            bool: 是否成功分配 / Whether allocation succeeded
            
        Raises:
            ResourceError: 资源不足 / Insufficient resources
        """
        available = await self.get_available_resources()
        
        # 检查资源是否充足 / Check if resources are sufficient
        if cpu > available["cpu"]:
            raise insufficient_resources("cpu", cpu, available["cpu"], job_id)
        if gpu > available["gpu"]:
            raise insufficient_resources("gpu", gpu, available["gpu"], job_id)
        if memory_gb > available["memory_gb"]:
            raise insufficient_resources("memory", memory_gb, available["memory_gb"], job_id)
        
        # 记录分配 / Record allocation
        self._allocated_resources[job_id] = ResourceRequirement(
            cpu=cpu,
            gpu=gpu,
            memory_gb=memory_gb,
        )
        
        # 更新节点可用资源 / Update node available resources
        nodes = await self._node_repo.list(healthy_only=True)
        remaining_cpu, remaining_gpu, remaining_memory = cpu, gpu, memory_gb
        
        for node in nodes:
            if remaining_cpu <= 0 and remaining_gpu <= 0 and remaining_memory <= 0:
                break
            
            # 从节点分配资源 / Allocate from node
            alloc_cpu = min(remaining_cpu, node.available_cpu)
            alloc_gpu = min(remaining_gpu, node.available_gpu)
            alloc_memory = min(remaining_memory, node.available_memory_gb)
            
            await self._node_repo.update_resources(
                node.node_id,
                node.available_cpu - alloc_cpu,
                node.available_gpu - alloc_gpu,
                node.available_memory_gb - alloc_memory,
            )
            
            remaining_cpu -= alloc_cpu
            remaining_gpu -= alloc_gpu
            remaining_memory -= alloc_memory
        
        await self._update_metrics()
        logger.info(f"Allocated resources for job {job_id}: cpu={cpu}, gpu={gpu}, memory={memory_gb}GB")
        return True
    
    async def release_resources(self, job_id: str) -> bool:
        """
        释放资源 / Release resources
        
        Args:
            job_id: 作业ID / Job ID
            
        Returns:
            bool: 是否成功释放 / Whether release succeeded
        """
        if job_id not in self._allocated_resources:
            return False
        
        resources = self._allocated_resources.pop(job_id)
        
        # 归还资源到节点 / Return resources to nodes
        nodes = await self._node_repo.list(healthy_only=True)
        remaining_cpu, remaining_gpu, remaining_memory = resources.cpu, resources.gpu, resources.memory_gb
        
        for node in nodes:
            if remaining_cpu <= 0 and remaining_gpu <= 0 and remaining_memory <= 0:
                break
            
            # 计算可归还的资源 / Calculate resources to return
            return_cpu = min(remaining_cpu, node.total_cpu - node.available_cpu)
            return_gpu = min(remaining_gpu, node.total_gpu - node.available_gpu)
            return_memory = min(remaining_memory, node.total_memory_gb - node.available_memory_gb)
            
            await self._node_repo.update_resources(
                node.node_id,
                node.available_cpu + return_cpu,
                node.available_gpu + return_gpu,
                node.available_memory_gb + return_memory,
            )
            
            remaining_cpu -= return_cpu
            remaining_gpu -= return_gpu
            remaining_memory -= return_memory
        
        await self._update_metrics()
        logger.info(f"Released resources for job {job_id}")
        
        # 处理等待队列 / Process waiting queue
        await self._process_job_queue()
        
        return True
    
    async def _process_job_queue(self) -> None:
        """
        处理等待资源的作业队列 / Process queue of jobs waiting for resources
        """
        # 在实际实现中，这里会尝试为队列中的作业分配资源
        # In actual implementation, this would try to allocate resources for queued jobs
        pass
    
    async def queue_job(self, job_id: str) -> int:
        """
        将作业加入等待队列 / Add job to waiting queue
        
        Args:
            job_id: 作业ID / Job ID
            
        Returns:
            int: 队列位置 / Queue position
        """
        if job_id not in self._job_queue:
            self._job_queue.append(job_id)
        return self._job_queue.index(job_id) + 1
    
    async def scale_cluster(self, num_workers: int) -> bool:
        """
        扩缩集群 / Scale cluster
        
        Args:
            num_workers: 目标工作节点数 / Target worker count
            
        Returns:
            bool: 是否成功扩缩 / Whether scaling succeeded
        """
        # 在实际实现中，这里会调用Ray的自动扩缩功能
        # In actual implementation, this would use Ray's autoscaling
        logger.info(f"Scaling cluster to {num_workers} workers")
        return True
    
    async def health_check(self) -> Dict[str, Any]:
        """
        健康检查 / Health check
        
        Returns:
            Dict[str, Any]: 健康状态信息 / Health status information
        """
        nodes = await self._node_repo.list()
        healthy_nodes = [n for n in nodes if n.is_healthy]
        
        # 检查心跳超时 / Check heartbeat timeout
        timeout_threshold = datetime.utcnow() - timedelta(seconds=30)
        for node in nodes:
            if node.last_heartbeat < timeout_threshold:
                await self._node_repo.update_health(node.node_id, False)
        
        is_healthy = len(healthy_nodes) > 0 and any(n.is_head for n in healthy_nodes)
        
        return {
            "is_healthy": is_healthy,
            "node_count": len(nodes),
            "healthy_node_count": len(healthy_nodes),
            "active_jobs": len(self._allocated_resources),
            "queued_jobs": len(self._job_queue),
            "cluster_address": self._cluster_address,
            "is_initialized": self._is_initialized,
        }
    
    async def get_metrics(self) -> Dict[str, Any]:
        """
        获取Prometheus指标 / Get Prometheus metrics
        
        Returns:
            Dict[str, Any]: 指标数据 / Metrics data
        """
        await self._update_metrics()
        return self._metrics.copy()
    
    async def update_node_heartbeat(self, node_id: str) -> bool:
        """
        更新节点心跳 / Update node heartbeat
        
        Args:
            node_id: 节点ID / Node ID
            
        Returns:
            bool: 是否成功 / Whether succeeded
        """
        return await self._node_repo.update_heartbeat(node_id)
