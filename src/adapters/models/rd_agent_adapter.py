"""
RD-Agent适配器 / RD-Agent Adapter

封装微软RD-Agent框架，提供自动化研究与开发能力
Wraps Microsoft RD-Agent framework, provides automated research and development capabilities

RD-Agent是一个用于自动化研究与开发的框架，支持：
- 自动化因子挖掘 / Automated factor mining
- 模型自动调优 / Automated model tuning
- 研究报告生成 / Research report generation

参考 / Reference: https://github.com/microsoft/RD-Agent
"""

import asyncio
import json
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field

from src.core.exceptions import QuantPlatformError


class RDAgentError(QuantPlatformError):
    """RD-Agent异常 / RD-Agent error"""
    pass


class RDAgentConfig(BaseModel):
    """
    RD-Agent适配器配置 / RD-Agent Adapter Configuration
    """
    # RD-Agent安装路径 / RD-Agent installation path
    rdagent_path: str = Field(
        default="",
        description="RD-Agent安装路径，为空则使用pip安装的版本 / RD-Agent installation path, empty for pip installed version"
    )
    
    # 工作目录 / Working directory
    workspace_dir: str = Field(
        default="data/rdagent_workspace",
        description="RD-Agent工作目录 / RD-Agent workspace directory"
    )
    
    # LLM配置 / LLM configuration
    llm_provider: str = Field(
        default="openai",
        description="LLM提供商 / LLM provider (openai/azure/local)"
    )
    llm_model: str = Field(
        default="gpt-4",
        description="LLM模型名称 / LLM model name"
    )
    llm_api_key_env: str = Field(
        default="OPENAI_API_KEY",
        description="LLM API密钥环境变量名 / LLM API key environment variable name"
    )
    
    # 执行配置 / Execution configuration
    max_iterations: int = Field(
        default=10,
        ge=1,
        description="最大迭代次数 / Maximum iterations"
    )
    timeout_seconds: int = Field(
        default=3600,
        ge=60,
        description="执行超时时间(秒) / Execution timeout in seconds"
    )
    
    # Mock模式 / Mock mode
    mock_mode: bool = Field(
        default=False,
        description="模拟模式，用于测试 / Mock mode for testing"
    )


class FactorResult(BaseModel):
    """
    因子挖掘结果 / Factor Mining Result
    """
    factor_name: str = Field(..., description="因子名称 / Factor name")
    factor_expression: str = Field(..., description="因子表达式 / Factor expression")
    factor_description: str = Field(default="", description="因子描述 / Factor description")
    ic_mean: float = Field(default=0.0, description="IC均值 / IC mean")
    ic_std: float = Field(default=0.0, description="IC标准差 / IC standard deviation")
    ir: float = Field(default=0.0, description="信息比率 / Information ratio")
    turnover: float = Field(default=0.0, description="换手率 / Turnover")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="元数据 / Metadata")


class ModelTuningResult(BaseModel):
    """
    模型调优结果 / Model Tuning Result
    """
    model_name: str = Field(..., description="模型名称 / Model name")
    best_params: Dict[str, Any] = Field(default_factory=dict, description="最优参数 / Best parameters")
    metrics: Dict[str, float] = Field(default_factory=dict, description="评估指标 / Evaluation metrics")
    iterations: int = Field(default=0, description="迭代次数 / Number of iterations")
    improvement: float = Field(default=0.0, description="性能提升 / Performance improvement")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")


class ResearchReport(BaseModel):
    """
    研究报告 / Research Report
    """
    title: str = Field(..., description="报告标题 / Report title")
    summary: str = Field(default="", description="摘要 / Summary")
    sections: List[Dict[str, str]] = Field(default_factory=list, description="章节列表 / Section list")
    conclusions: List[str] = Field(default_factory=list, description="结论 / Conclusions")
    recommendations: List[str] = Field(default_factory=list, description="建议 / Recommendations")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")


class RDAgentTask(BaseModel):
    """
    RD-Agent任务 / RD-Agent Task
    """
    task_id: str = Field(..., description="任务ID / Task ID")
    task_type: str = Field(..., description="任务类型 / Task type")
    status: str = Field(default="pending", description="任务状态 / Task status")
    progress: float = Field(default=0.0, ge=0, le=100, description="进度百分比 / Progress percentage")
    result: Optional[Dict[str, Any]] = Field(default=None, description="任务结果 / Task result")
    error: Optional[str] = Field(default=None, description="错误信息 / Error message")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间 / Created at")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="更新时间 / Updated at")


