"""
推理服务 / Inference Service

提供模型加载和推理功能，集成缓存
Provides model loading and inference with cache integration
"""
import logging
import time
from typing import Any, Dict, List, Optional
from uuid import UUID

import numpy as np

from ..models import (
    ExportFormat,
    CacheLevel,
    InferenceRequest,
    InferenceResponse,
)
from ..interfaces import InferenceServiceInterface
from ..cache.manager import CacheManager
from ..cache.key_builder import CacheKeyBuilder
from ..exceptions import InferenceError, ErrorCode


logger = logging.getLogger(__name__)


class InferenceService(InferenceServiceInterface):
    """
    推理服务 / Inference Service
    
    提供模型推理功能，支持缓存和批量处理
    Provides model inference with caching and batch processing support
    
    Attributes:
        cache_manager: 缓存管理器 / Cache manager
        loaded_models: 已加载的模型 / Loaded models
    """
    
    def __init__(
        self,
        cache_manager: Optional[CacheManager] = None
    ):
        """
        初始化推理服务 / Initialize inference service
        
        Args:
            cache_manager: 缓存管理器 / Cache manager
        """
        self._cache = cache_manager
        self._loaded_models: Dict[str, Any] = {}  # key: "{model_id}:{version}"
        self._model_formats: Dict[str, ExportFormat] = {}
    
    def _get_model_key(self, model_id: UUID, version: int) -> str:
        """生成模型键 / Generate model key"""
        return f"{model_id}:{version}"
    
    async def load_model(
        self,
        model_path: str,
        export_format: ExportFormat,
        model_id: Optional[UUID] = None,
        version: Optional[int] = None
    ) -> Any:
        """
        加载模型到内存 / Load model to memory
        
        Args:
            model_path: 模型路径 / Model path
            export_format: 导出格式 / Export format
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            
        Returns:
            Any: 加载的运行时 / Loaded runtime
        """
        try:
            if export_format == ExportFormat.ONNX:
                runtime = await self._load_onnx(model_path)
            elif export_format == ExportFormat.TORCHSCRIPT:
                runtime = await self._load_torchscript(model_path)
            elif export_format == ExportFormat.PYTORCH:
                runtime = await self._load_pytorch(model_path)
            else:
                raise InferenceError(
                    message=f"Unsupported format: {export_format}",
                    code=ErrorCode.INF_MODEL_NOT_LOADED
                )

            
            # 存储已加载的模型 / Store loaded model
            if model_id and version:
                key = self._get_model_key(model_id, version)
                self._loaded_models[key] = runtime
                self._model_formats[key] = export_format
            
            logger.info(f"Model loaded: {model_path}, format={export_format}")
            return runtime
            
        except InferenceError:
            raise
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise InferenceError(
                message=f"Failed to load model: {str(e)}",
                code=ErrorCode.INF_MODEL_NOT_LOADED
            )
    
    async def _load_onnx(self, model_path: str) -> Any:
        """加载ONNX模型 / Load ONNX model"""
        import onnxruntime as ort
        return ort.InferenceSession(model_path)
    
    async def _load_torchscript(self, model_path: str) -> Any:
        """加载TorchScript模型 / Load TorchScript model"""
        import torch
        model = torch.jit.load(model_path)
        model.eval()
        return model
    
    async def _load_pytorch(self, model_path: str) -> Any:
        """加载PyTorch模型 / Load PyTorch model"""
        import torch
        model = torch.load(model_path)
        model.eval()
        return model
    
    async def predict(
        self,
        request: InferenceRequest
    ) -> InferenceResponse:
        """
        单次预测 / Single prediction
        
        Args:
            request: 推理请求 / Inference request
            
        Returns:
            InferenceResponse: 推理响应 / Inference response
        """
        start_time = time.perf_counter()
        
        # 计算输入哈希 / Compute input hash
        input_hash = CacheKeyBuilder.compute_input_hash(request.input_data)
        
        # 尝试从缓存获取 / Try to get from cache
        if request.use_cache and self._cache:
            cache_result = await self._cache.get(
                request.model_id,
                request.model_version,
                input_hash
            )
            if cache_result:
                latency = (time.perf_counter() - start_time) * 1000
                return InferenceResponse(
                    model_id=request.model_id,
                    model_version=request.model_version,
                    output=cache_result[0],
                    latency_ms=latency,
                    cached=True,
                    cache_level=cache_result[1]
                )
        
        # 执行推理 / Execute inference
        key = self._get_model_key(request.model_id, request.model_version)
        if key not in self._loaded_models:
            raise InferenceError(
                message=f"Model not loaded: {request.model_id} v{request.model_version}",
                code=ErrorCode.INF_MODEL_NOT_LOADED,
                model_id=str(request.model_id)
            )
        
        runtime = self._loaded_models[key]
        export_format = self._model_formats[key]
        
        try:
            output = await self._run_inference(runtime, export_format, request.input_data)
        except Exception as e:
            raise InferenceError(
                message=f"Inference failed: {str(e)}",
                code=ErrorCode.INF_PREDICTION_FAILED,
                model_id=str(request.model_id)
            )
        
        latency = (time.perf_counter() - start_time) * 1000
        
        # 存入缓存 / Store in cache
        if request.use_cache and self._cache:
            await self._cache.set(
                request.model_id,
                request.model_version,
                input_hash,
                output,
                CacheLevel.L1
            )
        
        return InferenceResponse(
            model_id=request.model_id,
            model_version=request.model_version,
            output=output,
            latency_ms=latency,
            cached=False
        )

    
    async def _run_inference(
        self,
        runtime: Any,
        export_format: ExportFormat,
        input_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        执行推理 / Execute inference
        
        Args:
            runtime: 运行时 / Runtime
            export_format: 导出格式 / Export format
            input_data: 输入数据 / Input data
            
        Returns:
            Dict[str, Any]: 输出数据 / Output data
        """
        import torch
        
        # 准备输入 / Prepare input
        if "features" in input_data:
            features = np.array(input_data["features"], dtype=np.float32)
        else:
            features = np.array(list(input_data.values()), dtype=np.float32)
        
        if export_format == ExportFormat.ONNX:
            # ONNX推理 / ONNX inference
            input_name = runtime.get_inputs()[0].name
            output = runtime.run(None, {input_name: features.reshape(1, -1)})[0]
        else:
            # PyTorch/TorchScript推理 / PyTorch/TorchScript inference
            with torch.no_grad():
                input_tensor = torch.from_numpy(features).float().unsqueeze(0)
                output = runtime(input_tensor).numpy()
        
        return {"prediction": float(output.flatten()[0])}
    
    async def batch_predict(
        self,
        requests: List[InferenceRequest]
    ) -> List[InferenceResponse]:
        """
        批量预测 / Batch prediction
        
        Args:
            requests: 推理请求列表 / List of inference requests
            
        Returns:
            List[InferenceResponse]: 推理响应列表 / List of inference responses
        """
        responses = []
        for request in requests:
            try:
                response = await self.predict(request)
                responses.append(response)
            except InferenceError as e:
                # 部分失败处理 / Partial failure handling
                responses.append(InferenceResponse(
                    model_id=request.model_id,
                    model_version=request.model_version,
                    output={"error": str(e)},
                    latency_ms=0,
                    cached=False
                ))
        return responses
    
    async def warmup(
        self,
        model_id: UUID,
        version: int,
        sample_input: np.ndarray
    ) -> float:
        """
        模型预热 / Model warmup
        
        Args:
            model_id: 模型ID / Model ID
            version: 版本号 / Version number
            sample_input: 样本输入 / Sample input
            
        Returns:
            float: 预热耗时(毫秒) / Warmup time in ms
        """
        start_time = time.perf_counter()
        
        request = InferenceRequest(
            model_id=model_id,
            model_version=version,
            input_data={"features": sample_input.tolist()},
            use_cache=False
        )
        
        # 执行多次预热 / Execute multiple warmup runs
        for _ in range(10):
            await self.predict(request)
        
        warmup_time = (time.perf_counter() - start_time) * 1000
        logger.info(f"Model warmup completed: {model_id} v{version}, time={warmup_time:.2f}ms")
        return warmup_time
    
    def is_model_loaded(self, model_id: UUID, version: int) -> bool:
        """检查模型是否已加载 / Check if model is loaded"""
        key = self._get_model_key(model_id, version)
        return key in self._loaded_models
    
    async def unload_model(self, model_id: UUID, version: int) -> bool:
        """卸载模型 / Unload model"""
        key = self._get_model_key(model_id, version)
        if key in self._loaded_models:
            del self._loaded_models[key]
            del self._model_formats[key]
            logger.info(f"Model unloaded: {model_id} v{version}")
            return True
        return False
