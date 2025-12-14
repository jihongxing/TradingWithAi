"""
统一模型导出服务 / Unified Model Export Service

提供多格式模型导出功能
Provides multi-format model export functionality
"""
import logging
from typing import Any, Optional, Tuple
from uuid import UUID

import numpy as np

from ..models import ExportFormat, QuantizationPrecision
from ..interfaces import ModelExporterInterface
from ..exceptions import ExportError, ErrorCode
from .onnx_exporter import ONNXExporter


logger = logging.getLogger(__name__)


class ModelExportService(ModelExporterInterface):
    """
    统一模型导出服务 / Unified Model Export Service
    
    支持ONNX、TensorRT、TorchScript格式导出
    Supports ONNX, TensorRT, TorchScript format export
    """
    
    def __init__(self):
        """初始化导出服务 / Initialize export service"""
        self._onnx_exporter = ONNXExporter()
    
    async def export_onnx(
        self,
        model: Any,
        input_shape: Tuple[int, ...],
        output_path: str,
        opset_version: int = 13
    ) -> str:
        """导出ONNX格式 / Export to ONNX format"""
        return await self._onnx_exporter.export(model, input_shape, output_path, opset_version)
    
    async def export_tensorrt(
        self,
        onnx_path: str,
        output_path: str,
        precision: QuantizationPrecision = QuantizationPrecision.FP16
    ) -> str:
        """
        导出TensorRT格式 / Export to TensorRT format
        
        Args:
            onnx_path: ONNX模型路径 / ONNX model path
            output_path: 输出路径 / Output path
            precision: 精度 / Precision
            
        Returns:
            str: 导出文件路径 / Exported file path
        """
        try:
            # TensorRT导出需要NVIDIA GPU和tensorrt库 / TensorRT export requires NVIDIA GPU and tensorrt library
            import tensorrt as trt
            
            TRT_LOGGER = trt.Logger(trt.Logger.WARNING)
            builder = trt.Builder(TRT_LOGGER)
            network = builder.create_network(1 << int(trt.NetworkDefinitionCreationFlag.EXPLICIT_BATCH))
            parser = trt.OnnxParser(network, TRT_LOGGER)
            
            # 解析ONNX / Parse ONNX
            with open(onnx_path, 'rb') as f:
                if not parser.parse(f.read()):
                    raise ExportError(
                        message="Failed to parse ONNX model",
                        code=ErrorCode.EXP_TENSORRT_FAILED
                    )
            
            # 配置构建器 / Configure builder
            config = builder.create_builder_config()
            config.max_workspace_size = 1 << 30  # 1GB
            
            if precision == QuantizationPrecision.FP16:
                config.set_flag(trt.BuilderFlag.FP16)
            
            # 构建引擎 / Build engine
            engine = builder.build_engine(network, config)
            
            # 保存引擎 / Save engine
            with open(output_path, 'wb') as f:
                f.write(engine.serialize())
            
            logger.info(f"TensorRT engine exported to: {output_path}")
            return output_path
            
        except ImportError:
            raise ExportError(
                message="TensorRT is not installed",
                code=ErrorCode.EXP_TENSORRT_FAILED
            )
        except Exception as e:
            logger.error(f"TensorRT export failed: {e}")
            raise ExportError(
                message=f"Failed to export TensorRT model: {str(e)}",
                code=ErrorCode.EXP_TENSORRT_FAILED,
                output_path=output_path
            )

    
    async def export_torchscript(
        self,
        model: Any,
        output_path: str,
        use_trace: bool = True,
        example_input: Optional[Any] = None
    ) -> str:
        """
        导出TorchScript格式 / Export to TorchScript format
        
        Args:
            model: PyTorch模型 / PyTorch model
            output_path: 输出路径 / Output path
            use_trace: 使用trace还是script / Use trace or script
            example_input: 示例输入 / Example input
            
        Returns:
            str: 导出文件路径 / Exported file path
        """
        try:
            import torch
            
            model.eval()
            
            if use_trace:
                if example_input is None:
                    raise ExportError(
                        message="Example input is required for tracing",
                        code=ErrorCode.EXP_TORCHSCRIPT_FAILED
                    )
                scripted = torch.jit.trace(model, example_input)
            else:
                scripted = torch.jit.script(model)
            
            # 优化脚本 / Optimize script
            scripted = torch.jit.optimize_for_inference(scripted)
            
            # 保存 / Save
            scripted.save(output_path)
            
            logger.info(f"TorchScript model exported to: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"TorchScript export failed: {e}")
            raise ExportError(
                message=f"Failed to export TorchScript model: {str(e)}",
                code=ErrorCode.EXP_TORCHSCRIPT_FAILED,
                output_path=output_path
            )
    
    async def validate_export(
        self,
        source_model: Any,
        exported_path: str,
        export_format: ExportFormat,
        test_input: np.ndarray
    ) -> bool:
        """
        验证导出模型输出一致性 / Validate exported model output consistency
        
        Args:
            source_model: 源模型 / Source model
            exported_path: 导出文件路径 / Exported file path
            export_format: 导出格式 / Export format
            test_input: 测试输入 / Test input
            
        Returns:
            bool: 是否一致 / Whether consistent
        """
        if export_format == ExportFormat.ONNX:
            return await self._onnx_exporter.validate(source_model, exported_path, test_input)
        elif export_format == ExportFormat.TORCHSCRIPT:
            return await self._validate_torchscript(source_model, exported_path, test_input)
        else:
            logger.warning(f"Validation not implemented for format: {export_format}")
            return True
    
    async def _validate_torchscript(
        self,
        source_model: Any,
        script_path: str,
        test_input: np.ndarray,
        tolerance: float = 1e-5
    ) -> bool:
        """验证TorchScript模型 / Validate TorchScript model"""
        try:
            import torch
            
            # 加载TorchScript模型 / Load TorchScript model
            scripted = torch.jit.load(script_path)
            scripted.eval()
            source_model.eval()
            
            with torch.no_grad():
                input_tensor = torch.from_numpy(test_input).float()
                source_output = source_model(input_tensor).numpy()
                script_output = scripted(input_tensor).numpy()
            
            max_diff = np.max(np.abs(source_output - script_output))
            return max_diff <= tolerance
            
        except Exception as e:
            logger.error(f"TorchScript validation failed: {e}")
            return False
