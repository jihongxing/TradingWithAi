"""
ONNX导出器 / ONNX Exporter

提供PyTorch模型到ONNX格式的导出功能
Provides PyTorch to ONNX format export functionality
"""
import logging
from typing import Any, Optional, Tuple

import numpy as np

from ..models import ExportFormat
from ..exceptions import ExportError, ErrorCode


logger = logging.getLogger(__name__)


class ONNXExporter:
    """
    ONNX导出器 / ONNX Exporter
    
    将PyTorch模型导出为ONNX格式
    Exports PyTorch models to ONNX format
    """
    
    async def export(
        self,
        model: Any,
        input_shape: Tuple[int, ...],
        output_path: str,
        opset_version: int = 13,
        dynamic_axes: Optional[dict] = None
    ) -> str:
        """
        导出ONNX模型 / Export ONNX model
        
        Args:
            model: PyTorch模型 / PyTorch model
            input_shape: 输入形状 / Input shape
            output_path: 输出路径 / Output path
            opset_version: ONNX opset版本 / ONNX opset version
            dynamic_axes: 动态轴配置 / Dynamic axes config
            
        Returns:
            str: 导出文件路径 / Exported file path
        """
        try:
            import torch
            
            model.eval()
            
            # 创建示例输入 / Create example input
            dummy_input = torch.randn(*input_shape)
            
            # 导出ONNX / Export ONNX
            torch.onnx.export(
                model,
                dummy_input,
                output_path,
                opset_version=opset_version,
                input_names=['input'],
                output_names=['output'],
                dynamic_axes=dynamic_axes or {'input': {0: 'batch_size'}, 'output': {0: 'batch_size'}}
            )
            
            logger.info(f"ONNX model exported to: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"ONNX export failed: {e}")
            raise ExportError(
                message=f"Failed to export ONNX model: {str(e)}",
                code=ErrorCode.EXP_ONNX_FAILED,
                export_format="onnx",
                output_path=output_path
            )
    
    async def validate(
        self,
        source_model: Any,
        onnx_path: str,
        test_input: np.ndarray,
        tolerance: float = 1e-5
    ) -> bool:
        """
        验证ONNX模型输出一致性 / Validate ONNX model output consistency
        
        Args:
            source_model: 源PyTorch模型 / Source PyTorch model
            onnx_path: ONNX模型路径 / ONNX model path
            test_input: 测试输入 / Test input
            tolerance: 容忍度 / Tolerance
            
        Returns:
            bool: 是否一致 / Whether consistent
        """
        try:
            import torch
            import onnxruntime as ort
            
            # PyTorch推理 / PyTorch inference
            source_model.eval()
            with torch.no_grad():
                input_tensor = torch.from_numpy(test_input).float()
                pytorch_output = source_model(input_tensor).numpy()
            
            # ONNX推理 / ONNX inference
            session = ort.InferenceSession(onnx_path)
            onnx_output = session.run(None, {'input': test_input.astype(np.float32)})[0]
            
            # 比较输出 / Compare outputs
            max_diff = np.max(np.abs(pytorch_output - onnx_output))
            is_valid = max_diff <= tolerance
            
            logger.info(f"ONNX validation: max_diff={max_diff:.6f}, valid={is_valid}")
            return is_valid
            
        except Exception as e:
            logger.error(f"ONNX validation failed: {e}")
            raise ExportError(
                message=f"Failed to validate ONNX model: {str(e)}",
                code=ErrorCode.EXP_VALIDATION_FAILED,
                export_format="onnx"
            )
