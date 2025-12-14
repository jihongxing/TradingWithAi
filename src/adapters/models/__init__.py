"""
模型适配器模块 / Model Adapters Module

提供模型管理相关的适配器
Provides adapters for model management

注意：部分适配器需要额外依赖，使用延迟导入
Note: Some adapters require additional dependencies, using lazy imports
"""
from .mlflow_adapter import MLflowAdapter, MLflowConfig
from .cache_adapter import RedisCacheAdapter


def __getattr__(name: str):
    """
    延迟导入适配器 / Lazy import adapters
    
    避免在导入模块时加载所有依赖
    Avoid loading all dependencies when importing module
    """
    # K-Line Tokenizer / K线分词器
    if name in ("KLineTokenizer", "TokenizerConfig", "TokenizerError"):
        from .kline_tokenizer import KLineTokenizer, TokenizerConfig, TokenizerError
        return {
            "KLineTokenizer": KLineTokenizer,
            "TokenizerConfig": TokenizerConfig,
            "TokenizerError": TokenizerError,
        }[name]
    
    # Kronos适配器 / Kronos adapter
    if name in ("KronosAdapter", "KronosConfig", "PredictionResult", "KronosTrendAnalyzer"):
        from .kronos_adapter import KronosAdapter, KronosConfig, PredictionResult, KronosTrendAnalyzer
        return {
            "KronosAdapter": KronosAdapter,
            "KronosConfig": KronosConfig,
            "PredictionResult": PredictionResult,
            "KronosTrendAnalyzer": KronosTrendAnalyzer,
        }[name]
    
    # RD-Agent适配器 / RD-Agent adapter
    if name in ("RDAgentAdapter", "RDAgentConfig", "FactorResult", "ModelTuningResult", "ResearchReport"):
        from .rd_agent_adapter import (
            RDAgentAdapter,
            RDAgentConfig,
            FactorResult,
            ModelTuningResult,
            ResearchReport,
        )
        return {
            "RDAgentAdapter": RDAgentAdapter,
            "RDAgentConfig": RDAgentConfig,
            "FactorResult": FactorResult,
            "ModelTuningResult": ModelTuningResult,
            "ResearchReport": ResearchReport,
        }[name]
    
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = [
    # MLflow适配器 / MLflow adapter
    "MLflowAdapter",
    "MLflowConfig",
    
    # 缓存适配器 / Cache adapter
    "RedisCacheAdapter",
    
    # K-Line Tokenizer / K线分词器 (延迟导入 / lazy import)
    "KLineTokenizer",
    "TokenizerConfig",
    "TokenizerError",
    
    # Kronos适配器 / Kronos adapter (延迟导入 / lazy import)
    "KronosAdapter",
    "KronosConfig",
    "PredictionResult",
    "KronosTrendAnalyzer",
    
    # RD-Agent适配器 / RD-Agent adapter (延迟导入 / lazy import)
    "RDAgentAdapter",
    "RDAgentConfig",
    "FactorResult",
    "ModelTuningResult",
    "ResearchReport",
]