class RDAgentAdapter:
    """
    RD-Agent适配器 / RD-Agent Adapter
    
    封装微软RD-Agent框架，提供自动化研究与开发能力
    Wraps Microsoft RD-Agent framework for automated R&D
    
    主要功能 / Main Features:
    - 自动化因子挖掘 / Automated factor mining
    - 模型自动调优 / Automated model tuning
    - 研究报告生成 / Research report generation
    
    使用示例 / Usage Example:
        config = RDAgentConfig(llm_model="gpt-4")
        adapter = RDAgentAdapter(config=config)
        await adapter.initialize()
        
        # 因子挖掘 / Factor mining
        factors = await adapter.mine_factors(
            data=market_data,
            target="returns",
            n_factors=10
        )
        
        # 模型调优 / Model tuning
        result = await adapter.tune_model(
            model_type="lightgbm",
            data=training_data,
            target="returns"
        )
    """
    
    def __init__(self, config: Optional[RDAgentConfig] = None):
        """
        初始化RD-Agent适配器 / Initialize RD-Agent adapter
        
        Args:
            config: 适配器配置 / Adapter configuration
        """
        self.config = config or RDAgentConfig()
        self._workspace_path: Optional[Path] = None
        self._initialized = False
        self._tasks: Dict[str, RDAgentTask] = {}
    
    async def initialize(self) -> None:
        """
        初始化适配器 / Initialize adapter
        
        创建工作目录，验证RD-Agent安装
        Create workspace directory, verify RD-Agent installation
        """
        if self._initialized:
            return
        
        # 创建工作目录 / Create workspace directory
        self._workspace_path = Path(self.config.workspace_dir)
        self._workspace_path.mkdir(parents=True, exist_ok=True)
        
        # 创建子目录 / Create subdirectories
        (self._workspace_path / "factors").mkdir(exist_ok=True)
        (self._workspace_path / "models").mkdir(exist_ok=True)
        (self._workspace_path / "reports").mkdir(exist_ok=True)
        (self._workspace_path / "logs").mkdir(exist_ok=True)
        
        if not self.config.mock_mode:
            # 验证RD-Agent安装 / Verify RD-Agent installation
            await self._verify_installation()
        
        self._initialized = True
    
    async def cleanup(self) -> None:
        """
        清理资源 / Cleanup resources
        """
        self._tasks.clear()
        self._initialized = False
    
    async def _verify_installation(self) -> None:
        """
        验证RD-Agent安装 / Verify RD-Agent installation
        """
        try:
            # 尝试导入rdagent / Try to import rdagent
            def _check():
                try:
                    import rdagent
                    return True
                except ImportError:
                    return False
            
            loop = asyncio.get_event_loop()
            installed = await loop.run_in_executor(None, _check)
            
            if not installed:
                raise RDAgentError(
                    "RD-Agent未安装，请运行: pip install rdagent / "
                    "RD-Agent not installed, please run: pip install rdagent"
                )
        except Exception as e:
            if not isinstance(e, RDAgentError):
                raise RDAgentError(f"验证RD-Agent安装失败 / Failed to verify RD-Agent: {e}")
            raise
    
    def _generate_task_id(self) -> str:
        """
        生成任务ID / Generate task ID
        """
        import uuid
        return str(uuid.uuid4())[:8]
    
    async def mine_factors(
        self,
        data: Any,
        target: str = "returns",
        n_factors: int = 10,
        factor_types: Optional[List[str]] = None,
        constraints: Optional[Dict[str, Any]] = None
    ) -> List[FactorResult]:
        """
        自动化因子挖掘 / Automated factor mining
        
        使用RD-Agent的因子挖掘能力自动发现有效因子
        Use RD-Agent's factor mining capability to automatically discover effective factors
        
        Args:
            data: 市场数据 / Market data (DataFrame or path)
            target: 目标变量 / Target variable
            n_factors: 要挖掘的因子数量 / Number of factors to mine
            factor_types: 因子类型列表 / Factor type list (e.g., ["momentum", "value", "volatility"])
            constraints: 约束条件 / Constraints (e.g., {"min_ic": 0.03, "max_turnover": 0.5})
        
        Returns:
            List[FactorResult]: 挖掘到的因子列表 / List of mined factors
        """
        if not self._initialized:
            await self.initialize()
        
        # Mock模式 / Mock mode
        if self.config.mock_mode:
            return self._generate_mock_factors(n_factors)
        
        # 创建任务 / Create task
        task_id = self._generate_task_id()
        task = RDAgentTask(
            task_id=task_id,
            task_type="factor_mining",
            status="running"
        )
        self._tasks[task_id] = task
        
        try:
            # 准备配置 / Prepare configuration
            config = {
                "target": target,
                "n_factors": n_factors,
                "factor_types": factor_types or ["momentum", "value", "volatility", "quality"],
                "constraints": constraints or {},
                "max_iterations": self.config.max_iterations
            }
            
            # 执行因子挖掘 / Execute factor mining
            factors = await self._run_factor_mining(data, config)
            
            task.status = "completed"
            task.progress = 100
            task.result = {"factors": [f.model_dump() for f in factors]}
            
            return factors
            
        except Exception as e:
            task.status = "failed"
            task.error = str(e)
            raise RDAgentError(f"因子挖掘失败 / Factor mining failed: {e}")
    
    async def _run_factor_mining(
        self,
        data: Any,
        config: Dict[str, Any]
    ) -> List[FactorResult]:
        """
        执行因子挖掘 / Execute factor mining
        """
        def _mine():
            try:
                from rdagent.scenarios.qlib.factor_extraction import FactorExtractor
                
                extractor = FactorExtractor(
                    llm_model=self.config.llm_model,
                    max_iterations=config["max_iterations"]
                )
                
                raw_factors = extractor.extract(
                    data=data,
                    target=config["target"],
                    n_factors=config["n_factors"],
                    factor_types=config["factor_types"]
                )
                
                return [
                    FactorResult(
                        factor_name=f["name"],
                        factor_expression=f["expression"],
                        factor_description=f.get("description", ""),
                        ic_mean=f.get("ic_mean", 0.0),
                        ic_std=f.get("ic_std", 0.0),
                        ir=f.get("ir", 0.0),
                        turnover=f.get("turnover", 0.0),
                        metadata=f.get("metadata", {})
                    )
                    for f in raw_factors
                ]
            except ImportError:
                # RD-Agent未完全安装，返回空列表
                # RD-Agent not fully installed, return empty list
                return []
        
        loop = asyncio.get_event_loop()
        return await asyncio.wait_for(
            loop.run_in_executor(None, _mine),
            timeout=self.config.timeout_seconds
        )
    
    async def tune_model(
        self,
        model_type: str,
        data: Any,
        target: str = "returns",
        param_space: Optional[Dict[str, Any]] = None,
        metric: str = "ic"
    ) -> ModelTuningResult:
        """
        自动化模型调优 / Automated model tuning
        
        使用RD-Agent自动搜索最优模型参数
        Use RD-Agent to automatically search for optimal model parameters
        
        Args:
            model_type: 模型类型 / Model type (e.g., "lightgbm", "xgboost", "catboost")
            data: 训练数据 / Training data
            target: 目标变量 / Target variable
            param_space: 参数搜索空间 / Parameter search space
            metric: 优化指标 / Optimization metric
        
        Returns:
            ModelTuningResult: 调优结果 / Tuning result
        """
        if not self._initialized:
            await self.initialize()
        
        # Mock模式 / Mock mode
        if self.config.mock_mode:
            return self._generate_mock_tuning_result(model_type)
        
        # 创建任务 / Create task
        task_id = self._generate_task_id()
        task = RDAgentTask(
            task_id=task_id,
            task_type="model_tuning",
            status="running"
        )
        self._tasks[task_id] = task
        
        try:
            # 默认参数空间 / Default parameter space
            default_param_space = self._get_default_param_space(model_type)
            param_space = param_space or default_param_space
            
            # 执行调优 / Execute tuning
            result = await self._run_model_tuning(
                model_type, data, target, param_space, metric
            )
            
            task.status = "completed"
            task.progress = 100
            task.result = result.model_dump()
            
            return result
            
        except Exception as e:
            task.status = "failed"
            task.error = str(e)
            raise RDAgentError(f"模型调优失败 / Model tuning failed: {e}")
    
    def _get_default_param_space(self, model_type: str) -> Dict[str, Any]:
        """
        获取默认参数空间 / Get default parameter space
        """
        spaces = {
            "lightgbm": {
                "num_leaves": {"type": "int", "low": 20, "high": 150},
                "learning_rate": {"type": "float", "low": 0.01, "high": 0.3},
                "n_estimators": {"type": "int", "low": 100, "high": 1000},
                "max_depth": {"type": "int", "low": 3, "high": 12},
                "min_child_samples": {"type": "int", "low": 10, "high": 100}
            },
            "xgboost": {
                "max_depth": {"type": "int", "low": 3, "high": 12},
                "learning_rate": {"type": "float", "low": 0.01, "high": 0.3},
                "n_estimators": {"type": "int", "low": 100, "high": 1000},
                "subsample": {"type": "float", "low": 0.6, "high": 1.0},
                "colsample_bytree": {"type": "float", "low": 0.6, "high": 1.0}
            },
            "catboost": {
                "depth": {"type": "int", "low": 4, "high": 10},
                "learning_rate": {"type": "float", "low": 0.01, "high": 0.3},
                "iterations": {"type": "int", "low": 100, "high": 1000},
                "l2_leaf_reg": {"type": "float", "low": 1, "high": 10}
            }
        }
        return spaces.get(model_type, {})
    
    async def _run_model_tuning(
        self,
        model_type: str,
        data: Any,
        target: str,
        param_space: Dict[str, Any],
        metric: str
    ) -> ModelTuningResult:
        """
        执行模型调优 / Execute model tuning
        """
        def _tune():
            try:
                from rdagent.scenarios.qlib.model_tuning import ModelTuner
                
                tuner = ModelTuner(
                    model_type=model_type,
                    llm_model=self.config.llm_model,
                    max_iterations=self.config.max_iterations
                )
                
                result = tuner.tune(
                    data=data,
                    target=target,
                    param_space=param_space,
                    metric=metric
                )
                
                return ModelTuningResult(
                    model_name=model_type,
                    best_params=result["best_params"],
                    metrics=result["metrics"],
                    iterations=result["iterations"],
                    improvement=result.get("improvement", 0.0)
                )
            except ImportError:
                # 返回默认结果 / Return default result
                return ModelTuningResult(
                    model_name=model_type,
                    best_params={},
                    metrics={},
                    iterations=0
                )
        
        loop = asyncio.get_event_loop()
        return await asyncio.wait_for(
            loop.run_in_executor(None, _tune),
            timeout=self.config.timeout_seconds
        )
    
    async def generate_report(
        self,
        topic: str,
        data: Optional[Any] = None,
        analysis_results: Optional[Dict[str, Any]] = None,
        report_type: str = "factor_analysis"
    ) -> ResearchReport:
        """
        生成研究报告 / Generate research report
        
        使用LLM自动生成研究报告
        Use LLM to automatically generate research report
        
        Args:
            topic: 报告主题 / Report topic
            data: 相关数据 / Related data
            analysis_results: 分析结果 / Analysis results
            report_type: 报告类型 / Report type
        
        Returns:
            ResearchReport: 研究报告 / Research report
        """
        if not self._initialized:
            await self.initialize()
        
        # Mock模式 / Mock mode
        if self.config.mock_mode:
            return self._generate_mock_report(topic, report_type)
        
        try:
            report = await self._run_report_generation(
                topic, data, analysis_results, report_type
            )
            
            # 保存报告 / Save report
            report_path = self._workspace_path / "reports" / f"{topic.replace(' ', '_')}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.json"
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump(report.model_dump(mode="json"), f, ensure_ascii=False, indent=2)
            
            return report
            
        except Exception as e:
            raise RDAgentError(f"报告生成失败 / Report generation failed: {e}")
    
    async def _run_report_generation(
        self,
        topic: str,
        data: Optional[Any],
        analysis_results: Optional[Dict[str, Any]],
        report_type: str
    ) -> ResearchReport:
        """
        执行报告生成 / Execute report generation
        """
        def _generate():
            try:
                from rdagent.scenarios.qlib.report_generation import ReportGenerator
                
                generator = ReportGenerator(
                    llm_model=self.config.llm_model
                )
                
                result = generator.generate(
                    topic=topic,
                    data=data,
                    analysis_results=analysis_results,
                    report_type=report_type
                )
                
                return ResearchReport(
                    title=result["title"],
                    summary=result["summary"],
                    sections=result["sections"],
                    conclusions=result["conclusions"],
                    recommendations=result["recommendations"]
                )
            except ImportError:
                return ResearchReport(
                    title=topic,
                    summary="Report generation requires RD-Agent installation",
                    sections=[],
                    conclusions=[],
                    recommendations=[]
                )
        
        loop = asyncio.get_event_loop()
        return await asyncio.wait_for(
            loop.run_in_executor(None, _generate),
            timeout=self.config.timeout_seconds
        )
    
    async def get_task_status(self, task_id: str) -> Optional[RDAgentTask]:
        """
        获取任务状态 / Get task status
        
        Args:
            task_id: 任务ID / Task ID
        
        Returns:
            Optional[RDAgentTask]: 任务信息 / Task information
        """
        return self._tasks.get(task_id)
    
    async def list_tasks(self) -> List[RDAgentTask]:
        """
        列出所有任务 / List all tasks
        
        Returns:
            List[RDAgentTask]: 任务列表 / Task list
        """
        return list(self._tasks.values())
    
    def _generate_mock_factors(self, n_factors: int) -> List[FactorResult]:
        """
        生成模拟因子 / Generate mock factors
        """
        import random
        
        factor_templates = [
            ("momentum_{}d", "close.pct_change({}).rolling({}).mean()", "{}日动量因子"),
            ("volatility_{}d", "close.pct_change().rolling({}).std()", "{}日波动率因子"),
            ("volume_ratio_{}d", "volume / volume.rolling({}).mean()", "{}日成交量比率"),
            ("price_position_{}d", "(close - close.rolling({}).min()) / (close.rolling({}).max() - close.rolling({}).min())", "{}日价格位置"),
            ("rsi_{}", "ta.RSI(close, {})", "{}周期RSI"),
        ]
        
        factors = []
        for i in range(n_factors):
            template = random.choice(factor_templates)
            period = random.choice([5, 10, 20, 30, 60])
            
            factors.append(FactorResult(
                factor_name=template[0].format(period),
                factor_expression=template[1].format(period, period, period, period),
                factor_description=template[2].format(period),
                ic_mean=random.uniform(0.02, 0.08),
                ic_std=random.uniform(0.03, 0.06),
                ir=random.uniform(0.3, 1.2),
                turnover=random.uniform(0.1, 0.5),
                metadata={"period": period, "mock": True}
            ))
        
        return factors
    
    def _generate_mock_tuning_result(self, model_type: str) -> ModelTuningResult:
        """
        生成模拟调优结果 / Generate mock tuning result
        """
        import random
        
        params = self._get_default_param_space(model_type)
        best_params = {}
        
        for param, space in params.items():
            if space["type"] == "int":
                best_params[param] = random.randint(space["low"], space["high"])
            else:
                best_params[param] = random.uniform(space["low"], space["high"])
        
        return ModelTuningResult(
            model_name=model_type,
            best_params=best_params,
            metrics={
                "ic": random.uniform(0.03, 0.08),
                "icir": random.uniform(0.4, 1.0),
                "rank_ic": random.uniform(0.03, 0.08),
                "sharpe": random.uniform(0.5, 2.0)
            },
            iterations=random.randint(50, 100),
            improvement=random.uniform(0.05, 0.20)
        )
    
    def _generate_mock_report(self, topic: str, report_type: str) -> ResearchReport:
        """
        生成模拟报告 / Generate mock report
        """
        return ResearchReport(
            title=f"{topic} - 研究报告 / Research Report",
            summary=f"本报告对{topic}进行了深入分析... / This report provides in-depth analysis of {topic}...",
            sections=[
                {"title": "背景介绍 / Background", "content": "市场背景分析... / Market background analysis..."},
                {"title": "数据分析 / Data Analysis", "content": "数据统计结果... / Statistical results..."},
                {"title": "模型结果 / Model Results", "content": "模型预测结果... / Model prediction results..."}
            ],
            conclusions=[
                "结论1: 因子表现稳定 / Conclusion 1: Factor performance is stable",
                "结论2: 模型具有预测能力 / Conclusion 2: Model has predictive power"
            ],
            recommendations=[
                "建议1: 继续监控因子表现 / Recommendation 1: Continue monitoring factor performance",
                "建议2: 考虑组合优化 / Recommendation 2: Consider portfolio optimization"
            ]
        )
    
    async def __aenter__(self) -> "RDAgentAdapter":
        """异步上下文管理器入口 / Async context manager entry"""
        await self.initialize()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """异步上下文管理器出口 / Async context manager exit"""
        await self.cleanup()
