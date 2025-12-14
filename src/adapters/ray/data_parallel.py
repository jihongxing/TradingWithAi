"""
Ray数据并行训练适配器 / Ray Data Parallel Training Adapter

实现数据并行训练的数据分区、梯度聚合和批次分发
Implements data partitioning, gradient aggregation and batch distribution for data parallel training
"""
import logging
import math
from typing import Any, Dict, List, Optional
import numpy as np

from src.services.training_service.models import GradientStrategy

logger = logging.getLogger(__name__)


class DataParallelTrainer:
    """
    数据并行训练器 / Data Parallel Trainer
    
    实现数据并行训练的核心功能
    Implements core functionality for data parallel training
    """
    
    def __init__(
        self,
        num_workers: int,
        gradient_strategy: GradientStrategy = GradientStrategy.ALL_REDUCE,
        prefetch_buffer_size: int = 2,
    ):
        """
        初始化数据并行训练器 / Initialize data parallel trainer
        
        Args:
            num_workers: 工作节点数 / Number of workers
            gradient_strategy: 梯度聚合策略 / Gradient aggregation strategy
            prefetch_buffer_size: 预取缓冲区大小 / Prefetch buffer size
        """
        self._num_workers = num_workers
        self._gradient_strategy = gradient_strategy
        self._prefetch_buffer_size = prefetch_buffer_size
        self._worker_gradients: Dict[int, np.ndarray] = {}
        self._prefetch_queue: List[np.ndarray] = []
    
    def partition_data(
        self,
        dataset_size: int,
        batch_size: int,
    ) -> List[Dict[str, Any]]:
        """
        分区数据 / Partition data
        
        将数据集均匀分配到各工作节点
        Distribute dataset evenly across workers
        
        Args:
            dataset_size: 数据集大小 / Dataset size
            batch_size: 批次大小 / Batch size
            
        Returns:
            List[Dict[str, Any]]: 各工作节点的分区信息 / Partition info for each worker
        """
        # 计算每个工作节点的数据量 / Calculate data per worker
        base_size = dataset_size // self._num_workers
        remainder = dataset_size % self._num_workers
        
        partitions = []
        current_start = 0
        
        for worker_id in range(self._num_workers):
            # 前remainder个工作节点多分配一个样本 / First remainder workers get one extra sample
            partition_size = base_size + (1 if worker_id < remainder else 0)
            
            partition = {
                "worker_id": worker_id,
                "start_index": current_start,
                "end_index": current_start + partition_size,
                "size": partition_size,
                "num_batches": math.ceil(partition_size / batch_size),
            }
            partitions.append(partition)
            
            current_start += partition_size
        
        logger.info(
            f"Partitioned {dataset_size} samples across {self._num_workers} workers "
            f"(~{base_size} per worker)"
        )
        
        return partitions
    
    def distribute_batch(
        self,
        batch_size: int,
    ) -> List[Dict[str, Any]]:
        """
        分发批次 / Distribute batch
        
        将批次均匀分配到各工作节点
        Distribute batch evenly across workers
        
        Args:
            batch_size: 总批次大小 / Total batch size
            
        Returns:
            List[Dict[str, Any]]: 各工作节点的批次信息 / Batch info for each worker
        """
        # 计算每个工作节点的批次大小 / Calculate batch size per worker
        base_batch = batch_size // self._num_workers
        remainder = batch_size % self._num_workers
        
        distributions = []
        current_start = 0
        
        for worker_id in range(self._num_workers):
            worker_batch_size = base_batch + (1 if worker_id < remainder else 0)
            
            distribution = {
                "worker_id": worker_id,
                "batch_start": current_start,
                "batch_end": current_start + worker_batch_size,
                "batch_size": worker_batch_size,
            }
            distributions.append(distribution)
            
            current_start += worker_batch_size
        
        return distributions
    
    def aggregate_gradients(
        self,
        worker_gradients: Dict[int, np.ndarray],
    ) -> np.ndarray:
        """
        聚合梯度 / Aggregate gradients
        
        根据配置的策略聚合各工作节点的梯度
        Aggregate gradients from workers based on configured strategy
        
        Args:
            worker_gradients: 各工作节点的梯度 / Gradients from each worker
            
        Returns:
            np.ndarray: 聚合后的梯度 / Aggregated gradient
        """
        if not worker_gradients:
            raise ValueError("No gradients to aggregate")
        
        gradients = list(worker_gradients.values())
        
        if self._gradient_strategy == GradientStrategy.ALL_REDUCE:
            # All-Reduce: 计算所有梯度的平均值 / Calculate mean of all gradients
            aggregated = np.mean(gradients, axis=0)
            
        elif self._gradient_strategy == GradientStrategy.RING_ALL_REDUCE:
            # Ring All-Reduce: 模拟环形聚合 / Simulate ring aggregation
            # 实际效果与All-Reduce相同，但通信模式不同
            # Same result as All-Reduce but different communication pattern
            aggregated = np.mean(gradients, axis=0)
            
        elif self._gradient_strategy == GradientStrategy.PARAMETER_SERVER:
            # Parameter Server: 在参数服务器上聚合 / Aggregate on parameter server
            # 这里简化为求和后除以工作节点数 / Simplified to sum divided by worker count
            aggregated = np.sum(gradients, axis=0) / len(gradients)
            
        else:
            raise ValueError(f"Unknown gradient strategy: {self._gradient_strategy}")
        
        logger.debug(f"Aggregated gradients from {len(gradients)} workers using {self._gradient_strategy.value}")
        
        return aggregated
    
    def submit_gradient(self, worker_id: int, gradient: np.ndarray) -> None:
        """
        提交工作节点梯度 / Submit worker gradient
        
        Args:
            worker_id: 工作节点ID / Worker ID
            gradient: 梯度 / Gradient
        """
        self._worker_gradients[worker_id] = gradient
    
    def get_aggregated_gradient(self) -> Optional[np.ndarray]:
        """
        获取聚合梯度 / Get aggregated gradient
        
        当所有工作节点都提交梯度后返回聚合结果
        Returns aggregated result when all workers have submitted
        
        Returns:
            Optional[np.ndarray]: 聚合梯度或None / Aggregated gradient or None
        """
        if len(self._worker_gradients) < self._num_workers:
            return None
        
        aggregated = self.aggregate_gradients(self._worker_gradients)
        self._worker_gradients.clear()
        
        return aggregated
    
    def prefetch_data(self, data_batch: np.ndarray) -> None:
        """
        预取数据 / Prefetch data
        
        将数据加入预取队列以减少工作节点空闲时间
        Add data to prefetch queue to minimize worker idle time
        
        Args:
            data_batch: 数据批次 / Data batch
        """
        if len(self._prefetch_queue) < self._prefetch_buffer_size:
            self._prefetch_queue.append(data_batch)
            logger.debug(f"Prefetched batch, queue size: {len(self._prefetch_queue)}")
    
    def get_prefetched_data(self) -> Optional[np.ndarray]:
        """
        获取预取数据 / Get prefetched data
        
        Returns:
            Optional[np.ndarray]: 预取的数据批次或None / Prefetched data batch or None
        """
        if self._prefetch_queue:
            return self._prefetch_queue.pop(0)
        return None
    
    def get_prefetch_queue_size(self) -> int:
        """
        获取预取队列大小 / Get prefetch queue size
        
        Returns:
            int: 队列大小 / Queue size
        """
        return len(self._prefetch_queue)
    
    def validate_partition_correctness(
        self,
        partitions: List[Dict[str, Any]],
        dataset_size: int,
        batch_size: int,
    ) -> bool:
        """
        验证分区正确性 / Validate partition correctness
        
        确保每个工作节点接收约 D/N 个数据点（容差为batch_size）
        Ensure each worker receives approximately D/N data points (tolerance: batch_size)
        
        Args:
            partitions: 分区列表 / List of partitions
            dataset_size: 数据集大小 / Dataset size
            batch_size: 批次大小 / Batch size
            
        Returns:
            bool: 是否正确 / Whether correct
        """
        expected_per_worker = dataset_size / self._num_workers
        
        total_assigned = 0
        for partition in partitions:
            size = partition["size"]
            total_assigned += size
            
            # 检查是否在容差范围内 / Check if within tolerance
            if abs(size - expected_per_worker) > batch_size:
                logger.warning(
                    f"Worker {partition['worker_id']} has {size} samples, "
                    f"expected ~{expected_per_worker}"
                )
                return False
        
        # 检查总数是否正确 / Check if total is correct
        if total_assigned != dataset_size:
            logger.warning(f"Total assigned {total_assigned} != dataset size {dataset_size}")
            return False
        
        return True
    
    def validate_gradient_aggregation(
        self,
        worker_gradients: Dict[int, np.ndarray],
        aggregated: np.ndarray,
    ) -> bool:
        """
        验证梯度聚合正确性 / Validate gradient aggregation correctness
        
        对于All-Reduce策略，聚合梯度应等于所有工作节点梯度的平均值
        For All-Reduce strategy, aggregated gradient should equal mean of all worker gradients
        
        Args:
            worker_gradients: 各工作节点的梯度 / Gradients from each worker
            aggregated: 聚合后的梯度 / Aggregated gradient
            
        Returns:
            bool: 是否正确 / Whether correct
        """
        if self._gradient_strategy in [GradientStrategy.ALL_REDUCE, GradientStrategy.RING_ALL_REDUCE]:
            expected = np.mean(list(worker_gradients.values()), axis=0)
            return np.allclose(aggregated, expected)
        
        return True
