"""
基准测试服务 / Benchmark Service

提供模型性能基准测试功能
Provides model performance benchmarking functionality
"""
import logging
import time
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

import numpy as np

from ..models import BenchmarkResult
from ..interfaces import BenchmarkServiceInterface


logger = logging.getLogger(__name__)


class BenchmarkService(BenchmarkServiceInterface):
    """
    基准测试服务 / Benchmark Service
    
    测量模型延迟、吞吐量和资源使用
    Measures model latency, throughput and resource usage
    """
    
    def __init__(self, inference_service: Optional[Any] = None):
        """
        初始化基准测试服务 / Initialize benchmark service
        
        Args:
            inference_service: 推理服务 / Inference service
        """
        self._inference = inference_service
    
    async def run_benchmark(
        self,
        model_id: UUID,
        version: int,
        sample_data: np.ndarray,
        num_iterations: int = 1000,
        warmup_iterations: int = 100
    ) -> BenchmarkResult:
        """
        运行基准测试 / Run benchmark
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            sample_data: 样本数据 / Sample data
            num_iterations: 迭代次数 / Number of iterations
            warmup_iterations: 预热迭代次数 / Warmup iterations
            
        Returns:
            BenchmarkResult: 基准测试结果 / Benchmark result
        """
        logger.info(f"Starting benchmark: model={model_id}, v={version}, iterations={num_iterations}")
        
        latencies = []
        
        # 预热 / Warmup
        for _ in range(warmup_iterations):
            await self._run_single_inference(model_id, version, sample_data)
        
        # 正式测试 / Actual benchmark
        start_total = time.perf_counter()
        for _ in range(num_iterations):
            start = time.perf_counter()
            await self._run_single_inference(model_id, version, sample_data)
            latency = (time.perf_counter() - start) * 1000  # ms
            latencies.append(latency)
        total_time = time.perf_counter() - start_total

        
        # 计算统计指标 / Calculate statistics
        latencies_np = np.array(latencies)
        p50 = float(np.percentile(latencies_np, 50))
        p95 = float(np.percentile(latencies_np, 95))
        p99 = float(np.percentile(latencies_np, 99))
        throughput = num_iterations / total_time
        
        # 获取资源使用 / Get resource usage
        memory_mb, cpu_percent = self._get_resource_usage()
        
        result = BenchmarkResult(
            model_id=model_id,
            model_version=version,
            latency_p50_ms=p50,
            latency_p95_ms=p95,
            latency_p99_ms=p99,
            throughput_qps=throughput,
            memory_mb=memory_mb,
            cpu_percent=cpu_percent,
            sample_count=num_iterations,
            warmup_iterations=warmup_iterations,
            config={
                "num_iterations": num_iterations,
                "warmup_iterations": warmup_iterations,
                "sample_size": len(sample_data)
            }
        )
        
        logger.info(f"Benchmark completed: P50={p50:.2f}ms, P95={p95:.2f}ms, P99={p99:.2f}ms, QPS={throughput:.1f}")
        return result
    
    async def _run_single_inference(
        self,
        model_id: UUID,
        version: int,
        sample_data: np.ndarray
    ) -> Any:
        """执行单次推理 / Execute single inference"""
        if self._inference:
            from ..models import InferenceRequest
            request = InferenceRequest(
                model_id=model_id,
                model_version=version,
                input_data={"features": sample_data.tolist()},
                use_cache=False
            )
            return await self._inference.predict(request)
        else:
            # 模拟推理延迟 / Simulate inference latency
            await self._simulate_inference()
            return {"prediction": 0.5}
    
    async def _simulate_inference(self) -> None:
        """模拟推理延迟 / Simulate inference latency"""
        import asyncio
        await asyncio.sleep(0.01)  # 10ms
    
    def _get_resource_usage(self) -> Tuple[float, float]:
        """获取资源使用 / Get resource usage"""
        try:
            import psutil
            process = psutil.Process()
            memory_mb = process.memory_info().rss / (1024 * 1024)
            cpu_percent = process.cpu_percent()
            return memory_mb, cpu_percent
        except ImportError:
            return 0.0, 0.0
    
    async def compare_models(
        self,
        model_configs: List[Tuple[UUID, int]],
        sample_data: np.ndarray,
        num_iterations: int = 1000
    ) -> List[BenchmarkResult]:
        """
        比较多个模型性能 / Compare multiple models performance
        
        Args:
            model_configs: 模型配置列表 [(model_id, version), ...] / Model configs
            sample_data: 样本数据 / Sample data
            num_iterations: 迭代次数 / Number of iterations
            
        Returns:
            List[BenchmarkResult]: 基准测试结果列表 / List of benchmark results
        """
        results = []
        for model_id, version in model_configs:
            result = await self.run_benchmark(
                model_id, version, sample_data, num_iterations
            )
            results.append(result)
        return results
    
    async def generate_report(
        self,
        results: List[BenchmarkResult]
    ) -> Dict[str, Any]:
        """
        生成比较报告 / Generate comparison report
        
        Args:
            results: 基准测试结果列表 / List of benchmark results
            
        Returns:
            Dict[str, Any]: 比较报告 / Comparison report
        """
        if not results:
            return {"error": "No results to compare"}
        
        report = {
            "summary": {
                "total_models": len(results),
                "best_latency_p99": min(r.latency_p99_ms for r in results),
                "best_throughput": max(r.throughput_qps for r in results),
            },
            "models": []
        }
        
        for result in results:
            report["models"].append({
                "model_id": str(result.model_id),
                "version": result.model_version,
                "latency_p50_ms": result.latency_p50_ms,
                "latency_p95_ms": result.latency_p95_ms,
                "latency_p99_ms": result.latency_p99_ms,
                "throughput_qps": result.throughput_qps,
                "memory_mb": result.memory_mb
            })
        
        return report
